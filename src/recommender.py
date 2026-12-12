"""Step 3 of the pipeline: billing + profile -> cost_optimization_report.json."""
import json
from pathlib import Path
from typing import Optional

from src.analyzer import analyze_costs, load_billing, summarize
from src.config import REPORT_FILE
from src.json_llm import LLMOutputError, generate_validated
from src.profile_extractor import load_profile
from src.prompts import build_recommendation_prompt
from src.schemas import (
    Analysis, BillingRecord, CostOptimizationReport, ProjectProfile,
    Recommendation, RecommendationList,
)


def _make_checker(service_names: list[str]):
    """Reject recommendations for services that are not on the bill."""
    valid = {name.lower() for name in service_names}

    def check(data: RecommendationList) -> None:
        unknown = [r.service for r in data.recommendations if r.service.lower() not in valid]
        if unknown:
            raise ValueError(
                f"These services are not on the bill: {unknown}. "
                f"'service' must be exactly one of: {service_names}"
            )

    return check


def _fix_numbers(recs: list[Recommendation], analysis: Analysis) -> list[Recommendation]:
    """Overwrite the LLM's cost figures with the real ones from the bill."""
    canonical = {name.lower(): name for name in analysis.service_costs}
    fixed = []
    for rec in recs:
        name = canonical[rec.service.lower()]
        actual = analysis.service_costs[name]
        fixed.append(rec.model_copy(update={
            "service": name,
            "current_cost": actual,
            "potential_savings": round(min(rec.potential_savings, actual), 2),
        }))
    return fixed


def generate_recommendations(
    profile: ProjectProfile, records: list[BillingRecord], analysis: Analysis
) -> list[Recommendation]:
    """Ask the LLM for 6-10 recommendations, then correct its numbers."""
    service_names = list(analysis.service_costs)
    system = build_recommendation_prompt(service_names, analysis.is_over_budget)
    payload = json.dumps(
        {
            "project_profile": profile.model_dump(),
            "cost_analysis": analysis.model_dump(),
            "billing_records": [r.model_dump() for r in records],
        },
        indent=2,
    )
    try:
        data = generate_validated(
            system, payload, RecommendationList, validator=_make_checker(service_names)
        )
    except LLMOutputError as exc:
        raise LLMOutputError(f"Could not generate valid recommendations.\n{exc}") from exc

    return _fix_numbers(data.recommendations, analysis)


def run_cost_analysis(
    profile: Optional[ProjectProfile] = None,
    records: Optional[list[BillingRecord]] = None,
    report_path: Path = REPORT_FILE,
) -> CostOptimizationReport:
    """Run analysis + recommendations and save cost_optimization_report.json."""
    profile = profile or load_profile()
    records = records or load_billing()

    analysis = analyze_costs(records, profile.budget_inr_per_month)
    recommendations = generate_recommendations(profile, records, analysis)

    report = CostOptimizationReport(
        project_name=profile.name,
        analysis=analysis,
        recommendations=recommendations,
        summary=summarize(recommendations, analysis),
    )
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
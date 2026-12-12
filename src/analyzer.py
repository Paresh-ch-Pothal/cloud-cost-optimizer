"""Cost math. No LLM here, so every number is exact and testable."""
import json
from pathlib import Path

from src.config import BILLING_FILE
from src.schemas import Analysis, BillingRecord, Recommendation, Summary

HIGH_COST_SHARE = 0.20    # a service is "high cost" if it is >= 20% of the total
HIGH_IMPACT_SHARE = 0.10  # a recommendation is "high impact" if it saves >= 10% of the total


def load_billing(path: Path = BILLING_FILE) -> list[BillingRecord]:
    """Load mock_billing.json and re-validate every record."""
    if not path.exists():
        raise FileNotFoundError("mock_billing.json not found. Generate billing first.")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [BillingRecord.model_validate(item) for item in raw]


def analyze_costs(records: list[BillingRecord], budget: float) -> Analysis:
    """Total the bill, compare it with the budget, and find expensive services."""
    totals: dict[str, float] = {}
    for record in records:
        totals[record.service] = totals.get(record.service, 0) + record.cost_inr

    # Most expensive first
    service_costs = {
        name: round(cost, 2)
        for name, cost in sorted(totals.items(), key=lambda item: item[1], reverse=True)
    }
    total = round(sum(service_costs.values()), 2)

    high_cost = {
        name: cost for name, cost in service_costs.items()
        if total and cost / total >= HIGH_COST_SHARE
    }
    if not high_cost and service_costs:           # always report at least the top service
        top_name, top_cost = next(iter(service_costs.items()))
        high_cost = {top_name: top_cost}

    return Analysis(
        total_monthly_cost=total,
        budget=budget,
        budget_variance=round(total - budget, 2),  # positive = over budget
        service_costs=service_costs,
        high_cost_services=high_cost,
        is_over_budget=total > budget,
    )


def summarize(recommendations: list[Recommendation], analysis: Analysis) -> Summary:
    """Summarise savings without double-counting.

    Several ideas may target the same service, and you cannot save the same money
    twice. So per service we count only the largest saving, and cap the total at
    the whole bill.
    """
    best_per_service: dict[str, float] = {}
    for rec in recommendations:
        key = rec.service.lower()
        best_per_service[key] = max(best_per_service.get(key, 0), rec.potential_savings)

    total_cost = analysis.total_monthly_cost
    total_savings = min(sum(best_per_service.values()), total_cost)
    percentage = (total_savings / total_cost * 100) if total_cost else 0.0
    high_impact = sum(
        1 for rec in recommendations
        if total_cost and rec.potential_savings / total_cost >= HIGH_IMPACT_SHARE
    )

    return Summary(
        total_potential_savings=round(total_savings, 2),
        savings_percentage=round(percentage, 2),
        recommendations_count=len(recommendations),
        high_impact_recommendations=high_impact,
    )
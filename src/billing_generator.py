"""Step 2 of the pipeline: project profile -> mock_billing.json."""
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

from src.config import BILLING_FILE
from src.json_llm import LLMOutputError, generate_validated
from src.profile_extractor import load_profile
from src.prompts import build_billing_prompt
from src.schemas import BillingData, BillingRecord, ProjectProfile

SUPPORTED_PROVIDERS = ("aws", "azure", "gcp")


def last_month() -> str:
    """Return last month as 'YYYY-MM' (billing is for the last full month)."""
    first_of_this_month = date.today().replace(day=1)
    return (first_of_this_month - timedelta(days=1)).strftime("%Y-%m")


def detect_provider(profile: ProjectProfile) -> str:
    """Guess the cloud provider from the tech stack; default to AWS."""
    text = " ".join(profile.tech_stack.values()).lower() + " " + profile.description.lower()
    if "azure" in text:
        return "azure"
    if "gcp" in text or "google cloud" in text:
        return "gcp"
    return "aws"


def make_checker(provider: str, month: str, budget: float):
    """Build the extra rules the generated billing must satisfy."""
    low, high = budget * 0.6, budget * 1.6  # wider than the prompt's 80-130% target

    def check(data: BillingData) -> None:
        wrong = {r.cloud_provider for r in data.records} - {provider}
        if wrong:
            raise ValueError(f"All records must have cloud_provider '{provider}', found {sorted(wrong)}")
        wrong_months = {r.month for r in data.records} - {month}
        if wrong_months:
            raise ValueError(f"All records must use month '{month}', found {sorted(wrong_months)}")
        total = sum(r.cost_inr for r in data.records)
        if not low <= total <= high:
            raise ValueError(
                f"The costs add up to {total:.0f} INR, but they must add up to "
                f"between {budget * 0.8:.0f} and {budget * 1.3:.0f} INR."
            )

    return check


def generate_billing(
    profile: Optional[ProjectProfile] = None,
    provider: Optional[str] = None,
    billing_path: Path = BILLING_FILE,
) -> list[BillingRecord]:
    """Generate synthetic billing for the profile and save it as mock_billing.json."""
    profile = profile or load_profile()
    provider = (provider or detect_provider(profile)).lower()
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Provider must be one of {SUPPORTED_PROVIDERS}, got '{provider}'")

    month = last_month()
    system = build_billing_prompt(provider, month, profile.budget_inr_per_month)
    checker = make_checker(provider, month, profile.budget_inr_per_month)

    try:
        data = generate_validated(
            system, profile.model_dump_json(indent=2), BillingData, validator=checker
        )
    except LLMOutputError as exc:
        raise LLMOutputError(f"Could not generate valid billing data.\n{exc}") from exc

    # The PDF wants a plain list in mock_billing.json, so save only the records.
    records = data.records
    billing_path.write_text(
        json.dumps([r.model_dump() for r in records], indent=2), encoding="utf-8"
    )
    return records

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


Category = Literal["compute", "database", "storage", "networking", "monitoring", "other"]
Level = Literal["low", "medium", "high"]
RecType = Literal[
    "right_sizing", "reserved_pricing", "free_tier", "open_source",
    "alternative_provider", "storage_tiering", "architecture",
    "optimization", "other",
]

REQUIRED_CATEGORIES = {"compute", "database", "storage", "networking", "monitoring"}


def _lower(value):
    
    return value.strip().lower() if isinstance(value, str) else value



class ProjectProfile(BaseModel):
    name: str = Field(min_length=1)
    budget_inr_per_month: float = Field(gt=0)
    description: str = Field(min_length=1)
    tech_stack: dict[str, str] = Field(min_length=1)
    non_functional_requirements: list[str] = Field(default_factory=list)



class BillingRecord(BaseModel):
    
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    service: str = Field(min_length=1)
    category: Category
    cloud_provider: Literal["aws", "azure", "gcp"] = "aws"
    resource_id: str
    region: str
    usage_type: str
    usage_quantity: float = Field(ge=0)
    unit: str
    cost_inr: float = Field(ge=0)
    desc: str

    _normalise = field_validator("category", "cloud_provider", mode="before")(_lower)


class BillingData(BaseModel):
    """What the LLM returns for billing: an object holding 12-20 records."""
    records: list[BillingRecord] = Field(min_length=12, max_length=20)

    @model_validator(mode="after")
    def _check_distribution(self):
        present = {r.category for r in self.records}
        missing = REQUIRED_CATEGORIES - present
        if missing:
            raise ValueError(f"Billing must include these categories too: {sorted(missing)}")
        return self



class Recommendation(BaseModel):
    title: str
    service: str
    current_cost: float = Field(ge=0)
    potential_savings: float = Field(ge=0)
    recommendation_type: RecType
    description: str
    implementation_effort: Level
    risk_level: Level
    steps: list[str] = Field(min_length=1)
    cloud_providers: list[str] = Field(min_length=1)

    _normalise = field_validator(
        "recommendation_type", "implementation_effort", "risk_level", mode="before"
    )(_lower)

    @model_validator(mode="after")
    def _savings_not_above_cost(self):
        if self.potential_savings > self.current_cost:
            raise ValueError(
                f"'{self.title}': potential_savings ({self.potential_savings}) "
                f"cannot exceed current_cost ({self.current_cost})"
            )
        return self


class RecommendationList(BaseModel):
    """What the LLM returns for recommendations: 6-10 items, multi-cloud."""
    recommendations: list[Recommendation] = Field(min_length=6, max_length=10)

    @model_validator(mode="after")
    def _check_variety(self):
        types = {r.recommendation_type for r in self.recommendations}
        if not types & {"open_source", "free_tier"}:
            raise ValueError("Include at least one open_source or free_tier recommendation")
        providers = {p.strip().lower() for r in self.recommendations for p in r.cloud_providers}
        if len(providers) < 3:
            raise ValueError("Recommendations must cover several providers (AWS, Azure, GCP, open source)")
        return self



class Analysis(BaseModel):
    total_monthly_cost: float
    budget: float
    budget_variance: float
    service_costs: dict[str, float]
    high_cost_services: dict[str, float]
    is_over_budget: bool


class Summary(BaseModel):
    total_potential_savings: float
    savings_percentage: float
    recommendations_count: int
    high_impact_recommendations: int


class CostOptimizationReport(BaseModel):
    """cost_optimization_report.json"""
    project_name: str
    analysis: Analysis
    recommendations: list[Recommendation]
    summary: Summary
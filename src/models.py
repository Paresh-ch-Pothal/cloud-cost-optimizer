"""The shape of every JSON file. Pydantic rejects data that does not match."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


CATEGORIES = ["compute", "database", "storage", "networking", "monitoring"]
Category = Literal["compute", "database", "storage", "networking", "monitoring", "other"]
Level = Literal["low", "medium", "high"]
RecType = Literal[
    "right_sizing", "reserved_pricing", "free_tier", "open_source",
    "alternative_provider", "storage_tiering", "architecture",
    "optimization", "other",
]


def to_lowercase(value):
    """Converting the value into lowercase"""
    if isinstance(value, str):
        return value.strip().lower()
    return value



class ProjectProfile(BaseModel):
    """project_profile.json"""
    name: str = Field(min_length=1)
    budget_inr_per_month: float = Field(gt=0)
    description: str = Field(min_length=1)
    tech_stack: dict[str, str] = Field(min_length=1)
    non_functional_requirements: list[str] = []



class BillingRecord(BaseModel):
    """One service of mock_billing.json"""
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    service: str
    category: Category
    cloud_provider: Literal["aws", "azure", "gcp"]
    resource_id: str
    region: str
    usage_type: str
    usage_quantity: float = Field(ge=0)        
    unit: str
    cost_inr: float = Field(ge=0)
    desc: str

    @field_validator("category", "cloud_provider", mode="before")
    @classmethod
    def clean_text(cls, value):
        return to_lowercase(value)


class BillingData(BaseModel):
    """What the AI returns for billing: 12 to 20 records."""
    records: list[BillingRecord] = Field(min_length=12, max_length=20)

    @model_validator(mode="after")
    def check_all_categories(self):
        found = {record.category for record in self.records}
        missing = [c for c in CATEGORIES if c not in found]
        if missing:
            raise ValueError(f"Billing must also include these categories: {missing}")
        return self



class Recommendation(BaseModel):
    """Model for each of the record."""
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

    @field_validator(
        "recommendation_type", "implementation_effort", "risk_level", mode="before"
    )
    @classmethod
    def clean_text(cls, value):
        return to_lowercase(value)

    @model_validator(mode="after")
    def savings_not_above_cost(self):
        if self.potential_savings > self.current_cost:
            raise ValueError(
                f"'{self.title}': potential_savings cannot exceed current_cost"
            )
        return self


class RecommendationList(BaseModel):
    """List of recommendations"""
    recommendations: list[Recommendation] = Field(min_length=6, max_length=10)

    @model_validator(mode="after")
    def check_variety(self):
        types = [r.recommendation_type for r in self.recommendations]
        if "open_source" not in types and "free_tier" not in types:
            raise ValueError("Include at least one open_source or free_tier recommendation")

        providers = set()
        for r in self.recommendations:
            for p in r.cloud_providers:
                providers.add(p.strip().lower())
        if len(providers) < 3:
            raise ValueError("Recommendations must cover at least 3 different providers")
        return self



class Analysis(BaseModel):
    total_monthly_cost: float
    budget: float
    budget_variance: float            # total minus budget; positive = over budget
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
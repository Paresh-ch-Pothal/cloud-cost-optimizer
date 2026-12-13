from pydantic import ValidationError

from src.models import BillingData, BillingRecord, ProjectProfile


def make_record(i, category="compute"):
    return BillingRecord(
        month="2026-11", service=f"Svc{i}", category=category, cloud_provider="AWS",
        resource_id=f"r-{i}", region="ap-south-1", usage_type="on-demand",
        usage_quantity=10, unit="hours", cost_inr=100, desc="test",
    )


# 1. A good profile
profile = ProjectProfile(
    name="Food App", budget_inr_per_month=50000, description="A food app.",
    tech_stack={"backend": "Node.js"},
)
print("1. good profile:", profile.name)

# 2. A bad profile: budget -5 and empty tech stack
try:
    ProjectProfile(name="X", budget_inr_per_month=-5, description="d", tech_stack={})
except ValidationError as error:
    print("2. bad profile rejected:", error.error_count(), "errors")

# 3. Capital letters are fixed automatically
print("3. 'AWS' became:", make_record(1).cloud_provider)

# 4. Only 5 records: rejected
try:
    BillingData(records=[make_record(i) for i in range(5)])
except ValidationError as error:
    print("4. 5 records rejected:", error.errors()[0]["msg"])

# 5. 12 records but all 'compute': rejected
try:
    BillingData(records=[make_record(i) for i in range(12)])
except ValidationError as error:
    print("5. missing categories rejected:", error.errors()[0]["msg"])

# 6. 12 records covering all categories: accepted
cats = ["compute", "database", "storage", "networking", "monitoring"]
good = BillingData(records=[make_record(i, cats[i % 5]) for i in range(12)])
print("6. good billing accepted:", len(good.records), "records")
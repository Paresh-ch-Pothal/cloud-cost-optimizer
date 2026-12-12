import sys
from collections import defaultdict

from src.billing_generator import detect_provider, generate_billing
from src.schemas import ProjectProfile

profile = ProjectProfile(
    name="Food Delivery App",
    budget_inr_per_month=50000,
    description="A scalable food delivery platform serving about 10k monthly users.",
    tech_stack={"backend": "Node.js", "database": "PostgreSQL",
                "storage": "Object Storage", "monitoring": "Basic uptime"},
    non_functional_requirements=["Scalability", "Cost efficiency"],
)

provider = next((a for a in sys.argv[1:] if a in ("aws", "azure", "gcp")), None)
print("Provider:", provider or f"auto-detected -> {detect_provider(profile)}")

records = generate_billing(profile, provider)

by_category = defaultdict(float)
for r in records:
    by_category[r.category] += r.cost_inr

print(f"\nRecords: {len(records)}   Total: {sum(by_category.values()):,.0f} INR   Budget: 50,000")
for category, cost in by_category.items():
    print(f"  {category:<11} {cost:>8,.0f}")
print("\nFirst 3 records:")
for r in records[:3]:
    print(f"  {r.service:<22} {r.resource_id:<20} {r.usage_quantity} {r.unit:<10} {r.cost_inr} INR")
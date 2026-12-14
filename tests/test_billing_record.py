import sys

from src.models import ProjectProfile
from src.billing_record import detect_provider, generate_billing

profile = ProjectProfile(
    name="Food Delivery App",
    budget_inr_per_month=50000,
    description="A scalable food delivery platform serving about 10k monthly users.",
    tech_stack={"backend": "Node.js", "database": "PostgreSQL",
                "storage": "Object Storage", "monitoring": "Basic uptime"},
)

# python try_billing.py azure   -> picks azure; no argument -> auto-detect
provider = next((arg for arg in sys.argv[1:] if arg in ("aws", "azure", "gcp")), None)
print("Provider:", provider or f"auto-detected -> {detect_provider(profile)}")

records = generate_billing(profile, provider)

totals = {}
for record in records:
    totals[record.category] = totals.get(record.category, 0) + record.cost_inr

print(f"\nRecords: {len(records)}   Total: {sum(totals.values()):,.0f} INR   Budget: 50,000")
for category, cost in totals.items():
    print(f"  {category:<11}{cost:>9,.0f}")
print("\nFirst 3 records:")
for record in records[:3]:
    print(f"  {record.service:<22}{record.resource_id:<20}{record.usage_quantity} {record.unit:<10}{record.cost_inr} INR")
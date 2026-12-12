from src.analyzer import load_billing
from src.recommender import run_cost_analysis
from src.schemas import ProjectProfile

profile = ProjectProfile(
    name="Food Delivery App",
    budget_inr_per_month=50000,
    description="A scalable food delivery platform serving about 10k monthly users.",
    tech_stack={"backend": "Node.js", "database": "PostgreSQL",
                "storage": "Object Storage", "monitoring": "Basic uptime"},
    non_functional_requirements=["Scalability", "Cost efficiency"],
)

records = load_billing()          # reads output/mock_billing.json from the last billing run
report = run_cost_analysis(profile, records)

a = report.analysis
print(f"Total: {a.total_monthly_cost:,.0f}   Budget: {a.budget:,.0f}   "
      f"Variance: {a.budget_variance:+,.0f}   Over budget: {a.is_over_budget}")
print("\nCost by service:")
for name, cost in a.service_costs.items():
    flag = "  <-- high cost" if name in a.high_cost_services else ""
    print(f"  {name:<26} {cost:>9,.0f}{flag}")

print(f"\nRecommendations ({len(report.recommendations)}):")
for r in report.recommendations:
    print(f"  - {r.title} [{r.recommendation_type}] {r.service}: "
          f"save {r.potential_savings:,.0f} of {r.current_cost:,.0f} "
          f"(effort {r.implementation_effort}, risk {r.risk_level}) {r.cloud_providers}")

s = report.summary
print(f"\nSummary: {s.total_potential_savings:,.0f} INR potential savings "
      f"({s.savings_percentage}%), {s.high_impact_recommendations} high-impact")
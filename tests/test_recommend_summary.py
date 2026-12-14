from src.models import ProjectProfile
from src.recommend_analyzer import load_billing, run_cost_analysis

profile = ProjectProfile(
    name="Food Delivery App",
    budget_inr_per_month=50000,
    description="A scalable food delivery platform serving about 10k monthly users.",
    tech_stack={"backend": "Node.js", "database": "PostgreSQL",
                "storage": "Object Storage", "monitoring": "Basic uptime"},
)

records = load_billing()                  # from your last billing run
report = run_cost_analysis(profile, records)

a = report.analysis
print(f"Total: {a.total_monthly_cost:,.0f}   Budget: {a.budget:,.0f}   "
      f"Variance: {a.budget_variance:+,.0f}   Over budget: {a.is_over_budget}")

print("\nCost by service:")
for name, cost in a.service_costs.items():
    flag = "  <-- high cost" if name in a.high_cost_services else ""
    print(f"  {name:<26}{cost:>9,.0f}{flag}")

print(f"\nRecommendations ({len(report.recommendations)}):")
for rec in report.recommendations:
    print(f"  - {rec.title} [{rec.recommendation_type}] {rec.service}: "
          f"save {rec.potential_savings:,.0f} of {rec.current_cost:,.0f} "
          f"(effort {rec.implementation_effort}, risk {rec.risk_level}) {rec.cloud_providers}")

s = report.summary
print(f"\nSummary: {s.total_potential_savings:,.0f} INR savings ({s.savings_percentage}%), "
      f"{s.high_impact_recommendations} high impact")
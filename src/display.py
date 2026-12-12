"""Terminal output helpers. They only print; no logic."""
from src.schemas import CostOptimizationReport

WIDTH = 64


def print_summary(report: CostOptimizationReport) -> None:
    """Print the cost analysis: totals, budget status, cost by service, savings."""
    a, s = report.analysis, report.summary
    print("\n" + "=" * WIDTH)
    print(f"  COST ANALYSIS: {report.project_name}")
    print("=" * WIDTH)
    print(f"  Monthly cost : {a.total_monthly_cost:>12,.0f} INR")
    print(f"  Budget       : {a.budget:>12,.0f} INR")
    if a.is_over_budget:
        print(f"  Status       : OVER budget by {a.budget_variance:,.0f} INR")
    else:
        print(f"  Status       : within budget ({-a.budget_variance:,.0f} INR to spare)")

    print("\n  Cost by service:")
    for name, cost in a.service_costs.items():
        flag = "   <- high cost" if name in a.high_cost_services else ""
        print(f"    {name:<28}{cost:>10,.0f}{flag}")

    print(f"\n  Potential savings : {s.total_potential_savings:,.0f} INR ({s.savings_percentage}%)")
    print(f"  Recommendations   : {s.recommendations_count} "
          f"({s.high_impact_recommendations} high impact)")


def print_recommendations(report: CostOptimizationReport) -> None:
    """Print every recommendation, biggest saving first."""
    print("\n" + "=" * WIDTH)
    print(f"  RECOMMENDATIONS: {report.project_name}")
    print("=" * WIDTH)

    ranked = sorted(report.recommendations, key=lambda r: r.potential_savings, reverse=True)
    for number, r in enumerate(ranked, start=1):
        print(f"\n{number}. {r.title}")
        print(f"   Service : {r.service}   Type: {r.recommendation_type}")
        print(f"   Saving  : {r.potential_savings:,.0f} of {r.current_cost:,.0f} INR per month")
        print(f"   Effort  : {r.implementation_effort}   Risk: {r.risk_level}")
        print(f"   Clouds  : {', '.join(r.cloud_providers)}")
        print(f"   Why     : {r.description}")
        for step_number, step in enumerate(r.steps, start=1):
            print(f"     {step_number}) {step}")
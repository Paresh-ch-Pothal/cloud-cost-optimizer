import json

from src.config import BILLING_FILE, REPORT_FILE
from src.extract_profile import load_profile
from src.llm import LLMError, ask_for_json_llm
from src.models import (
    Analysis, BillingRecord, CostOptimizationReport, RecommendationList, Summary,
)
from src.prompts import RECOMMEND_PROMPT


"""This is used to load the billing from the mock_billing.json"""
def load_billing():
    if not BILLING_FILE.exists():
        raise FileNotFoundError("mock_billing.json not found. Generate billing first.")
    items = json.loads(BILLING_FILE.read_text(encoding="utf-8"))
    return [BillingRecord(**item) for item in items]


"""Here these steps has been performed
For each of the services find out the total cost for example ec2 , s3 may be used in different applications so make it one and calculate it's cost ---> for each of the service cost check is it high cost (more than 20% of the actual budget or not) ---> find out the sum of cost of all services ---> check whether it is greater than actual budget (over budget) or less.
"""
def analyze_costs(records, budget):
    """Add up the bill and compare it with the budget. No AI, only arithmetic."""
    
    service_costs = {}
    for record in records:
        if record.service not in service_costs:
            service_costs[record.service] = 0
        service_costs[record.service] += record.cost_inr

    
    total = sum(service_costs.values())

    
    high_cost = {}
    for service, cost in service_costs.items():
        if cost >= total * 0.20:
            high_cost[service] = cost

    return Analysis(
        total_monthly_cost=total,
        budget=budget,
        budget_variance=total - budget,      # positive = over budget
        service_costs=service_costs,
        high_cost_services=high_cost,
        is_over_budget=total > budget,
    )



"""Here these steps are taken into considerations
create the prompt with accurate status ----> call the llm for json output ---- > only saved those records which are there in the actual services or billing records"""
def generate_recommendations(profile, analysis):
    
    if analysis.is_over_budget:
        status = "The project is OVER budget, so prioritise the biggest savings."
    else:
        status = "The project is within budget; focus on efficiency."

    prompt = RECOMMEND_PROMPT.format(
        status=status, services=", ".join(analysis.service_costs)
    )
    info = json.dumps(
        {"project_profile": profile.model_dump(), "cost_analysis": analysis.model_dump()},
        indent=2,
    )
    result = ask_for_json_llm(prompt, info, RecommendationList)

    
    good = []
    for rec in result.recommendations:
        if rec.service in analysis.service_costs:
            real_cost = analysis.service_costs[rec.service]
            rec.current_cost = real_cost
            rec.potential_savings = min(rec.potential_savings, real_cost)
            good.append(rec)

    if len(good) < 6:
        raise LLMError("The AI recommended services that are not on the bill. Please run again.")
    return good

"""Here basically we need to find out the summarize of the whole recommendations (10% saves the bill) --> find out the savings and it's precentage"""
def summarize(recommendations, analysis):
    
    total = analysis.total_monthly_cost

    
    best = {}
    for rec in recommendations:
        if rec.service not in best or rec.potential_savings > best[rec.service]:
            best[rec.service] = rec.potential_savings

    savings = min(sum(best.values()), total)  
    percent = savings / total * 100 if total > 0 else 0

    
    high_impact = 0
    for rec in recommendations:
        if rec.potential_savings >= total * 0.10:
            high_impact += 1

    return Summary(
        total_potential_savings=round(savings, 2),
        savings_percentage=round(percent, 2),
        recommendations_count=len(recommendations),
        high_impact_recommendations=high_impact,
    )

"""Here these steps are running
Load the profile ---> load the billing records ---> do the analyze ---> find out the recommendations ---> find out the summary report ---> generate the cost optimization report."""
def run_cost_analysis(profile=None, records=None):
    """Do the whole task and save cost_optimization_report.json."""
    if profile is None:
        profile = load_profile()
    if records is None:
        records = load_billing()

    analysis = analyze_costs(records, profile.budget_inr_per_month)
    recommendations = generate_recommendations(profile, analysis)
    summary = summarize(recommendations, analysis)

    report = CostOptimizationReport(
        project_name=profile.name,
        analysis=analysis,
        recommendations=recommendations,
        summary=summary,
    )
    REPORT_FILE.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
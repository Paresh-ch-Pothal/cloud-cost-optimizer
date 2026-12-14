"""Show the report in the terminal and export it as JSON or HTML."""
import html
import re

from src.config import EXPORT_DIR, REPORT_FILE
from src.models import CostOptimizationReport


def load_report():
    """Read cost_optimization_report.json and check it again."""
    if not REPORT_FILE.exists():
        raise FileNotFoundError("No report yet. Choose menu option 2 first.")
    return CostOptimizationReport.model_validate_json(REPORT_FILE.read_text(encoding="utf-8"))


def saving_of(rec):
    """Used for sorting: the saving of one recommendation."""
    return rec.potential_savings


def file_name(report, ending):
    """'Food Delivery App' -> 'food_delivery_app_report.html'"""
    name = re.sub(r"[^a-z0-9]+", "_", report.project_name.lower()).strip("_")
    return f"{name or 'report'}_report.{ending}"


# ------------------------------------------------------------ terminal output
def print_summary(report):
    a = report.analysis
    s = report.summary

    print("\n" + "=" * 60)
    print(f"  COST ANALYSIS: {report.project_name}")
    print("=" * 60)
    print(f"  Monthly cost : {a.total_monthly_cost:,.0f} INR")
    print(f"  Budget       : {a.budget:,.0f} INR")
    if a.is_over_budget:
        print(f"  Status       : OVER budget by {a.budget_variance:,.0f} INR")
    else:
        print(f"  Status       : within budget ({-a.budget_variance:,.0f} INR to spare)")

    print("\n  Cost by service (most expensive first):")
    for name in sorted(a.service_costs, key=a.service_costs.get, reverse=True):
        note = "   <- high cost" if name in a.high_cost_services else ""
        print(f"    {name:<26}{a.service_costs[name]:>10,.0f}{note}")

    print(f"\n  Potential savings : {s.total_potential_savings:,.0f} INR ({s.savings_percentage}%)")
    print(f"  Recommendations   : {s.recommendations_count} ({s.high_impact_recommendations} high impact)")


def print_recommendations(report):
    print("\n" + "=" * 60)
    print(f"  RECOMMENDATIONS: {report.project_name}")
    print("=" * 60)

    biggest_first = sorted(report.recommendations, key=saving_of, reverse=True)
    number = 1
    for rec in biggest_first:
        print(f"\n{number}. {rec.title}")
        print(f"   Service : {rec.service}   Type: {rec.recommendation_type}")
        print(f"   Saving  : {rec.potential_savings:,.0f} of {rec.current_cost:,.0f} INR per month")
        print(f"   Effort  : {rec.implementation_effort}   Risk: {rec.risk_level}")
        print(f"   Clouds  : {', '.join(rec.cloud_providers)}")
        print(f"   Why     : {rec.description}")
        step_number = 1
        for step in rec.steps:
            print(f"     {step_number}) {step}")
            step_number += 1
        number += 1


# ------------------------------------------------------------------ exports
def export_json(report):
    EXPORT_DIR.mkdir(exist_ok=True)
    path = EXPORT_DIR / file_name(report, "json")
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


STYLE = """
body{font-family:Arial,sans-serif;background:#f4f6f8;margin:0;padding:24px;color:#1f2933}
.page{max-width:900px;margin:auto}
.banner{padding:14px;border-radius:8px;font-weight:bold;margin:16px 0}
.over{background:#fde8e8;color:#9b1c1c}
.ok{background:#def7ec;color:#03543f}
.tiles{display:flex;gap:12px;flex-wrap:wrap}
.tile{flex:1;min-width:150px;background:white;padding:14px;border-radius:8px}
.tile b{font-size:22px;display:block}
table{width:100%;border-collapse:collapse;background:white;margin-top:12px}
th,td{padding:10px;text-align:left;border-bottom:1px solid #e4e7eb}
th{background:#243b53;color:white}
.card{background:white;padding:16px;border-radius:8px;margin-top:14px}
.small{color:#616e7c;font-size:13px}
"""


def export_html(report):
    esc = html.escape          # makes AI text safe to place inside a web page
    a = report.analysis
    s = report.summary

    if a.is_over_budget:
        banner = f'<div class="banner over">Over budget by &#8377;{a.budget_variance:,.0f} per month</div>'
    else:
        banner = f'<div class="banner ok">Within budget, &#8377;{-a.budget_variance:,.0f} to spare</div>'

    rows = ""
    for name in sorted(a.service_costs, key=a.service_costs.get, reverse=True):
        note = " (high cost)" if name in a.high_cost_services else ""
        rows += f"<tr><td>{esc(name)}{note}</td><td>&#8377;{a.service_costs[name]:,.0f}</td></tr>"

    cards = ""
    for rec in sorted(report.recommendations, key=saving_of, reverse=True):
        steps = ""
        for step in rec.steps:
            steps += f"<li>{esc(step)}</li>"
        cards += f"""
<div class="card">
  <h3>{esc(rec.title)}</h3>
  <div class="small">{esc(rec.service)} | {esc(rec.recommendation_type)} |
    effort: {esc(rec.implementation_effort)} | risk: {esc(rec.risk_level)} |
    clouds: {esc(", ".join(rec.cloud_providers))}</div>
  <p><b>Saves &#8377;{rec.potential_savings:,.0f}</b> of &#8377;{rec.current_cost:,.0f} per month</p>
  <p>{esc(rec.description)}</p>
  <ol>{steps}</ol>
</div>"""

    page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Cost Report - {esc(report.project_name)}</title>
<style>{STYLE}</style></head>
<body><div class="page">
<h1>Cost Optimization Report</h1>
<div class="small">{esc(report.project_name)}</div>
{banner}
<div class="tiles">
  <div class="tile"><b>&#8377;{a.total_monthly_cost:,.0f}</b>Monthly cost</div>
  <div class="tile"><b>&#8377;{a.budget:,.0f}</b>Budget</div>
  <div class="tile"><b>&#8377;{s.total_potential_savings:,.0f}</b>Potential savings ({s.savings_percentage}%)</div>
  <div class="tile"><b>{s.recommendations_count}</b>Recommendations</div>
</div>
<h2>Cost by service</h2>
<table><tr><th>Service</th><th>Cost</th></tr>{rows}</table>
<h2>Recommendations</h2>
{cards}
</div></body></html>"""

    EXPORT_DIR.mkdir(exist_ok=True)
    path = EXPORT_DIR / file_name(report, "html")
    path.write_text(page, encoding="utf-8")
    return path
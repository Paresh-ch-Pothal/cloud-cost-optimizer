"""Load the saved report and export it as JSON or a styled HTML page."""
import html
import json
import re
from pathlib import Path

from src.config import EXPORT_DIR, REPORT_FILE
from src.schemas import CostOptimizationReport


def load_report(path: Path = REPORT_FILE) -> CostOptimizationReport:
    """Read cost_optimization_report.json and re-validate it."""
    if not path.exists():
        raise FileNotFoundError("No report yet. Choose menu option 2 first.")
    return CostOptimizationReport.model_validate(json.loads(path.read_text(encoding="utf-8")))


def _slug(name: str) -> str:
    """'Food Delivery App!' -> 'food_delivery_app' (safe for file names)."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "report"


def export_json(report: CostOptimizationReport, folder: Path = EXPORT_DIR) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{_slug(report.project_name)}_report.json"
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


# ------------------------------------------------------------------ HTML
CSS = """
body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f8;color:#1f2933;margin:0;padding:24px}
.wrap{max-width:980px;margin:auto}
h1{margin:0 0 4px} h2{margin-top:32px;border-bottom:2px solid #d9e2ec;padding-bottom:6px}
.sub{color:#616e7c;margin-bottom:20px}
.banner{padding:14px 18px;border-radius:8px;font-weight:600;margin-bottom:16px}
.banner.over{background:#fde8e8;color:#9b1c1c}
.banner.ok{background:#def7ec;color:#03543f}
.kpis{display:flex;gap:12px;flex-wrap:wrap}
.kpi{flex:1;min-width:170px;background:#fff;border-radius:8px;padding:14px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi .v{font-size:22px;font-weight:700} .kpi .l{color:#616e7c;font-size:13px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #e4e7eb}
th{background:#243b53;color:#fff} td.n{text-align:right}
.tag{background:#fde8e8;color:#9b1c1c;font-size:11px;padding:2px 6px;border-radius:4px;margin-left:6px}
.card{background:#fff;border-radius:8px;padding:16px;margin-bottom:14px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.card h3{margin:0 0 6px}
.meta span{display:inline-block;font-size:12px;padding:3px 8px;border-radius:12px;margin:0 6px 6px 0;background:#e4e7eb}
.meta .save{background:#def7ec;color:#03543f;font-weight:600}
.meta .low{background:#def7ec;color:#03543f}
.meta .medium{background:#fdf6b2;color:#723b13}
.meta .high{background:#fde8e8;color:#9b1c1c}
.chip{display:inline-block;background:#dbeafe;color:#1e40af;font-size:12px;padding:2px 8px;border-radius:10px;margin-right:6px}
ol{margin:8px 0 8px 20px;padding:0}
"""


def _e(value) -> str:
    """Escape any value so it is safe to place inside HTML."""
    return html.escape(str(value))


def _inr(value: float) -> str:
    return f"\u20b9{value:,.0f}"


def export_html(report: CostOptimizationReport, folder: Path = EXPORT_DIR) -> Path:
    """Write a styled, self-contained HTML report and return its path."""
    a, s = report.analysis, report.summary

    if a.is_over_budget:
        banner_class = "over"
        banner_text = f"Over budget by {_inr(abs(a.budget_variance))} per month"
    else:
        banner_class = "ok"
        banner_text = f"Within budget, with {_inr(abs(a.budget_variance))} to spare"

    # --- cost-by-service table
    rows = []
    for name, cost in a.service_costs.items():
        share = cost / a.total_monthly_cost * 100 if a.total_monthly_cost else 0
        tag = '<span class="tag">high cost</span>' if name in a.high_cost_services else ""
        rows.append(
            f"<tr><td>{_e(name)}{tag}</td>"
            f'<td class="n">{_inr(cost)}</td><td class="n">{share:.1f}%</td></tr>'
        )

    # --- recommendation cards, biggest saving first
    cards = []
    ranked = sorted(report.recommendations, key=lambda r: r.potential_savings, reverse=True)
    for r in ranked:
        steps = "".join(f"<li>{_e(step)}</li>" for step in r.steps)
        providers = "".join(f'<span class="chip">{_e(p)}</span>' for p in r.cloud_providers)
        cards.append(f"""
<div class="card">
  <h3>{_e(r.title)}</h3>
  <div class="meta">
    <span class="save">Saves {_inr(r.potential_savings)} of {_inr(r.current_cost)}</span>
    <span>{_e(r.service)}</span>
    <span>{_e(r.recommendation_type)}</span>
    <span class="{_e(r.implementation_effort)}">effort: {_e(r.implementation_effort)}</span>
    <span class="{_e(r.risk_level)}">risk: {_e(r.risk_level)}</span>
  </div>
  <p>{_e(r.description)}</p>
  <ol>{steps}</ol>
  <div>{providers}</div>
</div>""")

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cost Optimization Report - {_e(report.project_name)}</title>
<style>{CSS}</style></head>
<body><div class="wrap">
  <h1>Cost Optimization Report</h1>
  <div class="sub">{_e(report.project_name)}</div>
  <div class="banner {banner_class}">{banner_text}</div>

  <div class="kpis">
    <div class="kpi"><div class="v">{_inr(a.total_monthly_cost)}</div><div class="l">Monthly cost</div></div>
    <div class="kpi"><div class="v">{_inr(a.budget)}</div><div class="l">Monthly budget</div></div>
    <div class="kpi"><div class="v">{_inr(s.total_potential_savings)}</div><div class="l">Potential savings ({s.savings_percentage}%)</div></div>
    <div class="kpi"><div class="v">{s.recommendations_count}</div><div class="l">Recommendations ({s.high_impact_recommendations} high impact)</div></div>
  </div>

  <h2>Cost by service</h2>
  <table><tr><th>Service</th><th>Cost</th><th>Share</th></tr>{"".join(rows)}</table>

  <h2>Recommendations</h2>
  {"".join(cards)}
</div></body></html>"""

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{_slug(report.project_name)}_report.html"
    path.write_text(page, encoding="utf-8")
    return path
from src.config import DESCRIPTION_FILE
from src.extract_profile import save_description
from src.workflow import app, run_pipeline

# The workflow as a diagram (paste it at mermaid.live to see it)
print(app.get_graph().draw_mermaid())

# --- Test 1: a full run ---
save_description(
    "We are building a food delivery app for 10,000 users per month. "
    "Budget: 50000 INR per month. Tech stack: Node.js backend, PostgreSQL "
    "database, object storage for images, monitoring, and basic analytics. "
    "Non-functional requirements: scalability, cost efficiency, uptime monitoring."
)
state = run_pipeline()

if state.get("error"):
    print("\nPIPELINE FAILED:", state["error"])
else:
    report = state["report"]
    print(f"\nProject : {report.project_name}")
    print(f"Records : {len(state['records'])}")
    print(f"Total   : {report.analysis.total_monthly_cost:,.0f} INR "
          f"(budget {report.analysis.budget:,.0f}, over budget: {report.analysis.is_over_budget})")
    print(f"Advice  : {len(report.recommendations)} recommendations, "
          f"{report.summary.savings_percentage}% savings")

# --- Test 2: no description file, so the graph must stop at step 1 ---
print("\n--- Test 2: missing description ---")
DESCRIPTION_FILE.unlink()
state = run_pipeline()
print("Stopped with:", state.get("error"))
print("Later steps skipped:", "records" not in state and "report" not in state)
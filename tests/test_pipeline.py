from src.config import DESCRIPTION_FILE
from src.pipeline import _app, run_pipeline
from src.profile_extractor import save_description

# Print the workflow as a Mermaid diagram (handy for the README)
print(_app.get_graph().draw_mermaid())

# --- Test 1: full run ---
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
    a = state["report"].analysis
    print(f"\nPROJECT : {state['report'].project_name}")
    print(f"RECORDS : {len(state['records'])}")
    print(f"TOTAL   : {a.total_monthly_cost:,.0f} INR (budget {a.budget:,.0f}, "
          f"over budget: {a.is_over_budget})")
    print(f"RECS    : {len(state['report'].recommendations)}, "
          f"savings {state['report'].summary.savings_percentage}%")

# --- Test 2: error route (no LLM call is spent) ---
print("\n--- Test 2: missing description ---")
DESCRIPTION_FILE.unlink()
state = run_pipeline()
print("Stopped with:", state.get("error"))
print("Did the graph skip the later steps?", "report" not in state and "records" not in state)
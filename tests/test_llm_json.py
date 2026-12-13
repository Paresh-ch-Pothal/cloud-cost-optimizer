from src.llm import ask_for_json_llm, extract_json
from src.models import ProjectProfile

# ---- Part 1: extract_json, offline ----
print(extract_json('{"a": 1}'))
print(extract_json('```json\n{"a": 2}\n```'))
print(extract_json('Sure! Here it is: {"a": 3} Hope that helps.'))
try:
    extract_json("Sorry, I cannot do that.")
except ValueError as error:
    print("No JSON ->", error)

# ---- Part 2: a live call that is rejected once on purpose ----
system = (
    "Extract a project profile with these keys: name (string), "
    "budget_inr_per_month (number), description (string), "
    "tech_stack (object of string values), "
    "non_functional_requirements (list of strings)."
)
text = "A blog using Django and SQLite hosted on Azure. Budget 2000 rupees per month."

calls = {"count": 0}

def reject_first_time(profile):
    calls["count"] += 1
    if calls["count"] == 1:
        raise ValueError("The project name must be written in UPPERCASE letters.")

profile = ask_for_json_llm(system, text, ProjectProfile, extra_check=reject_first_time)
print(profile.model_dump_json(indent=2))
print("AI was called", calls["count"], "times")
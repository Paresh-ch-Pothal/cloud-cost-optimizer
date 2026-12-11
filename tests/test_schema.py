from pydantic import ValidationError
from src.schemas import ProjectProfile

good = {
    "name": "Food Delivery App",
    "budget_inr_per_month": 50000,
    "description": "A food delivery platform.",
    "tech_stack": {"backend": "Node.js", "database": "PostgreSQL"},
    "non_functional_requirements": ["Scalability"],
}
print("GOOD:", ProjectProfile(**good).name)

bad = dict(good, budget_inr_per_month=-5, tech_stack={})
try:
    ProjectProfile(**bad)
except ValidationError as e:
    print("BAD caught:")
    print(e)
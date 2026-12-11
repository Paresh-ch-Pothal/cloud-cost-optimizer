from src.json_llm import generate_validated
from src.schemas import ProjectProfile

description = (
    "We are building a food delivery app for 10,000 users per month. "
    "Budget: 50000 INR per month. Tech stack: Node.js backend, PostgreSQL "
    "database, object storage for images, monitoring and basic analytics. "
    "Non-functional requirements: scalability, cost efficiency, uptime monitoring."
)

system = (
    "Extract a project profile with these keys: name (string), "
    "budget_inr_per_month (number), description (string), "
    "tech_stack (object of string values), "
    "non_functional_requirements (list of strings)."
)

profile = generate_validated(system, description, ProjectProfile)
print(profile.model_dump_json(indent=2))
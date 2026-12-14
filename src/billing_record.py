
# project_profile ---> billing record --> check for each record the total cost must be within in a range of budget (0.6-1.6)
# if not make the budget of that range.

from src.prompts import BILLING_PROMPT , PROFILE_PROMPT
from src.models import BillingData, ProjectProfile
from src.extract_profile import load_profile
from src.llm import ask_for_json_llm
from src.config import BILLING_FILE
import json
from datetime import date,timedelta



"""Used to find out the last month. as all the services are of last month"""
def last_month():
    
    first_of_this_month = date.today().replace(day=1)
    return (first_of_this_month - timedelta(days=1)).strftime("%Y-%m")


"""It is used find out the provider that is aws , or gcp or azure. Default is aws"""
def detect_provider(profile):
    
    text = (" ".join(profile.tech_stack.values()) + " " + profile.description).lower()
    if "azure" in text:
        return "azure"
    if "gcp" in text or "google cloud" in text:
        return "gcp"
    return "aws"


"""Load the profile ---> find out the provider --> make the billing prompt --> ask the llm for the answer in json format ---> check for each record whether the budget lies with in the range or not ---> if not make into that range but make it into 90% of the total budget ---> write the list in the mock_billing.json"""
def generate_billing(profile=None, provider=None):
    
   
    if profile is None:
        profile = load_profile()
    if provider is None:
        provider = detect_provider(profile)
    if provider not in ["aws", "azure", "gcp"]:
        raise ValueError(f"Provider must be aws, azure or gcp, not '{provider}'")

    budget = profile.budget_inr_per_month
    month = last_month()

    
    prompt = BILLING_PROMPT.format(provider=provider, month=month, target=int(budget * 0.9))
    data = ask_for_json_llm(prompt, profile.model_dump_json(indent=2), BillingData)
    records = data.records

    
    total = sum(record.cost_inr for record in records)
    scale = 1
    if total > 0 and not (budget * 0.8 <= total <= budget * 1.3):
        scale = (budget * 0.9) / total        # shrink or grow every cost to fit the budget

    for record in records:
        record.month = month
        record.cloud_provider = provider
        record.cost_inr = round(record.cost_inr * scale)

    
    as_list = [record.model_dump() for record in records]
    BILLING_FILE.write_text(json.dumps(as_list, indent=2), encoding="utf-8")
    return records
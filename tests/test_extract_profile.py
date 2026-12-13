from src.llm import LLMError
from src.extract_profile import extract_profile, load_profile, save_description

# --- Test 1: the e-commerce example from the PDF ---
save_description(
    "Hi, I want to build a market analysis tool for e-commerce. The tool should "
    "track the highest-selling products each month. For the front end, I am using "
    "React, for the backend Node.js, and MongoDB for storing the data. I'll use "
    "Nginx as a proxy server and AWS for hosting. My monthly budget is 3000."
)
profile = extract_profile()
print(profile.model_dump_json(indent=2))
print("Reloaded from file:", load_profile().name)

# --- Test 2: no budget, must fail clearly ---
print("\n--- Test 2: no budget ---")
save_description("I want a simple blog using Django and SQLite hosted on Azure.")
try:
    extract_profile()
    print("Unexpected: this should have failed")
except LLMError as error:
    print("Failed clearly, as expected:")
    print(error)
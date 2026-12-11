from src.json_llm import LLMOutputError
from src.profile_extractor import extract_profile, save_description

# --- Test 1: the PDF's e-commerce example ---
save_description(
    "Hi, I want to build a market analysis tool for e-commerce. The tool should "
    "track the highest-selling products each month. For the front end, I am using "
    "React, for the backend Node.js, and MongoDB for storing the data. I'll use "
    "Nginx as a proxy server and AWS for hosting. My monthly budget is 3000."
)
profile = extract_profile()
print(profile.model_dump_json(indent=2))

# --- Test 2: no budget, should fail clearly ---
print("\n--- Test 2: no budget ---")
save_description("I want a simple blog using Django and SQLite hosted on Azure.")
try:
    extract_profile()
    print("Unexpected: this should have failed")
except LLMOutputError as e:
    print("Failed clearly, as expected:")
    print(e)

import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()


LLM_PROVIDERS = os.getenv("LLM_PROVIDERS", "gemini,huggingface")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

HF_TOKEN = os.getenv("HF_TOKEN")
HF_MODEL = os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")



# it is used to create files according to the user input and system generated text.
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

DESCRIPTION_FILE = OUTPUT_DIR / "project_description.txt"
PROFILE_FILE = OUTPUT_DIR / "project_profile.json"
BILLING_FILE = OUTPUT_DIR / "mock_billing.json"
REPORT_FILE = OUTPUT_DIR / "cost_optimization_report.json"

EXPORT_DIR = BASE_DIR / "exports"
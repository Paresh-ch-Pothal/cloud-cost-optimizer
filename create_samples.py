# Running this file create a sample result and stored in the samples directory
import shutil

from src.config import BASE_DIR, BILLING_FILE, DESCRIPTION_FILE, PROFILE_FILE, REPORT_FILE
from src.result_html_report import export_html
from src.extract_profile import save_description
from src.workflow import run_pipeline

DESCRIPTION = (
    "Hi, I want to build a market analysis tool for e-commerce. The tool should "
    "track the highest-selling products each month. For the front end, I am using "
    "React, for the backend Node.js, and MongoDB for storing the data. I'll use "
    "Nginx as a proxy server and AWS for hosting. My monthly budget is 3000."
)

samples = BASE_DIR / "samples"
samples.mkdir(exist_ok=True)

save_description(DESCRIPTION)
state = run_pipeline()

if state.get("error"):
    print("FAILED:", state["error"])
else:
    for file in [DESCRIPTION_FILE, PROFILE_FILE, BILLING_FILE, REPORT_FILE]:
        shutil.copy(file, samples / file.name)
    html_file = export_html(state["report"])
    shutil.copy(html_file, samples / html_file.name)
    print("Samples saved in:", samples)
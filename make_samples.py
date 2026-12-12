"""Generate the sample artifacts for submission (makes 3+ real LLM calls)."""
import shutil

from src.config import BASE_DIR, BILLING_FILE, DESCRIPTION_FILE, PROFILE_FILE, REPORT_FILE
from src.pipeline import run_pipeline
from src.profile_extractor import save_description
from src.report_exporter import export_html

SAMPLES_DIR = BASE_DIR / "samples"

DESCRIPTION = (
    "Hi, I want to build a market analysis tool for e-commerce. The tool should "
    "track the highest-selling products each month. For the front end, I am using "
    "React, for the backend Node.js, and MongoDB for storing the data. I'll use "
    "Nginx as a proxy server and AWS for hosting. My monthly budget is 3000."
)


def main() -> None:
    SAMPLES_DIR.mkdir(exist_ok=True)
    save_description(DESCRIPTION)
    state = run_pipeline()
    if state.get("error"):
        raise SystemExit(f"Failed: {state['error']}")

    for file in (DESCRIPTION_FILE, PROFILE_FILE, BILLING_FILE, REPORT_FILE):
        shutil.copy(file, SAMPLES_DIR / file.name)
    export_html(state["report"], SAMPLES_DIR)
    print(f"Samples saved to {SAMPLES_DIR}")


if __name__ == "__main__":
    main()
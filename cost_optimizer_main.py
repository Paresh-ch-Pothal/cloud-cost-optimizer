"""Cloud Cost Optimizer: a menu-driven tool."""
from src.config import DESCRIPTION_FILE, REPORT_FILE
from src.result_html_report import (
    export_html, export_json, load_report, print_recommendations, print_summary,
)
from src.extract_profile import save_description
from src.workflow import run_pipeline

MENU = """
==============================================================
  CLOUD COST OPTIMIZER
==============================================================
  1. Enter a new project description
  2. Run Complete Cost Analysis
  3. View Recommendations
  4. Export Report
  5. Exit
"""


def enter_description():
    print("\nDescribe your project in plain English, with your tech stack and your")
    print("monthly budget. Press Enter on an empty line when you are done:\n")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)

    save_description("\n".join(lines))
    print("\nSaved. Choose option 2 to run the analysis.")


def run_analysis():
    if not DESCRIPTION_FILE.exists():
        print("\nNo project description yet. Choose option 1 first.")
        return

    print("\nWhich cloud should the billing data look like?")
    print("  1. Auto-detect from my description (default)")
    print("  2. AWS")
    print("  3. Azure")
    print("  4. GCP")
    choice = input("Choice [1]: ").strip()
    providers = {"2": "aws", "3": "azure", "4": "gcp"}
    provider = providers.get(choice)      

    REPORT_FILE.unlink(missing_ok=True)
    print()
    state = run_pipeline(provider)

    if state.get("error"):
        print(f"\nFAILED: {state['error']}")
    else:
        print_summary(state["report"])
        print("\nChoose option 3 to see the recommendations.")


def view_recommendations():
    print_recommendations(load_report())


def export_report():
    report = load_report()

    print("\nExport as:  1. JSON   2. HTML   3. Both")
    choice = input("Choice [3]: ").strip() or "3"
    if choice in ("1", "3"):
        print("Saved:", export_json(report))
    if choice in ("2", "3"):
        print("Saved:", export_html(report))


def main():
    while True:
        print(MENU)
        choice = input("Choose an option [1-5]: ").strip()

        try:
            if choice == "1":
                enter_description()
            elif choice == "2":
                run_analysis()
            elif choice == "3":
                view_recommendations()
            elif choice == "4":
                export_report()
            elif choice == "5":
                print("Goodbye!")
                break
            else:
                print("\nPlease enter a number from 1 to 5.")
        except Exception as error: 
            print(f"\nError: {error}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
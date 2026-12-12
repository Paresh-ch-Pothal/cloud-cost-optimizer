"""Cloud Cost Optimizer - menu-driven command line tool."""
import argparse

from src.config import DESCRIPTION_FILE, REPORT_FILE
from src.display import print_recommendations, print_summary
from src.pipeline import run_pipeline
from src.profile_extractor import save_description
from src.report_exporter import export_html, export_json, load_report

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


def read_description() -> str:
    """Read a multi-line description. A blank line ends the input."""
    print("\nDescribe your project in plain English. Include your tech stack and")
    print("your monthly budget. Press Enter on an empty line when you are done:\n")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if not line.strip():
            break
        lines.append(line)
    return "\n".join(lines)


def choose_provider():
    """Ask which cloud's billing style to generate. None means auto-detect."""
    print("\nWhich cloud should the billing data look like?")
    print("  1. Auto-detect from my description (default)")
    print("  2. AWS")
    print("  3. Azure")
    print("  4. GCP")
    options = {"1": None, "2": "aws", "3": "azure", "4": "gcp"}
    choice = input("Choice [1]: ").strip() or "1"
    if choice not in options:
        print("Invalid choice, using auto-detect.")
        return None
    return options[choice]


# ------------------------------------------------------- menu actions
def new_description() -> None:
    try:
        path = save_description(read_description())
    except ValueError as exc:
        print(f"\nError: {exc}")
        return
    print(f"\nSaved to {path}")
    print("Choose option 2 to run the analysis.")


def run_analysis() -> None:
    if not DESCRIPTION_FILE.exists():
        print("\nNo project description yet. Choose option 1 first.")
        return

    provider = choose_provider()
    REPORT_FILE.unlink(missing_ok=True)  # so a failed run never leaves an old report behind
    print()
    state = run_pipeline(provider)

    if state.get("error"):
        print(f"\nFAILED: {state['error']}")
        return
    print_summary(state["report"])
    print("\nAll files are in the 'output' folder. Choose option 3 for the recommendations.")


def view_recommendations() -> None:
    try:
        print_recommendations(load_report())
    except FileNotFoundError as exc:
        print(f"\n{exc}")


def export_report() -> None:
    try:
        report = load_report()
    except FileNotFoundError as exc:
        print(f"\n{exc}")
        return

    print("\nExport format:")
    print("  1. JSON")
    print("  2. HTML (opens in any browser)")
    print("  3. Both")
    choice = input("Choice [3]: ").strip() or "3"
    if choice not in ("1", "2", "3"):
        print("Invalid choice.")
        return

    if choice in ("1", "3"):
        print(f"Saved: {export_json(report)}")
    if choice in ("2", "3"):
        print(f"Saved: {export_html(report)}")


ACTIONS = {
    "1": new_description,
    "2": run_analysis,
    "3": view_recommendations,
    "4": export_report,
}


def main() -> None:
    argparse.ArgumentParser(
        description="Cloud Cost Optimizer: describe your project in plain English and "
                    "get a multi-cloud cost optimization report (menu-driven)."
    ).parse_args()  # gives us a working --help flag

    while True:
        print(MENU)
        choice = input("Choose an option [1-5]: ").strip()
        if choice == "5":
            print("Goodbye!")
            return
        action = ACTIONS.get(choice)
        if action is None:
            print("\nPlease enter a number from 1 to 5.")
            continue
        try:
            action()
        except Exception as exc:  # last safety net: show the problem, keep the menu alive
            print(f"\nUnexpected error: {exc}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
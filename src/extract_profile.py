# User test --> project description .txt ---> project_profile.json
import json

from src.config import DESCRIPTION_FILE, PROFILE_FILE
from src.llm import LLMError, ask_for_json_llm
from src.models import ProjectProfile
from src.prompts import PROFILE_PROMPT

"""Save the description into the project description.txt"""
def save_description(user_text):
    text = user_text.strip()
    if not text:
        raise ValueError("Project description is empty.")
    DESCRIPTION_FILE.write_text(text, encoding="utf-8")
    return DESCRIPTION_FILE

"""From the description text saved as project_description.txt --> extract the project_profile.json"""

def extract_profile():
    if not DESCRIPTION_FILE.exists():
        raise FileNotFoundError("No project description found. Choose menu option 1 first.")

    description = DESCRIPTION_FILE.read_text(encoding="utf-8")

    try:
        profile = ask_for_json_llm(PROFILE_PROMPT, description, ProjectProfile)
    except LLMError as error:
        raise LLMError(
            f"Could not extract a valid project profile.\n{error}\n"
            "Tip: make sure your description states a monthly budget."
        ) from error

    PROFILE_FILE.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
    return profile


"""It is used to load the profile from the project_profile.json"""
def load_profile():

    if not PROFILE_FILE.exists():
        raise FileNotFoundError("project_profile.json not found. Run the analysis first.")
    data = json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
    return ProjectProfile.model_validate(data)
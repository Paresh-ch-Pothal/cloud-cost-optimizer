"""Step 1 of the pipeline: project description -> project_profile.json."""
import json
from pathlib import Path

from src.config import DESCRIPTION_FILE, PROFILE_FILE
from src.json_llm import LLMOutputError, generate_validated
from src.prompts import PROFILE_SYSTEM
from src.schemas import ProjectProfile


def save_description(text: str, path: Path = DESCRIPTION_FILE) -> Path:
    """Save the user's description to project_description.txt."""
    text = text.strip()
    if not text:
        raise ValueError("Project description is empty.")
    path.write_text(text, encoding="utf-8")
    return path


def extract_profile(
    description_path: Path = DESCRIPTION_FILE,
    profile_path: Path = PROFILE_FILE,
) -> ProjectProfile:
    """Read the description file, ask the LLM for a profile, save it as JSON."""
    if not description_path.exists():
        raise FileNotFoundError(
            "No project description found. Choose menu option 1 first."
        )

    description = description_path.read_text(encoding="utf-8")

    try:
        profile = generate_validated(PROFILE_SYSTEM, description, ProjectProfile)
    except LLMOutputError as exc:
        raise LLMOutputError(
            f"Could not extract a valid project profile.\n{exc}\n"
            "Tip: make sure your description states a monthly budget."
        ) from exc

    profile_path.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
    return profile


def load_profile(profile_path: Path = PROFILE_FILE) -> ProjectProfile:
    """Load and re-validate a saved profile (used by later steps)."""
    if not profile_path.exists():
        raise FileNotFoundError("project_profile.json not found. Run the analysis first.")
    return ProjectProfile.model_validate(json.loads(profile_path.read_text(encoding="utf-8")))
"""Ask the LLM for JSON, validate it against a Pydantic schema, retry if needed."""
import json
import re
from typing import Callable, Optional, Type, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from src.llm_client import get_llm, response_text

T = TypeVar("T", bound=BaseModel)

SYSTEM_RULES = (
    "You are a JSON API. Reply with ONE valid JSON object and nothing else: "
    "no markdown, no code fences, no comments, no explanations."
)

RETRY_NOTE = (
    "\n\nYour previous reply was rejected for this reason:\n{error}\n"
    "Fix the JSON structure and format. Reply with ONLY the corrected JSON "
    "object, exactly matching the requested structure.\n"
    "IMPORTANT: never invent or guess values that are not in the user's input. "
    "If information is missing, keep following the original instructions for "
    "missing values, even if that makes the reply invalid."
)


class LLMOutputError(Exception):
    """Raised when the LLM cannot be reached or never returns valid JSON."""


def extract_json(text: str):
    """Pull a JSON value out of a model reply, tolerating fences and extra text."""
    text = text.strip()

    # 1. Remove ```json ... ``` fences if present
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    # 2. Try the whole text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 3. Fall back to the outermost {...} block
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])

    raise ValueError("No JSON object found in the model reply")


def generate_validated(
    system_prompt: str,
    user_prompt: str,
    schema: Type[T],
    max_retries: int = 2,
    validator: Optional[Callable[[T], None]] = None,
) -> T:
    """Call the LLM and return a validated `schema` object.

    Tries once, then up to `max_retries` more times, each time telling the
    model exactly what was wrong with its previous reply.
    """
    llm = get_llm()
    error_note = ""
    last_error = "unknown error"

    for attempt in range(max_retries + 1):
        messages = [
            SystemMessage(content=f"{SYSTEM_RULES}\n\n{system_prompt}"),
            HumanMessage(content=user_prompt + error_note),
        ]

        try:
            reply = llm.invoke(messages)
        except Exception as exc:  # API/network/quota problem: do not retry
            raise LLMOutputError(f"LLM call failed: {exc}") from exc

        try:
            data = extract_json(response_text(reply))
            result = schema.model_validate(data)
            if validator:
                validator(result)  # raises ValueError if a custom rule fails
            return result
        except ValueError as exc:  # covers JSON errors AND Pydantic ValidationError
            last_error = str(exc)
            error_note = RETRY_NOTE.format(error=last_error[:1500])
            print(f"  [attempt {attempt + 1}/{max_retries + 1}] invalid output, retrying...")

    raise LLMOutputError(
        f"LLM returned invalid output after {max_retries + 1} attempts.\n"
        f"Last error: {last_error}"
    )
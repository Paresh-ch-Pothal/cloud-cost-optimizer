from langchain_core.messages import HumanMessage,SystemMessage
import json
import re

from src.config import GEMINI_MODEL, GOOGLE_API_KEY, HF_MODEL, HF_TOKEN, LLM_PROVIDERS


class LLMError(Exception):
    """Raised when the AI cannot be reached or never gives valid JSON."""


JSON_RULES = (
    "You are a JSON API. Reply with ONE valid JSON object and nothing else: "
    "no markdown, no code fences, no explanations.\n\n"
)

RETRY_NOTE = (
    "\n\nYour previous reply was rejected for this reason:\n{error}\n"
    "Fix the JSON structure and format. Reply with ONLY the corrected JSON object.\n"
    "IMPORTANT: never invent or guess values that are not in the user's input. "
    "If information is missing, keep following the original instructions for "
    "missing values, even if that makes the reply invalid."
)

def make_model(provider):
    """it is used to make the model."""
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = ChatGoogleGenerativeAI(
            model = GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            max_output_tokens=8192,
        )

        return model

    else:
        from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
        model = HuggingFaceEndpoint(
        repo_id=HF_MODEL,
        huggingfacehub_api_token=HF_TOKEN,
        max_new_tokens=4096,
        task="text-generation",
    )
    return ChatHuggingFace(llm=model)


def convert_reply_to_text(reply):
    """It is used to convert the reply from the llm to the plain text"""

    content = reply.content
    if isinstance(content,str):
        return content

    text = ""
    for part in content:
        if isinstance(part, dict):
            text = text + part.get("text", "")
        else:
            text = text + str(part)
    return text



def ask_llm(system_prompt,user_prompt):
    """It is used to find out the reply from the llm by giving the system prompt and the user prompt"""

    keys = {"gemini":GOOGLE_API_KEY,"huggingface":HF_TOKEN}
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]

    errors = []
    for provider in LLM_PROVIDERS.split(","):
        provider = provider.strip().lower()

        if not keys.get(provider):
            errors.append(f"{provider}: unknown provider or no key in .env")
            continue  # skip to the next provider

        try:
            model = make_model(provider)
            reply = model.invoke(messages)
            return convert_reply_to_text(reply)
        except Exception as error:
            errors.append(f"{provider}: {str(error)[:200]}")

    raise LLMError("All LLM providers failed:\n" + "\n".join(errors))


def extract_json(text):
    """This is used to find out the json text from the llm reply"""
    text = text.strip()

    
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start:end + 1])

    raise ValueError("No JSON object found in the reply")

def ask_for_json_llm(system_prompt,user_prompt,model_class,extra_check=None,max_tries=2):
    """This function is used like the user prompt has been passed into the llm ---> then the content has been extracted --->
    passed in to the extract json ---> find the json ---> if some extra check is present do that one --> then check for the model schema"""

    feedback = ""
    last_error = ""

    for attempt in range(max_tries+1):

        reply = ask_llm(JSON_RULES + system_prompt , user_prompt + feedback)

        try:
            data = extract_json(reply)
            result = model_class.model_validate(data)
            if extra_check:
                extra_check(result)

            return result

        except ValueError as error:
            last_error = str(error)
            print(f"  [attempt {attempt+1}/{max_tries + 1}] invalid output, retrying...")
            feedback = RETRY_NOTE.format(error=last_error[:1500])

    raise LLMError(
        f"The AI returned invalid output {max_tries + 1} times.\n"
        f"Last problem: {last_error}"
    )





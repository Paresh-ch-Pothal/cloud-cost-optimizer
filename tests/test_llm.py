from src.llm_client import get_llm, response_text

llm = get_llm()
reply = llm.invoke('Reply with only this JSON: {"status": "ok"}')
print(response_text(reply))
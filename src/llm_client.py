from src import config


def _build_gemini(temperature: float, max_tokens: int):
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=config.GEMINI_MODEL,
        google_api_key=config.GOOGLE_API_KEY,
        temperature=temperature,
        max_output_tokens=max_tokens,
    )


def _build_huggingface(temperature: float, max_tokens: int):
    from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
    endpoint = HuggingFaceEndpoint(
        repo_id=config.HF_MODEL,
        huggingfacehub_api_token=config.HF_TOKEN,
        temperature=temperature,
        max_new_tokens=max_tokens,
        task="text-generation",
    )
    return ChatHuggingFace(llm=endpoint)



_PROVIDERS = {
    "gemini": (_build_gemini, lambda: config.GOOGLE_API_KEY),
    "huggingface": (_build_huggingface, lambda: config.HF_TOKEN),
}


def get_llm(temperature: float = 0.2, max_tokens: int = 8192):
    
    models = []
    for name in (p.strip().lower() for p in config.LLM_PROVIDERS.split(",")):
        if name not in _PROVIDERS:
            raise ValueError(f"Unknown provider '{name}'. Use: {list(_PROVIDERS)}")
        builder, get_key = _PROVIDERS[name]
        if get_key():
            models.append(builder(temperature, max_tokens))

    if not models:
        raise RuntimeError("No LLM provider is configured. Check your .env file.")

    primary, *fallbacks = models
    return primary.with_fallbacks(fallbacks) if fallbacks else primary


def response_text(response) -> str:
    
    content = response.content
    if isinstance(content, str):
        return content
    
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
    )
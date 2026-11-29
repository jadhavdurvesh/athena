"""Provider adapters for ATHENA. Credentials stay server-side."""
import os
from openai import OpenAI

PROVIDERS = {
    "nvidia": {
        "label": "NVIDIA",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "key_env": "NVIDIA_API_KEY",
        "default_model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
        "default_model": os.getenv("OPENROUTER_MODEL", "openai/gpt-4.1-mini"),
    },
}
NVIDIA_MODELS = [
    {"id":"nvidia/nemotron-3.5-super-vl-120b-a12b","name":"Nemotron 3.5 Super VL","kind":"reasoning + vision","provider":"nvidia","status":"configured-default"},
    {"id":"nvidia/nemotron-3.5-bolt-e4b","name":"Nemotron 3.5 Bolt E4B","kind":"compact reasoning + tools","provider":"nvidia","status":"free-endpoint-listed"},\n    {"id":"nvidia/nemotron-3.5-lightning-30b-a3b","name":"Nemotron 3.5 Lightning 30B A3B","kind":"fast specialist model","provider":"nvidia","status":"downloadable-no-hosted-free-endpoint"},
    {"id":"nvidia/nemotron-3.5-embed-1b","name":"Nemotron 3.5 Embed 1B","kind":"embeddings","provider":"nvidia","status":"hosted-api-listed"},
    {"id":"nvidia/nemotron-3.5-embed-8b","name":"Nemotron 3.5 Embed 8B","kind":"multimodal embeddings","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-3.5-rerank-8b","name":"Nemotron 3.5 Rerank 8B","kind":"multimodal reranking","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-3.5-parse","name":"Nemotron 3.5 Parse","kind":"document parsing","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-transcribe","name":"Nemotron Transcribe","kind":"speech transcription","provider":"nvidia","status":"separate-api"},
]
OTHER_MODELS = [
    {"id":"openai/gpt-4.1-mini","name":"GPT-4.1 mini","kind":"general model","provider":"openrouter","status":"optional"},
    {"id":"anthropic/claude-sonnet-4.5","name":"Claude Sonnet 4.5","kind":"reasoning + vision","provider":"openrouter","status":"optional"},
]

def configured(provider):
    cfg = PROVIDERS.get(provider)
    return bool(cfg and os.getenv(cfg["key_env"]))

def get_client(provider="nvidia"):
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise ValueError("Unknown provider.")
    key = os.getenv(cfg["key_env"])
    if not key:
        raise RuntimeError(f"{cfg['key_env']} is not configured on the server.")
    headers = {}
    if provider == "openrouter":
        headers = {"HTTP-Referer": os.getenv("APP_PUBLIC_URL", "https://athena.onrender.com"), "X-Title": "ATHENA"}
    return OpenAI(base_url=cfg["base_url"], api_key=key, default_headers=headers or None,
                  timeout=90.0, max_retries=1)

def model_for(provider, requested=None):
    cfg = PROVIDERS.get(provider)
    if not cfg:
        raise ValueError("Unknown provider.")
    model = requested or os.getenv("NVIDIA_MODEL" if provider == "nvidia" else "OPENROUTER_MODEL") or cfg["default_model"]
    if len(model) > 160 or any(ch.isspace() for ch in model):
        raise ValueError("Invalid model identifier.")
    return model

def complete(messages, provider="nvidia", model=None, temperature=0.2, max_tokens=4096):
    client = get_client(provider)
    selected = model_for(provider, model)
    response = client.chat.completions.create(
        model=selected, messages=messages, temperature=temperature,
        max_tokens=max_tokens, stream=False
    )
    return {"content": response.choices[0].message.content or "",
            "provider": provider, "model": selected,
            "usage": response.usage.model_dump() if response.usage else None}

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
}
NVIDIA_MODELS = [
    {"id":"nvidia/nemotron-3.5-super-vl-120b-a12b","name":"Nemotron 3.5 Super VL","kind":"reasoning + vision","provider":"nvidia","status":"configured-default"},
    {"id":"nvidia/nemotron-3.5-bolt-e4b","name":"Nemotron 3.5 Bolt E4B","kind":"compact reasoning + tools","provider":"nvidia","status":"free-endpoint-listed"},
    {"id":"nvidia/nemotron-3.5-lightning-30b-a3b","name":"Nemotron 3.5 Lightning 30B A3B","kind":"fast specialist model","provider":"nvidia","status":"downloadable-no-hosted-free-endpoint"},
    {"id":"nvidia/nemotron-3.5-embed-1b","name":"Nemotron 3.5 Embed 1B","kind":"embeddings","provider":"nvidia","status":"hosted-api-listed"},
    {"id":"nvidia/nemotron-3.5-embed-8b","name":"Nemotron 3.5 Embed 8B","kind":"multimodal embeddings","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-3.5-rerank-8b","name":"Nemotron 3.5 Rerank 8B","kind":"multimodal reranking","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-3.5-parse","name":"Nemotron 3.5 Parse","kind":"document parsing","provider":"nvidia","status":"separate-api"},
    {"id":"nvidia/nemotron-transcribe","name":"Nemotron Transcribe","kind":"speech transcription","provider":"nvidia","status":"separate-api"},
]
OTHER_MODELS = []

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
    return OpenAI(base_url=cfg["base_url"], api_key=key, timeout=90.0, max_retries=1)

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

"""Capability registry: only mark an integration active when its credentials/runtime exist."""
import os

def capabilities():
    tavily=bool(os.getenv("TAVILY_API_KEY"))
    nvidia=bool(os.getenv("NVIDIA_API_KEY"))
    openrouter=bool(os.getenv("OPENROUTER_API_KEY"))
    return [
      {"id":"nemotron-chat","name":"Nemotron hosted inference","category":"models","status":"connected" if nvidia else "needs-configuration","provider":"NVIDIA","detail":"OpenAI-compatible NVIDIA hosted inference endpoint."},
      {"id":"openrouter","name":"External model routing","category":"models","status":"connected" if openrouter else "needs-configuration","provider":"OpenRouter","detail":"Optional OpenAI-compatible model gateway; key stays server-side."},
      {"id":"agent-council","name":"Multi-agent council","category":"agents","status":"active","provider":"ATHENA","detail":"Parallel specialist agents and central synthesis using configured chat provider."},
      {"id":"calculator","name":"Calculator","category":"tools","status":"active","provider":"ATHENA","detail":"Restricted arithmetic evaluator."},
      {"id":"clock","name":"Local time","category":"tools","status":"active","provider":"ATHENA","detail":"Timezone-aware server clock."},
      {"id":"web-search","name":"Web research","category":"research","status":"connected" if tavily else "needs-configuration","provider":"Tavily","detail":"Live search adapter; configure TAVILY_API_KEY to enable."},
      {"id":"file-text","name":"PDF, DOCX, TXT and CSV extraction","category":"files","status":"active","provider":"ATHENA","detail":"Text extraction; no OCR or visual understanding."},
      {"id":"nemotron-embed","name":"Nemotron embeddings","category":"knowledge","status":"available-separate-api","provider":"NVIDIA","detail":"Separate retrieval endpoint integration not yet enabled."},
      {"id":"nemotron-rerank","name":"Nemotron reranking","category":"knowledge","status":"available-separate-api","provider":"NVIDIA","detail":"Separate reranking endpoint integration not yet enabled."},
      {"id":"nemotron-parse","name":"Nemotron Parse","category":"documents","status":"available-separate-api","provider":"NVIDIA","detail":"NVIDIA model catalog lists a hosted document parsing model; endpoint adapter not configured."},
      {"id":"nemotron-transcribe","name":"Nemotron Transcribe / Riva","category":"voice","status":"available-separate-api","provider":"NVIDIA","detail":"Speech services require separate model endpoints and credentials."},
      {"id":"nim","name":"NVIDIA NIM self-hosted microservices","category":"infrastructure","status":"gpu-runtime-required","provider":"NVIDIA","detail":"Container deployment needs compatible GPU infrastructure; not run on Render Free."},
      {"id":"nemo-fabric","name":"NeMo Fabric","category":"agents","status":"optional-self-hosted","provider":"NVIDIA","detail":"Harness adapter SDK; optional runtime integration, not required for ATHENA's native council."},
      {"id":"nemo-relay","name":"NeMo Relay","category":"observability","status":"optional-self-hosted","provider":"NVIDIA","detail":"Runtime instrumentation and control; does not orchestrate agents."},
      {"id":"nemo-helix","name":"NeMo Helix","category":"evaluation","status":"optional-self-hosted","provider":"NVIDIA","detail":"Agent control plane, evaluation and optimization; deploy separately."},
      {"id":"guardrails","name":"NeMo Guardrails","category":"safety","status":"planned","provider":"NVIDIA","detail":"Requires separate installation, policy configuration and tests."},
      {"id":"database","name":"Persistent PostgreSQL memory","category":"memory","status":"connected" if os.getenv("DATABASE_URL") else "needs-configuration","provider":"PostgreSQL","detail":"Configure DATABASE_URL; otherwise browser storage is local and Render filesystem is ephemeral."},
    ]

def search_web(query, max_results=5):
    key=os.getenv("TAVILY_API_KEY")
    if not key: raise RuntimeError("TAVILY_API_KEY is not configured.")
    import json, urllib.request
    body=json.dumps({"api_key":key,"query":query,"max_results":max(1,min(int(max_results),8)),"search_depth":"basic"}).encode()
    req=urllib.request.Request("https://api.tavily.com/search",data=body,headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=25) as response: data=json.loads(response.read().decode())
    return [{"title":x.get("title",""),"url":x.get("url",""),"content":x.get("content","")[:1800],"score":x.get("score")} for x in data.get("results",[])]

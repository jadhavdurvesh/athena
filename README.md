# ATHENA

**Glory to Athena.** Personal intelligence workspace with NVIDIA-first hosted inference, specialist-agent orchestration and optional external model routing.

## Architecture

```
Browser UI
  | HTTPS
  v
Flask API on Render (free-friendly orchestration)
  |-- Provider adapters: NVIDIA NIM/API Catalog + optional OpenRouter
  |-- ATHENA agent council: parallel specialists + synthesis
  |-- Tool registry: restricted calculator, local clock
  |-- File extraction: PDF / DOCX / TXT / MD / CSV / JSON
  |-- Optional Tavily web research
  |-- Capability registry and execution traces
  v
Hosted model APIs (inference is not run on Render)
```

## What is implemented

- NVIDIA hosted chat completions through the OpenAI-compatible API.\n- NVIDIA Nemotron 3.5 Embed 1B hosted embedding endpoint adapter.\n- NVIDIA Nemotron 3.5 Rerank 8B hosted reranking endpoint adapter.\n- API routes: POST /api/nvidia/embed and POST /api/nvidia/rerank.
- Optional OpenRouter provider adapter. It is only available after adding `OPENROUTER_API_KEY` in Render.
- Multi-agent council: Strategist, Analyst, Engineer and Critic can run in parallel; ATHENA synthesizes their contributions.
- Model catalogue and provider configuration endpoints.
- Execution trace endpoint for recent council runs (in-memory, resets on restart).
- Restricted calculator and timezone-aware clock tools.
- Text extraction from PDF, DOCX, TXT, Markdown, CSV and JSON uploads (8 MB max).
- Optional Tavily web search adapter, activated only with `TAVILY_API_KEY`.
- Capability registry explicitly reports unavailable integrations.
- Browser UI, projects and local workspace remain supported.

## NVIDIA ecosystem integration status

| NVIDIA capability | Status in this deployment | Notes |
|---|---|---|
| NVIDIA hosted Nemotron inference | Implemented | Uses your existing NVIDIA API key and model endpoint. |
| NVIDIA model catalogue | Partial | Curated model metadata; verify availability and quotas in NVIDIA API Catalog. |
| Nemotron 3.5 Embed 1B | API adapter implemented | Hosted /v1/embeddings adapter; no vector database, indexing or persistent RAG store yet. |\n| Nemotron 3.5 Rerank 8B | API adapter implemented | Hosted NVIDIA retrieval reranking endpoint; no end-to-end RAG pipeline yet. |
| Nemotron Parse | Not connected | Separate model endpoint; current file support is text extraction only. |
| Nemotron Transcribe / Riva | GPU NIM required | Transcribe currently lists downloadable NIM, not a free hosted endpoint. |
| NVIDIA NIM self-hosting | Not deployed | GPU-backed container runtime required; not suitable for Render Free. |
| NeMo Fabric | Optional, not installed | Fabric is a harness adapter/runtime interface; ATHENA's native council currently handles scheduling. |
| NeMo Relay | Not installed | Runtime telemetry/control integration; does not itself orchestrate agents. |
| NeMo Helix | Not installed | Separate control-plane deployment for evaluation, optimization, security and agent lifecycle. |
| NeMo Guardrails | Planned | Needs dedicated installation, policies and validation tests. |
| NeMo Retriever | Planned | Requires embedding/reranking and indexing pipeline configuration. |
| NVIDIA Blueprints | Reference architecture only | Blueprints are deployable/reference workflows, not a single hosted API toggle. |

The NVIDIA API Catalog changes over time. A model appearing in the catalogue does not guarantee that its endpoint is enabled for your account, free, or compatible with the chat-completions API. Check the individual model card and endpoint contract before enabling it.

## API routes

- `GET /health` — health and configured providers.
- `GET /api/capabilities` — live integration status and specialist definitions.
- `GET /api/models` — curated model catalogue and provider configuration.
- `POST /api/chat` — single assistant conversation.
- `POST /api/council` — parallel multi-agent run and final synthesis.
- `GET /api/traces` — recent in-memory agent execution events.
- `POST /api/research` — optional Tavily search.
- `POST /api/files/extract` — extract supported text documents.\n- `POST /api/nvidia/embed` — NVIDIA hosted embeddings.\n- `POST /api/nvidia/rerank` — NVIDIA hosted reranking.

## Render deployment

Keep the existing Render service. Set:

| Variable | Required |
|---|---|
| `NVIDIA_API_KEY` | Yes |
| `NVIDIA_MODEL` | Optional; default is current ATHENA model |
| `APP_TIMEZONE` | Optional; default Asia/Kolkata |
| `NVIDIA_REASONING_EFFORT` | Optional; default low |
| `OPENROUTER_API_KEY` | Optional |
| `OPENROUTER_MODEL` | Optional |
| `TAVILY_API_KEY` | Optional |
| `APP_PUBLIC_URL` | Optional |

Deploy command remains:
```bash
pip install -r requirements.txt
gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
```

Do not put provider API keys in frontend code or commit them to Git.

## Free-tier constraints and security

- Render Free sleeps when idle and its local filesystem is ephemeral.
- Agent traces are in-memory and reset on restart; this is not a durable audit log.
- Projects and browser conversation history remain browser-local until an authenticated persistent database is implemented.
- Parallel agent runs multiply inference requests and may encounter provider rate limits or quotas.
- OpenRouter is optional and not free by default; costs depend on the selected model.
- Tavily is optional and subject to its own plan and quotas.
- No arbitrary shell, Python execution, browser control or external app actions are exposed to model tools.
- File extraction does not perform OCR, image understanding or execute document content.
- This is an experimental single-user prototype, not hardened multi-tenant production software.

## Local development

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python app.py
```

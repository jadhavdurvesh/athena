# ATHENA

**Glory to Athena.**

ATHENA is an experimental cloud AI agent. The first milestone connects a browser chat interface to NVIDIA's hosted Nemotron model through an OpenAI-compatible API.

## v0.1.0 scope

- Browser-based chat UI.
- NVIDIA Nemotron 3.5 Super VL hosted inference.
- Server-side NVIDIA API key handling.
- Tool calling with two tools: arithmetic calculator and configured local clock.
- Short conversation history stored in the user's browser.
- Health endpoint for Render deployment.

## Architecture

```text
Browser
  │ HTTPS
  ▼
ATHENA web app (Flask on Render)
  │ OpenAI-compatible chat completions
  ▼
NVIDIA API Catalog
  │
  ▼
nvidia/nemotron-3.5-super-vl-120b-a12b
```

ATHENA's application server runs on Render. Model inference runs on NVIDIA's hosted endpoint. No model weights are downloaded or run on the Render instance.

## Requirements

- A GitHub account and this repository.
- An NVIDIA API key with access to the model endpoint.
- A Render account.

## Deploy on Render using the browser

### 1. Connect the repository

1. Open https://dashboard.render.com/.
2. Sign in and choose **New → Blueprint**.
3. Connect GitHub if prompted and select `jadhavdurvesh/athena`.
4. Render reads `render.yaml`. Review the service named `athena` and choose the Free instance where prompted.
5. Apply the Blueprint.

Alternatively, create **New → Web Service**, connect this repository and use:
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
- Instance type: Free
- Health check path: `/health`

### 2. Add your NVIDIA API key

In Render, open the ATHENA service → **Environment** and add:

| Key | Value |
|---|---|
| `NVIDIA_API_KEY` | Your private NVIDIA API key |
| `NVIDIA_MODEL` | `nvidia/nemotron-3.5-super-vl-120b-a12b` |
| `APP_TIMEZONE` | `Asia/Kolkata` |
| `NVIDIA_REASONING_EFFORT` | `low` |

Save changes and redeploy if Render does not automatically restart the service.

Get the model API key from https://build.nvidia.com/nvidia/nemotron-3.5-super-vl-120b-a12b. Never put the key in frontend JavaScript, a committed file, screenshots, or a public issue.

### 3. Test

Open your Render URL:
- `https://YOUR-SERVICE.onrender.com/`

Then try:
- `Hello ATHENA. Introduce yourself.`
- `Calculate 125 multiplied by 48.`
- `What time is it right now?`

The health endpoint is:
- `https://YOUR-SERVICE.onrender.com/health`

Expected response:

```json
{
  "ok": true,
  "model": "nvidia/nemotron-3.5-super-vl-120b-a12b"
}
```

## Local development (optional)

Local development is not required for deployment.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env and set NVIDIA_API_KEY
python app.py
```

Open http://127.0.0.1:10000.

## Free hosting notes

Render Free web services sleep after 15 minutes without inbound traffic and may take about a minute to wake on the next request. Their local filesystem is ephemeral. The chat history in this version is stored in browser localStorage, so it is not a shared account-based history and is not stored on the server.

NVIDIA's free API endpoint access, quotas, model availability and terms are controlled by NVIDIA and can change. Render hosting being free does not make NVIDIA inference unlimited.

## Current limitations

- No web search.
- No PDF or file uploads.
- No authentication or user accounts.
- No shared server-side persistent memory.
- Browser history is local to that browser/device.
- Tool execution is restricted to the two built-in tools.

## Security notes

- NVIDIA credentials are read only from the server environment.
- The browser never receives the NVIDIA key.
- Client-supplied tool calls are not accepted; tool execution is decided and handled server-side.
- Arithmetic is parsed with a restricted AST evaluator and does not use Python `eval`.
- This is an experimental prototype, not a hardened multi-user production service.

## License

No license has been added yet. All rights remain with the repository owner until a license is chosen.

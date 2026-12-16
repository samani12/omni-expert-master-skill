# OMNI EXPERT — Multi-Provider Agent Platform

OMNI EXPERT is an open-source, modular AI orchestration project. It combines specialist routing, a portable master skill, multi-provider model adapters, conversation memory, an HTTP API, and approval-first operating rules.

**Important:** OMNI EXPERT is an orchestration layer, not a newly trained foundation model. Its quality depends on the selected provider/model, prompts, connected tools, data, and evaluations. It is designed to become stronger than a single general assistant on selected workflows through specialization and reliable integrations—not to claim universal superiority over Claude or ChatGPT.

## Current capabilities (v0.2.0)

- Provider adapters: OpenAI, Anthropic Claude, Google Gemini, and OpenAI-compatible endpoints.
- Automatic specialist routing across technical work, research, OSINT, software, business, marketing, data, and automation.
- SQLite conversation history.
- Optional second-pass answer review (`OMNI_REVIEW_PASS=true`).
- FastAPI endpoint: `POST /v1/chat`; health endpoint: `GET /health`.
- Approval-first policy: external, irreversible, financial, sensitive, and production actions require explicit approval.
- Python tests and GitHub Actions CI.

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/samani12/omni-expert-master-skill.git
cd omni-expert-master-skill
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
pip install -e .
cp .env.example .env
```

Edit `.env` and set:
- `OMNI_PROVIDER`: `openai`, `anthropic`, `gemini`, or `openai_compatible`
- `OMNI_MODEL`: a model identifier supported by that provider
- `OMNI_API_KEY`: your own provider API key
- `OMNI_HOST_API_KEY`: a long random secret for protecting the local API

Never commit `.env` or expose the API to the public internet without HTTPS, authentication, rate limits, and operational monitoring.

Start the API:

```bash
uvicorn omni_expert.api:app --app-dir src --host 127.0.0.1 --port 8000
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Chat request (replace the example secret):

```bash
curl http://127.0.0.1:8000/v1/chat \\\
  -H "Authorization: Bearer change-this-local-api-key" \\\
  -H "Content-Type: application/json" \\\
  -d '{"message":"Build a launch plan for a small service business","conversation_id":"demo"}'
```

Run tests:

```bash
pip install pytest
PYTHONPATH=src pytest -q
```

## Architecture

- `SKILL.md`: platform-neutral master behavior.
- `agents/` and `skills/`: specialist roles and playbooks.
- `src/omni_expert/providers.py`: provider API adapters.
- `src/omni_expert/engine.py`: route → context → model → optional review.
- `src/omni_expert/memory.py`: local SQLite conversation history.
- `src/omni_expert/api.py`: HTTP interface.
- `policy.yaml` and `docs/autonomy-and-approvals.md`: boundaries and approval gates.

## Roadmap

1. Tool registry with strict schemas, allowlists, timeouts, and audit logs.
2. Planner/executor/verifier workflow with task state and bounded retries.
3. Retrieval-augmented knowledge with source provenance and user-controlled memory.
4. Model selection and fallback based on measured task performance, latency, and cost.
5. Evaluation benchmark covering factuality, coding, technical troubleshooting, multilingual quality, tool correctness, safety, and cost.
6. Web dashboard, user authentication, per-user isolation, and deployment hardening.

## Limitations

- Provider API keys and usage charges are the user's responsibility.
- The current runtime makes model calls; it does not yet include general-purpose browser/computer control or arbitrary tool execution.
- Specialist routing is currently a transparent keyword-based baseline, not a learned classifier.
- The review pass is a second model call, not an independent guarantee of correctness.
- The API is a development starting point; production deployment needs stronger authentication, rate limiting, observability, data-retention controls, and security review.

## License

MIT. See `LICENSE`.

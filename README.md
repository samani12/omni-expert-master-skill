---
title: OMNI EXPERT MCP
emoji: 🧠
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
---

# OMNI EXPERT — Multi-Provider Agent Platform

OMNI EXPERT is an open-source, modular AI orchestration project. It combines specialist routing, a portable master skill, multi-provider model adapters, conversation memory, an HTTP API, and approval-first operating rules.

**Important:** OMNI EXPERT is an orchestration layer, not a newly trained foundation model. Its quality depends on the selected provider/model, prompts, connected tools, data, and evaluations. It is designed to become stronger than a single general assistant on selected workflows through specialization and reliable integrations—not to claim universal superiority over Claude or ChatGPT.

## Current capabilities (v0.4.0)

- Hybrid provider selection: per-domain preferences across OpenAI, Anthropic Claude, Google Gemini, and OpenAI-compatible endpoints, with bounded fallback on API and network failures.
- Automatic specialist routing across technical work, research, OSINT, software, business, marketing, data, and automation.
- SQLite conversation history.
- Optional second-pass answer review (`OMNI_REVIEW_PASS=true`).
- FastAPI endpoint: `POST /v1/chat`; health endpoint: `GET /health`.
- MCP Streamable HTTP endpoint: `/mcp`; tool: `omni_expert_chat`; protected by `OMNI_HOST_API_KEY`.
- Mobile-ready web dashboard at `/dashboard` with API-key session storage and integration status.
- Approval-first policy: external, irreversible, financial, sensitive, and production actions require explicit approval.
- Python tests and GitHub Actions CI.

## Hybrid provider configuration

The hybrid router can use multiple provider credentials at once. Add only the providers
you have access to in `.env`:

```dotenv
OMNI_OPENAI_API_KEY=
OMNI_OPENAI_MODEL=
OMNI_ANTHROPIC_API_KEY=
OMNI_ANTHROPIC_MODEL=
OMNI_GEMINI_API_KEY=
OMNI_GEMINI_MODEL=

OMNI_ROUTE_DEFAULT=openai
OMNI_ROUTE_RESEARCH=anthropic
OMNI_ROUTE_TECHNICAL=gemini
OMNI_ROUTE_CODING=openai
OMNI_FALLBACK_ORDER=openai,anthropic,gemini
```

A route preference is used only when that provider is configured. If it is unavailable
or its request fails (including connection errors and timeouts), OMNI tries the remaining
configured providers in fallback order. This is availability failover, not a guarantee
that models are interchangeable or equally capable. Provider/model choices should later
be calibrated against a repeatable task benchmark and actual cost/latency measurements.

For a first test, configure one provider only. You can add more keys gradually; never
paste secrets into issues, logs, or commits.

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

## MCP deployment

The repository includes a Docker deployment for Hugging Face Spaces. See [the deployment guide](docs/deploy-huggingface-mcp.md). The MCP endpoint is `/mcp`; use Streamable HTTP and send `Authorization: Bearer YOUR_OMNI_HOST_API_KEY`. Add all secrets in the host's secret settings, never in Git.

## Architecture

- `SKILL.md`: platform-neutral master behavior.
- `agents/` and `skills/`: specialist roles and playbooks.
- `src/omni_expert/providers.py`: provider API adapters.
- `src/omni_expert/hybrid.py`: per-domain provider selection and fallback.
- `src/omni_expert/engine.py`: route → context → model → optional review.
- `src/omni_expert/memory.py`: local SQLite conversation history.
- `src/omni_expert/api.py`: HTTP interface.
- `policy.yaml` and `docs/autonomy-and-approvals.md`: boundaries and approval gates.

## Roadmap

1. Tool registry with strict schemas, allowlists, timeouts, and audit logs.
2. Benchmark-driven provider selection: score candidate models on the same tasks for quality, latency, reliability, and cost.
2. Planner/executor/verifier workflow with task state and bounded retries.
3. Retrieval-augmented knowledge with source provenance and user-controlled memory.
4. Model selection and fallback based on measured task performance, latency, and cost.
5. Evaluation benchmark covering factuality, coding, technical troubleshooting, multilingual quality, tool correctness, safety, and cost.
6. Web dashboard, user authentication, per-user isolation, and deployment hardening.

## Marketplace AI Commerce

A design specification for product intake, AI listing generation, explainable pricing, inventory, supported messaging, and policy-compliant publishing is available in [docs/marketplace-ai-commerce.md](docs/marketplace-ai-commerce.md). Marketplace partner publishing is gated on Meta partner eligibility; ordinary sellers use a prepared manual-publish package unless access is confirmed.

## Business channel integrations

Optional adapters are available for Google Business Profile, Meta Ads campaign reporting, Instagram professional profile metrics, and WhatsApp Cloud API webhooks. Read [the integration setup guide](docs/business-integrations.md) before configuring provider credentials. All secrets belong in the hosting provider's secret settings, never in Git. Publishing Google Business posts requires an explicit approval header; WhatsApp auto-replies are disabled by default. The dashboard reports configuration readiness, not verified provider authentication.

## Limitations

- Provider API keys and usage charges are the user's responsibility.
- The current runtime makes model calls; it does not yet include general-purpose browser/computer control or arbitrary tool execution.
- Specialist routing is currently a transparent keyword-based baseline, not a learned classifier.
- The review pass is a second model call, not an independent guarantee of correctness.
- The API is a development starting point; production deployment needs stronger authentication, rate limiting, observability, data-retention controls, and security review.

## License

MIT. See `LICENSE`.

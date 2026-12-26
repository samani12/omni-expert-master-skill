---
title: M3ALEM-PRO AI AGENCY
emoji: 🧰
colorFrom: blue
colorTo: yellow
sdk: docker
app_port: 7860
---

# M3ALEM-PRO AI AGENCY · OMNI EXPERT

A multi-specialist agency workspace for software development, SEO/GEO, content, social media, research and quality assurance.

## Included

- FastAPI workspace API protected by `OMNI_HOST_API_KEY`.
- Browser dashboard at `/agency-ui`.
- Seven specialist roles and seven versioned skill packs.
- Client project registry and SQLite task ledger.
- Structured work-plan generator.
- Basic single-page public website audit (title, description, H1, image alt, canonical and HTTP status).
- Connector catalogue for Google Search Console, Google Business Profile, GA4, Meta/Instagram, TikTok, GitHub, WordPress, Ollama and SearXNG.
- Approval-first rules for publishing, external messages, ad spend, deletion, production deployment and access changes.

**Current limitation:** this is an agency workspace and planning foundation, not a fully autonomous team of live AI workers. The planner currently creates a deterministic task plan; it does not call a model for every task. External connectors are catalogue entries until their official integrations are implemented and authorized. A task marked done is not proof that an external action occurred.

## Free-first deployment on Hugging Face Spaces

This repository is configured for a Docker Space (port 7860). Create a new Docker Space and connect/import this GitHub repository.

In Space Settings, add a **Secret**:
- `OMNI_HOST_API_KEY`: a long random value generated privately by you.

Do not add provider keys unless you knowingly choose a paid or limited hosted model. For zero API spend, run a local model with Ollama on a computer you control; a free hosted Space does not include unlimited free LLM inference.

After the Space builds, open:
- `https://YOUR-SPACE.hf.space/agency-ui` — dashboard.
- `https://YOUR-SPACE.hf.space/health` — health check.
- `https://YOUR-SPACE.hf.space/docs` — API docs.

Enter the same secret in the dashboard connection field. Keep it private.

### Free-hosting caveats

Free Space hardware may sleep when idle, have resource limits and may not provide durable local disk storage. SQLite is stored inside the container filesystem and may reset after rebuilds/restarts. Do not store sensitive customer records or use as a production CRM until persistent storage, backups, per-user authentication, rate limits and a security review are added.

## Local development

Requires Python 3.10+.

```bash
git clone https://github.com/samani12/omni-expert-master-skill.git
cd omni-expert-master-skill
python -m venv .venv
pip install -e .
```

Set `OMNI_HOST_API_KEY` in your environment, then run:

```bash
uvicorn omni_expert.api:app --app-dir src --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/agency-ui`.

## API endpoints

All `/agency/*` endpoints require `Authorization: Bearer YOUR_OMNI_HOST_API_KEY`.

- `GET /agency/agents`
- `GET /agency/projects`
- `POST /agency/projects` with `{"name":"M3ALEM-PRO","website":"https://example.com","context":"..." }`
- `POST /agency/projects/{id}/plan` with `{"goal":"..." }`
- `POST /agency/projects/{id}/audit`
- `GET /agency/tasks`
- `PATCH /agency/tasks/{id}` with `{"status":"in_progress"}`
- `GET /agency/skills`

## Security

- Website audit permits only public HTTP(S) destinations and blocks local/private IPs.
- Keep API keys in host secret settings, never in Git.
- Use official APIs and minimum OAuth scopes.
- Publishing, messaging, ad spend, deletion and production deployment remain approval-gated.
- Review third-party repositories and skill files before importing or executing.

## Initial project context

Designed around M3ALEM-PRO, a mobile technical maintenance business serving Marrakech and nearby areas. Verify business details before publishing public copy.

## License

MIT. See `LICENSE`.

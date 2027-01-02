# M3ALEM-PRO · Claude Code → OmniRoute fallback

This folder runs the official **OmniRoute** gateway as a separate local service. It does not replace the existing FastAPI app. OmniRoute is an active open-source project with an Anthropic Messages endpoint and built-in provider/combo failover.

## Architecture

```text
Claude Code
   │ Anthropic Messages API
   ▼
OmniRoute (127.0.0.1:20128)
   │ priority combo: first eligible target, then next on retryable failure
   ├── Claude / Anthropic
   ├── DeepSeek
   ├── GLM (Z.ai)
   └── Gemini
```

The exact target identifiers depend on which provider connections and model versions you add to your OmniRoute dashboard. Do not assume a model ID from an old tutorial: copy the exact IDs from the current catalog.

## 1. Start locally

Requirements: Docker Engine/Desktop with Compose v2, and about 2 GB free RAM.

```sh
cd deploy/omniroute
cp .env.example .env
```

Edit the local `.env`:
- Keep `APP_BIND_HOST=127.0.0.1` (loopback only).
- Keep `REQUIRE_API_KEY=true`.
- Set `OMNIROUTE_API_KEY` to an inference key created in OmniRoute Dashboard → API Keys.
- Fill the four model IDs after connecting providers.

Start the gateway:

```sh
docker compose up -d
docker compose ps
curl -fsS http://127.0.0.1:20128/healthz
```

Open `http://127.0.0.1:20128`. Complete first-run dashboard onboarding and set a strong unique dashboard password. Add provider connections in Dashboard → Providers. Use each provider's own official authorization/API-key flow. OmniRoute stores provider credentials encrypted in its local data directory.

## 2. Create the ordered fallback combo

Set these values in local `.env`, using exact model IDs from the OmniRoute catalog:

```dotenv
CLAUDE_TARGET=anthropic/<exact-claude-model-id>
DEEPSEEK_TARGET=deepseek/<exact-deepseek-model-id>
GLM_TARGET=glm/<exact-glm-model-id>
GEMINI_TARGET=gemini/<exact-gemini-model-id>
FALLBACK_COMBO=m3alem-claude-fallback
```

The provider prefixes above are illustrative; use the exact provider/model IDs OmniRoute displays for your connected accounts. Then install the CLI and connect it to the local gateway:

```sh
npm install -g omniroute
omniroute connect http://127.0.0.1:20128
```

Authenticate the CLI context with the OmniRoute management/access token when prompted. Run:

```sh
sh ./configure-fallback.sh
```

This creates a `priority` combo in the order Claude → DeepSeek → GLM → Gemini. OmniRoute handles retryable quota/rate-limit failures and skips unavailable/locked-out targets. Authentication errors, malformed requests and other non-retryable failures are not blindly retried. A streamed response cannot be switched after the first byte has been sent.

## 3. Connect Claude Code

Claude Code expects the Anthropic API root, **without** a trailing `/v1`; it appends `/v1/messages` itself.

Linux/macOS shell:

```sh
export ANTHROPIC_BASE_URL="http://127.0.0.1:20128"
export ANTHROPIC_AUTH_TOKEN="$OMNIROUTE_API_KEY"
export ANTHROPIC_MODEL="m3alem-claude-fallback"
export CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY=1
claude
```

Alternatively put this in `~/.claude/settings.json`:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:20128",
    "ANTHROPIC_AUTH_TOKEN": "${OMNIROUTE_API_KEY}",
    "ANTHROPIC_MODEL": "m3alem-claude-fallback",
    "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY": "1"
  }
}
```

Note: Claude Code settings JSON does not expand shell variables in every installation. The safest method is to export the environment variables in the terminal before launching Claude Code. Never paste a real token into a committed JSON file.

Restart Claude Code after changing environment variables. If `ANTHROPIC_AUTH_TOKEN` is set, it is sent as Bearer auth; `ANTHROPIC_API_KEY` is an alternative.

## 4. Test

```sh
sh ./test-fallback.sh
```

The test checks `/healthz`, sends an Anthropic Messages request using the saved combo, and prints the `x-omniroute-fallback-attempts` header when available. A normal successful test proves the route works; it does not itself force a 429. To validate real failover, use a dedicated test provider account with a safely exhausted quota or a test connection configured to return a rate-limit response. Do not intentionally exhaust a production account.

## 5. Security and persistence

- Never commit `.env`, provider credentials, dashboard passwords, API keys, or the `data/` directory.
- The Compose ports bind to loopback by default. Do not change to `0.0.0.0` unless API-key enforcement is enabled and a TLS/authenticated reverse proxy protects remote access.
- Back up `data/` securely; it contains the encrypted provider credential database and the key material needed to decrypt it.
- This gateway is separate from M3ALEM-PRO's current API. The repo's existing Render/Hugging Face deployment does not automatically host this Docker Compose service.
- OmniRoute and each upstream provider have their own quotas, terms and availability. Fallback does not mean unlimited or guaranteed-free inference.

## References

- OmniRoute: https://github.com/cheaper-inference/OmniRoute
- Claude Code configuration: https://github.com/cheaper-inference/OmniRoute/blob/release/v3.8.58/docs/guides/CLAUDE-CODE-CONFIGURATION.md
- Provider failover behavior: https://github.com/cheaper-inference/OmniRoute/blob/release/v3.8.58/docs/OMNIROUTE_PROVIDER_FAILOVER.md
- Self-host guide: https://github.com/cheaper-inference/OmniRoute/blob/release/v3.8.58/docs/getting-started/SELF_HOST_GUIDE.md

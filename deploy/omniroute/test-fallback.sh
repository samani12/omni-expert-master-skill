#!/usr/bin/env sh
set -eu

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ENV_FILE="${ENV_FILE:-$HERE/.env}"
[ -f "$ENV_FILE" ] || { echo "Copy .env.example to .env first." >&2; exit 1; }

set -a
. "$ENV_FILE"
set +a

: "${OMNIROUTE_API_KEY:?Set OMNIROUTE_API_KEY in local .env}"
: "${FALLBACK_COMBO:=m3alem-claude-fallback}"
BASE_URL="${OMNIROUTE_BASE_URL:-http://127.0.0.1:20128}"

echo "Checking OmniRoute health..."
curl -fsS "$BASE_URL/healthz"
echo
echo "Sending an Anthropic Messages request through combo: $FALLBACK_COMBO"
curl -sS -D /tmp/m3alem-omniroute-headers.txt \
  -o /tmp/m3alem-omniroute-body.json \
  -w "HTTP %{http_code}\n" \
  "$BASE_URL/v1/messages" \
  -H "x-api-key: $OMNIROUTE_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  --data-binary "{\"model\":\"$FALLBACK_COMBO\",\"max_tokens\":128,\"messages\":[{\"role\":\"user\",\"content\":\"Reply with exactly: M3ALEM-PRO fallback test OK\"}]}"
echo "Fallback attempts header (if emitted):"
grep -i '^x-omniroute-fallback-attempts:' /tmp/m3alem-omniroute-headers.txt || true
echo "Response body:"
cat /tmp/m3alem-omniroute-body.json
echo
echo "Note: this verifies the Anthropic-compatible route and displays real fallback telemetry."
echo "It does not force a provider 429; test 429 failover only with a safely exhausted/test quota."

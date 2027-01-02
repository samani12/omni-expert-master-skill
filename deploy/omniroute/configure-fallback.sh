#!/usr/bin/env sh
set -eu

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ENV_FILE="${ENV_FILE:-$HERE/.env}"
if [ ! -f "$ENV_FILE" ]; then
  echo "Missing $ENV_FILE. Copy .env.example to .env and fill the four model IDs." >&2
  exit 1
fi

# shellcheck disable=SC1090
set -a
. "$ENV_FILE"
set +a

: "${CLAUDE_TARGET:?Set CLAUDE_TARGET to the exact Claude provider/model ID}"
: "${DEEPSEEK_TARGET:?Set DEEPSEEK_TARGET to the exact DeepSeek provider/model ID}"
: "${GLM_TARGET:?Set GLM_TARGET to the exact GLM provider/model ID}"
: "${GEMINI_TARGET:?Set GEMINI_TARGET to the exact Gemini provider/model ID}"
: "${FALLBACK_COMBO:=m3alem-claude-fallback}"

if ! command -v omniroute >/dev/null 2>&1; then
  echo "OmniRoute CLI not found. Install it with: npm install -g omniroute" >&2
  exit 1
fi

TARGETS="$CLAUDE_TARGET,$DEEPSEEK_TARGET,$GLM_TARGET,$GEMINI_TARGET"
echo "Creating priority combo '$FALLBACK_COMBO' in this OmniRoute context..."
omniroute combo create "$FALLBACK_COMBO" --strategy priority --models "$TARGETS"
echo "Done. Configure Claude Code with ANTHROPIC_MODEL=$FALLBACK_COMBO."

# Cross-provider skill integration

OMNI EXPERT uses one provider-neutral workflow and provider-specific adapters. It does not copy proprietary model internals or assume that a skill file can unlock another vendor's paid model.

## Sources and design choices

- Anthropic's official skills repository documents Claude API workflows, including token counting and prompt caching: https://github.com/anthropics/skills and https://platform.claude.com/docs/en/build-with-claude/token-counting
- OpenAI documents input-token counting and prompt caching: https://developers.openai.com/api/docs/guides/token-counting and https://developers.openai.com/api/docs/guides/prompt-caching
- Google's Gemini CLI documents Agent Skills, progressive disclosure, and context management: https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md and https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills-best-practices.md

## Integrated concepts

1. **Progressive disclosure:** keep only skill names/descriptions in the base context; load detailed instructions on activation.
2. **Token-aware routing:** estimate before calls where possible; prefer provider-native counting for exact request formats; log provider usage after calls.
3. **Prompt caching:** stable prefix first, volatile task data last; use provider-native cache controls only in that provider's adapter.
4. **Complex task graph:** planner defines dependencies and acceptance tests; executors produce artifacts; verifier checks evidence and tests.
5. **Budget and privacy gates:** cap calls/retries/tokens; do not fan out to every provider; redact secrets and require consent before sending sensitive content to another vendor.
6. **Provider-neutral skill portability:** common SKILL.md instructions plus optional vendor-specific reference files; do not assume identical tool semantics.

## Important limitations

- Token counting APIs and prompt-cache features are provider-specific and may require API credentials.
- A free chat subscription does not automatically include free API credits.
- This integration adds reusable workflows and guidance; it does not grant access to Claude, ChatGPT, or Gemini accounts.
- Current OMNI runtime does not yet implement provider-native token-count endpoints, cache-control fields, or a persistent task graph. Those require separate tested code changes.

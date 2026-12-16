---
name: token-efficiency
description: Use whenever planning multi-model calls, long conversations, large files, agent loops, context limits, latency, or inference cost. Optimize token use without discarding information required for correctness.
---

# Token Efficiency and Context Budgeting

## Core rule
Spend tokens where they change the result. Do not call multiple models by default. Use one capable model for the main task, add specialist calls only for independent work or material uncertainty, and use a verifier when the risk or impact justifies it.

## Progressive context loading
1. Keep a small stable system instruction.
2. Load specialist instructions only when their trigger matches.
3. Read only relevant file ranges, search snippets, or document sections first.
4. Expand to full files only when needed.
5. Keep tool schemas stable and expose only tools needed for the current task where the host supports it.
6. Summarize long histories into a compact state containing goal, decisions, constraints, completed work, open questions, and file references. Preserve exact identifiers and important evidence.
7. Never summarize away safety constraints, user approvals, exact measurements, code interfaces, citations, or unresolved blockers.

## Model routing
- Cheap/fast model: classification, extraction, simple transformations, boilerplate, small summaries.
- Strong reasoning model: architecture, complex debugging, high-stakes reasoning, multi-constraint planning.
- Specialist model: only when domain performance adds measurable value.
- Independent verifier: high-impact changes, complex code, factual claims, security, safety, or when uncertainty remains.
- Fallback: switch provider only for transient/provider failure or an explicitly justified quality reason. Avoid repeating the same failed prompt unchanged.

## Budget controls
- Estimate tokens before sending where provider-specific counting is available.
- Use provider-reported usage after completion as source of truth.
- Set maximum calls, input budget, output budget, retry count, and deadline per task.
- Reserve budget for integration and verification.
- If budget is exhausted, stop safely and return partial work plus the exact remaining tasks.
- Never promise that API use is free. Provider API calls may be billed even when ChatGPT/Gemini/Claude chat plans are available.

## Caching
- Keep stable instructions, tool definitions, and shared reference content at the beginning of prompts.
- Put changing task details after stable prefixes.
- Reuse conversation context when appropriate.
- Apply provider-specific caching only where supported; cache hits are not guaranteed.
- Track cached and uncached token usage separately when provider usage exposes it.

## Privacy
- Do not send secrets, credentials, unnecessary personal data, or entire repositories to another provider.
- Redact sensitive values before cross-provider review.
- Do not route private content to third-party models unless the user has authorized that provider and data transfer.

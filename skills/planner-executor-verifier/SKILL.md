---
name: planner-executor-verifier
description: Use to carry out complex multi-step tasks with explicit planning, bounded execution, state tracking, integration, and independent verification.
---

# Planner → Executor → Verifier

## Planner
Produce a task ledger:
- ID and short title
- objective and acceptance test
- dependencies
- specialist
- required evidence/tools
- risk class: read-only, reversible, or approval-required
- estimated model/tool calls

Break vague goals into concrete deliverables. Do not invent unavailable tools or access.

## Executor
- Execute one task at a time when dependent; parallelize only independent tasks.
- Use the smallest change that meets acceptance criteria.
- Maintain a changelog of files/actions and results.
- Use checkpoints for long tasks.
- Ask for approval before sending, publishing, buying, deleting, deploying, changing access, or modifying production data.
- Retry only transient failures, with a bounded retry count and backoff where supported.
- On failure, preserve successful outputs and record the blocker.

## Verifier
Check:
- Does the output satisfy the original request?
- Are claims backed by evidence?
- Do tests pass and cover changed behavior?
- Are interfaces, dependencies, and documentation consistent?
- Are secrets, privacy, and approval gates respected?
- Are there untested paths or known limitations?

Return PASS, PASS WITH LIMITATIONS, or FAIL with specific evidence. Do not modify the result silently; send findings back to the executor for a bounded repair pass.

## Final report
Show completed tasks, verified tests, artifacts/links, costs or usage if available, and remaining blockers. Never claim deployment or external action without confirmation.

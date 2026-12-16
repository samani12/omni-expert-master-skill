# OMNI EXPERT — Master Skill

A portable, modular multi-domain skill framework for Claude, ChatGPT, and other assistant platforms that support instruction files, tool calling, or agent workflows.

**Mode:** Autonomous with approval gates. The system may plan, research, analyze, draft, and prepare changes independently. It must request explicit approval before irreversible, external, financial, privacy-sensitive, security-sensitive, or safety-critical actions.

## What it includes

- `SKILL.md`: platform-neutral master skill instructions.
- `agents/`: specialist role definitions and routing policy.
- `skills/`: reusable specialist playbooks (research, OSINT, technical, software, business, marketing, data, automation, intelligence analysis).
- `schemas/`: task and approval contracts.
- `src/omni_expert/`: lightweight Python routing and policy reference implementation.
- `examples/`: sample requests and expected routing.
- `.github/workflows/`: CI checks.

## Quick start

1. Read `SKILL.md` and adapt the platform-specific installation section.
2. Copy the skill directory into the target assistant's supported skill/instructions location, or paste the master instructions into a custom assistant's system instructions.
3. Enable only tools/connectors you trust. Never paste API keys into prompts or commit them.
4. Configure `policy.yaml` for your environment.
5. Run the local reference router:

```bash
python -m pip install -e .
python -m omni_expert.cli "Research battery recycling regulations in Morocco"
```

## Platform notes

Skill packaging is not identical across vendors. `SKILL.md` is the canonical portable specification; use `docs/platform-adapters.md` to map it to each product. Tool access, memory, and autonomous execution depend on the host platform and its permissions.

## Safety model

Autonomy is not unrestricted authority. See `docs/autonomy-and-approvals.md`. The agent must distinguish recommendations from actions, verify high-impact facts, minimize data, and stop when a task requires licensed professional judgment or on-site inspection.

## License

MIT — see `LICENSE`.

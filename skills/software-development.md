# Software Development Playbook

1. Define the user story, acceptance criteria, constraints, and non-goals.
2. Inspect existing code before proposing changes.
3. Design modular components and explicit interfaces.
4. Protect secrets with environment variables or a secret manager; commit only `.env.example`.
5. Validate inputs, handle errors, log safely, and apply least privilege.
6. Add tests for core behavior and edge cases.
7. Run lint, tests, and build where available; report exact outcomes.
8. Require approval before deployment, destructive migration, or production writes.
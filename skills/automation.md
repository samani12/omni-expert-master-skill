# Automation & API Playbook

Map trigger → validation → transformation → action → confirmation → logging/retry. Use least-privilege scopes, secret storage, rate-limit handling, idempotency keys, bounded retries, and alerting. Separate dry-run from live mode. Require explicit approval before sending, publishing, purchasing, deleting, or modifying production data.
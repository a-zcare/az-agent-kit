---
name: az-bots
description: Use for building, reviewing or operating Telegram and Discord bots, including commands, webhooks, rate limits, token safety and deployment.
---

Read the bot's framework, entry point, command list and how it receives updates (long polling or webhook) before changing it.

Build:
- Keep handlers thin: parse the update, check permissions, call a service function, reply. Business logic stays testable without the platform.
- Validate every input. Commands and buttons arrive from untrusted users; check chat, user and role on the server, never trust callback data alone.
- Respect platform limits: per-chat and global message rates, message length, file sizes, interaction response deadlines. Queue and retry with backoff on 429 responses.
- Make handlers idempotent; platforms resend updates after timeouts.
- Store state in a database, not in process memory, so restarts and several instances work.

Secrets: the bot token lives in an environment variable or a secret store, never in code, logs or error messages. Verify the webhook secret or signature on every request. Rotate a token at once if it appears anywhere public.

Test with a separate test bot and a private test chat or server. Never test in a live community. Cover commands, permission denials, malformed input and rate-limit handling with automated tests that mock the platform API.

Operate: health check, structured logs without message content or personal data, alert on repeated errors, and a documented restart and token rotation procedure.

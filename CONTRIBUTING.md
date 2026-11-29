# Contributing

Thank you for your interest. This project is prepared for open source and is not public yet; until then contributions are accepted from the owner only.

## Workflow

1. Fork the repository (external contributors) or create a branch `az/<task>` (maintainers). Pull requests from forks only.
2. One topic per PR. Describe what and why, how it was tested and how to roll back.
3. Run `sh scripts/install-hooks.sh` once, then `scripts/local-ci.sh` before opening a PR.
4. Never commit secrets, tokens, real IDs (Telegram/Discord/chat IDs), personal data or private paths. Use `.env.example` with placeholders.
5. `main` is protected: no force push, merge only through a PR with green checks.

## CI for forks

Workflows of first-time contributors require manual approval by the maintainer. Repository secrets are never available to workflows from forks; do not change workflows to use `pull_request_target`.

## Licence

By contributing you agree that your contribution is licensed under the licence in `LICENSE`.

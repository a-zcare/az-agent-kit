# Contributing

Thank you for your interest. Use Issues for reproducible bugs or proposed changes. Follow [SECURITY.md](SECURITY.md) for confidential reports.

## Workflow

1. Fork the repository (external contributors) or create a branch `az/<task>` (maintainers). Submit changes through pull requests.
2. One topic per PR. Describe what and why, how it was tested and how to roll back.
3. Run `sh scripts/install-hooks.sh` once, then `scripts/local-ci.sh` before opening a PR.
4. Never commit secrets, tokens, real IDs (Telegram/Discord/chat IDs), personal data or private paths. Use `.env.example` with placeholders.
5. Merge to `main` through a pull request with green checks. Force pushes are prohibited.

## Adding or changing a skill

1. `python3 scripts/azkit.py skills new az-<name> --category <category> --description "Use for …"` creates `SKILL.md`, `manifest.yaml` and a test stub with status `unreviewed`.
2. Keep `SKILL.md` front matter to `name` and `description`; put everything else in `manifest.yaml`. Copy the folder to `.agents/skills/` unchanged.
3. Add the skill to [WORKFLOWS.md](WORKFLOWS.md) and, if it has measurable behaviour, a suite in `evaluations/suites/`.
4. Run `python3 scripts/azkit.py skills validate`, `python3 scripts/azkit.py skills scan az-<name>` and `python3 -m unittest discover tests`.
5. A maintainer sets `status: verified` after review. Do not copy text from sources whose license does not allow it; record adapted sources in `catalog/upstream/upstream.yaml`.

## CI for forks

Workflows of first-time contributors require manual approval by the maintainer. Repository secrets are never available to workflows from forks; do not change workflows to use `pull_request_target`.

## Licence

By contributing you agree that your contribution is licensed under the licence in `LICENSE`.

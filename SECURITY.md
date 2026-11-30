# Security policy

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub private vulnerability reporting: **Security → Report a vulnerability** in this repository. You will get a reply as soon as possible; please give reasonable time to fix the problem before any disclosure.

## Scope

Agent instructions, the Python installer and the local task runner.

## Rules

- Secrets never go into Git. Use `.env` (gitignored) and keep `.env.example` with placeholders only.
- Hooks: run `sh scripts/install-hooks.sh` once per clone — `gitleaks` scans staged changes before every commit and pushed commits before every push.
- Before merging to `main` run `scripts/local-ci.sh` (secret scan of the branch and full history, dependency audit, tests, build) and keep its log in the PR description. Submit changes through a pull request. Require green checks and forbid force pushes to `main`.
- A leaked secret is **revoked and replaced at the issuing service first**; deleting it from Git is not enough (history and clones keep it). Reviewed false positives are added to `.gitleaksignore` by exact fingerprint only, never by whole rule.
- Review Dependabot alerts and fix `critical`/`high` production advisories in a normal PR.

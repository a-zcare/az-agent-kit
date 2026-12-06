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

## Skills, upstream sources and MCP

- Every skill has a status. Only `verified` skills are selected automatically or installed without `--allow-unreviewed`; `blocked` and `deprecated` skills are never installed.
- `azkit skills scan` checks for instruction injection, hidden text, dangerous shell, credential access, exfiltration, network calls, obfuscation, undeclared permissions and licenses. Imported and generated skills start as `unreviewed` (or worse, from the scan). A clean scan is not a review.
- Roles and profiles never grant permissions; `~/.config/az-agent-kit/permissions.yaml` decides what agents may do.
- Upstream sources are pinned to full commit SHAs with checksums. `azkit upstream fetch` reads only the listed paths, never runs code and never follows links. `latest` or a branch name is rejected.
- MCP servers are listed, never started. Exports contain variable names (`${NAME}`), never secret values.
- Active security testing (for example Shannon, AGPL-3.0, external only) is allowed only against systems you own or are authorised to test, with a written scope, never against production or third-party sites.

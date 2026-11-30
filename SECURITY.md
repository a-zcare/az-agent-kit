# Security policy

This is a **private** repository of A-Z (GitHub: `a-zcare`). Do not copy its code or data outside the organisation.

## Reporting a problem

Open a private issue in this repository titled `SECURITY:` or contact the owner through the GitHub profile [`a-zcare`](https://github.com/a-zcare). Do not paste secrets, tokens or personal data into issues, PRs or commit messages.

## Rules

- Secrets never go into Git. Use `.env` (gitignored) and keep `.env.example` with placeholders only.
- Hooks: run `sh scripts/install-hooks.sh` once per clone — `gitleaks` scans staged changes before every commit and pushed commits before every push.
- Before merging to `main` run `scripts/local-ci.sh` (secret scan of the branch and full history, dependency audit, tests, build) and keep its log in the PR description. Private repositories on the free GitHub plan have no branch protection, so these checks are mandatory manually: no direct commits to `main`, no force push.
- A leaked secret is **revoked and replaced at the issuing service first**; deleting it from Git is not enough (history and clones keep it). Reviewed false positives are added to `.gitleaksignore` by exact fingerprint only, never by whole rule.
- Dependabot alerts are enabled; fix `critical`/`high` production advisories in a normal PR.

If GitHub displays **Security → Report a vulnerability**, use it for confidential reports.

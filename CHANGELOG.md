# Changelog

## 2026-12-13

### Added
- Business and engineering skills: `az-strategy` (executive decisions, OKRs, investor updates), `az-finance` (financial models, cash flow, runway), `az-seo` (technical SEO, structured data, content plans), `az-email` (sequences, consent, deliverability), `az-ads` (paid advertising with tracking first), `az-sales` (sales and customer success), `az-project` (sprints, status reports, risk logs), `az-compliance` (risk registers, ISO 27001/9001, SOC 2, AI Act, NIS2), `az-contracts` (contract and NDA review), `az-database` (schemas, indexes, safe migrations). Each has an evaluation suite (26 suites in total).
- Roles: CEO Advisor, CTO Advisor, CFO Advisor, CMO Advisor, Customer Success Manager. Existing roles use the new skills where they fit.
- Profile `founder` for a founder running a small company.
- Skills: `az-showcase` (product screenshots and covers on demo data), `az-github` (repository hygiene), `az-bots` (Telegram and Discord bots), `az-privacy` (GDPR and privacy for EU products), `az-pages` (static sites and GitHub Pages), `az-selfhost` (self-hosting with Docker Compose, backups and restore tests).
- Roles: Compliance Specialist, Support Specialist, Content Manager.
- Evaluation suites for the six new skills and for `az-api`, `az-ops`, `az-release`, `az-testing` and `az-ui` (16 suites in total).
- New skills and roles added to the matching profession profiles.

### Changed
- `figma-designer` is now `az-figma` and `landing-page-design` is now `az-landing`, so every skill in the kit has the `az-` prefix. Reinstall projects that used the old names (`azkit skills install ...`); the old folders can be removed after the update.

## 2026-12-06

### Added
- `azkit` engine (`python3 scripts/azkit.py`, `python3 -m azkit`): registry, router, dependency and conflict managers, context manager with four levels and token budgets, host adapters, installer with lock files and rollback.
- `manifest.yaml` for every skill (category, tags, triggers, dependencies, conflicts, permissions, risk, status, source, token budget). `SKILL.md` front matter is unchanged.
- New skills: `az-writing`, `az-security`, `az-ai`, `az-skill-builder`. Existing skills extended (delivery, flow, plan, review, architecture, testing, UI, eval, pricing, product, market, marketing, docs, memory).
- 21 profession profiles (combinable), project profiles, personal settings in `~/.config/az-agent-kit`.
- 37 specialised roles in `agents/`.
- Provider catalog (17 providers), model family catalog (claimed) and probes (verified).
- Extended memory schema (scopes, tags, expiry, privacy, lessons with "Do instead", FTS, export/import, brief, runbook) on the existing database.
- Portable handoff format `az-handoff/1`.
- Security scanner, status gating, pinned external-source manager (private source list), MCP registry without autostart.
- Evaluation runner with budgets and repeat requirements; skill builder (new, import, review, bump, publish).
- Design template (`DESIGN.md`, tokens) and business templates.
- Installers for Linux/macOS/WSL (`scripts/install.sh`) and Windows (`scripts/install.ps1`).
- Tests for the engine and a CI matrix on Linux, Windows and macOS with Python 3.9 and 3.12.

### Unchanged
- `scripts/install.py`, `scripts/memory.py`, `scripts/validate_skills.py` and the AZ AI Center Git source keep working.

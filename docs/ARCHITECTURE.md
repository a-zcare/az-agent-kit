# Architecture

AZ Agent Kit is a catalog plus a small Python engine (`azkit`, standard library and PyYAML only). Everything runs locally and offline. Network access happens only in commands that name a provider or an upstream source.

## Layers

| Layer | Module | Responsibility |
|---|---|---|
| Canonical format | `skills/<id>/SKILL.md` + `manifest.yaml`, [`azkit/schema.py`](../azkit/schema.py) | `SKILL.md` keeps only `name` and `description` in front matter, so any Agent Skills host can read it. Everything else (category, tags, triggers, dependencies, conflicts, permissions, risk, status, source, token budget) is in the manifest. |
| Registry | [`registry.py`](../azkit/registry.py) | Loads kit skills and the local catalog (`$AZ_AGENT_KIT_DATA/catalog`); search and validation. |
| Router | [`router.py`](../azkit/router.py) | Scores skills by trigger phrases, tags, project stack, profile and model capabilities. Picks one primary skill and adds a skill only when it is a declared follow-up, a separate concern or a named platform. Unverified, blocked and deprecated skills are never auto-selected. Falls back to `az-router` when nothing matches. |
| Dependencies | [`dependencies.py`](../azkit/dependencies.py) | Transitive resolution with version constraints (`>=`, `^`, `~` …), cycle detection, optional and external dependencies listed but never installed. |
| Conflicts | [`conflicts.py`](../azkit/conflicts.py) | Declared conflicts, duplicate capabilities (`provides`), contradictory instructions (always/never), missing permissions, host format and version problems. Precedence: safety > permissions > user > project > host > kit skill > third-party skill. |
| Context | [`context.py`](../azkit/context.py) | Builds the instruction bundle under a token budget. Levels `full`, `standard`, `compact`, `minimal` are chosen from the context window (<8k minimal, <32k compact, <100k standard). Core rules, task and acceptance criteria are never dropped; `--exact` refuses to shorten anything. |
| Adapters | [`adapters.py`](../azkit/adapters.py), [`catalog/hosts/hosts.yaml`](../catalog/hosts/hosts.yaml) | Turns a bundle into host files. Never overwrites a changed file without `--force`. |
| Installer | [`installer.py`](../azkit/installer.py) | Plan → apply with a lock file (`.az-agent-kit/<host>.lock.json`), backups and history for rollback; uninstall keeps locally changed files. |
| Profiles and roles | [`profiles.py`](../azkit/profiles.py), [`roles.py`](../azkit/roles.py) | Profession and project profiles; personal settings in `~/.config/az-agent-kit`; roles reference skills and may not use tools their skills do not declare. |
| Providers and models | [`providers.py`](../azkit/providers.py) | Provider catalog, user overrides (key variable names only), read-only probes, and a minimal chat client for evaluation. |
| Memory | [`memory.py`](../azkit/memory.py) | SQLite schema v2 on top of the legacy `notes` table: scopes, tags, expiry, privacy, lessons with "Do instead", FTS5 search, export/import, briefs. |
| Handoff | [`handoff.py`](../azkit/handoff.py) | `az-handoff/1` JSON plus Markdown in `.az/`, refusing secrets. |
| Security | [`scanner.py`](../azkit/scanner.py), [`updates.py`](../azkit/updates.py), [`mcp.py`](../azkit/mcp.py) | Static scan → suggested status; pinned upstream sources with checksum and rollback; MCP registry without autostart or secrets. |
| Evaluation and builder | [`evaluate.py`](../azkit/evaluate.py), [`builder.py`](../azkit/builder.py) | Suites with deterministic checks and budgets; create, import, review, version and publish local skills. |

## Skill statuses

| Status | Meaning | Auto-selected |
|---|---|---|
| `verified` | Reviewed, scanned, in the kit | yes |
| `experimental` | Works, medium findings or little use | only when named |
| `unreviewed` | New or imported, not reviewed yet | only when named |
| `restricted` | High findings or high risk; needs a person's decision | only when named |
| `blocked` | Critical findings | never |
| `deprecated` | Replaced; kept for compatibility | never |

## Data locations

| What | Default | Override |
|---|---|---|
| Personal settings, personal profiles, private project profiles | `~/.config/az-agent-kit` | `AZ_AGENT_KIT_CONFIG` |
| Local catalog, model checks, upstream state | `~/.local/share/az-agent-kit` | `AZ_AGENT_KIT_DATA` |
| Upstream mirrors | `~/.cache/az-agent-kit` | `AZ_AGENT_KIT_CACHE` |
| Memory database | `~/.local/share/ai-teacher/memory.sqlite3` | `XDG_DATA_HOME` |

## AZ ecosystem

- **AZ AI Center** (`az-agents`, in `az-local-ai`) reads this catalog as a pinned Git source and can delegate `az-agents kit …` to a local checkout of the engine that the user configured (`az-agents kit configure PATH` or `AZ_AGENT_KIT_HOME`); fetched sources are never executed. There is one CLI per product; the kit does not ship a second `az-agents`.
- **Azella** owns the AI Gateway, automation and agent runtime (Hermes Agent, FreeLLMAPI belong there). The kit lists Azella's MCP server but does not start it.
- **AZ Local AI** owns local models and services (Colibri, TwIL-8B candidates belong there).

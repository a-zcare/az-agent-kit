# Migration to 2.0

Version 2.0 keeps every 1.x workflow and adds the engine around it. Nothing is removed.

| 1.x | 2.0 | Action |
|---|---|---|
| `skills/<id>/SKILL.md` | Same file, unchanged front matter, plus `manifest.yaml` | None. Hosts read `SKILL.md` as before. |
| `.agents/skills` mirror | Kept, identical to `skills/` | None. |
| `scripts/install.py` | Still works; `azkit skills install` adds profiles, lock files and rollback | Optional: reinstall with `scripts/install.sh --profile …`. Existing installed files that match are reported as `current`; files changed locally are reported as `conflict` and kept. |
| `scripts/memory.py` and `memory.sqlite3` | Same database; `azkit memory` upgrades the schema to v2 in place | First use of `azkit memory` creates `memory.sqlite3.bak-v1` and adds columns, an FTS index and `kit_meta`. `scripts/memory.py` keeps working on the upgraded database. |
| AZ AI Center Git source | Same source and pin commands | None. Optional: set `AZ_AGENT_KIT_HOME` to use `az-agents kit …`. |
| `.az/HANDOFF.md` ledgers | `azkit handoff` writes `.az/handoff.json` and `.az/HANDOFF.md` | Existing Markdown handoffs stay readable. |

## Rolling back

- Installed skills: `scripts/install.sh rollback --host <host> --project <dir>`.
- Memory: stop agents, then copy `memory.sqlite3.bak-v1` back to `memory.sqlite3`. Notes added after the upgrade are lost; export them first with `azkit memory export --include-private`.
- The kit itself: check out the previous tag or commit in your clone.

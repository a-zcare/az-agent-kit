# Moving from the old layout

The engine was added around the existing catalog. Every earlier workflow keeps working; nothing was removed.

| Before | Now | Action |
|---|---|---|
| `skills/<id>/SKILL.md` | Same file, unchanged front matter, plus `manifest.yaml` | None. Hosts read `SKILL.md` as before. |
| `.agents/skills` mirror | Kept, identical to `skills/` | None. |
| `scripts/install.py` | Still works; `azkit skills install` adds profiles, lock files and rollback | Optional: reinstall with `scripts/install.sh --profile …`. Installed files that match are reported as `current`; files that differ are reported as `conflict` and kept unless you pass `--force` (a backup is made, and `rollback` restores it). |
| `scripts/memory.py` and `memory.sqlite3` | Same database; `azkit memory` extends the schema in place | First use of `azkit memory` creates `memory.sqlite3.bak-v1` and adds columns, a full-text index and `kit_meta`. `scripts/memory.py` keeps working on the extended database. |
| AZ AI Center Git source | Same source and pin commands | None. Optional: run `az-agents kit configure PATH` to use `az-agents kit …`. |
| `.az/HANDOFF.md` ledgers | `azkit handoff` writes `.az/handoff.json` and `.az/HANDOFF.md` | Existing Markdown handoffs stay readable. |

## Rolling back

- Installed skills: `scripts/install.sh rollback --host <host> --project <dir>` (or `--user`).
- Memory: stop agents, then copy `memory.sqlite3.bak-v1` back to `memory.sqlite3`. Notes added after the upgrade are lost; export them first with `azkit memory export --include-private`.
- The kit itself: check out the previous commit in your clone.

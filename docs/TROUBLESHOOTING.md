# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `PyYAML is required` | Missing dependency | `python3 -m pip install --user pyyaml==6.0.3` |
| `not reviewed (pass --allow-unreviewed …)` | A selected skill is not `verified` | Review it (`azkit skills review`) or pass `--allow-unreviewed` knowingly |
| `these installed files were changed locally` | You edited an installed `SKILL.md` | Keep your edit, or `--force` (a backup is kept under `.az-agent-kit/backups`) |
| `symbolic links are not supported in the install path` | The skills folder is a link | Install into the real folder |
| `required rules, task and acceptance criteria need N tokens` | Budget below the mandatory part | Raise `--budget` or use a shorter task |
| `exact mode does not shorten text` | `--exact` with too many skills | Raise the budget or choose fewer skills |
| Ollama returns empty text | Thinking model spent the token budget | `azkit` sends `think: false`; update Ollama if it still happens |
| `may charge per call; pass --allow-paid` | Evaluation with a cloud provider | Add `--allow-paid --max-calls N` deliberately |
| `memory.sqlite3.bak-v1` appeared | Memory schema upgrade | Keep it until you have confirmed the upgrade |
| `contains something that looks like a secret` | Memory or handoff text matches a secret pattern | Remove the value; reference the variable name instead |
| `azkit skills validate` reports problems | Broken manifest, dependency or profile | Fix the listed file; run `python3 -m unittest discover tests` |
| Windows: script execution is disabled | PowerShell policy | Run `python scripts\azkit.py …` instead of changing the policy |

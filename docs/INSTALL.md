# Installation

The kit needs Git, Python 3.9+ and PyYAML 6. It runs from the checkout; there is no package to install and nothing is downloaded after the clone.

```bash
git clone https://github.com/a-zcare/az-agent-kit.git
cd az-agent-kit
python3 -m pip install --user pyyaml==6.0.3
python3 scripts/azkit.py doctor
```

## Linux, macOS and WSL

```bash
scripts/install.sh --profile developer --host codex --project ~/src/app --dry-run   # show the plan
scripts/install.sh --profile developer --host codex --project ~/src/app             # install
scripts/install.sh --profile developer,security --host claude-code --user           # user-wide, two profiles
scripts/install.sh update --profile developer --host codex --project ~/src/app
scripts/install.sh status --host codex --project ~/src/app
scripts/install.sh rollback --host codex --project ~/src/app
scripts/install.sh uninstall --host codex --project ~/src/app
```

In WSL, install into the Linux file system (`~/…`) for agents that run in WSL, and into `/mnt/c/Users/<you>/…` only for agents that run on Windows.

## Windows (PowerShell)

```powershell
.\scripts\install.ps1 --profile developer --host codex --project C:\src\app --dry-run
.\scripts\install.ps1 --profile developer --host codex --project C:\src\app
.\scripts\install.ps1 rollback --host codex --project C:\src\app
```

The script finds `py -3`, `python3` or `python` (3.9+). If execution policy blocks scripts, run `python scripts\azkit.py skills install …` directly instead of changing the policy.

## What the installer does

- Resolves the profiles to skills, adds required dependencies, lists optional and external ones (never installs them).
- Refuses `blocked` and `deprecated` skills and, without `--allow-unreviewed`, anything that is not `verified`.
- Writes only `SKILL.md` files into the host's skills folder (`.agents/skills` for Codex, `.claude/skills` for Claude Code).
- Keeps a lock file (`.az-agent-kit/<host>.lock.json` in the project, or `~/.config/az-agent-kit/installs/` for `--user`) with versions, checksums, the kit revision and history.
- Stops if an installed file was changed locally; `--force` replaces it and keeps a backup.
- `rollback` restores the previous lock state; `uninstall` removes only unchanged files.

## Other hosts

Hosts without a skills folder get files from `azkit export`:

```bash
python3 scripts/azkit.py export --host gemini-cli --profile designer --dest ~/src/app
python3 scripts/azkit.py export --host chatgpt --profile business --dest ./out
python3 scripts/azkit.py export --host ollama --model <installed-model> --profile developer --dest ./out
```

## Checks after installation

```bash
python3 scripts/azkit.py skills status --host codex --project ~/src/app
python3 scripts/azkit.py doctor
```

The legacy installer `scripts/install.py` (all skills, no profiles) still works for existing setups.

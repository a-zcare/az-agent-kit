#!/usr/bin/env sh
# AZ Agent Kit installer for Linux, macOS and WSL.
# Installs selected skills (by profile or name) into Codex or Claude Code skill folders.
# Works offline from a local checkout; it never downloads tools, models or MCP servers.
#
#   scripts/install.sh --profile developer --host codex --project /path/to/project --dry-run
#   scripts/install.sh --profile developer,designer --host claude-code --user
#   scripts/install.sh status   --host codex --project /path/to/project
#   scripts/install.sh update   --profile developer --host codex --project /path/to/project
#   scripts/install.sh rollback --host codex --project /path/to/project
#   scripts/install.sh uninstall --host codex --project /path/to/project
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
py=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    py=$candidate; break
  fi
done
[ -n "$py" ] || { echo "Python 3.9 or later is required." >&2; exit 2; }
"$py" -c 'import yaml' 2>/dev/null || {
  echo "PyYAML is required: $py -m pip install --user pyyaml==6.0.3" >&2; exit 2; }
action=install
case "${1:-}" in
  install|update|status|rollback|uninstall) action=$1; shift ;;
esac
exec "$py" "$here/azkit.py" skills "$action" "$@"

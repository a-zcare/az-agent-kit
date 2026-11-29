#!/usr/bin/env bash
set -euo pipefail

# Reuse the existing queue and locks from AZ AI Center.
center_root=${AZ_CENTER_ROOT:-}
if [[ -z "$center_root" && -r "$HOME/.local/bin/az-center-root" ]]; then
    IFS= read -r center_root < "$HOME/.local/bin/az-center-root" || true
fi
center_root=${center_root:-"$HOME/dev/az-local-ai"}
if [[ "$center_root" != /* || ! -f "$center_root/agents/runner.py" ]]; then
    printf '%s\n' 'Set AZ_CENTER_ROOT to the absolute path of your reviewed AZ AI Center checkout.' >&2
    exit 2
fi
exec python3 "$center_root/agents/runner.py" "$@"

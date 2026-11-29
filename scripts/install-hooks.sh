#!/bin/sh
# Enables the versioned hooks in .githooks/ for this clone.
set -e
cd "$(git rev-parse --show-toplevel)"
chmod +x .githooks/* 2>/dev/null || true
git config core.hooksPath .githooks
echo "hooks enabled: $(git config core.hooksPath)"
command -v gitleaks >/dev/null 2>&1 || echo "WARNING: install gitleaks, otherwise commits will be blocked." >&2

#!/usr/bin/env bash
# Local CI (replacement for paid GitHub features on private repos, Stage 3).
# Run before every merge to main (MASTER section 10). Log: $LOCAL_CI_LOG or /tmp/local-ci-<repo>-<time>.log
#   scripts/local-ci.sh            secrets (branch diff vs origin/main + full history) + deps audit + checks
#   scripts/local-ci.sh --secrets  secrets only
# Env: BASE=origin/main  AUDIT_LEVEL=critical  INSTALL=1 (run npm ci --ignore-scripts first)
# Repo-specific commands: scripts/local-ci.local.sh (sourced if present, may set SKIP_AUTO=1).
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
repo=$(basename "$PWD"); BASE=${BASE:-origin/main}; AUDIT_LEVEL=${AUDIT_LEVEL:-critical}
LOG=${LOCAL_CI_LOG:-/tmp/local-ci-$repo-$(date +%Y%m%d-%H%M%S).log}
exec > >(tee "$LOG") 2>&1
fail=0; results=()
step() { local name=$1; shift; echo; echo "=== $name: $*"; if "$@"; then results+=("PASS $name"); else results+=("FAIL $name"); fail=1; fi; }
has_script() { node -e "process.exit(require('./package.json').scripts?.['$1']?0:1)" 2>/dev/null; }
echo "local-ci $repo $(git rev-parse --short HEAD) $(git branch --show-current) $(date -Is)"
command -v gitleaks >/dev/null || { echo "gitleaks not installed"; exit 2; }
if git rev-parse -q --verify "$BASE" >/dev/null && [ "$(git rev-list --count "$BASE"..HEAD)" -gt 0 ]; then
  step secrets-diff gitleaks git --redact --no-banner --log-opts="$BASE..HEAD" .
fi
step secrets-history gitleaks git --redact --no-banner .
step secrets-uncommitted gitleaks git --pre-commit --redact --no-banner .
[ "${1:-}" = "--secrets" ] && { echo; echo "=== summary ($LOG)"; printf '%s\n' "${results[@]}"; exit $fail; }
SKIP_AUTO=0
[ -f scripts/local-ci.local.sh ] && . scripts/local-ci.local.sh
if [ "$SKIP_AUTO" != 1 ]; then
  if [ -f package.json ]; then
    [ "${INSTALL:-0}" = 1 ] && step npm-ci npm ci --ignore-scripts --no-audit --no-fund
    [ -f prisma/schema.prisma ] && grep -q '"prisma"' package.json && step prisma-generate npx --no-install prisma generate
    [ -f package-lock.json ] && step npm-audit-prod npm audit --omit=dev --audit-level="$AUDIT_LEVEL"
    for s in typecheck lint test build; do has_script $s && step "npm-$s" npm run -s $s; done
  fi
  if [ -f pyproject.toml ] || ls requirements*.txt >/dev/null 2>&1; then
    command -v pip-audit >/dev/null && [ -f requirements.txt ] && step pip-audit pip-audit -r requirements.txt
    [ -d tests ] && command -v pytest >/dev/null && step pytest pytest -q
  fi
  [ -f go.mod ] && step go-test go test ./...
fi
echo; echo "=== summary ($LOG)"; printf '%s\n' "${results[@]}"
exit $fail

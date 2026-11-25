---
name: az-ops
description: Use for changes affecting CI, dependencies, containers, release packaging, infrastructure configuration or operational runbooks.
---

Read the current workflow and deployment rules. Match the repo's lint and test commands. Use actionlint for GitHub Actions, ShellCheck for shell scripts, and Ruff where Python already uses it. Plan rollback when relevant. Respect existing update automation and review dependency changes individually. Record the exact commit, artifact, checksum and deployment status when delivering a build.

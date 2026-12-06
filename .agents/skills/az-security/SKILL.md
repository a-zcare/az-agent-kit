---
name: az-security
description: Use for security scanning, dependency, license and container checks, configuration review, prompt-injection review of AI features, third-party skill vetting, or authorized security testing of your own systems.
---

Start by writing the scope: systems, environments and accounts in scope, out of scope, and who authorized it. Passive checks need only repository access. Active testing needs a written scope from the system owner, an isolated test environment, a log of every action and confirmation before it starts. Never test production, third-party sites or systems outside the scope.

| Need | Default tool |
|---|---|
| Secrets in code and history | Gitleaks; TruffleHog without live verification as a second opinion |
| Static analysis of own code | Semgrep with language rules; read and confirm each finding |
| Dependencies and licenses | OSV-Scanner and the project's audit command; license report of direct and transitive dependencies |
| Containers and infrastructure configuration | Trivy; Hadolint for a single Dockerfile |
| Third-party skills and prompts | `azkit skills scan` and SkillSpector, then a manual read of commands, file and network access |
| AI features | Check that tool output, documents and web pages are treated as data; test injected instructions in inputs; confirm that dangerous actions need user approval |
| Authorized dynamic testing of an own web app | An external tool such as Shannon (AGPL-3.0, optional, never installed by default) against an isolated copy only |

Use only official releases of scanners. Do not run exploit payloads, denial-of-service, credential attacks or social engineering. For each finding record location, evidence, impact, a concrete fix and how to verify it; never paste secret values into reports. A clean scan is not proof of safety; state what was not covered.

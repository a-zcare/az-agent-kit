# A-Z Care engineering

Inspect the target repository, current branch, local instructions, dependencies and test entry points before changing code. Preserve data and supported workflows. Work in a branch and prepare a PR. Follow the repo's own conventions, permissions and release process.

Use one primary A-Z workflow per task. Follow up with QA or review when applicable. For overlapping sources, prefer the project's established tool and version. Treat upstream examples as references and load only the relevant parts. Use official docs matching the installed version. Ask before changing live systems or making irreversible changes.

Use the user's requested language and follow the target repository's language conventions. Report verified results and outstanding checks. Consult WORKFLOWS.md when choosing a workflow or integration for this repository.

For requests to remember or recall work notes, use az-memory. Save confirmed tasks and decisions only when requested or while session recording is explicitly enabled. Keep project notes scoped to their repository.

Use the scenario az-delivery for implementation and debugging. Read its shared instructions in skills/az-delivery/SKILL.md when working from the kit. Keep private project guidance and personal notes in the target project or outside version control.

The kit's engine is `python3 scripts/azkit.py` (routing, context budgets, export for other hosts, profiles, memory, handoff). Run `python3 -m unittest discover tests` and `python3 scripts/azkit.py skills validate` before a PR.

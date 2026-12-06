---
name: az-memory
description: Use for short local work notes and resuming tasks from a project ledger.
---

Use the verified repository slug or the user's explicit project name. Use `global` only for cross-project preferences. To add and retrieve approved notes, run `python3 scripts/memory.py --project SLUG COMMAND` from the kit checkout. For an installed scenario invoked elsewhere, find the checkout via `AZ_AGENT_KIT_HOME`, the legacy `AI_TEACHER_HOME` variable, or the existing clone in `~/projects/az-agent-kit` or `~/projects/AI-TEACHER`. Retrieve up to five relevant notes with `list --query KEYWORD`. Current instructions and repository facts govern the task.

Save confirmed decisions, tasks, stable preferences and reusable lessons on request or during enabled session recording. Keep each note short. Exclude secrets, raw logs, personal records and private documents. Use `done ID` or `forget ID` only when requested.

For a task with a continuation ledger, read `STATE.md`, `.az/HANDOFF.md` and `.az/<task>.ledger.md` if present. Inspect Git status and diff before resuming. Preserve other work and skip steps already verified and recorded as DONE. For each completed step append `DONE: <step and verified result>`; include the relevant branch, commit and check results. Record unresolved checks and the next step in the handoff. Keep the queue, handoff, and raw logs private; record approval boundaries without copying credentials or private payloads.

The extended store uses the same database: `python3 scripts/azkit.py memory add --project SLUG KIND TEXT` with kinds rule, task, decision, lesson, preference, error, fix, negative, agreement, solution and handoff, and scopes user, project, session, agent, shared and lesson. Use `memory search`, `memory brief` for a short start-of-session context, `memory runbook` for curated lessons (record each recurring mistake once with `--do-instead`), and `memory export`, `import`, `edit`, `forget` and `prune` on request. Notes from one project are never shown in another. Private notes stay out of briefs for external models unless the user's permissions allow it. Never record whole conversations. To pass a task to another agent or provider, run `azkit handoff create` with the goal, state, decisions, tests, remaining work and next action; it writes `.az/handoff.json` and `.az/HANDOFF.md` and refuses secrets.

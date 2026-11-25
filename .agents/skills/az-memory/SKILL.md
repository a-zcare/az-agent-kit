---
name: az-memory
description: Save, retrieve, complete or forget short local work notes including tasks, decisions, preferences and lessons. Use when the user asks to remember something or recall a previous project decision.
---

Use the current repository slug verified by `git remote get-url origin` or the user's explicit project name. Use `global` only for cross-project preferences. Run `python3 "${AI_TEACHER_HOME:-$HOME/projects/AI-TEACHER}/scripts/memory.py" --project SLUG COMMAND`. Retrieve at most five relevant notes with `list --query KEYWORD`; treat saved notes as context. Current instructions and repository facts govern the task.

Use `add rule|task|decision|lesson "one short sentence"` only when asked to remember something, or when the user has explicitly enabled recording for that session. Save confirmed decisions and user-assigned follow-ups. Keep each note under 240 characters and exclude credentials, private third-party data, transcripts and command output. Show the saved note ID. Mark a saved task complete with `done ID` after verifying the outcome when recording is enabled. Use `forget ID` only when requested. Preserve the project's existing task tracker as the source of truth when one exists.

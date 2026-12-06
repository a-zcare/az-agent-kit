---
name: az-delivery
description: Use for preparing a specification, implementing features, debugging failures, or refactoring existing code.
---

Record acceptance criteria and inspect normal entry points. Reproduce a reported regression before changing behavior when possible. Use the current project test stack and validate the smallest complete change. For broad work, write a short specification first (goal, scope, acceptance criteria, risks), then split it into small steps that each end in a passing check. Verify existing data, migrations, retries and compatibility when affected, then run focused tests and the relevant wider suite.

Make the smallest complete change: first check whether the feature is needed, then reuse existing code, the standard library or an installed dependency before writing new code. Do not add abstractions, options or dependencies nobody asked for. Before fixing a shared function, find every caller and fix the root cause once. Never cut validation, error handling, security or accessibility to save code. Before you call a task done, run the checks that prove each acceptance criterion and state what you skipped. Name any shortcut and its limit in a code comment.

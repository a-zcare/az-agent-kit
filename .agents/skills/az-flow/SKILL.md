---
name: az-flow
description: Carry a product change from idea or issue through delivery, acceptance and release readiness. Use when asked to take a feature end to end, coordinate existing AZ Agent Kit workflows, or resume a task across code, design and testing.
---

# Carry a product change through delivery

Start at the earliest missing result. Reuse the existing issue, brief, design, tests and PR. Read the target repository's instructions and use the tools already available. For a narrow fix, go straight to implementation and verification.

| Stage | Use when needed | Result to carry forward |
|---|---|---|
| Scope | az-product for the user problem and smallest useful slice, az-research for evidence | Goal, scope and observable acceptance criteria |
| Design | az-ui for user flows, az-architecture for boundaries, az-api for contracts | Decisions, expected states, interfaces and compatibility needs |
| Build | az-delivery, with az-data or az-ops for relevant changes | Focused diff, tests and migration or configuration changes |
| Accept | az-testing and az-review, plus the checks below that match the change | Evidence for each criterion, defects and outstanding checks |
| Release | az-release, with az-docs or az-observability when applicable | Release readiness, smoke checks, rollback and follow-up |

Use az-browser-qa and az-accessibility for changed user flows, az-performance when speed or resource usage matters, and az-eval for model behavior. Prefer the existing automation. Use browser interaction for cases that need a visual or manual check. Read sibling skill instructions only when applicable and available. Apply the required checks directly if the sibling instructions are unavailable.

Keep progress in the existing issue or PR when authorized, otherwise in the working summary. Record acceptance checks as criterion, evidence and status. Report skipped and blocked checks accurately. If a check fails, fix or record the blocker, rerun the relevant checks and update the result. For work requested through implementation, proceed past planning. Complete only the publishing or deployment steps the user authorized.

Before closing, compare the result with each acceptance criterion and list the evidence. Work that exists only in a plan or in documentation is not done. For a long task, record progress with az-memory so another agent or provider can continue from the handoff.

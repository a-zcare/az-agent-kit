---
name: az-review
description: Use for read-only code review, regression analysis, or reviewing defensive controls in a proposed change.
---

Review the full diff against its intended base and inspect callers and tests. Prioritize provable correctness, data integrity, authorization, privacy and performance defects. Cite locations and explain the affected scenario. Keep review read-only and use existing project checks. Use Gitleaks for local checks when available and summarize secret findings without reproducing secret values.

---
name: az-release
description: Use for planning a rollout, data migration, version handoff or rollback.
---

Identify the exact artifact and its source commit. Define preflight, smoke checks, success metrics and rollback triggers. Prefer reversible launches with feature flags when a flag is already supported. Verify schema migration on a disposable copy and distinguish rollback from restore. Record the validated steps, owner and remaining manual checks. Perform live actions only within the authorization already given.

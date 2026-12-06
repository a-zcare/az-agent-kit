---
name: az-testing
description: Use for choosing a test strategy or covering failures across unit, integration, contract and end-to-end tests.
---

Map critical behaviors and error paths to the cheapest test level that proves each one. Write a regression for a reproduced defect when feasible. Use representative fixtures and avoid duplicate coverage. Use Testcontainers only if an actual service is needed and existing fixtures cannot verify the behavior. Separate flaky, skipped and passing tests and report the actual commands and results.

For a bug, write a test that fails before the fix and passes after it. Do not count a mocked external service as proof of a real integration; label such tests and list the real check that is still needed.

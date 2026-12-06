---
name: az-eval
description: Use for evaluating prompts, model-assisted workflows, retrieval quality or structured AI outputs.
---

Define expected outcomes, baseline, and a small versioned fixture set covering common and failure cases. Use deterministic checks for schemas and contracts. For subjective quality, write a rubric with anchored examples and verify a sample manually. Log model version, inputs, costs, latency and limitations without logging secrets. Compare the same fixtures before and after and report per-case regressions alongside aggregate results.

From the kit checkout, `python3 scripts/azkit.py skills evaluate SUITE --provider P --model M --repeats 3 --max-calls N` compares a model without the skill and with it. Results from the mock provider test the pipeline only. Do not call a model or skill better from a single run; repeat and report variance. Set a spending cap before running paid models. Promptfoo is an optional external runner for larger suites.

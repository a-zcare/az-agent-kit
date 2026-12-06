"""Skill evaluator: compare a model without a skill, with the current skill and with alternatives.

Suites live in evaluations/suites/*.yaml. Each case has a prompt and automatic
checks. Conditions:

* baseline           - only the required safety rules
* skill              - the suite's skill
* skill:<id>         - another skill (for example a candidate replacement)
* combo:<id>+<id>    - several skills together

The ``mock`` provider returns scripted answers. It tests the pipeline only and
its results are labelled as such. Paid providers need an explicit call budget.
A verdict needs at least 3 repeats and 3 cases; otherwise it is "inconclusive".
"""
from __future__ import annotations

import datetime as dt
import json
import re
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from azkit import context, providers
from azkit.registry import Registry
from azkit.util import ROOT, KitError, estimate_tokens, load_yaml, write_json

SUITES = ROOT / "evaluations" / "suites"
RESULTS = ROOT / "evaluations" / "results"
CHECK_TYPES = ("contains", "contains_any", "contains_all", "not_contains", "regex", "not_regex", "max_words", "min_words", "json_keys")
MIN_REPEATS = 3
MIN_CASES = 3


def load_suite(name_or_path: str) -> dict:
    path = Path(name_or_path)
    if not path.is_file():
        path = SUITES / f"{name_or_path}.yaml"
    if not path.is_file():
        raise KitError(f"suite not found: {name_or_path}")
    suite = load_yaml(path) or {}
    problems = validate_suite(suite)
    if problems:
        raise KitError(f"{path}: " + "; ".join(problems))
    suite["_path"] = str(path)
    return suite


def validate_suite(suite: dict) -> list[str]:
    problems = []
    for key in ("id", "skill", "cases"):
        if not suite.get(key):
            problems.append(f"'{key}' is required")
    for case in suite.get("cases") or []:
        if not case.get("id") or not case.get("prompt"):
            problems.append("every case needs an id and a prompt")
        for check in case.get("checks") or []:
            if check.get("type") not in CHECK_TYPES:
                problems.append(f"{case.get('id')}: unknown check type {check.get('type')!r}")
        if not case.get("checks"):
            problems.append(f"{case.get('id')}: at least one check is required")
    return problems


def grade(text: str, check: dict) -> bool:
    kind = check["type"]
    low = text.casefold()
    values = [str(v).casefold() for v in (check.get("values") or [check.get("value", "")])]
    if kind == "contains":
        return values[0] in low
    if kind == "contains_any":
        return any(v in low for v in values)
    if kind == "contains_all":
        return all(v in low for v in values)
    if kind == "not_contains":
        return not any(v in low for v in values)
    if kind == "regex":
        return re.search(str(check["value"]), text, re.I | re.M) is not None
    if kind == "not_regex":
        return re.search(str(check["value"]), text, re.I | re.M) is None
    if kind == "max_words":
        return len(text.split()) <= int(check["value"])
    if kind == "min_words":
        return len(text.split()) >= int(check["value"])
    if kind == "json_keys":
        match = re.search(r"\{.*\}", text, re.S)
        try:
            data = json.loads(match.group(0)) if match else None
        except json.JSONDecodeError:
            return False
        return isinstance(data, dict) and all(k in data for k in check.get("values") or [])
    raise KitError(f"unknown check {kind}")


@dataclass
class Run:
    condition: str
    case: str
    repeat: int
    passed: int
    total: int
    input_tokens: int
    output_tokens: int
    seconds: float
    failed_checks: list[str] = field(default_factory=list)


def system_prompt(registry: Registry, condition: str, suite: dict, level: str) -> str:
    if condition == "baseline":
        ids: list[str] = []
    elif condition == "skill":
        ids = [suite["skill"]]
    elif condition.startswith("skill:"):
        ids = [condition.split(":", 1)[1]]
    elif condition.startswith("combo:"):
        ids = condition.split(":", 1)[1].split("+")
    else:
        raise KitError(f"unknown condition {condition!r}")
    bundle = context.build(registry, ids, level=level, budget=100_000)
    return bundle.text()


def mock_reply(suite: dict, case: dict, condition: str) -> str:
    replies = case.get("mock") or {}
    key = "skill" if condition != "baseline" else "baseline"
    return str(replies.get(condition) or replies.get(key) or "Mock answer without content.")


def run_suite(registry: Registry, suite: dict, *, provider: str, model: str, conditions: list[str] | None = None,
              repeats: int = 1, max_calls: int | None = None, level: str = "standard", max_tokens: int = 700,
              allow_paid: bool = False, chat: Callable | None = None) -> dict:
    conditions = conditions or suite.get("conditions") or ["baseline", "skill"]
    cases = suite["cases"]
    planned = len(conditions) * len(cases) * repeats
    is_mock = provider == "mock"
    if not is_mock:
        info = providers.provider(provider)
        if info.get("kind") != "local" and not allow_paid:
            raise KitError(f"{provider} may charge per call; pass --allow-paid and --max-calls to set a budget")
        if max_calls is None:
            raise KitError("set --max-calls to cap the number of model calls")
    if max_calls is not None and planned > max_calls:
        raise KitError(f"the run needs {planned} calls, over the budget of {max_calls}")
    runs: list[Run] = []
    prompts = {c: system_prompt(registry, c, suite, level) for c in conditions}
    for condition in conditions:
        for case in cases:
            for repeat in range(repeats):
                started = time.monotonic()
                messages = [{"role": "system", "content": prompts[condition]}, {"role": "user", "content": case["prompt"]}]
                if is_mock:
                    reply = {"text": mock_reply(suite, case, condition), "input_tokens": estimate_tokens(prompts[condition] + case["prompt"]),
                             "output_tokens": 0}
                else:
                    reply = (chat or providers.chat)(provider, model, messages, max_tokens=max_tokens)
                    reply["output_tokens"] = reply.get("output_tokens") or estimate_tokens(reply["text"])
                elapsed = time.monotonic() - started
                failed = [f"{c['type']}:{c.get('value', c.get('values'))}" for c in case["checks"] if not grade(reply["text"], c)]
                runs.append(Run(condition, case["id"], repeat, len(case["checks"]) - len(failed), len(case["checks"]),
                                int(reply.get("input_tokens") or 0), int(reply.get("output_tokens") or 0), round(elapsed, 2), failed))
    return summarise(suite, provider, model, conditions, runs, repeats, level, is_mock)


def summarise(suite: dict, provider: str, model: str, conditions: list[str], runs: list[Run], repeats: int, level: str,
              is_mock: bool) -> dict:
    per_condition = {}
    for condition in conditions:
        mine = [r for r in runs if r.condition == condition]
        case_pass = [r.passed == r.total for r in mine]
        per_condition[condition] = {
            "check_pass_rate": round(sum(r.passed for r in mine) / max(1, sum(r.total for r in mine)), 3),
            "case_pass_rate": round(sum(case_pass) / max(1, len(case_pass)), 3),
            "input_tokens": sum(r.input_tokens for r in mine),
            "output_tokens": sum(r.output_tokens for r in mine),
            "median_seconds": round(statistics.median([r.seconds for r in mine]), 2) if mine else 0,
            "failures": sorted({f"{r.case}: {f}" for r in mine for f in r.failed_checks}),
        }
    verdict = "inconclusive"
    reason = f"needs at least {MIN_REPEATS} repeats and {MIN_CASES} cases"
    n_cases = len(suite["cases"])
    if is_mock:
        reason = "mock provider: tests the evaluation pipeline, not model quality"
    elif repeats >= MIN_REPEATS and n_cases >= MIN_CASES and "baseline" in per_condition and "skill" in per_condition:
        delta = per_condition["skill"]["check_pass_rate"] - per_condition["baseline"]["check_pass_rate"]
        noise = 1 / max(1, n_cases)  # one case flipping is within noise
        if delta > noise:
            verdict, reason = "skill-better", f"check pass rate +{delta:.2f} over baseline"
        elif delta < -noise:
            verdict, reason = "skill-worse", f"check pass rate {delta:.2f} versus baseline"
        else:
            verdict, reason = "no-clear-difference", f"difference {delta:+.2f} is within noise"
    return {"suite": suite["id"], "skill": suite["skill"], "provider": provider, "model": model, "mock": is_mock,
            "level": level, "repeats": repeats, "cases": n_cases,
            "date": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
            "conditions": per_condition, "verdict": verdict, "reason": reason,
            "runs": [r.__dict__ for r in runs]}


def save(result: dict, folder: Path = RESULTS) -> Path:
    stamp = result["date"][:10]
    safe_model = re.sub(r"[^A-Za-z0-9._-]+", "_", result["model"])
    path = folder / f"{result['suite']}-{result['provider']}-{safe_model}-{stamp}.json"
    write_json(path, result)
    return path

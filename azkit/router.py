"""Skill router: pick one primary skill for a request and add follow-ups only when needed.

The router scores reviewed skills against the request, the detected project
stack, the active profiles and the model's capabilities. It returns a short
explanation for every decision, including skills it excluded.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from azkit.registry import Registry, Skill
from azkit.schema import AUTO_STATUSES, RISKS
from azkit.util import words

# Files that reveal a project's stack. Only names are checked; contents are not executed.
STACK_MARKERS = {
    "web": ("package.json", "vite.config.ts", "vite.config.js", "next.config.js", "manifest.json", "tsconfig.json"),
    "python": ("pyproject.toml", "requirements.txt", "setup.py", "uv.lock", "Pipfile"),
    "dotnet": ("*.csproj", "*.sln", "*.fsproj", "Directory.Build.props", "global.json"),
    "android": ("build.gradle", "build.gradle.kts", "settings.gradle.kts", "AndroidManifest.xml"),
    "apple": ("Package.swift", "*.xcodeproj", "Podfile"),
    "crossplatform": ("pubspec.yaml", "app.json", "*.MAUI.csproj"),
    "systems": ("go.mod", "Cargo.toml", "pom.xml", "composer.json", "CMakeLists.txt", "Makefile"),
}
RISK_ORDER = {name: index for index, name in enumerate(RISKS)}


@dataclass
class Choice:
    skill: Skill
    score: float
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"id": self.skill.id, "score": round(self.score, 2), "reasons": self.reasons}


@dataclass
class Route:
    primary: Choice | None
    additional: list[Choice]
    excluded: list[tuple[str, str]]
    candidates: list[Choice]
    stacks: list[str]

    def ids(self) -> list[str]:
        return ([self.primary.skill.id] if self.primary else []) + [c.skill.id for c in self.additional]

    def as_dict(self) -> dict:
        return {
            "primary": self.primary.as_dict() if self.primary else None,
            "additional": [c.as_dict() for c in self.additional],
            "excluded": [{"id": sid, "reason": why} for sid, why in self.excluded],
            "candidates": [c.as_dict() for c in self.candidates[:5]],
            "stacks": self.stacks,
        }


def detect_stacks(project: Path | None) -> list[str]:
    if not project or not project.is_dir():
        return []
    found = []
    names = {p.name for p in project.iterdir()}
    for stack, markers in STACK_MARKERS.items():
        for marker in markers:
            if ("*" in marker and any(project.glob(marker))) or marker in names:
                found.append(stack)
                break
    return found


def _phrase_hits(text: str, tokens: list[str], phrase: str) -> bool:
    phrase = phrase.casefold().strip()
    if not phrase:
        return False
    if " " in phrase or not phrase.isalnum():
        return phrase in text
    # Single words match whole tokens or as a stem prefix of at least 4 letters
    # (handles inflected languages, e.g. "исправь" for "исправ").
    return any(tok == phrase or (len(phrase) >= 4 and tok.startswith(phrase)) for tok in tokens)


def route(registry: Registry, request: str, *, project: Path | None = None, stacks: list[str] | None = None,
          required: list[str] | None = None, excluded: list[str] | None = None, preferred: list[str] | None = None,
          capabilities: set[str] | None = None, max_risk: str = "high", max_skills: int = 3,
          allow_statuses: tuple[str, ...] = AUTO_STATUSES, category: str | None = None) -> Route:
    """Choose skills for a request. ``required`` skills are always included (if allowed by policy)."""
    required = list(dict.fromkeys(required or []))
    excluded_set = set(excluded or [])
    preferred_set = set(preferred or [])
    stack_list = list(dict.fromkeys((stacks or []) + detect_stacks(project)))
    text = " ".join(request.casefold().split())
    tokens = words(request)
    out_excluded: list[tuple[str, str]] = []
    choices: list[Choice] = []

    for skill in registry.all():
        sid = skill.id
        if sid in excluded_set:
            out_excluded.append((sid, "excluded by request or profile"))
            continue
        explicit = sid in required
        if skill.status in ("blocked", "deprecated"):
            out_excluded.append((sid, f"status is {skill.status}"))
            continue
        if not explicit and skill.status not in allow_statuses:
            if skill.status != "verified":
                out_excluded.append((sid, f"status {skill.status} needs an explicit request"))
            continue
        if RISK_ORDER.get(skill.risk, 2) > RISK_ORDER.get(max_risk, 2):
            out_excluded.append((sid, f"risk {skill.risk} is above the allowed {max_risk}"))
            continue
        needs = set(skill.manifest.get("required_capabilities") or []) - {"text"}
        if capabilities is not None and not needs <= capabilities:
            out_excluded.append((sid, "model or host lacks " + ", ".join(sorted(needs - capabilities))))
            continue
        if category and skill.category != category and not explicit:
            continue
        reasons: list[str] = []
        score = 0.0
        trig = skill.manifest.get("triggers") or {}
        for phrase in trig.get("keywords") or []:
            if _phrase_hits(text, tokens, phrase):
                score += 3 if " " in phrase else 2
                reasons.append(f"request mentions '{phrase}'")
        for tag in skill.tags:
            if _phrase_hits(text, tokens, tag.replace("-", " ")):
                score += 1
                reasons.append(f"tag '{tag}'")
        if re.search(rf"(^|[\s$/]){re.escape(sid)}\b", text):
            score += 20
            reasons.append("named in the request")
        stack_hit = set(trig.get("stacks") or []) & set(stack_list)
        if stack_hit and score > 0:
            score += 2
            reasons.append("project stack " + ", ".join(sorted(stack_hit)))
        elif stack_hit:
            score += 0.5
        if sid in preferred_set and score > 0:
            score += 1.5
            reasons.append("preferred by profile")
        if explicit:
            score += 100
            reasons.insert(0, "required")
        if score <= 0:
            continue
        score += skill.priority / 100.0  # tie-breaker only
        choices.append(Choice(skill, score, reasons))

    choices.sort(key=lambda c: (-c.score, c.skill.id))
    if not choices:
        fallback = registry.skills.get("az-router")
        if fallback and fallback.id not in excluded_set and fallback.status in allow_statuses:
            choice = Choice(fallback, 0.0, ["no specific match; the router skill clarifies the task"])
            return Route(choice, [], out_excluded, [choice], stack_list)
        return Route(None, [], out_excluded, [], stack_list)

    primary = choices[0]
    chosen = {primary.skill.id}
    additional: list[Choice] = []
    for choice in choices[1:]:
        if len(chosen) >= max_skills:
            break
        sid = choice.skill.id
        if sid in required:
            additional.append(choice)
            chosen.add(sid)
            continue
        # Add a second skill only when it is a declared follow-up of the primary or
        # matches strongly in a different category; never two skills that do the same job.
        follow = sid in (primary.skill.manifest.get("followups") or [])
        overlap = set(choice.skill.manifest.get("provides") or []) & set(primary.skill.manifest.get("provides") or [])
        conflict = sid in (primary.skill.manifest.get("conflicts") or []) or primary.skill.id in (
            choice.skill.manifest.get("conflicts") or [])
        if overlap or conflict:
            out_excluded.append((sid, f"overlaps with {primary.skill.id}"))
            continue
        strong = choice.score >= max(4.0, primary.score * 0.6) and choice.skill.category != primary.skill.category
        # A named language or platform adds its platform skill to a general workflow.
        platform = (choice.skill.category == "platforms" and primary.skill.category != "platforms"
                    and choice.score >= 2.5 and not any(c.skill.category == "platforms" for c in additional))
        if (follow and choice.score >= 2) or strong or platform:
            choice.reasons.append("follow-up of the primary skill" if follow else
                                  "platform named in the request" if platform else "separate concern in the request")
            additional.append(choice)
            chosen.add(sid)
    return Route(primary, additional, out_excluded, choices, stack_list)

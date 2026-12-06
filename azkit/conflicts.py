"""Conflict detection between selected skills, with an explicit precedence order.

Precedence (highest first). A lower layer can never relax a higher one:

1. Safety rules of the kit (never removed or overridden).
2. Permissions the user granted (permissions.yaml).
3. The user's explicit instructions for the task.
4. The project profile.
5. The agent host's own rules.
6. Kit skills (verified).
7. Third-party or local skills.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from azkit.dependencies import resolve
from azkit.registry import Registry, Skill

PRECEDENCE = ["safety", "permissions", "user", "project", "host", "kit-skill", "third-party-skill"]
_NEVER = re.compile(r"\b(?:never|do not|don't|must not)\s+([a-z][a-z -]{3,40}?)(?:[.,;:]|$)", re.I | re.M)
_ALWAYS = re.compile(r"\b(?:always|must)\s+([a-z][a-z -]{3,40}?)(?:[.,;:]|$)", re.I | re.M)


@dataclass
class Conflict:
    kind: str
    skills: tuple[str, ...]
    detail: str
    resolution: str

    def as_dict(self) -> dict:
        return {"kind": self.kind, "skills": list(self.skills), "detail": self.detail, "resolution": self.resolution}


def _layer(skill: Skill) -> str:
    return "kit-skill" if skill.origin == "kit" else "third-party-skill"


def check(registry: Registry, selected: list[str], *, granted: set[str] | None = None, host: str | None = None) -> list[Conflict]:
    skills = [registry.get(sid) for sid in dict.fromkeys(selected)]
    found: list[Conflict] = []
    for index, first in enumerate(skills):
        for second in skills[index + 1:]:
            pair = (first.id, second.id)
            if second.id in (first.manifest.get("conflicts") or []) or first.id in (second.manifest.get("conflicts") or []):
                found.append(Conflict("declared", pair, "the manifests declare these skills incompatible",
                                      f"keep one; prefer {_preferred(first, second).id}"))
            shared = set(first.manifest.get("provides") or []) & set(second.manifest.get("provides") or [])
            if shared:
                found.append(Conflict("duplicate", pair, "both provide " + ", ".join(sorted(shared)),
                                      f"keep {_preferred(first, second).id} (higher precedence or priority)"))
            contradiction = _contradiction(first.body, second.body)
            if contradiction:
                found.append(Conflict("instructions", pair, contradiction,
                                      f"{_preferred(first, second).id} wins; review the other skill"))
    if granted is not None:
        for skill in skills:
            missing = set(skill.permissions) - granted
            if missing:
                found.append(Conflict("permissions", (skill.id,), "needs " + ", ".join(sorted(missing)),
                                      "not granted; the skill runs without these actions or is skipped"))
    if host:
        for skill in skills:
            hosts = skill.manifest.get("hosts") or []
            if hosts and host not in hosts and "generic" not in hosts:
                found.append(Conflict("format", (skill.id,), f"not declared for host {host}",
                                      "export the portable instructions instead"))
    resolution = resolve(registry, [s.id for s in skills])
    for problem in resolution.problems:
        found.append(Conflict("version", tuple(s.id for s in skills), problem, "pin a compatible version"))
    return found


def _preferred(first: Skill, second: Skill) -> Skill:
    rank = {name: i for i, name in enumerate(PRECEDENCE)}
    key = lambda s: (rank[_layer(s)], s.status != "verified", -s.priority, s.id)  # noqa: E731
    return min((first, second), key=key)


def _contradiction(first: str, second: str) -> str | None:
    def phrases(pattern: re.Pattern, text: str) -> set[str]:
        return {" ".join(m.group(1).casefold().split()) for m in pattern.finditer(text)}

    for never in phrases(_NEVER, first) & phrases(_ALWAYS, second):
        return f"one skill says never '{never}', the other says always '{never}'"
    for never in phrases(_NEVER, second) & phrases(_ALWAYS, first):
        return f"one skill says always '{never}', the other says never '{never}'"
    return None

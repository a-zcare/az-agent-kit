"""Skill registry: reads SKILL.md + manifest.yaml from the kit and the local catalog."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from azkit import schema
from azkit.util import ROOT, KitError, data_dir, estimate_tokens, load_yaml, split_frontmatter, words


@dataclass
class Skill:
    id: str
    path: Path  # folder
    origin: str  # "kit" or "local"
    description: str
    body: str
    manifest: dict = field(default_factory=dict)

    @property
    def version(self) -> str:
        return str(self.manifest.get("version", "0.0.0"))

    @property
    def category(self) -> str:
        return self.manifest.get("category", "development")

    @property
    def status(self) -> str:
        return self.manifest.get("status", "unreviewed")

    @property
    def risk(self) -> str:
        return self.manifest.get("risk", "medium")

    @property
    def tags(self) -> list[str]:
        return list(self.manifest.get("tags") or [])

    @property
    def permissions(self) -> list[str]:
        return list(self.manifest.get("permissions") or [])

    @property
    def priority(self) -> int:
        return int(self.manifest.get("priority", 50))

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.body)

    def required(self) -> list[str]:
        return [d for d in (self.manifest.get("dependencies") or {}).get("required") or [] if isinstance(d, str)]

    def optional(self) -> list[str]:
        return [d for d in (self.manifest.get("dependencies") or {}).get("optional") or [] if isinstance(d, str)]

    def external(self) -> list[dict]:
        deps = self.manifest.get("dependencies") or {}
        return [d for group in ("required", "optional") for d in deps.get(group) or [] if isinstance(d, dict)]

    def compact_text(self) -> str:
        return self.manifest.get("compact") or first_paragraph(self.body)

    def keywords(self) -> set[str]:
        trig = self.manifest.get("triggers") or {}
        found = set(words(" ".join(trig.get("keywords") or [])))
        found.update(t.casefold() for t in self.tags)
        return found

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.manifest.get("name", self.id), "version": self.version,
            "category": self.category, "status": self.status, "risk": self.risk, "origin": self.origin,
            "tags": self.tags, "description": self.description, "tokens": self.tokens,
            "license": (self.manifest.get("source") or {}).get("license"),
        }


def first_paragraph(text: str) -> str:
    for block in text.strip().split("\n\n"):
        if block.strip() and not block.lstrip().startswith("#"):
            return block.strip()
    return text.strip()[:600]


def read_skill(folder: Path, origin: str = "kit") -> Skill:
    skill_md = folder / "SKILL.md"
    if not skill_md.is_file() or skill_md.is_symlink():
        raise KitError(f"{folder}: SKILL.md is missing or is a link")
    front, body = split_frontmatter(skill_md.read_text(encoding="utf-8"))
    name = front.get("name")
    if name != folder.name:
        raise KitError(f"{skill_md}: name {name!r} must match the folder")
    manifest_path = folder / "manifest.yaml"
    manifest = load_yaml(manifest_path) if manifest_path.is_file() else {}
    if not isinstance(manifest, dict):
        raise KitError(f"{manifest_path}: must be a mapping")
    return Skill(id=name, path=folder, origin=origin, description=str(front.get("description", "")),
                 body=body.strip() + "\n", manifest=manifest or {})


def catalog_roots(include_local: bool = True) -> list[tuple[Path, str]]:
    roots = [(ROOT / "skills", "kit")]
    if include_local:
        roots.append((data_dir() / "catalog", "local"))
    return roots


class Registry:
    def __init__(self, skills: Iterable[Skill]):
        self.skills: dict[str, Skill] = {}
        for skill in skills:
            # The kit's own copy wins over a local catalog entry with the same id.
            self.skills.setdefault(skill.id, skill)

    @classmethod
    def load(cls, roots: list[tuple[Path, str]] | None = None, include_local: bool = True) -> "Registry":
        found = []
        for root, origin in roots or catalog_roots(include_local):
            if not root.is_dir():
                continue
            for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
                found.append(read_skill(folder, origin))
        return cls(found)

    def __contains__(self, sid: str) -> bool:
        return sid in self.skills

    def get(self, sid: str) -> Skill:
        try:
            return self.skills[sid]
        except KeyError:
            raise KitError(f"unknown skill: {sid}") from None

    def all(self) -> list[Skill]:
        return list(self.skills.values())

    def by_category(self) -> dict[str, list[Skill]]:
        result: dict[str, list[Skill]] = {}
        for skill in self.all():
            result.setdefault(skill.category, []).append(skill)
        return result

    def search(self, query: str, category: str | None = None) -> list[tuple[int, Skill]]:
        terms = [t for t in words(query) if len(t) > 1]
        scored = []
        for skill in self.all():
            if category and skill.category != category:
                continue
            hay = " ".join([skill.id, skill.description, " ".join(skill.tags), " ".join(skill.keywords())]).casefold()
            body = skill.body.casefold()
            score = sum(5 * hay.count(t) + body.count(t) for t in terms) if terms else 1
            if score:
                scored.append((score, skill))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        return scored

    def validate(self) -> dict[str, list[str]]:
        problems: dict[str, list[str]] = {}
        for skill in self.all():
            issues = schema.validate_manifest(skill.manifest, skill.path.name) if skill.manifest else ["manifest.yaml is missing"]
            budget = skill.manifest.get("token_budget")
            if isinstance(budget, int) and skill.tokens > budget:
                issues.append(f"instructions use about {skill.tokens} tokens, over the declared budget {budget}")
            for dep in skill.required() + skill.optional():
                target = schema.parse_constraint(dep)[0]
                if target not in self.skills:
                    issues.append(f"dependency {target!r} is not in the catalog")
            for other in skill.manifest.get("conflicts") or []:
                if other not in self.skills:
                    issues.append(f"conflict target {other!r} is not in the catalog")
            for follow in skill.manifest.get("followups") or []:
                if follow not in self.skills:
                    issues.append(f"follow-up {follow!r} is not in the catalog")
            if issues:
                problems[skill.id] = issues
        return problems

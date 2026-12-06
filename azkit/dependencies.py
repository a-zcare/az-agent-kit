"""Dependency resolution for skills, plus reporting of external requirements.

Skill-to-skill dependencies are text and are resolved transitively. External
requirements (scripts, apps, MCP servers, system packages, models, APIs) are
reported but never installed automatically.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from azkit.registry import Registry
from azkit.schema import parse_constraint, satisfies
from azkit.util import KitError


@dataclass
class Resolution:
    order: list[str]  # install order, dependencies first
    optional: list[str] = field(default_factory=list)
    external: list[dict] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"order": self.order, "optional": self.optional, "external": self.external, "problems": self.problems}


def find_cycles(registry: Registry) -> list[list[str]]:
    graph = {s.id: [parse_constraint(d)[0] for d in s.required()] for s in registry.all()}
    cycles: list[list[str]] = []
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycles.append(stack[stack.index(nxt):] + [nxt])
            elif state.get(nxt) is None and nxt in graph:
                visit(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if node not in state:
            visit(node)
    return cycles


def resolve(registry: Registry, wanted: list[str], include_optional: bool = False) -> Resolution:
    order: list[str] = []
    optional: list[str] = []
    external: list[dict] = []
    problems: list[str] = []
    visiting: set[str] = set()

    def add(sid: str, op: str | None = None, version: str | None = None, path: tuple[str, ...] = ()) -> None:
        if sid not in registry:
            problems.append(f"{' -> '.join(path + (sid,))}: not in the catalog")
            return
        skill = registry.get(sid)
        if not satisfies(skill.version, op, version):
            problems.append(f"{' -> '.join(path)} needs {sid} {op}{version}, catalog has {skill.version}")
        if sid in order:
            return
        if sid in visiting:
            raise KitError("dependency cycle: " + " -> ".join(path + (sid,)))
        visiting.add(sid)
        for dep in skill.required():
            target, dop, dver = parse_constraint(dep)
            add(target, dop, dver, path + (sid,))
        for dep in skill.optional():
            target = parse_constraint(dep)[0]
            if include_optional:
                add(target, None, None, path + (sid,))
            elif target not in wanted and target not in optional:
                optional.append(target)
        for ext in skill.external():
            entry = {**ext, "for": sid}
            if entry not in external:
                external.append(entry)
        visiting.discard(sid)
        order.append(sid)

    for item in wanted:
        target, op, version = parse_constraint(item)
        add(target, op, version)
    optional = [o for o in optional if o not in order]
    return Resolution(order, optional, external, problems)


def dependents(registry: Registry, sid: str) -> list[str]:
    """Skills that require ``sid`` (used before removal)."""
    return sorted(s.id for s in registry.all() if any(parse_constraint(d)[0] == sid for d in s.required()))

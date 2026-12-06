"""Specialised agent roles (agents/<group>/<id>.yaml).

A role describes expertise, inputs, output format and quality criteria and
points to the skills it uses. A role never grants permissions: its tools must
be a subset of what its skills declare, and the user's permissions still apply.
"""
from __future__ import annotations

from pathlib import Path

from azkit.registry import Registry
from azkit.schema import ID, PERMISSIONS, RISKS
from azkit.util import ROOT, KitError, load_yaml

AGENTS = ROOT / "agents"
GROUPS = ("engineering", "product", "design", "business", "research", "operations", "security")
REQUIRED = ("id", "name", "group", "purpose", "competencies", "tools", "skills", "limits", "inputs", "output",
            "quality", "models", "risk")


def load(folder: Path = AGENTS) -> dict[str, dict]:
    roles: dict[str, dict] = {}
    if not folder.is_dir():
        return roles
    for path in sorted(folder.glob("*/*.yaml")):
        data = load_yaml(path) or {}
        if not isinstance(data, dict) or "id" not in data:
            raise KitError(f"{path}: role needs an id")
        data["_path"] = str(path)
        roles[data["id"]] = data
    return roles


def validate(registry: Registry, folder: Path = AGENTS) -> dict[str, list[str]]:
    problems: dict[str, list[str]] = {}
    for rid, role in load(folder).items():
        issues = [f"'{key}' is required" for key in REQUIRED if not role.get(key)]
        if not ID.match(rid):
            issues.append("id must be lowercase with hyphens")
        if role.get("group") not in GROUPS:
            issues.append(f"group must be one of {', '.join(GROUPS)}")
        if Path(role["_path"]).parent.name != role.get("group"):
            issues.append("file must be in the folder of its group")
        if role.get("risk") not in RISKS:
            issues.append("unknown risk level")
        allowed: set[str] = set()
        for sid in role.get("skills") or []:
            if sid not in registry:
                issues.append(f"unknown skill {sid!r}")
            else:
                allowed.update(registry.get(sid).permissions)
        for tool in role.get("tools") or []:
            if tool not in PERMISSIONS:
                issues.append(f"unknown tool permission {tool!r}")
            elif tool not in allowed:
                issues.append(f"tool {tool!r} is not declared by any of the role's skills (roles cannot add permissions)")
        if issues:
            problems[rid] = issues
    return problems


def render(role: dict, registry: Registry, compact: bool = False) -> str:
    """Instructions for one role. The skills themselves are added by the context builder."""
    lines = [f"## Role: {role['name']}", "", role["purpose"].strip(), ""]
    lines.append("Competencies: " + "; ".join(role["competencies"]) + ".")
    if not compact:
        lines.append("Inputs you need: " + "; ".join(role["inputs"]) + ".")
        lines.append("Deliver: " + role["output"].strip())
        lines.append("Quality bar: " + "; ".join(role["quality"]) + ".")
    lines.append("Limits: " + "; ".join(role["limits"]) + ".")
    lines.append("Allowed actions: " + ", ".join(role["tools"]) + " (only if the user granted them).")
    return "\n".join(lines) + "\n"

"""Canonical skill manifest (manifest.yaml) and its validation.

SKILL.md stays a plain Agent Skills file (name + description front matter and
the instructions). Everything else that tools need lives in manifest.yaml next
to it, so hosts that only understand SKILL.md keep working unchanged.
"""
from __future__ import annotations

import re
from typing import Any

CATEGORIES = {
    "development": "Requirements, planning, architecture, implementation, debugging, testing, review, Git, CI/CD and docs-as-code",
    "platforms": "Language and platform workflows (web, Python, .NET, Android, Apple, cross-platform, systems)",
    "memory": "Working memory, lessons learned and task handoff",
    "design": "UI, UX, design systems, accessibility and visual review",
    "business": "Market, discovery, product, pricing, growth, marketing and metrics",
    "agents": "Agent roles, orchestration and skill authoring",
    "security": "Security review, scanning and authorized testing",
    "writing": "Natural, professional and technical writing, translation and documentation",
    "ai-data": "Prompting, model selection, evaluation, RAG, data and machine learning",
    "operations": "Releases, infrastructure, observability and performance",
}
STATUSES = ("verified", "restricted", "experimental", "unreviewed", "blocked", "deprecated")
AUTO_STATUSES = ("verified",)  # the only status the router may select without an explicit request
RISKS = ("low", "medium", "high")
PERMISSIONS = {
    "read-repo": "read files in the working project",
    "write-repo": "edit files in the working project",
    "shell": "run local commands",
    "network": "make network requests",
    "browser": "drive a browser",
    "external-accounts": "act on external accounts (publishing, email, cloud)",
    "active-testing": "send attack traffic to an in-scope test target",
}
FORBIDDEN_PERMISSIONS = ("secrets", "credentials", "sudo", "root")
CAPABILITIES = ("text", "tool-calling", "file-access", "shell", "browser", "vision", "structured-output", "long-context", "embeddings")
DEPENDENCY_KINDS = ("skill", "script", "app", "mcp", "system", "model", "api")
HOSTS = ("codex", "claude-code", "gemini-cli", "aider", "continue", "chatgpt", "claude-web", "grok-web", "gemini-web",
         "ollama", "lmstudio", "llamacpp", "openai-compatible", "az-ai-center", "azella", "generic")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VERSION = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
CONSTRAINT = re.compile(r"^(?P<id>[a-z0-9]+(?:-[a-z0-9]+)*)\s*(?:(?P<op>>=|<=|==|<|>|\^|~)\s*(?P<ver>\d+(?:\.\d+){0,2}))?$")
REQUIRED = ("id", "name", "version", "category", "tags", "instructions", "permissions", "risk", "status",
            "source", "token_budget")


def parse_version(text: str) -> tuple[int, int, int]:
    parts = [int(p) for p in re.split(r"[-+]", str(text))[0].split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])  # type: ignore[return-value]


def satisfies(version: str, op: str | None, wanted: str | None) -> bool:
    if not op:
        return True
    have, want = parse_version(version), parse_version(wanted or "0")
    if op == ">=":
        return have >= want
    if op == "<=":
        return have <= want
    if op == ">":
        return have > want
    if op == "<":
        return have < want
    if op == "==":
        return have == want
    if op == "^":  # same major, at least wanted
        return have[0] == want[0] and have >= want
    if op == "~":  # same major.minor, at least wanted
        return have[:2] == want[:2] and have >= want
    return False


def parse_constraint(text: str) -> tuple[str, str | None, str | None]:
    match = CONSTRAINT.match(str(text).strip())
    if not match:
        raise ValueError(f"invalid dependency constraint: {text!r}")
    return match["id"], match["op"], match["ver"]


def validate_manifest(data: Any, folder_name: str | None = None) -> list[str]:
    """Return a list of problems; an empty list means the manifest is valid."""
    if not isinstance(data, dict):
        return ["manifest must be a mapping"]
    problems = [f"'{key}' is required" for key in REQUIRED if key not in data]
    sid = data.get("id")
    if sid is not None and not (isinstance(sid, str) and ID.match(sid) and len(sid) <= 64):
        problems.append("'id' must be lowercase letters, digits and single hyphens (max 64)")
    if folder_name and sid and sid != folder_name:
        problems.append("'id' must match the folder name")
    if "version" in data and not VERSION.match(str(data["version"])):
        problems.append("'version' must be semantic (MAJOR.MINOR.PATCH)")
    if "category" in data and data["category"] not in CATEGORIES:
        problems.append(f"unknown category {data['category']!r}")
    for key in ("tags", "provides", "conflicts", "required_capabilities", "providers", "hosts", "followups"):
        if key in data and not (isinstance(data[key], list) and all(isinstance(v, str) for v in data[key])):
            problems.append(f"'{key}' must be a list of strings")
    for cap in data.get("required_capabilities") or []:
        if cap not in CAPABILITIES:
            problems.append(f"unknown capability {cap!r}")
    for host in data.get("hosts") or []:
        if host not in HOSTS:
            problems.append(f"unknown host {host!r}")
    perms = data.get("permissions")
    if perms is not None:
        if not isinstance(perms, list):
            problems.append("'permissions' must be a list")
        else:
            for perm in perms:
                if perm in FORBIDDEN_PERMISSIONS:
                    problems.append(f"permission {perm!r} can never be granted by a skill")
                elif perm not in PERMISSIONS:
                    problems.append(f"unknown permission {perm!r}")
    if "risk" in data and data["risk"] not in RISKS:
        problems.append(f"'risk' must be one of {', '.join(RISKS)}")
    if "status" in data and data["status"] not in STATUSES:
        problems.append(f"'status' must be one of {', '.join(STATUSES)}")
    if perms and "active-testing" in perms and data.get("risk") != "high":
        problems.append("skills with 'active-testing' must have risk: high")
    if perms and "external-accounts" in perms and data.get("risk") == "low":
        problems.append("skills acting on external accounts cannot be low risk")
    budget = data.get("token_budget")
    if budget is not None and not (isinstance(budget, int) and 0 < budget <= 20000):
        problems.append("'token_budget' must be a positive integer up to 20000")
    deps = data.get("dependencies") or {}
    if not isinstance(deps, dict):
        problems.append("'dependencies' must be a mapping")
    else:
        for group in ("required", "optional"):
            for dep in deps.get(group) or []:
                problems.extend(_check_dependency(dep, sid))
        unknown = set(deps) - {"required", "optional"}
        if unknown:
            problems.append(f"unknown dependency groups: {', '.join(sorted(unknown))}")
    source = data.get("source")
    if source is not None:
        if not isinstance(source, dict):
            problems.append("'source' must be a mapping")
        else:
            for key in ("license", "attribution"):
                if not source.get(key):
                    problems.append(f"'source.{key}' is required")
            if source.get("url") and not str(source["url"]).startswith("https://"):
                problems.append("'source.url' must be an https URL")
            rev = source.get("revision")
            if source.get("url") and rev and not re.fullmatch(r"[0-9a-f]{40}|v?\d[\w.-]*|local", str(rev)):
                problems.append("'source.revision' must be a commit SHA or a version tag")
    triggers = data.get("triggers") or {}
    if triggers and not isinstance(triggers, dict):
        problems.append("'triggers' must be a mapping")
    compact = data.get("compact")
    if compact is not None and (not isinstance(compact, str) or len(compact) > 1200):
        problems.append("'compact' must be text of at most 1200 characters")
    return problems


def _check_dependency(dep: Any, sid: Any) -> list[str]:
    if isinstance(dep, str):
        try:
            target, _, _ = parse_constraint(dep)
        except ValueError as exc:
            return [str(exc)]
        return ["a skill cannot depend on itself"] if target == sid else []
    if isinstance(dep, dict):
        problems = []
        if dep.get("kind") not in DEPENDENCY_KINDS:
            problems.append(f"dependency kind must be one of {', '.join(DEPENDENCY_KINDS)}")
        if not dep.get("name"):
            problems.append("external dependency needs a 'name'")
        if dep.get("kind") == "skill":
            problems.append("skill dependencies are written as 'id' or 'id>=1.0'")
        if dep.get("auto_install"):
            problems.append("external dependencies are never installed automatically")
        return problems
    return ["dependency must be text or a mapping"]

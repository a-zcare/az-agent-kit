"""Profession profiles, project profiles and the user's personal settings.

The repository ships schemas, templates and safe defaults only. Personal data
lives in ~/.config/az-agent-kit (user.yaml, preferences.yaml, permissions.yaml,
providers.yaml, projects/, profiles/) and is never written into the repository.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from azkit.registry import Registry
from azkit.schema import PERMISSIONS
from azkit.util import ROOT, KitError, config_dir, dump_yaml, load_yaml, write_text

PROFESSIONS = ROOT / "profiles" / "professions"
PROJECTS = ROOT / "profiles" / "projects"
TEMPLATES = ROOT / "profiles" / "templates"
PERSONAL_FILES = ("user.yaml", "preferences.yaml", "permissions.yaml", "providers.yaml")
PROFILE_KEYS = {"id", "name", "description", "skills", "roles", "includes", "suggested_tools", "suggested_mcp", "excluded"}


def _load_dir(*folders: Path) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.yaml")):
            data = load_yaml(path) or {}
            if not isinstance(data, dict) or not data.get("id"):
                raise KitError(f"{path}: profile needs an id")
            data["_path"] = str(path)
            found[data["id"]] = data  # personal profiles override kit profiles with the same id
    return found


def professions() -> dict[str, dict]:
    return _load_dir(PROFESSIONS, config_dir() / "profiles")


def projects() -> dict[str, dict]:
    return _load_dir(PROJECTS, config_dir() / "projects")


def validate_profiles(registry: Registry) -> dict[str, list[str]]:
    problems: dict[str, list[str]] = {}
    roles = set()
    from azkit import roles as role_mod  # local import to avoid a cycle
    roles = set(role_mod.load())
    for pid, data in {**professions(), **{f"project:{k}": v for k, v in projects().items()}}.items():
        issues = []
        for key in ("skills", "required_skills", "excluded_skills", "excluded"):
            value = data.get(key) or []
            if value == "all" and key == "skills":
                continue
            if not isinstance(value, list):
                issues.append(f"'{key}' must be a list (or 'all' for skills)")
                continue
            for sid in value:
                if sid not in registry:
                    issues.append(f"unknown skill {sid!r} in {key}")
        for rid in data.get("roles") or []:
            if rid not in roles:
                issues.append(f"unknown role {rid!r}")
        for inc in data.get("includes") or []:
            if inc not in professions():
                issues.append(f"unknown included profile {inc!r}")
        if pid.startswith("project:"):
            for key in ("stack", "testing", "security", "git", "documentation", "deployment", "token_budget"):
                if key not in data:
                    issues.append(f"'{key}' is required for project profiles")
        if issues:
            problems[pid] = issues
    return problems


def resolve(profile_ids: list[str], registry: Registry) -> dict:
    """Union of several profiles (with includes). Returns skills, roles and suggestions."""
    known = professions()
    skills: list[str] = []
    roles: list[str] = []
    tools: list[str] = []
    mcp: list[str] = []
    excluded: set[str] = set()
    seen: set[str] = set()

    def visit(pid: str) -> None:
        if pid in seen:
            return
        if pid not in known:
            raise KitError(f"unknown profile {pid!r}; see `azkit profiles list`")
        seen.add(pid)
        data = known[pid]
        for inc in data.get("includes") or []:
            visit(inc)
        if data.get("skills") == "all":
            # "Full" means every reviewed skill in the catalog, never external services.
            skills.extend(s.id for s in registry.all() if s.status == "verified")
        else:
            skills.extend(data.get("skills") or [])
        roles.extend(data.get("roles") or [])
        tools.extend(data.get("suggested_tools") or [])
        mcp.extend(data.get("suggested_mcp") or [])
        excluded.update(data.get("excluded") or [])

    # "--profile developer,designer" and repeated --profile flags both select several profiles.
    for pid in (p.strip() for item in profile_ids for p in item.split(",") if p.strip()):
        visit(pid)
    final = [s for s in dict.fromkeys(skills) if s not in excluded]
    return {"profiles": list(seen), "skills": final, "roles": list(dict.fromkeys(roles)),
            "suggested_tools": list(dict.fromkeys(tools)), "suggested_mcp": list(dict.fromkeys(mcp))}


def create(pid: str, skills: list[str], registry: Registry, *, name: str = "", description: str = "",
           includes: list[str] | None = None, roles: list[str] | None = None) -> Path:
    for sid in skills:
        registry.get(sid)
    data = {"id": pid, "name": name or pid, "description": description or "Custom profile", "includes": includes or [],
            "skills": skills, "roles": roles or []}
    path = config_dir() / "profiles" / f"{pid}.yaml"
    if path.exists():
        raise KitError(f"{path} exists")
    write_text(path, dump_yaml(data))
    return path


def export_profile(pid: str) -> str:
    data = dict(professions().get(pid) or {})
    if not data:
        raise KitError(f"unknown profile {pid!r}")
    data.pop("_path", None)
    return dump_yaml(data)


def import_profile(source: Path, registry: Registry, overwrite: bool = False) -> Path:
    data = load_yaml(source) or {}
    if not isinstance(data, dict) or not data.get("id"):
        raise KitError("profile file needs an id")
    unknown = set(data) - PROFILE_KEYS
    if unknown:
        raise KitError("unexpected keys: " + ", ".join(sorted(unknown)))
    skills = data.get("skills") or []
    if skills != "all":
        for sid in skills:
            registry.get(sid)
    path = config_dir() / "profiles" / f"{data['id']}.yaml"
    if path.exists() and not overwrite:
        raise KitError(f"{path} exists; use --overwrite")
    write_text(path, dump_yaml(data))
    return path


# ---- personal settings ------------------------------------------------------

def init_personal(force: bool = False) -> list[Path]:
    """Copy the templates into the personal config folder (never overwrites unless forced)."""
    target = config_dir()
    target.mkdir(parents=True, exist_ok=True)
    try:
        target.chmod(0o700)
    except OSError:
        pass
    written = []
    for name in PERSONAL_FILES:
        dst = target / name
        if dst.exists() and not force:
            continue
        shutil.copyfile(TEMPLATES / name, dst)
        dst.chmod(0o600)
        written.append(dst)
    for sub in ("projects", "profiles", "installs"):
        (target / sub).mkdir(exist_ok=True)
        try:
            (target / sub).chmod(0o700)  # private project profiles live here
        except OSError:
            pass
    return written


def personal(name: str) -> dict:
    path = config_dir() / name
    template = TEMPLATES / name
    data = load_yaml(path) if path.is_file() else load_yaml(template)
    return data or {}


def granted_permissions() -> set[str]:
    data = personal("permissions.yaml")
    granted = set(data.get("granted") or [])
    unknown = granted - set(PERMISSIONS)
    if unknown:
        raise KitError("permissions.yaml grants unknown permissions: " + ", ".join(sorted(unknown)))
    return granted


def share_private_with(provider_kind: str) -> bool:
    policy = (personal("permissions.yaml").get("memory") or {}).get("share_private_with") or ["local"]
    return provider_kind in policy


def preferences_text() -> str:
    """Short instructions from user.yaml and preferences.yaml for the context bundle."""
    user = personal("user.yaml")
    prefs = personal("preferences.yaml")
    lines = []
    lang = prefs.get("language") or {}
    if lang.get("conversation"):
        lines.append(f"- Talk to the user in {lang['conversation']}.")
    if lang.get("code"):
        lines.append(f"- Write code identifiers and comments in {lang['code']}.")
    if lang.get("documentation"):
        lines.append(f"- Write documentation in {lang['documentation']} unless the project uses another language.")
    style = prefs.get("style") or {}
    if style.get("answers"):
        lines.append(f"- Answer style: {style['answers']}.")
    if style.get("detail"):
        lines.append(f"- Level of detail: {style['detail']}.")
    if prefs.get("autonomy"):
        lines.append(f"- Autonomy: {prefs['autonomy']}.")
    for rule in prefs.get("rules") or []:
        lines.append(f"- {rule}")
    for key, title in (("git", "Git"), ("testing", "Testing"), ("documentation", "Documentation"), ("completion", "Done means")):
        for rule in prefs.get(key) or []:
            lines.append(f"- {title}: {rule}")
    if prefs.get("budget"):
        lines.append(f"- Spending limit for AI calls: {prefs['budget']}.")
    if user.get("stack"):
        lines.append("- Preferred stack: " + ", ".join(user["stack"]) + " (follow the project's own stack first).")
    return "\n".join(lines)


def project_text(pid: str) -> str:
    data = projects().get(pid)
    if not data:
        raise KitError(f"unknown project profile {pid!r}")
    lines = [f"Project: {data.get('name', pid)}"]
    for key, title in (("stack", "Stack"), ("architecture_rules", "Architecture"), ("testing", "Testing"),
                       ("security", "Security"), ("git", "Git"), ("documentation", "Documentation"),
                       ("deployment", "Deployment"), ("design_system", "Design system")):
        value = data.get(key)
        if not value:
            continue
        if isinstance(value, list):
            lines.append(f"{title}: " + "; ".join(str(v) for v in value))
        else:
            lines.append(f"{title}: {value}")
    return "\n".join(lines)

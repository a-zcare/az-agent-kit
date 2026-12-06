"""Skill builder: create, import, check, version and publish skills to the local catalog.

New and imported skills start as ``unreviewed`` (or worse, from the scan) and are
never selected automatically until a person reviews them.
"""
from __future__ import annotations

import datetime as dt
import re
import shutil
from pathlib import Path

from azkit import scanner, schema
from azkit.registry import read_skill
from azkit.util import KitError, data_dir, dump_yaml, load_yaml, write_text

KINDS = ("workflow", "role", "project", "basic")
TEMPLATES = {
    "workflow": "Use this workflow when {when}.\n\n1. Confirm the goal, inputs and acceptance criteria.\n2. {steps}\n3. Verify the result with the project's own checks and report what was and was not verified.\n",
    "role": "Act as {when}. Use the project's conventions. State assumptions, list open questions, and deliver: {steps}.\n",
    "project": "Rules for the {when} project. {steps}\n\nFollow the repository's own instructions first. Report verified results and outstanding checks.\n",
    "basic": "Use when {when}. {steps}\n",
}
STATUS_ORDER = ["blocked", "restricted", "experimental", "unreviewed"]


def local_catalog() -> Path:
    return data_dir() / "catalog"


def new(sid: str, *, category: str, description: str, kind: str = "workflow", when: str = "", steps: str = "",
        dest: Path | None = None, tags: list[str] | None = None) -> Path:
    if not schema.ID.match(sid) or len(sid) > 64:
        raise KitError("id must be lowercase letters, digits and single hyphens")
    if category not in schema.CATEGORIES:
        raise KitError(f"category must be one of {', '.join(schema.CATEGORIES)}")
    if kind not in KINDS:
        raise KitError(f"kind must be one of {', '.join(KINDS)}")
    if not description or len(description) > 1024:
        raise KitError("description is required (max 1024 characters)")
    folder = (dest or local_catalog()) / sid
    if folder.exists():
        raise KitError(f"{folder} exists")
    body = TEMPLATES[kind].format(when=when or description.rstrip("."), steps=steps or "Describe the concrete steps here.")
    write_text(folder / "SKILL.md", f"---\nname: {sid}\ndescription: {description}\n---\n\n{body}")
    manifest = {
        "id": sid, "name": sid.replace("-", " ").title(), "version": "0.1.0", "category": category,
        "tags": tags or [], "instructions": "SKILL.md", "dependencies": {"required": [], "optional": []},
        "conflicts": [], "provides": [], "followups": [], "required_capabilities": ["text"], "providers": ["any"],
        "hosts": ["generic"], "permissions": ["read-repo"], "risk": "low", "status": "unreviewed", "priority": 40,
        "token_budget": 600, "triggers": {"keywords": [], "stacks": []},
        "source": {"url": None, "revision": "local", "license": "MIT", "attribution": "local author"},
        "tests": [f"tests/{sid}.yaml"],
    }
    write_text(folder / "manifest.yaml", dump_yaml(manifest))
    write_text(folder / "tests" / f"{sid}.yaml", dump_yaml({
        "id": sid, "skill": sid, "description": f"Checks for {sid}",
        "cases": [{"id": "example", "prompt": "Describe a realistic task for this skill.",
                   "checks": [{"type": "min_words", "value": 20}]}]}))
    return folder


def from_workflow(sid: str, source: Path, *, category: str, description: str) -> Path:
    """Turn a written, repeatable procedure (Markdown) into a skill draft."""
    text = Path(source).read_text(encoding="utf-8").strip()
    if not text:
        raise KitError("the workflow file is empty")
    folder = new(sid, category=category, description=description, kind="basic", when=description.rstrip("."))
    front = f"---\nname: {sid}\ndescription: {description}\n---\n\n"
    write_text(folder / "SKILL.md", front + text + "\n\nReport what was verified and what still needs checking.\n")
    return folder


def check(folder: Path) -> dict:
    skill = read_skill(Path(folder), origin="local")
    problems = schema.validate_manifest(skill.manifest, skill.path.name) if skill.manifest else ["manifest.yaml is missing"]
    result = scanner.scan(skill.path, skill.permissions)
    return {"id": skill.id, "problems": problems, "scan": result.as_dict(), "tokens": skill.tokens}


def import_skill(source: Path, *, license_id: str | None = None, url: str | None = None, revision: str | None = None,
                 overwrite: bool = False) -> dict:
    """Copy a third-party skill folder into the local catalog after a scan."""
    source = Path(source)
    skill_md = source / "SKILL.md"
    if not skill_md.is_file():
        raise KitError(f"{source} has no SKILL.md")
    text = skill_md.read_text(encoding="utf-8")
    match = re.search(r"^name:\s*['\"]?([a-z0-9-]+)['\"]?\s*$", text.split("---", 2)[1] if text.startswith("---") else "", re.M)
    if not match:
        raise KitError("SKILL.md front matter needs a lowercase name")
    sid = match.group(1)
    result = scanner.scan(source)
    lic = license_id or result.license
    if license_id:
        # The person checked the license by hand; keep every other finding.
        result.findings = [f for f in result.findings if f.rule != "license.missing"]
        if any(license_id.upper().startswith(c) for c in scanner.COPYLEFT):
            result.findings.append(scanner.Finding("license.copyleft", "high", ".", 0,
                                                   f"{license_id} needs a compatibility decision before use", ""))
    if not lic or lic in ("UNKNOWN",):
        raise KitError("the skill has no recognisable license; pass --license after checking it, or do not import it")
    target = local_catalog() / sid
    if target.exists():
        if not overwrite:
            raise KitError(f"{sid} is already in the local catalog; use --overwrite to replace it")
        shutil.rmtree(target)
    for path in source.rglob("*"):
        if path.is_symlink():
            continue  # links are never followed or copied
        rel = path.relative_to(source)
        if any(part.startswith(".git") for part in rel.parts):
            continue
        out = target / rel
        if path.is_dir():
            out.mkdir(parents=True, exist_ok=True)
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, out)  # no execute bits are copied
    status = result.suggested_status()
    manifest_path = target / "manifest.yaml"
    manifest = load_yaml(manifest_path) if manifest_path.is_file() else {}
    manifest = manifest if isinstance(manifest, dict) else {}
    description = re.search(r"^description:\s*(.+)$", text, re.M)
    manifest.update({
        "id": sid, "name": manifest.get("name") or sid, "version": manifest.get("version") or "0.1.0",
        "category": manifest.get("category") if manifest.get("category") in schema.CATEGORIES else "development",
        "tags": manifest.get("tags") or [], "instructions": "SKILL.md",
        "permissions": [p for p in manifest.get("permissions") or ["read-repo"] if p in schema.PERMISSIONS],
        "risk": manifest.get("risk") if manifest.get("risk") in schema.RISKS else "medium",
        "status": status if status in STATUS_ORDER else "unreviewed",
        "token_budget": manifest.get("token_budget") or 8000,
        "source": {"url": url, "revision": revision or "local", "license": lic,
                   "attribution": f"imported from {url or source}; see the original license"},
        "scan": {"date": dt.date.today().isoformat(), "worst": result.worst or "clean", "findings": len(result.findings)},
    })
    if description and not manifest.get("summary"):
        manifest["summary"] = description.group(1).strip()[:300]
    write_text(manifest_path, dump_yaml(manifest))
    return {"id": sid, "path": str(target), "status": manifest["status"], "scan": result.as_dict()}


def review(sid: str, *, approve: bool, reviewer: str, note: str = "") -> dict:
    """Record a human review in the local catalog. Approval needs a scan without high or critical findings."""
    folder = local_catalog() / sid
    if not folder.is_dir():
        raise KitError(f"{sid} is not in the local catalog (kit skills are reviewed through pull requests)")
    manifest = load_yaml(folder / "manifest.yaml") or {}
    result = scanner.scan(folder, manifest.get("permissions") or [])
    if approve and result.worst in ("critical", "high"):
        raise KitError(f"scan reports {result.worst} findings; fix or block the skill instead of approving it")
    if not reviewer:
        raise KitError("a reviewer name is required")
    manifest["status"] = "verified" if approve else "blocked"
    manifest["review"] = {"by": reviewer, "date": dt.date.today().isoformat(), "note": note, "scan": result.worst or "clean"}
    write_text(folder / "manifest.yaml", dump_yaml(manifest))
    return manifest


def bump(folder: Path, part: str = "patch") -> str:
    path = Path(folder) / "manifest.yaml"
    manifest = load_yaml(path) or {}
    major, minor, patch = schema.parse_version(manifest.get("version", "0.0.0"))
    if part == "major":
        major, minor, patch = major + 1, 0, 0
    elif part == "minor":
        minor, patch = minor + 1, 0
    elif part == "patch":
        patch += 1
    else:
        raise KitError("part must be major, minor or patch")
    manifest["version"] = f"{major}.{minor}.{patch}"
    write_text(path, dump_yaml(manifest))
    return manifest["version"]


def publish(folder: Path, overwrite: bool = False) -> Path:
    """Copy a checked draft into the local catalog as unreviewed."""
    report = check(folder)
    if report["problems"]:
        raise KitError("fix the manifest first: " + "; ".join(report["problems"]))
    if report["scan"]["worst"] == "critical":
        raise KitError("critical scan findings; the skill cannot be published")
    target = local_catalog() / report["id"]
    if Path(folder).resolve() == target.resolve():
        return target
    if target.exists():
        if not overwrite:
            raise KitError(f"{target} exists; use --overwrite")
        shutil.rmtree(target)
    shutil.copytree(folder, target, symlinks=False, ignore=shutil.ignore_patterns(".git*", "__pycache__"))
    manifest = load_yaml(target / "manifest.yaml") or {}
    if manifest.get("status") == "verified":
        manifest["status"] = "unreviewed"  # a copy needs its own review
    write_text(target / "manifest.yaml", dump_yaml(manifest))
    return target

"""Install selected skills (by profile or by name) for an agent host, with a lock file and rollback.

* Files are written only into the host's skills folder.
* A file changed by the user since the last install is never overwritten (unless forced).
* Every change keeps a backup and a previous lock, so ``rollback`` restores the earlier state.
* External tools, MCP servers, models and services are listed, never installed.
"""
from __future__ import annotations

import datetime as dt
import shutil
import subprocess
from pathlib import Path

from azkit import __version__
from azkit.adapters import host_info
from azkit.conflicts import check as check_conflicts
from azkit.dependencies import resolve
from azkit.registry import Registry
from azkit.util import ROOT, KitError, config_dir, read_json, sha256_bytes, write_json

INSTALL_HOSTS = ("codex", "claude-code")


def kit_revision() -> str:
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return done.stdout.strip() if done.returncode == 0 else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def _paths(host: str, project: Path | None, user: bool) -> tuple[Path, Path]:
    if host not in INSTALL_HOSTS:
        raise KitError(f"{host} has no skills folder; use `azkit export --host {host}` instead")
    info = host_info(host)
    if user:
        skills_dir = Path(info["user_dir"]).expanduser()
        lock_dir = config_dir() / "installs"
        lock = lock_dir / f"{host}-user.lock.json"
    else:
        if project is None or not project.is_dir():
            raise KitError("choose --user or an existing project directory")
        skills_dir = project.resolve() / info["project_dir"]
        lock = project.resolve() / ".az-agent-kit" / f"{host}.lock.json"
    return skills_dir, lock


def _check_path(path: Path) -> None:
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise KitError(f"symbolic links are not supported in the install path: {part}")


def plan(registry: Registry, wanted: list[str], host: str, *, project: Path | None = None, user: bool = False,
         allow_unreviewed: bool = False) -> dict:
    resolution = resolve(registry, wanted)
    if resolution.problems:
        raise KitError("; ".join(resolution.problems))
    blocked = [sid for sid in resolution.order if registry.get(sid).status in ("blocked", "deprecated")]
    if blocked:
        raise KitError("these skills are blocked or deprecated: " + ", ".join(blocked))
    if not allow_unreviewed:
        pending = [sid for sid in resolution.order if registry.get(sid).status != "verified"]
        if pending:
            raise KitError("not reviewed (pass --allow-unreviewed to install anyway): " + ", ".join(pending))
    skills_dir, lock_path = _paths(host, project, user)
    _check_path(skills_dir)
    lock = read_json(lock_path, {}) or {}
    locked = lock.get("skills", {})
    actions = []
    for sid in resolution.order:
        skill = registry.get(sid)
        data = (skill.path / "SKILL.md").read_bytes()
        target = skills_dir / sid / "SKILL.md"
        new_hash = sha256_bytes(data)
        if target.is_symlink():
            raise KitError(f"symbolic link at {target}")
        if not target.exists():
            action = "add"
        else:
            current = sha256_bytes(target.read_bytes())
            if current == new_hash:
                action = "current"
            elif locked.get(sid, {}).get("sha256") == current:
                action = "update"
            else:
                action = "conflict"  # changed locally or installed by something else
        actions.append({"id": sid, "action": action, "version": skill.version, "sha256": new_hash, "target": str(target)})
    conflicts = [c.as_dict() for c in check_conflicts(registry, resolution.order, host=host)]
    return {"host": host, "skills_dir": str(skills_dir), "lock": str(lock_path), "actions": actions,
            "optional": resolution.optional, "external": resolution.external, "conflicts": conflicts}


def apply(registry: Registry, the_plan: dict, *, force: bool = False, dry_run: bool = False) -> dict:
    blocking = [a["id"] for a in the_plan["actions"] if a["action"] == "conflict"]
    if blocking and not force:
        raise KitError("these installed files were changed locally; nothing was written (use --force to replace them, "
                       "a backup is kept): " + ", ".join(blocking))
    if dry_run:
        return {**the_plan, "dry_run": True}
    lock_path = Path(the_plan["lock"])
    lock = read_json(lock_path, {}) or {}
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup_root = lock_path.parent / "backups" / stamp
    changed = []
    for action in the_plan["actions"]:
        if action["action"] == "current":
            continue
        target = Path(action["target"])
        if target.exists():
            backup = backup_root / action["id"] / "SKILL.md"
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (registry.get(action["id"]).path / "SKILL.md").read_bytes()
        tmp = target.with_name(".SKILL.md.tmp")
        tmp.write_bytes(data)
        tmp.replace(target)
        changed.append(action["id"])
    history = lock.get("history", [])
    # Record a step also on the first install over existing files, so their backup can be restored.
    if lock.get("skills") is not None or backup_root.is_dir():
        history.append({"date": lock.get("date"), "skills": lock.get("skills"), "backup": str(backup_root) if changed else None,
                        "added": [a["id"] for a in the_plan["actions"] if a["action"] == "add"]})
    skills = dict(lock.get("skills", {}))
    for action in the_plan["actions"]:
        skills[action["id"]] = {"version": action["version"], "sha256": action["sha256"], "path": action["target"]}
    new_lock = {"format": "az-agent-kit-lock/1", "kit_version": __version__, "kit_revision": kit_revision(),
                "host": the_plan["host"], "date": stamp, "skills": skills, "history": history[-10:]}
    write_json(lock_path, new_lock)
    return {**the_plan, "changed": changed, "backup": str(backup_root) if changed else None}


def rollback(host: str, *, project: Path | None = None, user: bool = False) -> dict:
    skills_dir, lock_path = _paths(host, project, user)
    lock = read_json(lock_path, {}) or {}
    history = lock.get("history") or []
    if not history:
        raise KitError("nothing to roll back")
    previous = history.pop()
    restored, removed = [], []
    backup = Path(previous["backup"]) if previous.get("backup") else None
    for sid in previous.get("added") or []:
        target = skills_dir / sid / "SKILL.md"
        info = lock.get("skills", {}).get(sid)
        if target.is_file() and info and sha256_bytes(target.read_bytes()) == info["sha256"]:
            target.unlink()
            try:
                target.parent.rmdir()
            except OSError:
                pass
            removed.append(sid)
    if backup and backup.is_dir():
        for file in backup.glob("*/SKILL.md"):
            target = skills_dir / file.parent.name / "SKILL.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, target)
            restored.append(file.parent.name)
    write_json(lock_path, {**lock, "skills": previous.get("skills") or {}, "history": history,
                           "date": dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")})
    return {"restored": restored, "removed": removed}


def uninstall(host: str, ids: list[str] | None, *, project: Path | None = None, user: bool = False) -> dict:
    skills_dir, lock_path = _paths(host, project, user)
    lock = read_json(lock_path, {}) or {}
    skills = dict(lock.get("skills", {}))
    removed, kept = [], []
    for sid in list(ids or skills):
        info = skills.get(sid)
        target = skills_dir / sid / "SKILL.md"
        if not info or not target.is_file():
            continue
        if sha256_bytes(target.read_bytes()) != info["sha256"]:
            kept.append(sid)  # locally changed: never delete user edits
            continue
        target.unlink()
        try:
            target.parent.rmdir()
        except OSError:
            pass
        skills.pop(sid)
        removed.append(sid)
    write_json(lock_path, {**lock, "skills": skills})
    return {"removed": removed, "kept_changed": kept}


def status(host: str, *, project: Path | None = None, user: bool = False) -> dict:
    skills_dir, lock_path = _paths(host, project, user)
    lock = read_json(lock_path, {}) or {}
    report = []
    for sid, info in sorted((lock.get("skills") or {}).items()):
        target = skills_dir / sid / "SKILL.md"
        if not target.is_file():
            state = "missing"
        elif sha256_bytes(target.read_bytes()) == info["sha256"]:
            state = "as installed"
        else:
            state = "changed locally"
        report.append({"id": sid, "version": info.get("version"), "state": state})
    return {"host": host, "skills_dir": str(skills_dir), "lock": str(lock_path), "kit_revision": lock.get("kit_revision"),
            "skills": report, "history": len(lock.get("history") or [])}

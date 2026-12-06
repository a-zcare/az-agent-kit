"""Upstream sources: pinned revisions, checksums, update checks, review and rollback.

Sources are listed in a private file, upstream.yaml in the personal config
folder (~/.config/az-agent-kit), never in the public repository. The manager
fetches only the listed paths at a pinned commit into a private cache, checks
their checksum, scans them and never runs any of their code, hooks or installers.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
from pathlib import Path

from azkit import scanner
from azkit.util import KitError, cache_dir, config_dir, data_dir, dump_yaml, load_yaml, read_json, sha256_tree, write_json, write_text

DECISIONS = ("adopt", "adapt", "external", "reference", "covered", "reject", "deferred")
SHA = re.compile(r"^[0-9a-f]{40}$")
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "https:file", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_LFS_SKIP_SMUDGE": "1", "GIT_ASKPASS": "", "SSH_ASKPASS": ""}


def upstream_file() -> Path:
    return config_dir() / "upstream.yaml"


def load(path: Path | None = None) -> dict:
    path = path or upstream_file()
    if not path.is_file():
        return {}
    return load_yaml(path) or {}


def entries(path: Path | None = None) -> dict[str, dict]:
    return {e["id"]: e for e in load(path).get("sources", [])}


def validate(path: Path | None = None) -> list[str]:
    problems = []
    seen = set()
    for entry in load(path).get("sources", []):
        sid = entry.get("id")
        if not sid or sid in seen:
            problems.append(f"missing or duplicate id: {sid!r}")
        seen.add(sid)
        for key in ("url", "license", "revision", "decision", "purpose", "last_checked", "security_review"):
            if not entry.get(key):
                problems.append(f"{sid}: '{key}' is required")
        if entry.get("decision") not in DECISIONS:
            problems.append(f"{sid}: decision must be one of {', '.join(DECISIONS)}")
        if entry.get("revision") and not SHA.match(str(entry["revision"])):
            problems.append(f"{sid}: revision must be a full commit SHA (never 'latest' or a branch)")
        if not str(entry.get("url", "")).startswith("https://github.com/"):
            problems.append(f"{sid}: url must be an https GitHub URL")
        lic = str(entry.get("license", ""))
        if entry.get("decision") in ("adopt", "adapt") and any(lic.upper().startswith(c) for c in ("AGPL", "GPL", "SSPL")):
            problems.append(f"{sid}: {lic} cannot be adopted into the kit; use 'external' or 'reference'")
        if entry.get("auto_install"):
            problems.append(f"{sid}: upstream sources are never installed automatically")
    return problems


def _git(*args: str, cwd: Path | None = None, timeout: int = 120) -> str:
    env = {**os.environ, **GIT_ENV}
    try:
        done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise KitError("git is required for upstream operations") from None
    except subprocess.TimeoutExpired:
        raise KitError(f"git {args[0]} timed out") from None
    if done.returncode:
        raise KitError(f"git {args[0]} failed: {done.stderr.strip()[:400]}")
    return done.stdout


def _state_path() -> Path:
    return data_dir() / "upstream-state.json"


def state() -> dict:
    return read_json(_state_path(), {}) or {}


def _save_state(data: dict) -> None:
    write_json(_state_path(), data, mode=0o600)


def check(ids: list[str] | None = None, path: Path | None = None) -> list[dict]:
    """Compare the pinned revision with the remote default branch (git ls-remote only)."""
    current = state()
    results = []
    for sid, entry in entries(path).items():
        if ids and sid not in ids:
            continue
        ref = entry.get("ref", "HEAD")
        try:
            out = _git("ls-remote", entry["url"], ref, timeout=60)
            latest = out.split()[0] if out.strip() else None
            status = "current" if latest == entry["revision"] else ("update-available" if latest else "unknown")
        except KitError as exc:
            latest, status = None, f"error: {exc}"
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        current.setdefault(sid, {}).update({"latest": latest, "checked": now, "status": status})
        results.append({"id": sid, "pinned": entry["revision"], "latest": latest, "status": status})
    _save_state(current)
    return results


def _mirror(entry: dict) -> Path:
    repo = cache_dir() / "upstream" / f"{entry['id']}.git"
    if not (repo / "HEAD").is_file():
        repo.parent.mkdir(parents=True, exist_ok=True)
        _git("init", "--bare", "--quiet", str(repo))
        _git("remote", "add", "origin", entry["url"], cwd=repo)
    return repo


def fetch(sid: str, revision: str | None = None, path: Path | None = None) -> dict:
    """Fetch the listed paths at a revision into the cache, verify and scan them."""
    entry = entries(path).get(sid)
    if not entry:
        raise KitError(f"unknown upstream: {sid}")
    revision = revision or entry["revision"]
    if not SHA.match(revision):
        raise KitError("fetch needs a full commit SHA")
    repo = _mirror(entry)
    _git("fetch", "--quiet", "--depth", "1", "--no-tags", "origin", revision, cwd=repo, timeout=600)
    paths = entry.get("paths") or ["README.md", "LICENSE"]
    listing = _git("ls-tree", "-r", "--name-only", revision, "--", *paths, cwd=repo).splitlines()
    if not listing:
        raise KitError(f"{sid}: none of {paths} exist at {revision[:12]}")
    target = cache_dir() / "upstream" / sid / revision
    if target.exists():
        shutil.rmtree(target)
    files = []
    for rel in listing:
        if rel.startswith("/") or ".." in Path(rel).parts:
            raise KitError(f"{sid}: unsafe path {rel}")
        mode = _git("ls-tree", revision, "--", rel, cwd=repo).split()[0]
        if mode not in ("100644", "100755"):
            continue  # links and submodules are skipped, never followed
        blob = subprocess.run(["git", "show", f"{revision}:{rel}"], cwd=repo, capture_output=True,
                              env={**os.environ, **GIT_ENV}, check=True).stdout
        out = target / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob)
        files.append(out)
    checksum = sha256_tree(files, target)
    expected = entry.get("checksum") if revision == entry["revision"] else None
    if expected and expected != checksum:
        raise KitError(f"{sid}: checksum mismatch at {revision[:12]} (expected {expected[:12]}, got {checksum[:12]})")
    result = scanner.scan(target)
    current = state()
    current.setdefault(sid, {}).setdefault("fetched", {})[revision] = {
        "checksum": checksum, "files": len(files), "scan": result.worst or "clean",
        "suggested_status": result.suggested_status()}
    _save_state(current)
    return {"id": sid, "revision": revision, "path": str(target), "checksum": checksum, "files": len(files),
            "scan": result.as_dict()}


def diff(sid: str, to_revision: str, path: Path | None = None) -> str:
    entry = entries(path).get(sid)
    if not entry:
        raise KitError(f"unknown upstream: {sid}")
    repo = _mirror(entry)
    for rev in (entry["revision"], to_revision):
        _git("fetch", "--quiet", "--depth", "1", "--no-tags", "origin", rev, cwd=repo, timeout=600)
    return _git("diff", "--stat", entry["revision"], to_revision, "--", *(entry.get("paths") or ["."]), cwd=repo)


def pin(sid: str, revision: str, path: Path | None = None, reviewer: str = "") -> dict:
    """Move the pin after a fetch with no critical finding. Keeps the previous pin for rollback."""
    path = path or upstream_file()
    data = load(path)
    for entry in data.get("sources", []):
        if entry["id"] != sid:
            continue
        fetched = (state().get(sid) or {}).get("fetched", {}).get(revision)
        if not fetched:
            raise KitError(f"fetch and scan {sid} at {revision[:12]} first")
        if fetched["scan"] == "critical":
            raise KitError(f"{sid} at {revision[:12]} has critical findings; it cannot be pinned")
        history = entry.setdefault("history", [])
        history.append({"revision": entry["revision"], "checksum": entry.get("checksum"), "until": _today()})
        entry.update({"revision": revision, "checksum": fetched["checksum"], "last_checked": _today(),
                      "security_review": f"scanned ({fetched['scan']}); manual review {'by ' + reviewer if reviewer else 'pending'}",
                      "update_status": "current", "compatibility": "untested"})
        write_text(path, _header(path) + dump_yaml(data), mode=0o600)
        return entry
    raise KitError(f"unknown upstream: {sid}")


def rollback(sid: str, path: Path | None = None) -> dict:
    path = path or upstream_file()
    data = load(path)
    for entry in data.get("sources", []):
        if entry["id"] != sid:
            continue
        history = entry.get("history") or []
        if not history:
            raise KitError(f"{sid} has no earlier pin")
        previous = history.pop()
        entry.update({"revision": previous["revision"], "checksum": previous.get("checksum"),
                      "update_status": "rolled-back", "last_checked": _today()})
        write_text(path, _header(path) + dump_yaml(data), mode=0o600)
        return entry
    raise KitError(f"unknown upstream: {sid}")


def _today() -> str:
    return dt.date.today().isoformat()


def _header(path: Path) -> str:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            lines.append(line)
        else:
            break
    return "\n".join(lines) + ("\n" if lines else "")

"""Portable task handoff between agents and providers.

One format (JSON for tools, Markdown for people) carries the task state from
one agent to the next. It is written to .az/handoff.json and .az/HANDOFF.md,
the paths AZ AI Center's runner already reads. Secrets are refused, not
redacted silently, and private conversations are never included.
"""
from __future__ import annotations

import datetime as dt
import subprocess
from pathlib import Path

from azkit.memory import SECRET
from azkit.util import KitError, read_json, write_json, write_text

FIELDS = {
    "project": "Project",
    "task": "Task",
    "goal": "Goal",
    "requirements": "Requirements",
    "completed": "Completed work",
    "state": "Current state",
    "modified_files": "Modified files",
    "decisions": "Decisions",
    "tests": "Test results",
    "known_errors": "Known errors",
    "remaining": "Remaining work",
    "next_action": "Next action",
    "restrictions": "Security restrictions",
    "permissions": "Required permissions",
}
REQUIRED = ("project", "task", "goal", "state", "next_action")
LISTS = ("requirements", "completed", "modified_files", "decisions", "tests", "known_errors", "remaining", "restrictions", "permissions")
FORMAT = "az-handoff/1"


def git_state(project_dir: Path) -> dict:
    def run(*args: str) -> str:
        try:
            done = subprocess.run(["git", *args], cwd=project_dir, capture_output=True, text=True, timeout=20)
            return done.stdout.strip() if done.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            return ""

    branch = run("branch", "--show-current")
    commit = run("rev-parse", "--short", "HEAD")
    changed = [line[3:] for line in run("status", "--porcelain").splitlines() if len(line) > 3]
    return {"branch": branch, "commit": commit, "modified_files": changed}


def create(fields: dict, *, project_dir: Path | None = None, source_agent: str = "", target_agent: str = "") -> dict:
    data = {"format": FORMAT, "created_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
            "from": source_agent, "to": target_agent}
    for key in FIELDS:
        value = fields.get(key)
        if key in LISTS:
            data[key] = [str(v).strip() for v in (value or []) if str(v).strip()]
        else:
            data[key] = str(value or "").strip()
    if project_dir:
        git = git_state(project_dir)
        data["git"] = {"branch": git["branch"], "commit": git["commit"]}
        if not data["modified_files"]:
            data["modified_files"] = git["modified_files"]
    problems = validate(data)
    if problems:
        raise KitError("handoff is incomplete or unsafe: " + "; ".join(problems))
    return data


def validate(data: dict) -> list[str]:
    problems = []
    if data.get("format") != FORMAT:
        problems.append(f"format must be {FORMAT}")
    for key in REQUIRED:
        if not data.get(key):
            problems.append(f"'{key}' is required")
    for key in LISTS:
        if not isinstance(data.get(key, []), list):
            problems.append(f"'{key}' must be a list")
    text = "\n".join(str(v) for v in _values(data))
    if SECRET.search(text):
        problems.append("contains something that looks like a secret; remove it (reference the secret's name instead)")
    if len(text) > 20_000:
        problems.append("too long for a handoff (over 20,000 characters); summarise and link to files instead")
    return problems


def _values(data: dict):
    for value in data.values():
        if isinstance(value, list):
            yield from value
        elif isinstance(value, dict):
            yield from _values(value)
        else:
            yield value


def markdown(data: dict) -> str:
    lines = [f"# Handoff: {data['task']}", ""]
    meta = [f"Project: {data['project']}", f"Created: {data['created_at']}"]
    if data.get("from") or data.get("to"):
        meta.append(f"From: {data.get('from') or '-'} → To: {data.get('to') or 'any agent'}")
    if data.get("git", {}).get("branch"):
        meta.append(f"Branch: {data['git']['branch']} @ {data['git'].get('commit', '')}")
    lines += [" · ".join(meta), ""]
    for key, title in FIELDS.items():
        if key in ("project", "task"):
            continue
        value = data.get(key)
        if not value:
            continue
        lines.append(f"## {title}")
        lines.extend([f"- {v}" for v in value] if isinstance(value, list) else [str(value)])
        lines.append("")
    lines.append("This handoff contains no secrets or private conversations. Re-check the repository state before acting.")
    return "\n".join(lines) + "\n"


def write(data: dict, project_dir: Path) -> tuple[Path, Path]:
    folder = project_dir / ".az"
    json_path, md_path = folder / "handoff.json", folder / "HANDOFF.md"
    write_json(json_path, data)
    write_text(md_path, markdown(data))
    return json_path, md_path


def read(project_dir: Path) -> dict:
    data = read_json(project_dir / ".az" / "handoff.json")
    if not data:
        raise KitError(f"no handoff in {project_dir / '.az'}")
    problems = validate(data)
    if problems:
        raise KitError("stored handoff is invalid: " + "; ".join(problems))
    return data


def prompt(data: dict) -> str:
    """Text to give the next agent, regardless of provider."""
    return ("Continue this task. Read the handoff, check the repository state, then do the next action.\n\n" + markdown(data))

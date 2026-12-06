"""Host adapters: turn one source of instructions into the format each host reads.

Skills are written once (SKILL.md). Adapters only change packaging:
folders for hosts with a skills directory, one context file for hosts that
read Markdown, a Modelfile for Ollama, request JSON for OpenAI-compatible
APIs and a paste-ready file for web apps without a skill installer.
"""
from __future__ import annotations

import json
from pathlib import Path

from azkit.context import Bundle
from azkit.registry import Registry
from azkit.util import ROOT, KitError, load_yaml

HOSTS_FILE = ROOT / "catalog" / "hosts" / "hosts.yaml"


def hosts() -> dict:
    return (load_yaml(HOSTS_FILE) or {}).get("hosts", {})


def host_info(host: str) -> dict:
    data = hosts()
    if host not in data:
        raise KitError(f"unknown host {host!r}; known: {', '.join(sorted(data))}")
    return data[host]


def _skill_files(registry: Registry, skill_ids: list[str], base: str) -> dict[str, str]:
    files = {}
    for sid in skill_ids:
        skill = registry.get(sid)
        files[f"{base}/{sid}/SKILL.md"] = (skill.path / "SKILL.md").read_text(encoding="utf-8")
    return files


def export(host: str, registry: Registry, skill_ids: list[str], bundle: Bundle, *, model: str | None = None) -> dict[str, str]:
    """Return {relative path: content}. Nothing is written here."""
    info = host_info(host)
    delivery = info.get("delivery")
    text = bundle.text()
    if delivery == "skills-dir":
        files = _skill_files(registry, skill_ids, info["project_dir"])
        # The host loads skills from the folder by itself; the assembled context
        # (rules, preferences, memory) is a separate file to reference from AGENTS.md/CLAUDE.md.
        files["AZ-CONTEXT.md"] = text
        return files
    if delivery == "context-file":
        return {info["context_file"]: f"# Instructions (AZ Agent Kit)\n\n{text}"}
    if delivery == "rules-dir":
        return {f"{info['project_dir']}/az-agent-kit.md": "---\nname: AZ Agent Kit\nalwaysApply: true\n---\n\n" + text}
    if delivery == "manual-paste":
        targets = ", ".join(info.get("targets") or [])
        header = (f"<!-- Paste into: {targets}. This app has no skill installer; "
                  f"{bundle.tokens} estimated tokens at level {bundle.level}. -->\n\n")
        return {f"export/{host}-instructions.md": header + text}
    if delivery == "modelfile":
        if not model:
            raise KitError("Ollama export needs --model (an installed model name, for example from `ollama list`)")
        if '"""' in text:
            raise KitError("instructions contain triple quotes and cannot be placed in a Modelfile")
        return {"export/Modelfile": f'FROM {model}\nSYSTEM """\n{text}"""\n',
                "export/system-prompt.md": text}
    if delivery == "system-prompt":
        return {f"export/{host}-system-prompt.md": text}
    if delivery == "request-json":
        body = {"model": model or "MODEL_NAME", "messages": [{"role": "system", "content": text},
                                                           {"role": "user", "content": "TASK"}]}
        return {"export/openai-request.json": json.dumps(body, indent=2, ensure_ascii=False) + "\n",
                "export/system-prompt.md": text}
    if delivery in ("catalog-source", "mcp"):
        raise KitError(f"{host}: {info.get('note')}")
    raise KitError(f"{host}: unsupported delivery {delivery!r}")


def write(files: dict[str, str], destination: Path, *, force: bool = False) -> list[Path]:
    """Write exported files without overwriting changed files unless forced."""
    from azkit.util import write_text

    written = []
    destination = destination.resolve()
    for relative, content in files.items():
        target = (destination / relative).resolve()
        if not str(target).startswith(str(destination)):
            raise KitError(f"path escapes the destination: {relative}")
        if target.exists() and target.read_text(encoding="utf-8") != content and not force:
            raise KitError(f"{target} exists with different content; use --force to replace it")
        write_text(target, content)
        written.append(target)
    return written

"""MCP server registry and configuration export.

Listing a server here never starts it. Exports contain commands and the
NAMES of required environment variables only; secrets are never written.
"""
from __future__ import annotations

import json
import re

from azkit.util import ROOT, KitError, load_yaml

MCP_FILE = ROOT / "catalog" / "mcp" / "servers.yaml"
REQUIRED = ("id", "name", "purpose", "source", "version", "license", "permissions", "credentials", "compatibility",
            "command", "risk", "network")
TARGETS = ("claude-code", "codex", "gemini-cli", "generic")


def servers() -> dict[str, dict]:
    return {s["id"]: s for s in (load_yaml(MCP_FILE) or {}).get("servers", [])}


def validate() -> list[str]:
    problems = []
    for sid, server in servers().items():
        for key in REQUIRED:
            if key not in server:
                problems.append(f"{sid}: '{key}' is required")
        cmd = server.get("command") or {}
        if not cmd.get("run"):
            problems.append(f"{sid}: command.run is required")
        for value in list(cmd.get("args") or []) + list((cmd.get("env") or {}).values()):
            if re.search(r"(sk-|ghp_|github_pat_|xox[bp]-|AKIA)[A-Za-z0-9]", str(value)):
                problems.append(f"{sid}: command contains what looks like a secret")
        for name in server.get("credentials") or []:
            if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", str(name)):
                problems.append(f"{sid}: credentials list environment variable names only")
        if server.get("autostart"):
            problems.append(f"{sid}: servers are never started automatically")
        if server.get("risk") not in ("low", "medium", "high"):
            problems.append(f"{sid}: risk must be low, medium or high")
    return problems


def export(ids: list[str], target: str) -> tuple[str, str]:
    """Return (suggested file name, content) for a host's MCP configuration."""
    if target not in TARGETS:
        raise KitError(f"target must be one of {', '.join(TARGETS)}")
    known = servers()
    chosen = []
    for sid in ids:
        if sid not in known:
            raise KitError(f"unknown MCP server {sid!r}")
        chosen.append(known[sid])

    def env_of(server: dict) -> dict[str, str]:
        env = dict((server.get("command") or {}).get("env") or {})
        for name in server.get("credentials") or []:
            env[name] = "${" + name + "}"
        return env

    if target in ("claude-code", "gemini-cli", "generic"):
        config = {"mcpServers": {}}
        for server in chosen:
            cmd = server["command"]
            entry = {"command": cmd["run"], "args": list(cmd.get("args") or [])}
            env = env_of(server)
            if env:
                entry["env"] = env
            config["mcpServers"][server["id"]] = entry
        name = {"claude-code": ".mcp.json", "gemini-cli": ".gemini/settings.json (merge into mcpServers)",
                "generic": "mcp.json"}[target]
        return name, json.dumps(config, indent=2) + "\n"
    lines = ["# Add to ~/.codex/config.toml. Set the listed environment variables in your shell, not in this file."]
    for server in chosen:
        cmd = server["command"]
        lines.append(f"\n[mcp_servers.{server['id'].replace('-', '_')}]")
        lines.append(f"command = {json.dumps(cmd['run'])}")
        lines.append("args = [" + ", ".join(json.dumps(a) for a in cmd.get("args") or []) + "]")
        env = dict(cmd.get("env") or {})
        if env:
            lines.append("env = { " + ", ".join(f"{k} = {json.dumps(v)}" for k, v in env.items()) + " }")
        if server.get("credentials"):
            lines.append("# Needs: " + ", ".join(server["credentials"]) + " in the environment Codex passes to MCP servers"
                         " (check your Codex version's documentation for how to forward variables).")
    return "config.toml", "\n".join(lines) + "\n"

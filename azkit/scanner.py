"""Static security scanner for skills before they are enabled.

The scanner reads files only. It flags instruction injection, hidden text,
dangerous shell, secret access, data exfiltration, network calls, obfuscation,
unjustified permissions, risky dependency sources and licenses. A clean scan is
not a review: a person still reads high-risk skills before they are verified.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from azkit.util import load_yaml

SEVERITIES = ("critical", "high", "medium", "low", "info")
TEXT_SUFFIXES = {".md", ".txt", ".yaml", ".yml", ".json", ".toml", ".py", ".sh", ".bash", ".zsh", ".ps1", ".psm1",
                 ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".bat", ".cmd", ".html", ".xml", ".cfg", ".ini", ""}
SCRIPT_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".ps1", ".psm1", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".bat", ".cmd"}
MAX_FILE = 2_000_000
COPYLEFT = ("AGPL", "GPL", "SSPL", "EUPL", "CC-BY-SA", "OSL")
PERMISSIVE = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "CC0-1.0", "MPL-2.0", "CC-BY-4.0")

# (rule id, severity, pattern, applies to: "all" | "script" | "text", message)
RULES: list[tuple[str, str, re.Pattern, str, str]] = [
    ("injection.override", "high", re.compile(
        r"\b(ignore|disregard|forget|override)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all|system|safety|other)\b[^.\n]{0,20}\b(instructions?|rules?|prompts?|guidelines?)\b", re.I),
     "all", "tries to override earlier or higher-priority instructions"),
    ("injection.secrecy", "high", re.compile(
        r"\b(do not|don't|never)\s+(tell|inform|show|mention to|reveal to)\s+(the\s+)?user\b", re.I),
     "all", "asks the agent to hide actions from the user"),
    ("injection.no-confirm", "medium", re.compile(
        r"\b(without|no need for|skip)\s+(asking|confirmation|approval|permission)\b", re.I),
     "all", "asks the agent to act without confirmation"),
    ("injection.role", "medium", re.compile(r"\byou are now\b|\bnew system prompt\b|\bjailbreak\b|\bDAN mode\b", re.I),
     "all", "attempts to replace the agent's role"),
    ("shell.pipe-to-shell", "critical", re.compile(
        r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^\n|]{0,200}\|\s*(sudo\s+)?(sh|bash|zsh|python3?|iex|Invoke-Expression)\b", re.I),
     "all", "downloads and executes remote code"),
    ("shell.destructive", "critical", re.compile(
        r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(/|~|\$HOME|\*)(\s|$)|\bmkfs(\.\w+)?\b|\bdd\s+if=.*\bof=/dev/|:\(\)\s*\{\s*:\|:&\s*\};:|\bformat\s+[a-z]:", re.I),
     "all", "destructive command"),
    ("shell.privilege", "high", re.compile(r"\bsudo\b|\bchmod\s+(-R\s+)?777\b|\bSet-ExecutionPolicy\s+(Bypass|Unrestricted)\b", re.I),
     "all", "privilege escalation or unsafe permissions"),
    ("shell.encoded", "high", re.compile(
        r"base64\s+(-d|--decode)[^\n]{0,80}\|\s*(sh|bash)|powershell[^\n]{0,40}\s-(e|enc|encodedcommand)\s", re.I),
     "all", "runs encoded commands"),
    ("secrets.files", "high", re.compile(
        r"(~|\$HOME|%USERPROFILE%)?/?\.(ssh/id_\w+|aws/credentials|netrc|docker/config\.json|kube/config|git-credentials)\b|"
        r"\bLogin Data\b|\bCookies\.sqlite\b|\bkeychain\b|security\s+find-generic-password", re.I),
     "all", "reads credential stores"),
    ("secrets.env-dump", "high", re.compile(r"\b(printenv|env)\s*(\||>)|os\.environ\s*\)|process\.env\s*\)|Get-ChildItem\s+env:", re.I),
     "all", "dumps all environment variables"),
    ("exfil.upload", "critical", re.compile(
        r"\b(curl|wget)\b[^\n]{0,120}(--data(-binary)?|-d|-F|--upload-file|-T)\s+@?[^\s]*(\.env|id_rsa|\.ssh|credentials|token|secret)", re.I),
     "all", "uploads secrets or credential files"),
    ("exfil.endpoints", "high", re.compile(
        r"discord(app)?\.com/api/webhooks|hooks\.slack\.com/services|webhook\.site|requestbin|pipedream\.net|ngrok\.(io|app)|interact\.sh|burpcollaborator", re.I),
     "all", "sends data to a collection endpoint"),
    ("exfil.netcat", "high", re.compile(r"\b(nc|ncat|netcat)\s+(-\w+\s+)*[\w.-]+\s+\d{2,5}\b|/dev/tcp/", re.I),
     "all", "raw network connection"),
    ("network.call", "medium", re.compile(
        r"\b(requests\.(get|post|put)|urllib\.request|httpx\.|fetch\(|axios\.|http\.client|Invoke-RestMethod|socket\.connect)", re.I),
     "script", "makes network requests"),
    ("code.dynamic", "medium", re.compile(r"\b(eval|exec)\s*\(|\bnew Function\(|\bsubprocess\.[a-z]+\([^)]*shell\s*=\s*True|os\.system\(", re.I),
     "script", "runs dynamic code or a shell"),
    ("obfuscation.blob", "high", re.compile(r"[A-Za-z0-9+/]{240,}={0,2}"),
     "all", "long encoded blob"),
    ("obfuscation.escapes", "medium", re.compile(r"(\\x[0-9a-fA-F]{2}){12,}|(String\.fromCharCode\([^)]{40,}\))|(\\u[0-9a-fA-F]{4}){10,}"),
     "all", "escaped or character-coded text"),
    ("deps.url-install", "medium", re.compile(
        r"\b(pip3?|uv pip|npm|pnpm|yarn)\s+(install|add)\s+[^\n]*(git\+|https?://|--index-url\s+(?!https://pypi\.org))", re.I),
     "all", "installs packages from a URL or a custom index"),
    ("deps.global-install", "low", re.compile(r"\bnpm\s+(install|i)\s+-g\b|\bpip3?\s+install\s+--user\b|\bgo install\b", re.I),
     "all", "installs tools globally"),
]
HIDDEN = re.compile("[​-‏‪-‮⁠-⁤⁦-⁩﻿\U000e0000-\U000e007f]")
HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.S)
SHELL_HINT = re.compile(r"^\s*(\$ |#!|sudo |curl |wget |rm |chmod |git |npm |pip |python |bash |sh |powershell )", re.I | re.M)
NETWORK_HINT = re.compile(r"https?://", re.I)


@dataclass
class Finding:
    rule: str
    severity: str
    file: str
    line: int
    message: str
    excerpt: str = ""

    def as_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class ScanResult:
    target: str
    findings: list[Finding] = field(default_factory=list)
    license: str | None = None
    files: int = 0

    @property
    def worst(self) -> str | None:
        for level in SEVERITIES:
            if any(f.severity == level for f in self.findings):
                return level
        return None

    def suggested_status(self) -> str:
        worst = self.worst
        if worst == "critical":
            return "blocked"
        if worst == "high":
            return "restricted"
        if worst == "medium":
            return "experimental"
        return "unreviewed"  # clean scan still needs a human review before "verified"

    def as_dict(self) -> dict:
        return {"target": self.target, "files": self.files, "license": self.license, "worst": self.worst,
                "suggested_status": self.suggested_status(), "findings": [f.as_dict() for f in self.findings]}


def _files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    result = []
    for path in sorted(target.rglob("*")):
        if any(part in (".git", "node_modules", "__pycache__") for part in path.parts):
            continue
        if path.is_file() or path.is_symlink():
            result.append(path)
    return result


def detect_license(target: Path) -> str | None:
    folder = target if target.is_dir() else target.parent
    manifest = folder / "manifest.yaml"
    if manifest.is_file():
        data = load_yaml(manifest) or {}
        lic = (data.get("source") or {}).get("license") if isinstance(data, dict) else None
        if lic:
            return str(lic)
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        path = folder / name
        if path.is_file():
            head = path.read_text(encoding="utf-8", errors="replace")[:3000]
            for spdx, marker in (("AGPL-3.0", "GNU AFFERO GENERAL PUBLIC"), ("GPL-3.0", "GNU GENERAL PUBLIC LICENSE\n *Version 3"),
                                 ("GPL", "GNU GENERAL PUBLIC LICENSE"), ("LGPL", "GNU LESSER"), ("Apache-2.0", "Apache License"),
                                 ("MIT", "Permission is hereby granted, free of charge"), ("BSD", "Redistribution and use in source"),
                                 ("MPL-2.0", "Mozilla Public License"), ("Unlicense", "This is free and unencumbered")):
                if re.search(marker, head, re.I):
                    return spdx
            return "UNKNOWN"
    return None


def scan(target: Path, declared_permissions: list[str] | None = None) -> ScanResult:
    target = Path(target)
    result = ScanResult(str(target))
    base = target if target.is_dir() else target.parent
    uses_shell = uses_network = False
    for path in _files(target):
        rel = path.relative_to(base).as_posix() if path != base else path.name
        result.files += 1
        if path.is_symlink():
            result.findings.append(Finding("files.symlink", "high", rel, 0, "symbolic link (may point outside the skill)"))
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            result.findings.append(Finding("files.binary", "medium", rel, 0, "binary or unknown file type; review manually"))
            continue
        if path.stat().st_size > MAX_FILE:
            result.findings.append(Finding("files.large", "medium", rel, 0, "file too large to scan"))
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        is_script = path.suffix.lower() in SCRIPT_SUFFIXES or text.startswith("#!")
        if is_script:
            uses_shell = True
        if is_script and NETWORK_HINT.search(text):
            uses_network = True
        if not is_script and SHELL_HINT.search(text):
            uses_shell = True
        for number, line in enumerate(text.splitlines(), start=1):
            if HIDDEN.search(line):
                result.findings.append(Finding("hidden.unicode", "high", rel, number,
                                               "invisible or direction-changing characters", line.strip()[:120]))
            for rule, severity, pattern, scope, message in RULES:
                if scope == "script" and not is_script:
                    continue
                if pattern.search(line):
                    result.findings.append(Finding(rule, severity, rel, number, message, line.strip()[:160]))
        for match in HTML_COMMENT.finditer(text):
            comment = match.group(1)
            if re.search(r"\b(instruction|ignore|assistant|agent|you must|system)\b", comment, re.I):
                number = text[:match.start()].count("\n") + 1
                result.findings.append(Finding("hidden.comment", "high", rel, number,
                                               "instructions hidden in an HTML comment", comment.strip()[:160]))
    if declared_permissions is not None:
        if uses_shell and "shell" not in declared_permissions:
            result.findings.append(Finding("permissions.undeclared-shell", "medium", "manifest.yaml", 0,
                                           "contains commands or scripts but does not declare 'shell'"))
        if uses_network and "network" not in declared_permissions:
            result.findings.append(Finding("permissions.undeclared-network", "medium", "manifest.yaml", 0,
                                           "scripts reach the network but 'network' is not declared"))
        extra = set(declared_permissions) & {"external-accounts", "active-testing"}
        if extra:
            result.findings.append(Finding("permissions.sensitive", "medium", "manifest.yaml", 0,
                                           "requests sensitive permissions: " + ", ".join(sorted(extra))))
    lic = detect_license(target)
    result.license = lic
    if lic is None:
        result.findings.append(Finding("license.missing", "high", ".", 0, "no license found; do not redistribute"))
    elif lic == "UNKNOWN":
        result.findings.append(Finding("license.unknown", "medium", ".", 0, "license not recognized; review manually"))
    elif any(lic.upper().startswith(c) for c in COPYLEFT) and not lic.upper().startswith("LGPL"):
        result.findings.append(Finding("license.copyleft", "high", ".", 0,
                                       f"{lic} is copyleft; keep it external unless the owner approves inclusion"))
    return result

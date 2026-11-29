#!/usr/bin/env python3
"""Validate every skills/<name>/SKILL.md against the Agent Skills spec.

Checks the frontmatter rules from https://agentskills.io/specification:
  - the file starts with a YAML frontmatter block delimited by ---
  - name: required, 1-64 chars, lowercase letters, digits and single
    hyphens, no leading or trailing hyphen, equal to the folder name
  - description: required, non-empty, at most 1024 chars
  - compatibility: optional, 1-500 chars when present

Also checks shared instructions for hard-coded model names and common
credential formats. The kit's default tree checks its compatibility copies
and AGENTS.md as well.

Usage:
    python scripts/validate_skills.py [skills_dir]

Exits with status 1 if any skill is invalid, 0 otherwise.
"""

import os
import re
import sys
from pathlib import Path

import yaml

NAME_MAX = 64
DESCRIPTION_MAX = 1024
COMPATIBILITY_MAX = 500
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MODEL_PATTERN = re.compile(
    r"\b(?:gpt[- ]?\d[\w.-]*|o[134]-(?:mini|preview|pro)|"
    r"claude[- ](?:\d|opus\b|sonnet\b|haiku\b)|"
    r"(?:gemini|qwen|llama|mistral|deepseek|grok|gemma|phi)[- ]?(?:v?\d|r1\b))",
    re.IGNORECASE,
)
SECRET_PATTERN = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[a-zA-Z0-9_]{30,}|"
    r"sk-[a-zA-Z0-9_-]{20,}|xox[baprs]-[a-zA-Z0-9-]{16,}|"
    r"(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[a-zA-Z0-9_-]{35})\b|"
    r"https?://[^\s/@:]+:[^\s/@]+@|"
    r"""\b(?:[A-Z0-9_]*(?:TOKEN|PASSWORD|SECRET|API_KEY))\s*[:=]\s*["'][^\s"']{12,}["']""",
)


def read_frontmatter(text):
    """Return (frontmatter_dict, error). Exactly one of them is None."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "file must start with a '---' frontmatter line"

    for end, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            break
    else:
        return None, "frontmatter is missing its closing '---' line"

    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError:
        return None, "frontmatter is not valid YAML"

    if not isinstance(data, dict):
        return None, "frontmatter must be a set of 'key: value' fields"
    return data, None


def check_text_field(data, field, max_len, required):
    """Return a list of problems for a string field."""
    if field not in data:
        return [f"'{field}' is required"] if required else []

    value = data[field]
    if not isinstance(value, str):
        return [f"'{field}' must be text"]
    if not value.strip():
        return [f"'{field}' must not be empty"]
    if len(value) > max_len:
        return [f"'{field}' is {len(value)} characters, the limit is {max_len}"]
    return []


def check_instructions(text):
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if MODEL_PATTERN.search(line):
            problems.append(f"line {number}: concrete model reference")
        if SECRET_PATTERN.search(line):
            problems.append(f"line {number}: possible credential")
    return problems


def validate_skill(skill_dir):
    """Return a list of problems found in one skill folder."""
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        return ["SKILL.md is missing"]

    text = skill_file.read_text(encoding="utf-8")
    problems = check_instructions(text)
    data, error = read_frontmatter(text)
    if error:
        return [error, *problems]

    name_problems = check_text_field(data, "name", NAME_MAX, required=True)
    problems += name_problems
    name = data.get("name")
    if not name_problems:
        if not NAME_PATTERN.match(name):
            problems.append(
                "'name' must use only lowercase letters, digits and "
                "single hyphens, not at the start or end"
            )
        if name != skill_dir.name:
            problems.append("'name' and the folder must match")

    problems += check_text_field(data, "description", DESCRIPTION_MAX, required=True)
    problems += check_text_field(data, "compatibility", COMPATIBILITY_MAX, required=False)
    return problems


def report(path, problem):
    """Print a problem, as a GitHub annotation when running in Actions."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error file={path}::{problem}")
    else:
        print(f"{path}: {problem}")


def validate_shared_files(skills_root, checkout):
    compatibility = checkout / ".agents" / "skills"
    canonical = {p.parent.name: p for p in skills_root.glob("az-*/SKILL.md")}
    mirrors = {p.parent.name: p for p in compatibility.glob("az-*/SKILL.md")}
    problems = []
    for name in sorted(canonical.keys() | mirrors.keys()):
        mirror = compatibility / name / "SKILL.md"
        if (name not in canonical or name not in mirrors or mirror.is_symlink()
                or mirror.read_text(encoding="utf-8") != canonical[name].read_text(encoding="utf-8")):
            problems.append((mirror, "must match the canonical skill as a regular file"))
    agents = checkout / "AGENTS.md"
    if agents.is_file():
        problems.extend((agents, problem) for problem in check_instructions(agents.read_text(encoding="utf-8")))
    else:
        problems.append((agents, "shared instructions are missing"))
    for path, problem in problems:
        report(path, problem)
    return bool(problems)


def main(argv):
    skills_root = Path(argv[1]) if len(argv) > 1 else Path("skills")
    if not skills_root.is_dir():
        print(f"{skills_root}: folder not found")
        return 1

    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir())
    if not skill_dirs:
        print(f"{skills_root}: no skills found")
        return 1

    failed = 0
    for skill_dir in skill_dirs:
        problems = validate_skill(skill_dir)
        for problem in problems:
            report(skill_dir / "SKILL.md", problem)
        if problems:
            failed += 1

    print(f"Checked {len(skill_dirs)} skill(s), {failed} with problems.")
    checkout = Path(__file__).resolve().parents[1]
    shared_failed = skills_root.resolve() == checkout / "skills" and validate_shared_files(skills_root, checkout)
    return 1 if failed or shared_failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Shared helpers: paths, YAML, hashing, safe writes and token estimates."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Iterable

import yaml

ROOT = Path(__file__).resolve().parents[1]


class KitError(Exception):
    """A user-facing error. The CLI prints the message and exits with status 2."""


def config_dir() -> Path:
    base = os.environ.get("AZ_AGENT_KIT_CONFIG")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "az-agent-kit"


def data_dir() -> Path:
    base = os.environ.get("AZ_AGENT_KIT_DATA")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "az-agent-kit"


def cache_dir() -> Path:
    base = os.environ.get("AZ_AGENT_KIT_CACHE")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "az-agent-kit"


def load_yaml(path: Path) -> Any:
    try:
        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        raise KitError(f"{path}: invalid YAML: {exc}") from None


def dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def write_text(path: Path, text: str, mode: int | None = None) -> None:
    """Write atomically; never follow a symbolic link at the destination."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise KitError(f"refusing to write through a symbolic link: {path}")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        if mode is not None:
            os.chmod(tmp, mode)
        elif path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_json(path: Path, data: Any, mode: int | None = None) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False, sort_keys=False) + "\n", mode)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def sha256_tree(files: Iterable[Path], base: Path) -> str:
    """Checksum of a set of files, independent of order and line endings."""
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda p: p.relative_to(base).as_posix()):
        digest.update(path.relative_to(base).as_posix().encode())
        digest.update(b"\0")
        digest.update(sha256_bytes(path.read_bytes()).encode())
        digest.update(b"\n")
    return digest.hexdigest()


_WORD = re.compile(r"\w+|[^\w\s]", re.UNICODE)


def estimate_tokens(text: str) -> int:
    """Provider-neutral estimate: about 4 characters per token for Latin text.

    Non-Latin scripts (Cyrillic, CJK) tokenize less efficiently in most
    tokenizers, so they count roughly double. The estimate is meant for
    budgeting, not billing; real counts come from the provider.
    """
    if not text:
        return 0
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    other = len(text) - ascii_chars
    return math.ceil(ascii_chars / 4 + other / 2)


def split_frontmatter(text: str) -> tuple[dict, str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise KitError("missing YAML front matter")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            try:
                front = yaml.safe_load("".join(lines[1:index])) or {}
            except yaml.YAMLError as exc:
                raise KitError(f"front matter is not valid YAML: {str(exc).splitlines()[0]}") from None
            if not isinstance(front, dict):
                raise KitError("front matter must be a mapping")
            return front, "".join(lines[index + 1:])
    raise KitError("front matter is not closed")


def words(text: str) -> list[str]:
    return [w.casefold() for w in re.findall(r"[\w+#.-]+", text, re.UNICODE)]


def is_relative_to(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False

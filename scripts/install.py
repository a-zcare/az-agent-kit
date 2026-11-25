"""Install, check, or update AI-TEACHER scenarios in Codex's standard folders."""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path


def previously_published(source_root, relative, installed):
    """Only replace bytes found in the source checkout's committed history."""
    history = subprocess.run(
        ["git", "log", "--format=%H", "--", relative],
        cwd=source_root, capture_output=True, check=True,
    )
    for revision in history.stdout.decode("ascii").splitlines():
        version = subprocess.run(
            ["git", "show", f"{revision}:{relative}"],
            cwd=source_root, capture_output=True,
        )
        if version.returncode == 0 and canonical(version.stdout) == canonical(installed):
            return True
    return False


def canonical(data):
    return data.replace(b"\r\n", b"\n")


def installed_names(folder):
    for skill in folder.glob("*/SKILL.md"):
        header = skill.read_bytes().split(b"---", 2)
        match = re.search(rb"^name:\s*([a-z0-9-]+)\s*$", header[1], re.M) if len(header) == 3 else None
        if match:
            yield match.group(1).decode("ascii"), skill


def replace_skill(target, data):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--user", action="store_true", help="use the current user's skill directory")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--check", action="store_true", help="report status without writing")
    operation.add_argument("--update", action="store_true", help="update recognized published versions")
    args = parser.parse_args()
    if args.user == (args.project is not None):
        parser.error("choose --user or an existing project directory")
    home = Path.home().resolve()
    install_root = home if args.user else args.project.resolve()
    if not install_root.is_dir():
        parser.error("project must be an existing directory")

    source_root = Path(__file__).resolve().parents[1]
    root = source_root / ".agents" / "skills"
    destination = install_root / ".agents" / "skills"
    files = sorted(root.glob("az-*/SKILL.md"))
    if not files:
        parser.error("source skills are missing")

    folders = {destination, home / ".agents" / "skills"}
    if args.project is not None:
        folders.update(parent / ".agents" / "skills" for parent in install_root.parents if (parent / ".git").exists())
    source_names = {source.parent.name for source in files}
    locations = {}
    if args.check:
        for folder in sorted(folders):
            for name, path in installed_names(folder):
                if name in source_names:
                    locations.setdefault(name, []).append(path)
        for name, paths in sorted(locations.items()):
            if len(paths) > 1:
                print(f"Duplicate {name}: " + ", ".join(map(str, paths)))

    pending = []
    conflicts = []
    for source in files:
        target = destination / source.relative_to(root)
        if not target.resolve().is_relative_to(install_root) or target.is_symlink():
            parser.error(f"path escapes the installation root or is a symlink: {target}")
        data = source.read_bytes()
        installed = target.read_bytes() if target.is_file() else None
        if installed is not None and canonical(installed) == canonical(data):
            status = "current"
        elif not target.exists():
            status = "missing"
            pending.append((target, data, False))
        else:
            status = "locally changed or unrecognized"
            if installed is not None and (args.check or args.update):
                try:
                    known = previously_published(source_root, source.relative_to(source_root).as_posix(), installed)
                except (OSError, subprocess.CalledProcessError):
                    known = False
                if known:
                    status = "update available"
                    if args.update:
                        pending.append((target, data, True))
            if status != "update available" or not args.update:
                conflicts.append(target)
        if args.check:
            print(f"{source.parent.name}: {status}")

    if args.check:
        print(f"Checked {len(files)} skills in {destination}")
        return
    if conflicts:
        parser.error("existing files differ; no changes made:\n" + "\n".join(map(str, conflicts)))

    for target, data, update in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        if update:
            replace_skill(target, data)
        else:
            with target.open("xb") as output:
                output.write(data)
    updated = sum(update for _, _, update in pending)
    print(f"Added {len(pending) - updated} of {len(files)} skills to {destination}; updated {updated}")


if __name__ == "__main__":
    main()

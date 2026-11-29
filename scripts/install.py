"""Install, check, or update AZ Agent Kit scenarios."""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path


TARGETS = {"codex": Path(".agents/skills"), "claude": Path(".claude/skills")}


def previously_published(source_root, paths, installed):
    """Only replace bytes found in the source checkout's committed history."""
    history = subprocess.run(
        ["git", "log", "--format=%H", "--", *paths],
        cwd=source_root, capture_output=True, check=True,
    )
    for revision in history.stdout.decode("ascii").splitlines():
        for relative in paths:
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
    if folder.resolve() != folder:
        return
    for skill in folder.glob("*/SKILL.md"):
        if skill.resolve() != skill or not skill.is_file():
            continue
        header = skill.read_bytes().split(b"---", 2)
        match = re.search(rb"^name:\s*([a-z0-9-]+)\s*$", header[1], re.M) if len(header) == 3 else None
        if match:
            yield match.group(1).decode("ascii"), skill


def replace_skill(target, data, previous):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        if target.resolve() != target or target.read_bytes() != previous:
            raise OSError(f"file changed during update: {target}")
        temporary.chmod(target.stat().st_mode & 0o777)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def plan_install(parser, args, files, root, checkout, install_root, home, target_name):
    pending, conflicts = [], []
    target_path = TARGETS[target_name]
    destination = install_root / target_path
    if args.check:
        folders = {destination, home / target_path}
        if args.project is not None:
            folders.update(parent / target_path for parent in install_root.parents if (parent / ".git").exists())
        source_names = {source.parent.name for source in files}
        locations = {}
        for folder in sorted(folders):
            for name, path in installed_names(folder):
                if name in source_names:
                    locations.setdefault(name, []).append(path)
        for name, paths in sorted(locations.items()):
            if len(paths) > 1:
                print(f"Duplicate {name}: " + ", ".join(map(str, paths)))

    for source in files:
        relative = source.relative_to(root)
        target = destination / relative
        if any(path.is_symlink() for path in (destination.parent, destination, target.parent, target)):
            parser.error(f"symbolic links are unsupported: {target}")
        if target.resolve() != target:
            parser.error(f"path escapes the installation root: {target}")
        data = source.read_bytes()
        installed = target.read_bytes() if target.is_file() else None
        if installed is not None and canonical(installed) == canonical(data):
            status = "current"
        elif not target.exists() and all(
            not folder.exists() or folder.is_dir()
            for folder in (destination.parent, destination, target.parent)
        ):
            status = "missing"
            pending.append((target, data, None))
        else:
            status = "locally changed or unrecognized"
            if installed is not None and (args.check or args.update):
                paths = [(Path("skills") / relative).as_posix(), (TARGETS["codex"] / relative).as_posix()]
                try:
                    known = previously_published(checkout, paths, installed)
                except (OSError, subprocess.CalledProcessError):
                    known = False
                if known:
                    status = "update available"
                    if args.update:
                        pending.append((target, data, installed))
            if status != "update available" or not args.update:
                conflicts.append(target)
        if args.check:
            print(f"{source.parent.name}: {status}")

    if args.check:
        print(f"Checked {len(files)} skills in {destination}")
    return pending, conflicts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--user", action="store_true", help="use the current user's skill directory")
    parser.add_argument("--target", choices=(*TARGETS, "all"), default="codex")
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

    checkout = Path(__file__).resolve().parents[1]
    root = checkout / "skills"
    files = sorted(root.glob("az-*/SKILL.md"))
    if not files:
        # Older checkouts and integrations supplied only the compatibility tree.
        root = checkout / TARGETS["codex"]
        files = sorted(root.glob("az-*/SKILL.md"))
    if not files:
        parser.error("source skills are missing")

    pending, conflicts = [], []
    targets = tuple(TARGETS) if args.target == "all" else (args.target,)
    for target_name in targets:
        additions, differences = plan_install(parser, args, files, root, checkout, install_root, home, target_name)
        pending.extend(additions)
        conflicts.extend(differences)
    if args.check:
        return
    if conflicts:
        parser.error("existing files differ; no changes made:\n" + "\n".join(map(str, conflicts)))

    try:
        for target, data, previous in pending:
            if target.resolve() != target or target.is_symlink():
                raise OSError(f"destination changed during install: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            if previous is None:
                with target.open("xb") as output:
                    output.write(data)
            else:
                replace_skill(target, data, previous)
    except OSError as exc:
        parser.exit(1, f"Installation stopped: {exc}\n")
    updated = sum(previous is not None for _, _, previous in pending)
    destinations = ", ".join(str(install_root / TARGETS[name]) for name in targets)
    print(f"Added {len(pending) - updated} of {len(files) * len(targets)} skills to {destinations}; updated {updated}")


if __name__ == "__main__":
    main()

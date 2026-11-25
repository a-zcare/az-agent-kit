"""Install AI-TEACHER skills for this user or one project."""
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path)
    parser.add_argument("--user", action="store_true", help="install for all projects of the current user")
    args = parser.parse_args()
    if args.user == (args.project is not None):
        parser.error("choose --user or an existing project directory")
    install_root = Path.home().resolve() if args.user else args.project.resolve()
    if not install_root.is_dir():
        parser.error("project must be an existing directory")

    root = Path(__file__).resolve().parents[1] / ".agents" / "skills"
    destination = install_root / ".agents" / "skills"
    files = sorted(root.glob("az-*/SKILL.md"))
    if not files:
        parser.error("source skills are missing")
    pending = []
    for source in files:
        relative = source.relative_to(root)
        target = destination / relative
        if not target.resolve().is_relative_to(install_root):
            parser.error(f"path escapes the installation root: {target}")
        data = source.read_bytes()
        if target.exists():
            if not target.is_file() or target.read_bytes() != data:
                parser.error(f"existing file differs: {target}")
        else:
            pending.append((target, data))

    for target, data in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(data)
    print(f"Added {len(pending)} of {len(files)} skills to {destination}")

if __name__ == "__main__":
    main()

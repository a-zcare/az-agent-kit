"""Copy A-Z Care's repo-scoped Codex skills into an existing project."""
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    if not args.project.is_dir():
        parser.error("project must be an existing directory")

    root = Path(__file__).resolve().parents[1] / ".agents" / "skills"
    destination = args.project.resolve() / ".agents" / "skills"
    files = sorted(root.glob("az-*/SKILL.md"))
    if not files:
        parser.error("source skills are missing")
    pending = []
    for source in files:
        relative = source.relative_to(root)
        target = destination / relative
        if not target.resolve().is_relative_to(args.project.resolve()):
            parser.error(f"path escapes the project: {target}")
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

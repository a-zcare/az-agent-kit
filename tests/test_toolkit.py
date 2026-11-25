import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ToolkitTest(unittest.TestCase):
    def test_repository_metadata(self):
        workflows = (ROOT / "WORKFLOWS.md").read_text(encoding="utf-8")
        names = set()
        for skill in (ROOT / ".agents" / "skills").glob("*/SKILL.md"):
            header = re.match(
                r"^---\nname: ([a-z0-9-]+)\ndescription: [^\n]+\n---\n",
                skill.read_text(encoding="utf-8"),
            )
            self.assertIsNotNone(header, skill)
            name = header[1]
            self.assertEqual(skill.parent.name, name)
            self.assertNotIn(name, names)
            names.add(name)
            self.assertIn(f"`${name}`", workflows)
        self.assertGreaterEqual(len(names), 21)

        modules = subprocess.check_output(
            ["git", "ls-files", "--stage", "--", "third-party"], cwd=ROOT, text=True
        )
        entries = dict((path, sha) for sha, path in re.findall(r"^160000 ([a-f0-9]{40}) 0\t(.+)$", modules, re.M))
        config = (ROOT / ".gitmodules").read_text(encoding="utf-8")
        paths = set(re.findall(r"^\s*path = (.+)$", config, re.M))
        self.assertTrue(paths)
        self.assertEqual(paths, set(entries))
        catalog = (ROOT / "CATALOG.md").read_text(encoding="utf-8")
        for path, sha in entries.items():
            self.assertIn(f"https://github.com/{path.removeprefix('third-party/')}/commit/{sha}", catalog)

    def test_install_diagnostics_and_update(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, home, project = (root / name for name in ("source", "home", "project"))
            for path in (source, home, project):
                path.mkdir()
            installer = source / "scripts" / "install.py"
            installer.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "install.py", installer)
            relative = Path(".agents/skills/az-example/SKILL.md")
            skill = source / relative
            skill.parent.mkdir(parents=True)
            first = b"---\nname: az-example\ndescription: Initial version\n---\n"
            second = first.replace(b"Initial", b"Updated")
            skill.write_bytes(first)

            def git(*args):
                subprocess.run(
                    ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
                    cwd=source, check=True, capture_output=True,
                )

            def install(*args):
                return subprocess.run(
                    [sys.executable, str(installer), *args], cwd=source,
                    env={**os.environ, "HOME": str(home), "USERPROFILE": str(home)},
                    capture_output=True, text=True,
                )

            git("init")
            git("add", ".")
            git("commit", "-m", "Initial skill")
            self.assertIn("missing", install("--user", "--check").stdout)
            self.assertIn("Added 1 of 1", install("--user").stdout)
            self.assertIn("Added 0 of 1", install("--user").stdout)
            self.assertEqual(install(str(project)).returncode, 0)
            self.assertIn("Duplicate az-example", install(str(project), "--check").stdout)
            skill.write_bytes(second)
            git("add", ".")
            git("commit", "-m", "Update skill")
            self.assertIn("update available", install("--user", "--check").stdout)
            self.assertEqual((home / relative).read_bytes(), first)
            self.assertIn("updated 1", install("--user", "--update").stdout)
            self.assertEqual((home / relative).read_bytes(), second)
            (home / relative).write_bytes(b"local edit")
            self.assertIn("locally changed", install("--user", "--check").stdout)
            self.assertEqual(install("--user", "--update").returncode, 2)
            self.assertEqual((home / relative).read_bytes(), b"local edit")

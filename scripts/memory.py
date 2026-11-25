"""Store short, explicitly approved work notes in a local SQLite database."""
import argparse
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

KINDS = ("rule", "task", "decision", "lesson")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="repository slug or global")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("kind", choices=KINDS)
    add.add_argument("text")
    listing = commands.add_parser("list")
    listing.add_argument("--query", default="")
    listing.add_argument("--limit", type=int, default=5, choices=range(1, 21))
    listing.add_argument("--all", action="store_true", help="include completed tasks")
    commands.add_parser("done").add_argument("id", type=int)
    commands.add_parser("forget").add_argument("id", type=int)
    args = parser.parse_args()

    project = args.project.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", project):
        parser.error("project must be a short repository slug")
    if args.command == "add":
        note = " ".join(args.text.split())
        if not 1 <= len(note) <= 240:
            parser.error("write one short note of 1–240 characters")

    directory = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    directory = directory / "ai-teacher"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(directory / "memory.sqlite3")) as db, db:
        db.create_function("casefold", 1, str.casefold)
        db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project TEXT NOT NULL,
                kind TEXT NOT NULL,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0
            )
        """)

        if args.command == "add":
            existing = db.execute(
                "SELECT id FROM notes WHERE project = ? AND kind = ? AND text = ? AND done = 0",
                (project, args.kind, note),
            ).fetchone()
            if existing:
                print(f"Already saved: #{existing[0]}")
            else:
                result = db.execute(
                    "INSERT INTO notes(project, kind, text) VALUES (?, ?, ?)",
                    (project, args.kind, note),
                )
                print(f"Saved: #{result.lastrowid}")
        elif args.command == "list":
            rows = db.execute("""
                SELECT id, kind, text, done FROM notes
                WHERE project = ? AND (done = 0 OR ?)
                AND instr(casefold(text), ?) > 0
                ORDER BY id DESC LIMIT ?
            """, (project, args.all, args.query.casefold(), args.limit))
            for note_id, kind, note, done in rows:
                suffix = " (done)" if done else ""
                print(f"#{note_id} [{kind}{suffix}] {note}")
        else:
            sql = (
                "UPDATE notes SET done = 1 WHERE project = ? AND id = ? AND kind = 'task' AND done = 0"
                if args.command == "done"
                else "DELETE FROM notes WHERE project = ? AND id = ?"
            )
            result = db.execute(sql, (project, args.id))
            if result.rowcount != 1:
                parser.error("matching note or open task not found in this project")
            print(f"{'Completed' if args.command == 'done' else 'Removed'}: #{args.id}")


if __name__ == "__main__":
    main()

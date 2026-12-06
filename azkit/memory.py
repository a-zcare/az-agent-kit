"""Provider-neutral working memory on the existing SQLite database.

The database path and the ``notes`` table of scripts/memory.py are kept, so the
old command keeps working on a migrated database. Migration adds columns, an
FTS index (when SQLite has FTS5) and a metadata table, after a file backup.

Scopes: user, project, session, agent, shared, lesson.
Nothing is stored automatically: every note is added by an explicit command.
Private notes are excluded from exports and from briefs for external models
unless the user's policy allows it.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Iterable

from azkit.util import KitError, estimate_tokens

SCOPES = ("user", "project", "session", "agent", "shared", "lesson")
KINDS = ("rule", "task", "decision", "lesson", "preference", "error", "fix", "negative", "agreement", "solution", "handoff")
SCHEMA_VERSION = 2
MAX_NOTE = 1000
PROJECT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{20,}|"
    r"xox[baprs]-[A-Za-z0-9-]{16,}|(AKIA|ASIA)[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}|\d{8,10}:[A-Za-z0-9_-]{35})\b|"
    r"https?://[^\s/@:]+:[^\s/@]+@|\b(password|passwd|пароль|secret|api[_ -]?key|token)\s*[:=]\s*\S{6,}", re.I)


def default_path() -> Path:
    override = os.environ.get("AZ_AGENT_KIT_MEMORY_DB")
    if override:
        return Path(override)
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "ai-teacher" / "memory.sqlite3"  # unchanged location for compatibility


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


class Memory:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or default_path())
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.fts = False
        self.migrate()

    # ---- schema ---------------------------------------------------------
    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        db.create_function("casefold", 1, lambda s: (s or "").casefold())
        return db

    def version(self, db: sqlite3.Connection) -> int:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "kit_meta" in tables:
            row = db.execute("SELECT value FROM kit_meta WHERE key='schema_version'").fetchone()
            return int(row[0]) if row else 1
        return 1 if "notes" in tables else 0

    def migrate(self) -> None:
        existed = self.path.exists() and self.path.stat().st_size > 0
        with closing(self.connect()) as db:
            current = self.version(db)
        if current >= SCHEMA_VERSION:
            self.fts = self._has_fts()
            return
        if existed and current >= 1:
            backup = self.path.with_name(self.path.name + f".bak-v{current}")
            if not backup.exists():
                shutil.copy2(self.path, backup)
                os.chmod(backup, 0o600)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, kind TEXT NOT NULL,
                text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)""")
            columns = {r[1] for r in db.execute("PRAGMA table_info(notes)")}
            for name, decl in (("scope", "TEXT NOT NULL DEFAULT 'project'"), ("created_at", "TEXT NOT NULL DEFAULT ''"),
                               ("updated_at", "TEXT NOT NULL DEFAULT ''"), ("expires_at", "TEXT NOT NULL DEFAULT ''"),
                               ("tags", "TEXT NOT NULL DEFAULT ''"), ("private", "INTEGER NOT NULL DEFAULT 0"),
                               ("agent", "TEXT NOT NULL DEFAULT ''"), ("session", "TEXT NOT NULL DEFAULT ''"),
                               ("category", "TEXT NOT NULL DEFAULT ''"), ("do_instead", "TEXT NOT NULL DEFAULT ''"),
                               ("source", "TEXT NOT NULL DEFAULT 'user'")):
                if name not in columns:
                    db.execute(f"ALTER TABLE notes ADD COLUMN {name} {decl}")
            stamp = now()
            db.execute("UPDATE notes SET created_at=?, updated_at=? WHERE created_at=''", (stamp, stamp))
            db.execute("UPDATE notes SET scope='user', private=1 WHERE project='global' AND scope='project'")
            db.execute("UPDATE notes SET scope='lesson' WHERE kind='lesson' AND scope='project'")
            # Rows added later by the legacy script get timestamps from a trigger.
            db.execute("""CREATE TRIGGER IF NOT EXISTS notes_stamp AFTER INSERT ON notes WHEN NEW.created_at='' BEGIN
                UPDATE notes SET created_at=strftime('%Y-%m-%dT%H:%M:%S+00:00','now'),
                                 updated_at=strftime('%Y-%m-%dT%H:%M:%S+00:00','now'),
                                 scope=CASE WHEN NEW.project='global' THEN 'user' WHEN NEW.kind='lesson' THEN 'lesson' ELSE NEW.scope END,
                                 private=CASE WHEN NEW.project='global' THEN 1 ELSE NEW.private END
                WHERE id=NEW.id; END""")
            db.execute("CREATE INDEX IF NOT EXISTS notes_project ON notes(project, scope, kind, done)")
            db.execute("CREATE TABLE IF NOT EXISTS kit_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            try:
                db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(text, tags, do_instead, content='notes', content_rowid='id')")
                db.executescript("""
                    CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
                      INSERT INTO notes_fts(rowid, text, tags, do_instead) VALUES (new.id, new.text, new.tags, new.do_instead); END;
                    CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
                      INSERT INTO notes_fts(notes_fts, rowid, text, tags, do_instead) VALUES ('delete', old.id, old.text, old.tags, old.do_instead); END;
                    CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE OF text, tags, do_instead ON notes BEGIN
                      INSERT INTO notes_fts(notes_fts, rowid, text, tags, do_instead) VALUES ('delete', old.id, old.text, old.tags, old.do_instead);
                      INSERT INTO notes_fts(rowid, text, tags, do_instead) VALUES (new.id, new.text, new.tags, new.do_instead); END;
                """)
                db.execute("INSERT INTO notes_fts(notes_fts) VALUES ('rebuild')")
            except sqlite3.OperationalError:
                pass  # SQLite without FTS5: search falls back to substring matching
            db.execute("INSERT OR REPLACE INTO kit_meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
        os.chmod(self.path, 0o600)
        self.fts = self._has_fts()

    def _has_fts(self) -> bool:
        with closing(self.connect()) as db:
            return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='notes_fts'").fetchone())

    # ---- writes ---------------------------------------------------------
    @staticmethod
    def check_text(text: str) -> str:
        note = " ".join(str(text).split())
        if not 1 <= len(note) <= MAX_NOTE:
            raise KitError(f"write one note of 1–{MAX_NOTE} characters")
        if SECRET.search(note):
            raise KitError("the note looks like it contains a secret; store secrets in a credential manager, not in memory")
        return note

    def add(self, project: str, kind: str, text: str, *, scope: str | None = None, tags: Iterable[str] = (),
            private: bool | None = None, expires_days: int | None = None, agent: str = "", session: str = "",
            category: str = "", do_instead: str = "", source: str = "user") -> int:
        project = check_project(project)
        if kind not in KINDS:
            raise KitError(f"kind must be one of {', '.join(KINDS)}")
        scope = scope or ("user" if project == "global" else "lesson" if kind == "lesson" else "project")
        if scope not in SCOPES:
            raise KitError(f"scope must be one of {', '.join(SCOPES)}")
        if scope == "session" and not session:
            raise KitError("session notes need --session")
        if scope == "agent" and not agent:
            raise KitError("agent notes need --agent")
        note = self.check_text(text)
        do_instead = self.check_text(do_instead) if do_instead else ""
        private = (scope == "user") if private is None else private
        expires = ""
        if expires_days:
            expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=expires_days)).replace(microsecond=0).isoformat()
        elif scope == "session":
            expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=7)).replace(microsecond=0).isoformat()
        stamp = now()
        with closing(self.connect()) as db, db:
            existing = db.execute("SELECT id FROM notes WHERE project=? AND kind=? AND text=? AND scope=? AND done=0",
                                  (project, kind, note, scope)).fetchone()
            if existing:
                return -int(existing[0])
            cur = db.execute(
                "INSERT INTO notes(project, kind, text, scope, created_at, updated_at, expires_at, tags, private, agent,"
                " session, category, do_instead, source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (project, kind, note, scope, stamp, stamp, expires, ",".join(sorted({t.strip() for t in tags if t.strip()})),
                 int(private), agent, session, category, do_instead, source))
            return int(cur.lastrowid)

    def edit(self, project: str, note_id: int, *, text: str | None = None, tags: Iterable[str] | None = None,
             private: bool | None = None, expires_days: int | None = None, do_instead: str | None = None) -> None:
        project = check_project(project)
        sets, values = ["updated_at=?"], [now()]
        if text is not None:
            sets.append("text=?")
            values.append(self.check_text(text))
        if tags is not None:
            sets.append("tags=?")
            values.append(",".join(sorted(set(tags))))
        if private is not None:
            sets.append("private=?")
            values.append(int(private))
        if do_instead is not None:
            sets.append("do_instead=?")
            values.append(self.check_text(do_instead) if do_instead else "")
        if expires_days is not None:
            sets.append("expires_at=?")
            values.append("" if expires_days == 0 else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=expires_days)).replace(microsecond=0).isoformat())
        with closing(self.connect()) as db, db:
            cur = db.execute(f"UPDATE notes SET {', '.join(sets)} WHERE id=? AND project=?", (*values, note_id, project))
            if cur.rowcount != 1:
                raise KitError("note not found in this project")

    def done(self, project: str, note_id: int) -> None:
        with closing(self.connect()) as db, db:
            cur = db.execute("UPDATE notes SET done=1, updated_at=? WHERE id=? AND project=? AND kind='task' AND done=0",
                             (now(), note_id, check_project(project)))
            if cur.rowcount != 1:
                raise KitError("open task not found in this project")

    def forget(self, project: str, note_id: int) -> None:
        with closing(self.connect()) as db, db:
            cur = db.execute("DELETE FROM notes WHERE id=? AND project=?", (note_id, check_project(project)))
            if cur.rowcount != 1:
                raise KitError("note not found in this project")

    def prune(self) -> int:
        with closing(self.connect()) as db, db:
            cur = db.execute("DELETE FROM notes WHERE expires_at != '' AND expires_at < ?", (now(),))
            return cur.rowcount

    # ---- reads ----------------------------------------------------------
    def search(self, project: str, query: str = "", *, scopes: Iterable[str] | None = None, kinds: Iterable[str] | None = None,
               include_done: bool = False, include_private: bool = True, limit: int = 20, agent: str = "",
               session: str = "") -> list[dict]:
        """Notes visible from one project: its own notes plus user, shared and lesson notes.

        Other projects' notes are never returned.
        """
        project = check_project(project)
        where = ["(project=? OR scope IN ('user','shared') OR (scope='lesson' AND project IN (?, 'global')))",
                 "(expires_at='' OR expires_at>=?)"]
        values: list[Any] = [project, project, now()]
        if not include_done:
            where.append("done=0")
        if not include_private:
            where.append("private=0")
        if scopes:
            where.append(f"scope IN ({','.join('?' * len(list(scopes)))})")
            values.extend(scopes)
        if kinds:
            kinds = list(kinds)
            where.append(f"kind IN ({','.join('?' * len(kinds))})")
            values.extend(kinds)
        # Session and agent notes are visible only to the same session or agent.
        where.append("(scope!='session' OR session=?)")
        values.append(session)
        where.append("(scope!='agent' OR agent=?)")
        values.append(agent)
        sql = f"SELECT * FROM notes WHERE {' AND '.join(where)}"
        order = " ORDER BY id DESC"
        query = query.strip()
        with closing(self.connect()) as db:
            if query and self.fts:
                terms = " OR ".join('"' + t.replace('"', "") + '"*' for t in query.split() if t.replace('"', ""))
                try:
                    rows = db.execute(
                        f"SELECT notes.*, bm25(notes_fts) AS rank FROM notes JOIN notes_fts ON notes_fts.rowid = notes.id "
                        f"WHERE notes_fts MATCH ? AND {' AND '.join(where)} "
                        f"ORDER BY rank LIMIT ?", (terms, *values, limit)).fetchall()
                    return [dict(r) for r in rows]
                except sqlite3.OperationalError:
                    pass
            if query:
                sql += " AND instr(casefold(text || ' ' || tags || ' ' || do_instead), ?) > 0"
                values.append(query.casefold())
            rows = db.execute(sql + order + " LIMIT ?", (*values, limit)).fetchall()
            return [dict(r) for r in rows]

    def get(self, project: str, note_id: int) -> dict:
        with closing(self.connect()) as db:
            row = db.execute("SELECT * FROM notes WHERE id=? AND (project=? OR scope IN ('user','shared'))",
                             (note_id, check_project(project))).fetchone()
        if not row:
            raise KitError("note not found")
        return dict(row)

    def status(self) -> dict:
        with closing(self.connect()) as db:
            total = db.execute("SELECT count(*) FROM notes").fetchone()[0]
            by_scope = dict(db.execute("SELECT scope, count(*) FROM notes GROUP BY scope").fetchall())
            projects = db.execute("SELECT count(DISTINCT project) FROM notes").fetchone()[0]
            expired = db.execute("SELECT count(*) FROM notes WHERE expires_at!='' AND expires_at<?", (now(),)).fetchone()[0]
            version = self.version(db)
        return {"path": str(self.path), "schema_version": version, "fts": self.fts, "notes": total,
                "projects": projects, "by_scope": by_scope, "expired": expired}

    # ---- transfer -------------------------------------------------------
    def export(self, project: str | None = None, include_private: bool = False) -> dict:
        with closing(self.connect()) as db:
            sql, values = "SELECT * FROM notes", []
            clauses = []
            if project:
                clauses.append("project=?")
                values.append(check_project(project))
            if not include_private:
                clauses.append("private=0")
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
            rows = [dict(r) for r in db.execute(sql + " ORDER BY id", values)]
        for row in rows:
            row.pop("id", None)
        return {"format": "az-agent-kit-memory", "version": SCHEMA_VERSION, "exported_at": now(),
                "private_included": include_private, "notes": rows}

    def import_(self, data: dict) -> tuple[int, int]:
        if data.get("format") != "az-agent-kit-memory":
            raise KitError("not an AZ Agent Kit memory export")
        added = skipped = 0
        fields = ("project", "kind", "text", "done", "scope", "created_at", "updated_at", "expires_at", "tags", "private",
                  "agent", "session", "category", "do_instead", "source")
        with closing(self.connect()) as db, db:
            for note in data.get("notes", []):
                try:
                    check_project(note["project"])
                    self.check_text(note["text"])
                    if note.get("kind") not in KINDS or note.get("scope", "project") not in SCOPES:
                        raise KitError("bad kind or scope")
                except (KitError, KeyError):
                    skipped += 1
                    continue
                if db.execute("SELECT 1 FROM notes WHERE project=? AND kind=? AND text=? AND scope=?",
                              (note["project"], note["kind"], note["text"], note.get("scope", "project"))).fetchone():
                    skipped += 1
                    continue
                values = [note.get(f, "" if f not in ("done", "private") else 0) for f in fields]
                db.execute(f"INSERT INTO notes({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})", values)
                added += 1
        return added, skipped

    # ---- context --------------------------------------------------------
    def runbook(self, project: str, per_category: int = 10) -> str:
        """Curated lessons: grouped by category, newest first, each with a 'Do instead' line."""
        lessons = self.search(project, kinds=["lesson", "error", "fix", "negative", "solution"], limit=500)
        groups: dict[str, list[dict]] = {}
        for note in lessons:
            groups.setdefault(note.get("category") or note["kind"], []).append(note)
        lines = ["# Runbook", ""]
        for category in sorted(groups):
            lines.append(f"## {category}")
            for note in groups[category][:per_category]:
                lines.append(f"- [{note['created_at'][:10]}] {note['text']}")
                if note.get("do_instead"):
                    lines.append(f"  Do instead: {note['do_instead']}")
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def brief(self, project: str, query: str = "", *, budget_tokens: int = 600, external: bool = True,
              share_private: bool = False, agent: str = "", session: str = "") -> str:
        """Short context for a new session. Private notes stay out when the model is external
        unless the user's policy allows it."""
        include_private = share_private or not external
        sections = [
            ("Rules and preferences", self.search(project, kinds=["rule", "preference", "agreement"], include_private=include_private, limit=8, agent=agent, session=session)),
            ("Open tasks", self.search(project, kinds=["task", "handoff"], include_private=include_private, limit=8, agent=agent, session=session)),
            ("Decisions", self.search(project, kinds=["decision"], include_private=include_private, limit=6, agent=agent, session=session)),
            ("Lessons", self.search(project, query, kinds=["lesson", "error", "fix", "negative", "solution"], include_private=include_private, limit=8, agent=agent, session=session)),
        ]
        if query:
            sections.insert(0, ("Matching notes", self.search(project, query, include_private=include_private, limit=6, agent=agent, session=session)))
        seen: set[int] = set()
        lines: list[str] = []
        used = 0
        for title, notes in sections:
            block = []
            for note in notes:
                if note["id"] in seen:
                    continue
                text = f"- #{note['id']} {note['text']}" + (f" Do instead: {note['do_instead']}" if note.get("do_instead") else "")
                cost = estimate_tokens(text)
                if used + cost > budget_tokens:
                    break
                block.append(text)
                seen.add(note["id"])
                used += cost
            if block:
                lines.append(f"{title}:")
                lines.extend(block)
        return "\n".join(lines)


def check_project(project: str) -> str:
    project = str(project).strip().lower()
    if not PROJECT.match(project):
        raise KitError("project must be a short repository slug (or 'global')")
    return project


def dump(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

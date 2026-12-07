"""Personal records: sessions, attempts, bookmarks and notes, in SQLite.

The database holds identifiers of problems, never their text; the problem
bank stays in its Markdown files. Every change is committed at once, so an
interrupted program loses at most the last few seconds of timing.

Vocabulary kept deliberately separate:

  outcome      correct | partial | incorrect | uncertain | skipped | abandoned
  assessed_by  auto (checked against a stored key) | self (your own judgement)
  assistance   hints_used, answer_revealed, solution_revealed — all recorded
               only when they happened *before* the assessment
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

OUTCOMES = ("correct", "partial", "incorrect", "uncertain", "skipped", "abandoned")
SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS sessions (
    id             INTEGER PRIMARY KEY,
    mode           TEXT NOT NULL,              -- practice | review | exam
    status         TEXT NOT NULL,              -- active | completed | ended-early
    label          TEXT,                       -- what was selected, in words
    started_at     TEXT NOT NULL,              -- UTC, ISO 8601
    ended_at       TEXT,
    last_active_at TEXT,
    active_seconds REAL NOT NULL DEFAULT 0,    -- excludes pauses
    count_limit    INTEGER,
    time_limit     REAL,                       -- seconds
    settings       TEXT,                       -- JSON: filters and options
    queue          TEXT,                       -- JSON: problem ids in order
    position       INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS attempts (
    id                INTEGER PRIMARY KEY,
    session_id        INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    problem_id        TEXT NOT NULL,
    seq               INTEGER NOT NULL,        -- position within the session, from 0
    started_at        TEXT NOT NULL,
    ended_at          TEXT,
    solve_seconds     REAL NOT NULL DEFAULT 0, -- until assessed or the solution was opened
    review_seconds    REAL NOT NULL DEFAULT 0, -- after that
    outcome           TEXT,                    -- NULL while in progress
    assessed_by       TEXT,                    -- auto | self
    response          TEXT,                    -- what was typed, for objective problems
    hints_used        INTEGER NOT NULL DEFAULT 0,
    answer_revealed   INTEGER NOT NULL DEFAULT 0,
    solution_revealed INTEGER NOT NULL DEFAULT 0,
    solution_viewed   INTEGER NOT NULL DEFAULT 0   -- at any time, also after assessing
);
CREATE INDEX IF NOT EXISTS attempts_problem ON attempts(problem_id);
CREATE INDEX IF NOT EXISTS attempts_session ON attempts(session_id);
CREATE TABLE IF NOT EXISTS revisions (
    id              INTEGER PRIMARY KEY,
    attempt_id      INTEGER NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
    changed_at      TEXT NOT NULL,
    old_outcome     TEXT,
    old_assessed_by TEXT,
    new_outcome     TEXT,
    reason          TEXT
);
CREATE TABLE IF NOT EXISTS bookmarks (
    problem_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    reason     TEXT
);
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY,
    problem_id TEXT NOT NULL,
    attempt_id INTEGER REFERENCES attempts(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    text       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS views (
    problem_id TEXT PRIMARY KEY,
    first_at   TEXT NOT NULL,
    last_at    TEXT NOT NULL,
    count      INTEGER NOT NULL DEFAULT 1
);
"""

_SESSION_FIELDS = {"mode", "status", "label", "started_at", "ended_at", "last_active_at",
                   "active_seconds", "count_limit", "time_limit", "settings", "queue",
                   "position"}
_ATTEMPT_FIELDS = {"ended_at", "solve_seconds", "review_seconds", "outcome", "assessed_by",
                   "response", "hints_used", "answer_revealed", "solution_revealed",
                   "solution_viewed"}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def independent(attempt) -> bool:
    """Solved correctly with no hint, no answer and no solution seen first."""
    return (attempt["outcome"] == "correct" and not attempt["hints_used"]
            and not attempt["answer_revealed"] and not attempt["solution_revealed"])


def assisted(attempt) -> bool:
    return bool(attempt["hints_used"] or attempt["answer_revealed"]
                or attempt["solution_revealed"])


class Store:
    def __init__(self, path: Path | str):
        self.path = Path(path) if str(path) != ":memory:" else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(_SCHEMA)
        self.db.execute("INSERT OR IGNORE INTO meta VALUES ('schema_version', ?)",
                        (str(SCHEMA_VERSION),))
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    def _update(self, table: str, allowed: set, row_id: int, fields: dict) -> None:
        unknown = set(fields) - allowed
        if unknown:
            raise KeyError(f"unknown {table} fields: {sorted(unknown)}")
        if not fields:
            return
        assignments = ", ".join(f"{name} = ?" for name in fields)
        self.db.execute(f"UPDATE {table} SET {assignments} WHERE id = ?",
                        (*fields.values(), row_id))
        self.db.commit()

    # -- sessions ----
    def create_session(self, mode: str, queue: list[str], label: str = "",
                       count_limit: int | None = None, time_limit: float | None = None,
                       settings: dict | None = None) -> int:
        stamp = now()
        cur = self.db.execute(
            "INSERT INTO sessions (mode, status, label, started_at, last_active_at, count_limit,"
            " time_limit, settings, queue) VALUES (?, 'active', ?, ?, ?, ?, ?, ?, ?)",
            (mode, label, stamp, stamp, count_limit, time_limit,
             json.dumps(settings or {}), json.dumps(queue)))
        self.db.commit()
        return cur.lastrowid

    def update_session(self, session_id: int, **fields) -> None:
        if "queue" in fields and not isinstance(fields["queue"], str):
            fields["queue"] = json.dumps(fields["queue"])
        self._update("sessions", _SESSION_FIELDS, session_id, fields)

    def session(self, session_id: int):
        return self.db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()

    def sessions(self, limit: int | None = None, since: str | None = None, status: str | None = None):
        sql, args = "SELECT * FROM sessions WHERE 1=1", []
        if since:
            sql += " AND started_at >= ?"
            args.append(since)
        if status:
            sql += " AND status = ?"
            args.append(status)
        sql += " ORDER BY started_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return self.db.execute(sql, args).fetchall()

    def active_sessions(self):
        return self.sessions(status="active")

    def delete_session(self, session_id: int) -> None:
        self.db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self.db.commit()

    # -- attempts ----
    def create_attempt(self, session_id: int, problem_id: str, seq: int) -> int:
        cur = self.db.execute(
            "INSERT INTO attempts (session_id, problem_id, seq, started_at) VALUES (?, ?, ?, ?)",
            (session_id, problem_id, seq, now()))
        self.db.commit()
        return cur.lastrowid

    def update_attempt(self, attempt_id: int, **fields) -> None:
        self._update("attempts", _ATTEMPT_FIELDS, attempt_id, fields)

    def attempt(self, attempt_id: int):
        return self.db.execute("SELECT * FROM attempts WHERE id = ?", (attempt_id,)).fetchone()

    def attempts(self, session_id: int | None = None, problem_id: str | None = None,
                 since: str | None = None, finished_only: bool = False):
        sql = ("SELECT a.*, s.mode AS session_mode FROM attempts a "
               "JOIN sessions s ON s.id = a.session_id WHERE 1=1")
        args: list = []
        if session_id is not None:
            sql += " AND a.session_id = ?"
            args.append(session_id)
        if problem_id is not None:
            sql += " AND a.problem_id = ?"
            args.append(problem_id)
        if since:
            sql += " AND a.started_at >= ?"
            args.append(since)
        if finished_only:
            sql += " AND a.outcome IS NOT NULL"
        return self.db.execute(sql + " ORDER BY a.started_at, a.id", args).fetchall()

    def latest_attempts(self) -> dict:
        """The most recent finished attempt at each problem."""
        latest: dict = {}
        for row in self.attempts(finished_only=True):
            latest[row["problem_id"]] = row
        return latest

    def revise(self, attempt_id: int, new_outcome: str, reason: str = "") -> None:
        """Correct an assessment. The earlier verdict stays on record, and the
        corrected one is always marked as self-assessed."""
        if new_outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
        row = self.attempt(attempt_id)
        if row is None:
            raise KeyError(f"no attempt {attempt_id}")
        if row["outcome"] is None:
            raise ValueError(f"Attempt {attempt_id} is still in progress and has no verdict to revise.")
        self.db.execute(
            "INSERT INTO revisions (attempt_id, changed_at, old_outcome, old_assessed_by,"
            " new_outcome, reason) VALUES (?, ?, ?, ?, ?, ?)",
            (attempt_id, now(), row["outcome"], row["assessed_by"], new_outcome, reason))
        self.db.execute("UPDATE attempts SET outcome = ?, assessed_by = 'self' WHERE id = ?",
                        (new_outcome, attempt_id))
        self.db.commit()

    def revisions(self, attempt_id: int | None = None):
        if attempt_id is None:
            return self.db.execute("SELECT * FROM revisions ORDER BY id").fetchall()
        return self.db.execute("SELECT * FROM revisions WHERE attempt_id = ? ORDER BY id",
                               (attempt_id,)).fetchall()

    # -- bookmarks, notes, views ----
    def bookmarked(self, problem_id: str) -> bool:
        return self.db.execute("SELECT 1 FROM bookmarks WHERE problem_id = ?",
                               (problem_id,)).fetchone() is not None

    def set_bookmark(self, problem_id: str, on: bool = True, reason: str | None = None) -> None:
        if on:
            self.db.execute(
                "INSERT INTO bookmarks VALUES (?, ?, ?) ON CONFLICT(problem_id) DO UPDATE SET"
                " reason = COALESCE(excluded.reason, reason)", (problem_id, now(), reason))
        else:
            self.db.execute("DELETE FROM bookmarks WHERE problem_id = ?", (problem_id,))
        self.db.commit()

    def bookmarks(self):
        return self.db.execute("SELECT * FROM bookmarks ORDER BY created_at").fetchall()

    def add_note(self, problem_id: str, text: str, attempt_id: int | None = None) -> int:
        cur = self.db.execute(
            "INSERT INTO notes (problem_id, attempt_id, created_at, text) VALUES (?, ?, ?, ?)",
            (problem_id, attempt_id, now(), text.strip()))
        self.db.commit()
        return cur.lastrowid

    def notes(self, problem_id: str | None = None):
        if problem_id is None:
            return self.db.execute("SELECT * FROM notes ORDER BY created_at, id").fetchall()
        return self.db.execute("SELECT * FROM notes WHERE problem_id = ? ORDER BY created_at, id",
                               (problem_id,)).fetchall()

    def delete_note(self, note_id: int) -> None:
        self.db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        self.db.commit()

    def record_view(self, problem_id: str) -> None:
        stamp = now()
        self.db.execute(
            "INSERT INTO views VALUES (?, ?, ?, 1) ON CONFLICT(problem_id) DO UPDATE SET"
            " last_at = excluded.last_at, count = count + 1", (problem_id, stamp, stamp))
        self.db.commit()

    def seen_ids(self) -> set[str]:
        """Problems shown in practice or attempted in a recorded session."""
        rows = self.db.execute("SELECT problem_id FROM views UNION "
                               "SELECT problem_id FROM attempts").fetchall()
        return {row[0] for row in rows}

    # -- export and backup ----
    def check_destination(self, dest: Path) -> None:
        if self.path and dest.exists() and dest.samefile(self.path):
            raise ValueError(f"{dest} is the active records database. Choose a different destination.")

    def export(self) -> dict:
        def rows(table):
            return [dict(row) for row in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]
        data = {"exported_at": now(), "schema_version": SCHEMA_VERSION}
        for table in ("sessions", "attempts", "revisions", "bookmarks", "notes", "views"):
            data[table] = rows(table)
        for session in data["sessions"]:
            for key in ("settings", "queue"):
                if session.get(key):
                    session[key] = json.loads(session[key])
        return data

    def export_csv(self) -> str:
        """One row per attempt, with its session's context."""
        out = io.StringIO()
        writer = csv.writer(out)
        cols = ["attempt_id", "session_id", "session_mode", "problem_id", "started_at",
                "ended_at", "solve_seconds", "review_seconds", "outcome", "assessed_by",
                "response", "hints_used", "answer_revealed", "solution_revealed",
                "solution_viewed", "independent"]
        writer.writerow(cols)
        for a in self.attempts():
            writer.writerow([a["id"], a["session_id"], a["session_mode"], a["problem_id"],
                             a["started_at"], a["ended_at"], round(a["solve_seconds"], 1),
                             round(a["review_seconds"], 1), a["outcome"], a["assessed_by"],
                             a["response"], a["hints_used"], a["answer_revealed"],
                             a["solution_revealed"], a["solution_viewed"],
                             int(independent(a))])
        return out.getvalue()

    def backup(self, dest: Path) -> None:
        self.check_destination(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        target = sqlite3.connect(str(dest))
        try:
            self.db.backup(target)
        finally:
            target.close()

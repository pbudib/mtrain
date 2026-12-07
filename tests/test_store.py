import csv
import io
import sqlite3

import pytest

from mtrain.store import Store, independent


def test_records_persist_across_restarts(tmp_path):
    path = tmp_path / "r.sqlite"
    store = Store(path)
    sid = store.create_session("practice", ["a", "b"], label="all", count_limit=2)
    aid = store.create_attempt(sid, "a", 0)
    store.update_attempt(aid, outcome="correct", assessed_by="self", solve_seconds=12.5,
                         hints_used=1)
    store.set_bookmark("a", True, "elegant")
    store.add_note("a", "revisit with Baire")
    store.close()

    again = Store(path)
    row = again.attempts(session_id=sid)[0]
    assert (row["problem_id"], row["outcome"], row["solve_seconds"]) == ("a", "correct", 12.5)
    assert not independent(row)                       # a hint was used
    assert again.bookmarked("a") and again.bookmarks()[0]["reason"] == "elegant"
    assert again.notes("a")[0]["text"] == "revisit with Baire"
    assert again.active_sessions()[0]["id"] == sid
    again.close()


def test_revision_keeps_the_earlier_verdict(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    sid = store.create_session("practice", ["a"])
    aid = store.create_attempt(sid, "a", 0)
    with pytest.raises(ValueError, match="still in progress"):
        store.revise(aid, "correct")
    assert not store.revisions(aid)
    store.update_attempt(aid, outcome="correct", assessed_by="auto")
    store.revise(aid, "incorrect", "misread the question")
    row = store.attempt(aid)
    assert (row["outcome"], row["assessed_by"]) == ("incorrect", "self")   # no longer "verified"
    rev = store.revisions(aid)[0]
    assert (rev["old_outcome"], rev["old_assessed_by"], rev["new_outcome"], rev["reason"]) == \
        ("correct", "auto", "incorrect", "misread the question")
    with pytest.raises(ValueError):
        store.revise(aid, "brilliant")
    with pytest.raises(KeyError):
        store.update_attempt(aid, grade=10)


def test_latest_attempt_and_seen(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    sid = store.create_session("practice", ["a", "a"])
    first = store.create_attempt(sid, "a", 0)
    store.update_attempt(first, outcome="incorrect")
    second = store.create_attempt(sid, "a", 1)
    store.update_attempt(second, outcome="correct")
    store.record_view("b")
    store.record_view("b")
    assert store.latest_attempts()["a"]["outcome"] == "correct"
    assert store.seen_ids() == {"a", "b"}


def test_export_and_backup(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    sid = store.create_session("exam", ["a"], label="Exame Sintético 2021")
    aid = store.create_attempt(sid, "a", 0)
    store.update_attempt(aid, outcome="correct", assessed_by="auto", response="B")
    data = store.export()
    assert data["sessions"][0]["queue"] == ["a"] and data["attempts"][0]["response"] == "B"
    rows = list(csv.DictReader(io.StringIO(store.export_csv())))
    assert rows[0]["problem_id"] == "a" and rows[0]["independent"] == "1"
    backup = tmp_path / "backups" / "copy.sqlite"
    store.backup(backup)
    copy = sqlite3.connect(backup)
    assert copy.execute("SELECT label FROM sessions").fetchone()[0] == "Exame Sintético 2021"


def test_deleting_a_session_removes_its_attempts(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    sid = store.create_session("practice", ["a"])
    store.create_attempt(sid, "a", 0)
    store.delete_session(sid)
    assert store.attempts() == [] and store.sessions() == []

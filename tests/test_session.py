"""Sessions driven by scripted keys and a fake monotonic clock."""
import pytest

from conftest import output
from mtrain.session import (Session, Stopwatch, check_choices, check_short_answer,
                            parse_choice_response)
from mtrain.store import independent


def run(app, mode, ids, **kw):
    session = Session(app, mode, list(ids), **kw)
    code = session.run()
    return session, code


def attempts(app):
    return {a["problem_id"]: a for a in app.store.attempts()}


def test_turning_pages_and_refocusing_the_statement(make_app, clock, monkeypatch):
    app = make_app(["h", clock.advance(7), "\x0c", "k", "v", "q"])
    app.keys.interactive = app.renderer.term.is_tty = True
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setenv("LINES", "24")
    session, _ = run(app, "practice", ["syn-uniform", "syn-parts"], record=True)
    pages = output(app).split("\n" * 24 + "\x1b[H\x1b[J")
    assert len(pages) == 4
    assert "Problem 1" in pages[0] and "Hint 1 of 2" in pages[0]
    assert "Problem 1" in pages[1] and "Hint 1 of 2" not in pages[1]
    assert "Problem 2" in pages[2] and "Problem 1" in pages[3]
    first = session.states[0]
    assert first.visits == 2 and first.hints_used == 1 and first.solve.elapsed == 7


@pytest.mark.parametrize("interactive,tty,term,auto,breaks", [
    (False, True, "xterm", True, 0), (True, False, "xterm", True, 0),
    (True, True, "dumb", True, 0), (True, True, "xterm", False, 1),
])
def test_page_breaks_require_an_interactive_terminal(make_app, monkeypatch,
                                                      interactive, tty, term, auto, breaks):
    app = make_app(["n", "\x0c", "q"])
    app.keys.interactive, app.renderer.term.is_tty = interactive, tty
    app.cfg.values["ui"]["clear_between_questions"] = auto
    monkeypatch.setenv("TERM", term)
    run(app, "view", ["syn-uniform", "syn-parts"])
    assert output(app).count("\x1b[H") == breaks


# -- assessment helpers -----------------------------------------------------

def test_choice_parsing(make_app):
    bank = make_app().bank
    single, multi = bank.by_id["syn-ciclico"], bank.by_id["syn-afirmacoes"]
    assert parse_choice_response(single, " b ") == ["B"]
    assert parse_choice_response(single, "(B)") == ["B"]
    assert parse_choice_response(multi, "a c") == ["a", "c"]
    assert parse_choice_response(multi, "AC") == ["a", "c"]
    assert parse_choice_response(multi, "a, c, a") == ["a", "c"]
    assert parse_choice_response(multi, "none") == []
    for bad in ("z", "ab", "none", ""):
        with pytest.raises(ValueError):
            parse_choice_response(single, bad)
    assert check_choices(multi, ["c", "a"]) and not check_choices(multi, ["a"])
    assert not check_choices(multi, ["a", "b", "c"])


def test_short_answers_are_checked_only_when_reliable(make_app):
    p = make_app().bank.by_id["syn-short"]
    assert check_short_answer(p, " 1/2 ") is True
    assert check_short_answer(p, "0.50") is True          # same number, different spelling
    assert check_short_answer(p, "2/4") is True
    assert check_short_answer(p, "1/3") is False          # both plain numbers, and different
    assert check_short_answer(p, r"\frac{1}{2}") is None  # equivalent, but not decidable here
    assert check_short_answer(p, "one half") is None


def test_stopwatch(clock):
    w = Stopwatch(clock)
    w.start(); clock.t += 5; w.stop(); clock.t += 100; w.start(); clock.t += 2
    assert w.elapsed == 7 and w.running
    w.stop()
    assert w.elapsed == 7 and not w.running


# -- unrecorded -------------------------------------------------------------

def test_random_mode_records_no_performance(make_app):
    app = make_app(["n", "h", "n", "q"])
    session, code = run(app, "random", ["syn-uniform", "syn-parts", "syn-short"])
    assert code == 0
    assert app.store.sessions() == [] and app.store.attempts() == []
    assert app.store.seen_ids() == {"syn-uniform", "syn-parts", "syn-short"}   # merely "seen"
    assert "Not recorded" in output(app)


def test_unrecorded_practice_can_assess_without_saving(make_app):
    app = make_app(["a", "B", "n", "a", "c", "n"])
    session, _ = run(app, "practice", ["syn-ciclico", "syn-parts"], count_limit=2)
    assert app.store.attempts() == []
    assert [st.outcome for st in session.states.values()] == ["correct", "correct"]
    text = output(app)
    assert "1 checked against a stored key · 1 by your own judgement" in text


def test_session_does_not_repeat_until_pool_is_exhausted(make_app):
    ids = ["syn-uniform", "syn-parts", "syn-short"]
    app = make_app(["n", "n", "n", "n", "n", "n"])        # the 4th input answers "go round again?"
    session = Session(app, "practice", list(ids))
    session.keys.inputs = ["n", "n", "n", "y", "n", "n", "q"]
    session.run()
    shown = [session.states[i].problem.id for i in sorted(session.states)]
    assert sorted(shown[:3]) == sorted(ids)               # each exactly once first
    assert len(shown) == 6 and shown[3] != shown[2]
    assert "been through all 3 problems" in output(app)


def test_declining_to_repeat_ends_the_session(make_app):
    app = make_app(["n", "n", "N"])
    session, _ = run(app, "practice", ["syn-uniform", "syn-parts"])
    assert len(session.states) == 2


# -- recorded ---------------------------------------------------------------

def test_multiple_choice_is_checked_automatically(make_app, clock):
    app = make_app([clock.advance(60), "a", "B", "n", clock.advance(30), "a", "A", "n"])
    session, _ = run(app, "practice", ["syn-ciclico", "syn-ciclico"], record=True, count_limit=2)
    rows = app.store.attempts()
    assert [(r["outcome"], r["assessed_by"], r["response"]) for r in rows] == \
        [("correct", "auto", "B"), ("incorrect", "auto", "A")]
    assert rows[0]["solve_seconds"] == 60 and rows[1]["solve_seconds"] == 30
    text = output(app)
    assert "✓ Correct" in text and "✗ Incorrect" in text
    assert "Solution\n" not in text           # marking it wrong does not reveal the solution
    assert app.store.session(session.session_id)["status"] == "completed"


def test_multiple_select(make_app):
    app = make_app(["a", "a c", "n", "a", "a", "n"])
    run(app, "practice", ["syn-afirmacoes", "syn-afirmacoes"], record=True, count_limit=2)
    assert [r["outcome"] for r in app.store.attempts()] == ["correct", "incorrect"]


def test_missing_key_falls_back_to_self_assessment(make_app):
    app = make_app(["a", "u", "n"])
    run(app, "practice", ["syn-sem-gabarito"], record=True, count_limit=1)
    row = app.store.attempts()[0]
    assert (row["outcome"], row["assessed_by"]) == ("uncertain", "self")
    assert "No answer key is stored" in output(app)


def test_short_answer_undecidable_goes_to_self_assessment(make_app):
    app = make_app(["a", r"\frac12", "c", "n", "a", "1/3", "n"])
    run(app, "practice", ["syn-short", "syn-short"], record=True, count_limit=2)
    rows = app.store.attempts()
    assert (rows[0]["outcome"], rows[0]["assessed_by"]) == ("correct", "self")
    assert rows[0]["answer_revealed"] and not independent(rows[0])
    assert (rows[1]["outcome"], rows[1]["assessed_by"]) == ("incorrect", "auto")
    assert "cannot be checked reliably" in output(app)


def test_assistance_is_tracked_separately_from_correctness(make_app):
    app = make_app([
        "a", "c", "n",                    # unaided
        "h", "a", "c", "n",               # one hint, then correct
        "s", "a", "c", "n",               # solution first, then "correct"
        "a", "c", "s", "h", "n",          # correct, solution and hint read afterwards
    ])
    run(app, "practice", ["syn-uniform"] * 4, record=True, count_limit=4)
    rows = app.store.attempts()
    assert [independent(r) for r in rows] == [True, False, False, True]
    assert rows[1]["hints_used"] == 1 and not rows[1]["solution_revealed"]
    assert rows[2]["solution_revealed"] == 1 and rows[2]["solution_viewed"] == 1
    assert rows[3]["hints_used"] == 0 and rows[3]["solution_revealed"] == 0
    assert rows[3]["solution_viewed"] == 1
    assert all(r["assessed_by"] == "self" for r in rows)
    assert "3 by your own judgement" not in output(app)   # all four are self-assessed
    assert "(2 unaided, 2 with help)" in output(app)


def test_hints_are_progressive_and_answer_reveal_is_recorded(make_app):
    app = make_app(["h", "h", "h", "r", "a", "p", "n"])
    run(app, "practice", ["syn-uniform"], record=True, count_limit=1)
    row = app.store.attempts()[0]
    assert row["hints_used"] == 2 and row["answer_revealed"] == 1 and row["outcome"] == "partial"
    text = output(app)
    assert text.index("Hint 1 of 2") < text.index("Hint 2 of 2") < text.index("No more hints")


def test_missing_solution_is_stated(make_app):
    app = make_app(["s", "r", "h", "k"])
    run(app, "practice", ["syn-unclassified"], record=True, count_limit=1)
    text = output(app)
    assert "no stored solution" in text                        # in the header
    assert "No solution is stored for this problem." in text   # on request
    assert "No answer is stored" in text and "No hints are stored" in text
    row = app.store.attempts()[0]
    assert row["outcome"] == "skipped" and not row["solution_revealed"]


def test_recorded_session_requires_a_verdict_or_a_skip(make_app):
    app = make_app(["n", "k"])
    run(app, "practice", ["syn-parts"], record=True, count_limit=1)
    assert "Not assessed yet" in output(app)
    assert app.store.attempts()[0]["outcome"] == "skipped"


def test_solving_time_excludes_pauses_and_reading(make_app, clock):
    app = make_app([
        clock.advance(100),
        "p", clock.advance(1000), "x",       # paused for 1000 s; any key resumes
        clock.advance(20),
        "a", "c",                            # solved after 120 s of work
        clock.advance(50), "s",              # then 50 s (and more) reading
        clock.advance(10), "n",
    ])
    session, _ = run(app, "practice", ["syn-uniform"], record=True, count_limit=1)
    row = app.store.attempts()[0]
    assert row["solve_seconds"] == 120
    assert row["review_seconds"] == 60
    assert app.store.session(session.session_id)["active_seconds"] == 180
    assert "Paused" in output(app) and "Resumed" in output(app)


def test_opening_the_solution_stops_the_solving_clock(make_app, clock):
    app = make_app([clock.advance(40), "s", clock.advance(300), "a", "i", "n"])
    run(app, "practice", ["syn-uniform"], record=True, count_limit=1)
    row = app.store.attempts()[0]
    assert row["solve_seconds"] == 40 and row["review_seconds"] == 300
    assert row["solution_revealed"] == 1 and row["outcome"] == "incorrect"


def test_time_limit_lets_the_current_problem_finish(make_app, clock):
    app = make_app([clock.advance(50), "a", "c", "n",
                    clock.advance(70), "a", "c", "n",      # limit passes during problem 2
                    "a", "c", "n"])
    session, _ = run(app, "practice", ["syn-uniform", "syn-parts", "syn-short"],
                     record=True, time_limit=100)
    assert len(app.store.attempts()) == 2                  # the third was never started
    assert "Time limit reached" in output(app)
    assert app.store.session(session.session_id)["status"] == "completed"


def test_time_limit_can_be_waived(make_app, clock):
    app = make_app([clock.advance(150), "x", "a", "c", "n", "a", "c", "n", "q"])
    run(app, "practice", ["syn-uniform", "syn-parts"], record=True, time_limit=100)
    assert len(app.store.attempts()) == 2 and "Time limit lifted" in output(app)


def test_waived_limit_stays_waived_after_resume(make_app, clock):
    app = make_app()
    app.keys = Interrupting([clock.advance(150), "x"])
    session, code = run(app, "practice", ["syn-uniform", "syn-parts"], record=True,
                        count_limit=2, time_limit=100)
    assert code == 130
    again = make_app(["k", "k"])
    assert Session.resume(again, again.store.session(session.session_id)).run() == 0
    assert len(again.store.attempts()) == 2


def test_finishing_preserves_when_each_attempt_ended(make_app, clock, monkeypatch):
    monkeypatch.setattr("mtrain.session.now", lambda: str(clock()))
    app = make_app(["k", clock.advance(15), "q", "y"])
    session, _ = run(app, "practice", ["syn-uniform", "syn-parts"], record=True, count_limit=2)
    first, last = app.store.attempts()
    assert float(last["ended_at"]) - float(first["ended_at"]) == 15
    assert app.store.session(session.session_id)["status"] == "ended-early"


def test_ending_early_marks_the_open_problem_abandoned(make_app):
    app = make_app(["a", "c", "n", "q", "y"])
    session, _ = run(app, "practice", ["syn-uniform", "syn-parts", "syn-short"],
                     record=True, count_limit=3)
    assert [r["outcome"] for r in app.store.attempts()] == ["correct", "abandoned"]
    assert app.store.session(session.session_id)["status"] == "ended-early"


def test_bookmarks_and_notes_work_in_any_mode(make_app):
    app = make_app(["b", "w", "elegant use of compactness", "q"])
    run(app, "random", ["syn-uniform"])
    assert app.store.bookmarked("syn-uniform")
    assert app.store.notes("syn-uniform")[0]["text"] == "elegant use of compactness"
    assert app.bank.by_id["syn-uniform"].notes == ""      # the problem file is untouched


def test_assessment_can_be_changed_and_history_is_kept(make_app):
    app = make_app(["a", "c", "a", "y", "p", "n"])
    run(app, "practice", ["syn-parts"], record=True, count_limit=1)
    row = app.store.attempts()[0]
    assert row["outcome"] == "partial"
    revisions = app.store.revisions(row["id"])
    assert [(r["old_outcome"], r["new_outcome"]) for r in revisions] == [("correct", "partial")]


# -- interruption and resumption --------------------------------------------

class Interrupting:
    """Scripted keys that simulate Ctrl+C when the script runs out."""
    interactive = False

    def __init__(self, inputs):
        self.inputs = list(inputs)

    def key(self, timeout=None):
        if not self.inputs:
            raise KeyboardInterrupt
        value = self.inputs.pop(0)
        if callable(value):
            value()
            return None
        return value

    def line(self, prompt=""):
        return self.inputs.pop(0)

    def confirm(self, question, default=False):
        return True


def test_interrupted_session_survives_and_resumes(make_app, clock):
    app = make_app()
    app.keys = Interrupting(["a", "c", "n", clock.advance(45), "h"])
    session = Session(app, "practice", ["syn-uniform", "syn-parts", "syn-short"],
                      record=True, count_limit=3)
    assert session.run() == 130
    sid = session.session_id
    row = app.store.session(sid)
    assert row["status"] == "active"
    saved = app.store.attempts(session_id=sid)
    assert saved[0]["outcome"] == "correct"
    assert saved[1]["outcome"] is None and saved[1]["solve_seconds"] == 45
    assert saved[1]["hints_used"] == 1
    app.store.close()

    # A new process: reopen the database from disk and carry on.
    again = make_app([clock.advance(15), "a", "c", "n", "a", "1/2", "n"])
    row = again.store.active_sessions()[0]
    resumed = Session.resume(again, row)
    assert resumed.pos == 1
    assert resumed.run() == 0
    rows = again.store.attempts(session_id=sid)
    assert [r["outcome"] for r in rows] == ["correct", "correct", "correct"]
    assert rows[1]["solve_seconds"] == 60                 # 45 s before + 15 s after
    assert rows[1]["hints_used"] == 1                     # the hint is still on record
    assert again.store.session(sid)["status"] == "completed"
    assert again.store.active_sessions() == []


def test_resume_after_opening_solution_continues_reading_timer(make_app, clock):
    app = make_app()
    app.keys = Interrupting([clock.advance(30), "s", clock.advance(5)])
    session = Session(app, "practice", ["syn-uniform"], record=True, count_limit=1)
    assert session.run() == 130
    app.close()

    clock.t += 600  # Time with the app closed.
    again = make_app([clock.advance(15), "a", "c", "n"])
    assert Session.resume(again, again.store.active_sessions()[0]).run() == 0
    attempt, = again.store.attempts()
    assert attempt["solve_seconds"] == 30
    assert attempt["review_seconds"] == 20


def test_progress_is_written_as_it_happens(make_app, clock):
    """Nothing waits for the end of the session to reach the disk."""
    app = make_app()
    seen = {}

    def peek():
        other = make_app()
        seen["rows"] = [dict(r) for r in other.store.attempts()]

    app.keys.inputs = ["a", "c", "n", clock.advance(30), peek, "q", "y"]
    run(app, "practice", ["syn-uniform", "syn-parts"], record=True, count_limit=2)
    assert seen["rows"][0]["outcome"] == "correct"
    assert seen["rows"][1]["outcome"] is None and seen["rows"][1]["solve_seconds"] >= 30


# -- examination ------------------------------------------------------------

def test_exam_hides_feedback_until_submission(make_app):
    ids = ["syn-ciclico", "syn-afirmacoes", "syn-sem-gabarito"]
    app = make_app(["a", "A", "s", "r", "h", "n",      # wrong answer; reveals are refused
                    "a", "a c", "n",
                    "v", "g", "1", "a", "B",           # go back and change the first answer
                    "q", "y",                          # submit
                    "c"])                              # self-assess the keyless question
    session, _ = run(app, "exam", ids, record=True)
    text = output(app)
    before_submit = text[:text.index("cannot be checked by machine")]
    assert "✓" not in before_submit and "Incorrect" not in before_submit
    assert "stay hidden until you submit" in before_submit
    assert "Answer recorded: A" in before_submit
    rows = attempts(app)
    assert (rows["syn-ciclico"]["outcome"], rows["syn-ciclico"]["response"]) == ("correct", "B")
    assert rows["syn-afirmacoes"]["outcome"] == "correct"
    assert (rows["syn-sem-gabarito"]["outcome"], rows["syn-sem-gabarito"]["assessed_by"]) == \
        ("correct", "self")
    assert "not the examination's official grading" in text
    assert "2 of 2 answered questions correct" in text
    assert app.store.session(session.session_id)["mode"] == "exam"


def test_exam_blank_answers_are_skipped_not_wrong(make_app):
    app = make_app(["q", "y", "k"])
    run(app, "exam", ["syn-ciclico", "syn-sem-gabarito"], record=True)
    rows = attempts(app)
    assert rows["syn-ciclico"]["outcome"] == "skipped"
    assert rows["syn-sem-gabarito"]["outcome"] == "skipped"


def test_interrupted_exam_grading_resumes_after_submission(make_app, clock):
    app = make_app()
    app.keys = Interrupting([clock.advance(30), "a", "B", "n", "q", "c"])
    session, code = run(app, "exam", ["syn-ciclico", "syn-uniform", "syn-parts"], record=True)
    assert code == 130
    again = make_app([clock.advance(50), "p"])
    resumed = Session.resume(again, again.store.session(session.session_id))
    assert resumed.run() == 0
    rows = again.store.attempts()
    assert [a["outcome"] for a in rows] == ["correct", "correct", "partial"]
    assert "2 shown" in output(again)
    assert again.store.session(session.session_id)["active_seconds"] == 30


def test_resuming_with_the_wrong_bank_keeps_the_session(make_app):
    app = make_app()
    sid = app.store.create_session("exam", ["other-bank-question"])
    with pytest.raises(ValueError, match="select the original bank"):
        Session.resume(app, app.store.session(sid))
    assert app.store.session(sid)["status"] == "active"

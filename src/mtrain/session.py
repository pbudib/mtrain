"""Showing problems and running sessions: random, practice, review, exam.

A session walks a queue of problems. For each one it keeps an AttemptState:
what was revealed, how it was assessed, and two stopwatches — time spent
solving, and time spent afterwards reading the answer or solution. Recorded
sessions write that state to the store as it changes; unrecorded ones keep it
in memory for the closing summary and then forget it.
"""
from __future__ import annotations

import json
import random
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from .bank import Problem
from .config import format_duration
from .store import independent, now

SELF_OUTCOMES = {"c": "correct", "p": "partial", "i": "incorrect", "u": "uncertain"}
MARKS = {"correct": "✓", "partial": "◐", "incorrect": "✗", "uncertain": "?",
         "skipped": "–", "abandoned": "–", None: "·"}


# -- assessment -------------------------------------------------------------

def parse_choice_response(problem: Problem, response: str) -> list[str]:
    """Turn 'a', 'A C', 'a,c' or 'ac' into choice labels. Raises ValueError
    with a message for the user when the response names no known choice."""
    labels = {label.lower(): label for label, _ in problem.choices}
    text = response.strip().lower()
    if text in ("none", "nenhuma", "0", "-", "∅"):
        if problem.type != "multiple-select":
            raise ValueError("this problem has exactly one correct choice")
        return []
    parts = [part for part in re.split(r"[\s,;/+]+", text.strip("()")) if part]
    if len(parts) == 1 and parts[0] not in labels:
        parts = list(parts[0])              # "ac" -> a, c
    parts = [part.strip("()") for part in parts]
    unknown = [part for part in parts if part not in labels]
    if not parts or unknown:
        raise ValueError(f"choose among {', '.join(labels.values())}")
    chosen = list(dict.fromkeys(labels[part] for part in parts))
    if problem.type == "multiple-choice" and len(chosen) != 1:
        raise ValueError("this problem has exactly one correct choice")
    return chosen


def check_choices(problem: Problem, chosen: list[str]) -> bool:
    return set(chosen) == set(problem.correct_choices or [])


def _number(text: str) -> Fraction | None:
    text = text.replace(",", ".") if re.fullmatch(r"-?\d+,\d+", text) else text
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def _normalize_answer(text: str) -> str:
    text = text.strip().strip("$").strip().rstrip(".")
    text = text.replace("−", "-").replace("–", "-").replace("\\,", "")
    return re.sub(r"\s+", "", text).casefold()


def check_short_answer(problem: Problem, response: str) -> bool | None:
    """True: matches a stored answer. False: both are plain numbers and they
    differ. None: cannot tell — equivalent expressions may be written in many
    ways, so anything else is left to the user's own judgement."""
    given = _normalize_answer(response)
    accepted = [_normalize_answer(a) for a in problem.accepted_answers]
    if given in accepted:
        return True
    value = _number(given)
    numbers = [_number(a) for a in accepted]
    if value is not None and numbers and all(n is not None for n in numbers):
        return value in numbers
    return None


# -- timing -----------------------------------------------------------------

class Stopwatch:
    def __init__(self, clock, initial: float = 0.0):
        self.clock = clock
        self.total = float(initial)
        self.since: float | None = None

    @property
    def running(self) -> bool:
        return self.since is not None

    def start(self) -> None:
        if self.since is None:
            self.since = self.clock()

    def stop(self) -> None:
        if self.since is not None:
            self.total += self.clock() - self.since
            self.since = None

    @property
    def elapsed(self) -> float:
        return self.total + (self.clock() - self.since if self.since is not None else 0.0)


# -- showing a problem ------------------------------------------------------

def print_header(app, p: Problem, extra: str = "") -> None:
    r = app.renderer
    topics = " · ".join(app.bank.topics.path_title(t) for t in p.topic_list)
    r.write(r.style(topics, "bold"))
    source = p.source_label()
    r.write(r.style(" · ".join(x for x in (source, p.type, p.id) if x), "dim"))
    remarks = []
    if extra:
        remarks.append(extra)
    if isinstance(p.difficulty, int):
        remarks.append(f"difficulty {p.difficulty}")
    if app.store.bookmarked(p.id):
        remarks.append("★ bookmarked")
    if p.status != "ok":
        remarks.append(f"text {p.status}")
    if remarks:
        r.write(r.style(" · ".join(remarks), "dim"))
    r.rule()


def print_statement(app, p: Problem) -> None:
    r = app.renderer
    r.bank_root = app.bank.root
    r.problem_dir = Path(p.path).parent if p.path else None
    r.refresh_theme()
    if p.title:
        r.write(r.style(p.title, "bold"))
        r.write()
    r.markdown(p.statement)
    if p.choices:
        r.write()
        for label, body in p.choices:
            r.markdown(body, indent=6, first_prefix=f"({label}) ".rjust(6))
    if p.status == "needs-review":
        r.write()
        r.write(r.style("This text is an unreviewed PDF extraction; formulas may be damaged. "
                        "Press o for the original.", "warn"))


def availability(p: Problem) -> str:
    bits = []
    bits.append(f"{len(p.hints)} hint{'s' if len(p.hints) != 1 else ''}" if p.hints else "no hints")
    if p.type in ("multiple-choice", "multiple-select", "short-answer"):
        bits.append("answer key: checked automatically" if p.auto_checkable
                    else "no answer key: self-assessed")
    else:
        bits.append("answer stored" if p.has_answer else "no stored answer")
    bits.append("solution stored" if p.has_solution else "no stored solution")
    return " · ".join(bits)


def print_answer(app, p: Problem) -> bool:
    r = app.renderer
    if not p.has_answer:
        r.write(r.style("No answer is stored for this problem.", "dim"))
        return False
    r.write(r.style("Answer", "bold"))
    key = p.correct_choices
    if key is not None:
        status = p.answer.get("status")
        text = ", ".join(key) if key else "none of the choices"
        r.write(f"  {text}" + (r.style(f"  ({status} key)", "dim") if status else ""))
    for accepted in ([] if key is not None else p.accepted_answers[:1]):
        r.markdown(accepted, indent=2)
    if p.answer_text.strip():
        r.markdown(p.answer_text, indent=2)
    if p.answer.get("note"):
        r.markdown(str(p.answer["note"]), indent=2)
    return True


def print_solution(app, p: Problem) -> bool:
    r = app.renderer
    if not p.has_solution:
        r.write(r.style("No solution is stored for this problem.", "dim"))
        return False
    r.write(r.style("Solution", "bold"))
    r.markdown(p.solution, indent=2)
    if p.references.strip():
        r.write()
        r.write(r.style("References", "bold"))
        r.markdown(p.references, indent=2)
    return True


def open_source(app, p: Problem) -> None:
    r = app.renderer
    src = p.source
    target = None
    if src.get("file"):
        for base in (app.bank.root, Path.cwd()):
            candidate = (Path(base) / str(src["file"])).resolve()
            if candidate.is_file():
                target = candidate
                break
    pages = src.get("pages")
    page_note = f" (page {', '.join(map(str, pages))})" if isinstance(pages, list) and pages else ""
    if target is None:
        if src.get("url"):
            r.write(f"Source: {src['url']}{page_note}")
        else:
            r.write(r.style("No source file or URL is recorded for this problem.", "dim"))
        return
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    try:
        subprocess.Popen([opener, str(target)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        r.write(f"Opened {target.name}{page_note}")
    except OSError:
        r.write(f"Source file: {target}{page_note}")


def show_problem(app, p: Problem, answer: bool = False, solution: bool = False,
                 hints: bool = False) -> None:
    """Non-interactive display, for `mtrain show`."""
    r = app.renderer
    print_header(app, p, availability(p))
    print_statement(app, p)
    if hints and p.hints:
        for i, hint in enumerate(p.hints, 1):
            r.write()
            r.write(r.style(f"Hint {i} of {len(p.hints)}", "bold"))
            r.markdown(hint, indent=2)
    if answer:
        r.write()
        print_answer(app, p)
    if solution:
        r.write()
        print_solution(app, p)
    if p.notes.strip() and (answer or solution):
        r.write()
        r.write(r.style("Notes on the source", "bold"))
        r.markdown(p.notes, indent=2)
    r.rule()


# -- sessions ---------------------------------------------------------------

@dataclass
class AttemptState:
    problem: Problem
    seq: int
    solve: Stopwatch
    review: Stopwatch
    attempt_id: int | None = None
    outcome: str | None = None
    assessed_by: str | None = None
    response: str | None = None
    hints_shown: int = 0
    hints_used: int = 0             # hints seen before the assessment
    answer_revealed: bool = False   # before the assessment
    solution_revealed: bool = False  # before the assessment
    solution_viewed: bool = False
    visits: int = 0
    ended_at: str | None = None

    @property
    def assessed(self) -> bool:
        return self.outcome is not None

    def as_row(self) -> dict:
        return {"outcome": self.outcome, "assessed_by": self.assessed_by,
                "hints_used": self.hints_used, "answer_revealed": int(self.answer_revealed),
                "solution_revealed": int(self.solution_revealed),
                "solve_seconds": self.solve.elapsed, "review_seconds": self.review.elapsed,
                "problem_id": self.problem.id}


class Interrupted(Exception):
    """Ctrl+C inside a session."""


@dataclass
class Session:
    app: object
    mode: str                                 # random | practice | review | exam | view
    queue: list[str]
    record: bool = False
    count_limit: int | None = None
    time_limit: float | None = None           # seconds of active time
    label: str = ""
    settings: dict = field(default_factory=dict)
    rng: random.Random = field(default_factory=random.Random)
    session_id: int | None = None
    pos: int = 0
    states: dict = field(default_factory=dict)
    submitted: bool = False
    time_up: bool = False
    limit_waived: bool = False
    _last_checkpoint: float = 0.0
    _prompt_drawn: bool = False

    def __post_init__(self):
        self.clock = self.app.clock
        self.active = Stopwatch(self.clock)
        self.r = self.app.renderer
        self.keys = self.app.keys
        self.store = self.app.store
        self.exam = self.mode == "exam"
        self.view = self.mode == "view"           # browsing: nothing is recorded or tallied
        timer = self.app.cfg.values["ui"]["timer"]
        self.timer = timer if timer in ("live", "static", "off") else "live"
        self.show_timer = self.record or self.time_limit is not None

    # -- creation / resumption ----
    def begin(self) -> None:
        if self.record and self.session_id is None:
            self.session_id = self.store.create_session(
                self.mode, self.queue, self.label, self.count_limit, self.time_limit,
                self.settings)

    @classmethod
    def resume(cls, app, row) -> "Session":
        queue = json.loads(row["queue"] or "[]")
        missing = [pid for pid in dict.fromkeys(queue) if pid not in app.bank.by_id]
        if missing:
            raise ValueError(f"Session #{row['id']} needs problems missing from {app.bank.root}: "
                             f"{', '.join(missing)}. Restore them or select the original bank.")
        session = cls(app, row["mode"], queue, record=True, count_limit=row["count_limit"],
                      time_limit=row["time_limit"], label=row["label"] or "",
                      settings=json.loads(row["settings"] or "{}"), session_id=row["id"])
        session.active = Stopwatch(app.clock, row["active_seconds"])
        attempts = app.store.attempts(session_id=row["id"])
        # Older recordings first saved the submission phase by writing verdicts.
        session.submitted = session.exam and (session.settings.get("submitted", False)
                                              or any(a["outcome"] is not None for a in attempts))
        session.limit_waived = session.settings.get("limit_waived", False)
        shown = set(session.settings.get("shown", range(len(queue))))
        session.pos = min(row["position"], max(0, len(queue) - 1)) if queue else 0
        for a in attempts:
            problem = app.bank.by_id.get(a["problem_id"])
            if problem is None:
                continue
            st = AttemptState(problem, a["seq"], Stopwatch(app.clock, a["solve_seconds"]),
                              Stopwatch(app.clock, a["review_seconds"]), attempt_id=a["id"],
                              outcome=a["outcome"], assessed_by=a["assessed_by"],
                              response=a["response"], hints_shown=a["hints_used"],
                              hints_used=a["hints_used"],
                              answer_revealed=bool(a["answer_revealed"]),
                              solution_revealed=bool(a["solution_revealed"]),
                              solution_viewed=bool(a["solution_viewed"]), visits=int(a["seq"] in shown),
                              ended_at=a["ended_at"])
            session.states[a["seq"]] = st
        # Continue with the first problem that has no verdict yet.
        if not session.exam:
            while session.pos in session.states and session.states[session.pos].assessed \
                    and session.pos < len(queue):
                session.pos += 1
        return session

    # -- persistence ----
    def persist(self, st: AttemptState | None = None, final: bool = False) -> None:
        if not self.record:
            return
        if st is not None and st.attempt_id is not None:
            fields = dict(solve_seconds=st.solve.elapsed, review_seconds=st.review.elapsed,
                          outcome=st.outcome, assessed_by=st.assessed_by, response=st.response,
                          hints_used=st.hints_used, answer_revealed=int(st.answer_revealed),
                          solution_revealed=int(st.solution_revealed),
                          solution_viewed=int(st.solution_viewed))
            if final and (not self.exam or self.submitted) and st.ended_at is None:
                st.ended_at = now()
                fields["ended_at"] = st.ended_at
            self.store.update_attempt(st.attempt_id, **fields)
        self.store.update_session(self.session_id, active_seconds=self.active.elapsed,
                                  last_active_at=now(), position=self.pos, queue=self.queue)
        self._last_checkpoint = self.clock()

    def tick(self, st: AttemptState | None) -> None:
        """Called about once a second while waiting for a key."""
        if self.record and self.clock() - self._last_checkpoint >= 10:
            self.persist(st)
        if (self.time_limit is not None and not self.time_up and not self.limit_waived
                and self.active.elapsed >= self.time_limit):
            self.time_up = True
            self.say(self.r.style(
                f"Time limit reached ({format_duration(self.time_limit)}). "
                + ("Finish this problem; the session ends after it. " if not self.exam else
                   "Submit with q when you are ready. ")
                + "Press x to carry on without a limit.", "warn"))

    # -- output ----
    def say(self, text: str = "") -> None:
        self.clear_prompt()
        self.r.write(text)

    def clear_prompt(self) -> None:
        if self._prompt_drawn:
            self.r.out.write("\r\x1b[K")
            self._prompt_drawn = False

    def draw_prompt(self, st: AttemptState | None) -> None:
        if not self.r.term.is_tty:
            return
        parts = []
        if self.show_timer and self.timer != "off":
            session_time = format_duration(self.active.elapsed, short=True)
            if self.time_limit is not None and not self.limit_waived:
                session_time += " / " + format_duration(self.time_limit, short=True)
            if st is not None and len(self.states) > 1:
                parts.append("problem " + format_duration(
                    st.solve.elapsed + st.review.elapsed, short=True))
            parts.append(("session " if parts else "") + session_time)
        text = self.r.style(" · ".join(parts), "dim") + (" " if parts else "") + "› "
        self.r.out.write("\r\x1b[K" + text)
        self.r.out.flush()
        self._prompt_drawn = True

    def wait_key(self, st: AttemptState | None) -> str:
        live = self.show_timer and self.timer == "live" and self.r.term.is_tty
        self.draw_prompt(st)
        while True:
            try:
                key = self.keys.key(timeout=1.0 if live else 5.0)
            except KeyboardInterrupt:
                self.clear_prompt()
                raise Interrupted from None
            if key == "eof" and getattr(self.keys, "exhausted", False):
                self.clear_prompt()        # piped input ran out: stop as if interrupted
                raise Interrupted
            self.tick(st)
            if key is not None:
                self.clear_prompt()
                return key
            if live or not self._prompt_drawn:
                self.draw_prompt(st)

    # -- the queue ----
    def done_count(self) -> int:
        return sum(1 for st in self.states.values() if st.assessed and st.outcome != "abandoned")

    def target(self) -> int | None:
        if self.exam or self.view:
            return len(self.queue)
        if self.count_limit:
            return self.count_limit
        return None

    def more_to_come(self) -> bool:
        """Is there a problem at self.pos to present? May extend the queue
        with a fresh round when the pool is used up and the user agrees."""
        if self.exam or self.view:
            return 0 <= self.pos < len(self.queue)
        if self.count_limit and self.pos >= self.count_limit:
            return False
        if self.time_up and not self.limit_waived:
            return False
        if self.pos < len(self.queue):
            return True
        pool = list(dict.fromkeys(self.queue))
        if not pool:
            return False
        self.say(f"You have been through all {len(pool)} problems in this selection.")
        if not self.keys.confirm("Go round again?", default=False):
            return False
        last = self.queue[-1]
        self.rng.shuffle(pool)
        if len(pool) > 1 and pool[0] == last:
            pool[0], pool[-1] = pool[-1], pool[0]
        self.queue += pool
        return True

    def state_at(self, index: int) -> AttemptState:
        if index not in self.states:
            problem = self.app.bank.by_id[self.queue[index]]
            st = AttemptState(problem, index, Stopwatch(self.clock), Stopwatch(self.clock))
            if self.record:
                st.attempt_id = self.store.create_attempt(self.session_id, problem.id, index)
            self.states[index] = st
        return self.states[index]

    # -- running ----
    def run(self) -> int:
        self.begin()
        if not self.submitted:
            self.active.start()
        self._last_checkpoint = self.clock()
        # Practice, review and exams print their setup just before the first problem.
        fresh_page = self.view or self.mode == "random"
        try:
            while not self.submitted and self.more_to_come():
                st = self.state_at(self.pos)
                action = self.present(st, fresh_page=fresh_page)
                fresh_page = True
                if action == "quit":
                    break
                if action == "prev":
                    self.pos = max(0, self.pos - 1)
                elif isinstance(action, int):
                    self.pos = action
                else:
                    self.pos += 1
                self.persist()
            self.finish()
        except (Interrupted, KeyboardInterrupt):
            return self.interrupted()
        return 0

    def interrupted(self) -> int:
        for st in self.states.values():
            st.solve.stop()
            st.review.stop()
        self.active.stop()
        self.r.write()
        if self.record:
            self.persist(self.states.get(self.pos))
            self.r.write(f"Interrupted. Session #{self.session_id} is saved as it stands; "
                         f"`mtrain resume` continues it.")
        return 130

    def present(self, st: AttemptState, *, fresh_page: bool):
        p = st.problem
        st.visits += 1
        if not self.view and (not self.exam or st.visits == 1):
            self.store.record_view(p.id)
        self.clear_prompt()
        if not (fresh_page and self.app.cfg.get("ui", "clear_between_questions")
                and self.keys.interactive and self.r.new_page()):
            self.r.write()
        self.draw_question(st)
        if st.assessed or st.solution_revealed or self.submitted:
            st.review.start()
        else:
            st.solve.start()
        try:
            return self.interact(st)
        finally:
            st.solve.stop()
            st.review.stop()

    def draw_question(self, st: AttemptState) -> None:
        p = st.problem
        position = f"Problem {st.seq + 1}"
        if self.target():
            position += f" of {self.target()}"
        if self.exam:
            position = f"Question {st.seq + 1} of {len(self.queue)}"
            if st.response:
                position += f" · your answer: {st.response}"
        extra = position
        if self.record:
            extra += " · recorded"
        if not self.exam:
            extra += " · " + availability(p)
        print_header(self.app, p, extra)
        print_statement(self.app, p)
        self.r.rule()
        self.command_bar(st)

    def command_bar(self, st: AttemptState) -> None:
        p = st.problem
        if self.exam and not self.submitted:
            keys = [("a", "answer" if p.auto_checkable else "—"), ("n", "next"), ("v", "previous"),
                    ("g", "go to"), ("b", "bookmark"), ("p", "pause"), ("q", "submit")]
            keys = [k for k in keys if k[1] != "—"]
        else:
            keys = []
            if not self.view:
                keys.append(("a", "assess"))
            elif p.auto_checkable:
                keys.append(("a", "check"))
            if p.hints:
                keys.append(("h", "hint"))
            if p.has_answer:
                keys.append(("r", "answer"))
            if p.has_solution:
                keys.append(("s", "solution"))
            keys += [("b", "bookmark")]
            if self.can_skip:
                keys.append(("k", "skip"))
            if self.pos > 0:
                keys.append(("v", "prev"))
            if not (self.view and self.pos >= len(self.queue) - 1):
                keys.append(("n", "next"))
            if self.show_timer:
                keys.append(("p", "pause"))
            keys.append(("q", self.quit_label))
        keys.append(("?", "more"))
        self.r.write("  ".join(self.r.style(k, "accent") + " " + self.r.style(label, "dim")
                               for k, label in keys))

    @property
    def can_skip(self) -> bool:
        return self.mode in ("practice", "review")

    @property
    def quit_label(self) -> str:
        return {"random": "quit", "view": "back"}.get(self.mode, "end")

    def help(self) -> None:
        """The keys that work here, and nothing else."""
        hidden = self.exam and not self.submitted
        item = "question" if self.exam else "problem"
        if self.view:
            entries = [("a", "check your answer against the stored key")]
        elif hidden:
            entries = [("a", "enter or change your answer")]
        else:
            entries = [("a", "assess: check an objective answer, or record your own verdict")]
        if not hidden:
            entries += [("h", "next hint"), ("r", "answer"), ("s", "full solution")]
        entries += [("b", "bookmark on/off"), ("w", "write a note"),
                    ("o", "open the original source"), ("i", f"{item} details and times")]
        if self.can_skip:
            entries.append(("k", "skip"))
        previous = "←, k" if self.view else "←"
        following = "Enter, →, j" if self.view else "Enter, →"
        entries += [("v", f"previous {item} (also {previous})"),
                    ("n", f"next {item} (also {following})")]
        entries.append(("Ctrl+L", f"show the current {item} on a fresh screen"))
        if self.exam:
            entries.append(("g", "go to question number"))
        if self.show_timer:
            entries.append(("p", "pause"))
        if self.time_limit is not None:
            entries.append(("x", "carry on without the time limit"))
        entries.append(("q", {"random": "quit", "view": "back to the list"}.get(
            self.mode, "submit the examination" if hidden else "end the session")))
        entries.append(("?", "this list"))
        cells = [f"{k}  {text}" for k, text in entries]
        column = max(len(c) for c in cells) + 3
        if 2 * column <= self.r.width:
            cells = [cells[i].ljust(column) + (cells[i + 1] if i + 1 < len(cells) else "")
                     for i in range(0, len(cells), 2)]
        for line in cells:
            self.say(self.r.style(line.rstrip(), "dim"))
        if hidden:
            self.say(self.r.style("Answers, hints and solutions stay hidden until you submit "
                                  "with q.", "dim"))

    def interact(self, st: AttemptState):
        p = st.problem
        hidden = self.exam and not self.submitted
        while True:
            key = self.wait_key(st)
            if key in ("?",):
                self.help()
            elif key == "\x0c" and self.keys.interactive and self.r.new_page():
                self.draw_question(st)
            elif key == "a":
                if self.view and not p.auto_checkable:
                    self.say(self.r.style("Nothing is assessed while browsing; r shows the "
                                          "answer. Practice keeps score.", "dim"))
                else:
                    self.assess(st)
            elif key == "h":
                if hidden:
                    self.say(self.r.style("Hints stay hidden until you submit.", "dim"))
                elif st.hints_shown >= len(p.hints):
                    self.say(self.r.style("No more hints." if p.hints
                                          else "No hints are stored for this problem.", "dim"))
                else:
                    st.hints_shown += 1
                    if not st.assessed:
                        st.hints_used += 1
                    self.say(self.r.style(f"Hint {st.hints_shown} of {len(p.hints)}", "bold"))
                    self.r.markdown(p.hints[st.hints_shown - 1], indent=2)
                    self.persist(st)
            elif key == "r":
                if hidden:
                    self.say(self.r.style("Answers stay hidden until you submit.", "dim"))
                else:
                    self.clear_prompt()
                    if print_answer(self.app, p) and not st.assessed:
                        st.answer_revealed = True
                        self.persist(st)
            elif key == "s":
                if hidden:
                    self.say(self.r.style("Solutions stay hidden until you submit.", "dim"))
                else:
                    self.clear_prompt()
                    if print_solution(self.app, p):
                        st.solution_viewed = True
                        if not st.assessed:
                            st.solution_revealed = True
                            # From here on the time is reading, not solving.
                            st.solve.stop()
                            st.review.start()
                        self.persist(st)
            elif key == "b":
                on = not self.store.bookmarked(p.id)
                reason = None
                if on and self.keys.interactive:
                    self.clear_prompt()
                    reason = self.keys.line("Bookmark — reason (optional): ") or None
                self.store.set_bookmark(p.id, on, reason)
                self.say("★ Bookmarked." if on else "Bookmark removed.")
            elif key == "w":
                self.clear_prompt()
                text = self.keys.line("Note: ")
                if text:
                    self.store.add_note(p.id, text, st.attempt_id)
                    self.say("Note saved.")
            elif key == "o":
                self.clear_prompt()
                open_source(self.app, p)
            elif key == "i":
                self.info(st)
            elif key == "p" and self.show_timer:
                self.pause(st)
            elif key == "x" and self.time_limit is not None:
                self.limit_waived = True
                if self.record:
                    self.settings["limit_waived"] = True
                    self.store.update_session(self.session_id, settings=json.dumps(self.settings))
                self.say("Time limit lifted.")
            elif key == "k" and self.can_skip and not hidden:
                if not st.assessed:
                    st.outcome = "skipped"
                self.persist(st, final=True)
                return "next"
            elif key in ("n", "enter", " ", "right") or (self.view and key == "j"):
                if (self.record and not self.exam and not st.assessed):
                    self.say(self.r.style("Not assessed yet — a to assess, k to skip.", "dim"))
                    continue
                if self.view and self.pos >= len(self.queue) - 1:
                    self.say(self.r.style("That was the last one; q goes back.", "dim"))
                    continue
                if self.exam and self.pos == len(self.queue) - 1:
                    self.say("That was the last question. q submits; v goes back.")
                    continue
                self.persist(st, final=True)
                return "next"
            elif key in ("v", "left") or (self.view and key == "k"):
                if self.pos == 0:
                    self.say(self.r.style(f"This is the first {'question' if self.exam else 'problem'}.",
                                          "dim"))
                    continue
                self.persist(st)
                return "prev"
            elif key == "g" and self.exam:
                self.clear_prompt()
                text = self.keys.line(f"Go to question (1–{len(self.queue)}): ")
                if text.isdigit() and 1 <= int(text) <= len(self.queue) and int(text) - 1 != self.pos:
                    self.persist(st)
                    return int(text) - 1
            elif key in ("q", "eof") or (key == "esc" and self.view):
                if self.confirm_end(st):
                    return "quit"
            elif key == "esc":
                continue

    def confirm_end(self, st: AttemptState) -> bool:
        self.clear_prompt()
        if self.exam and not self.submitted:
            unanswered = sum(1 for i in range(len(self.queue))
                             if self.app.bank.by_id[self.queue[i]].auto_checkable
                             and not (i in self.states and self.states[i].response))
            note = f" ({unanswered} objective question(s) unanswered)" if unanswered else ""
            return self.keys.confirm(f"Submit the examination{note}?", default=False)
        if self.record and not st.assessed:
            if not self.keys.confirm("End the session? This problem will be recorded as "
                                     "abandoned.", default=False):
                return False
            st.outcome = "abandoned"
            self.persist(st, final=True)
        return True

    def pause(self, st: AttemptState) -> None:
        solving, reviewing = st.solve.running, st.review.running
        st.solve.stop()
        st.review.stop()
        self.active.stop()
        self.persist(st)
        self.say(f"Paused at {format_duration(self.active.elapsed, short=True)}. "
                 "Press any key to resume.")
        try:
            while self.keys.key(timeout=None) is None:
                pass
        except KeyboardInterrupt:
            raise Interrupted from None
        self.active.start()
        if solving:
            st.solve.start()
        if reviewing:
            st.review.start()
        self._last_checkpoint = self.clock()
        self.say("Resumed.")

    def info(self, st: AttemptState) -> None:
        p = st.problem
        r = self.r
        self.clear_prompt()
        r.write(r.style(p.id, "bold") + (f"  {p.path}" if p.path else ""))
        r.write(f"  topics     {', '.join(p.topic_list)}")
        r.write(f"  source     {p.source_label() or '—'}")
        if p.source.get("url"):
            r.write(f"  url        {p.source['url']}")
        r.write(f"  stored     {availability(p)}")
        r.write(f"  solving    {format_duration(st.solve.elapsed)}"
                f"   reading  {format_duration(st.review.elapsed)}"
                f"   session  {format_duration(self.active.elapsed)}")
        if st.assessed and not (self.exam and not self.submitted):
            who = "checked automatically" if st.assessed_by == "auto" else "self-assessed"
            r.write(f"  assessment {st.outcome} ({who})")
        for note in self.store.notes(p.id):
            r.write(f"  note       {note['created_at'][:10]}  {note['text']}")
        if p.notes.strip() and not (self.exam and not self.submitted):
            r.markdown(p.notes, indent=2)

    # -- assessment ----
    def assess(self, st: AttemptState) -> None:
        p = st.problem
        r = self.r
        self.clear_prompt()
        if self.exam and not self.submitted:
            if not p.auto_checkable:
                self.say(r.style("Nothing to enter here: you assess this one after "
                                 "submitting.", "dim"))
                return
            self.objective(st, hidden=True)
            return
        if st.assessed:
            who = "automatically" if st.assessed_by == "auto" else "by you"
            if not self.keys.confirm(f"Already assessed {who} as {st.outcome}. Change it?",
                                     default=False):
                return
            self.self_assess(st, revising=True)
            return
        if p.auto_checkable:
            self.objective(st, hidden=False)
        else:
            if p.type in ("multiple-choice", "multiple-select", "short-answer"):
                self.say(r.style("No answer key is stored, so this one is self-assessed.", "dim"))
            self.self_assess(st)

    def objective(self, st: AttemptState, hidden: bool) -> None:
        p = st.problem
        r = self.r
        if p.type == "short-answer":
            response = self.keys.line("Your answer: ")
            if not response:
                return
            st.response = response
            if hidden:
                self.say("Answer recorded.")
                self.persist(st)
                return
            verdict = check_short_answer(p, response)
            if verdict is None:
                self.say("This cannot be checked reliably by machine (equivalent answers can "
                         "be written in many ways).")
                self.say(r.style("Stored answer", "bold"))
                st.answer_revealed = True
                self.persist(st)
                r.markdown(p.accepted_answers[0], indent=2)
                self.self_assess(st)
                return
            self.settle(st, "correct" if verdict else "incorrect", "auto")
            return
        labels = ", ".join(label for label, _ in p.choices)
        many = p.type == "multiple-select"
        prompt = (f"Correct choices ({labels}; several allowed, 'none' for none): " if many
                  else f"Your answer ({labels}): ")
        response = self.keys.line(prompt)
        if not response:
            return
        try:
            chosen = parse_choice_response(p, response)
        except ValueError as exc:
            self.say(r.style(f"Not understood: {exc}.", "warn"))
            return
        st.response = ",".join(chosen) if chosen else "none"
        if hidden:
            self.say(f"Answer recorded: {st.response}.")
            self.persist(st)
            return
        self.settle(st, "correct" if check_choices(p, chosen) else "incorrect", "auto")

    def self_assess(self, st: AttemptState, revising: bool = False) -> None:
        r = self.r
        self.say("Your assessment: " + "  ".join(
            r.style(k, "accent") + " " + label for k, label in SELF_OUTCOMES.items())
            + r.style("   (any other key cancels)", "dim"))
        key = self.wait_key(st)
        if key not in SELF_OUTCOMES:
            return
        self.settle(st, SELF_OUTCOMES[key], "self", revising)

    def settle(self, st: AttemptState, outcome: str, by: str, revising: bool = False) -> None:
        r = self.r
        if revising and self.record and st.attempt_id is not None:
            self.store.revise(st.attempt_id, outcome, "changed during the session")
        st.outcome, st.assessed_by = outcome, by
        st.solve.stop()
        st.review.start()
        self.persist(st)
        mark = MARKS[outcome]
        if by == "auto":
            text = f"{mark} {outcome.capitalize()}" + r.style("  (checked against the stored key)", "dim")
            self.say(r.style(text, "good" if outcome == "correct" else "bad")
                     if outcome in ("correct", "incorrect") else text)
        else:
            self.say(f"{mark} Recorded as {outcome}" + r.style("  (self-assessed)", "dim"))
        follow = ["n next"]
        if st.problem.has_answer:
            follow.append("r answer")
        if st.problem.has_solution:
            follow.append("s solution")
        self.say(r.style(" · ".join(follow), "dim"))

    # -- finishing ----
    def finish(self) -> None:
        self.active.stop()
        for st in self.states.values():
            st.solve.stop()
            st.review.stop()
        if self.exam:
            self.submit()
        for st in self.states.values():
            if self.record and st.outcome is None:
                st.outcome = "abandoned" if st.visits else None
            self.persist(st, final=True)
        if self.record:
            full = self.exam or (self.count_limit and self.done_count() >= self.count_limit) \
                or (self.time_up and not self.limit_waived)
            self.store.update_session(self.session_id, status="completed" if full else "ended-early",
                                      ended_at=now(), active_seconds=self.active.elapsed)
        self.summary()

    def submit(self) -> None:
        """Close an examination: reveal the verdicts, then walk through what
        could not be checked by machine."""
        r = self.r
        if not self.submitted:
            self.submitted = True
            if self.record:
                self.settings["submitted"] = True
                self.settings["shown"] = [st.seq for st in self.states.values() if st.visits]
                self.store.update_session(self.session_id, settings=json.dumps(self.settings))
        r.bank_root = self.app.bank.root
        for index in range(len(self.queue)):
            st = self.state_at(index)
            p = st.problem
            if p.auto_checkable and not st.assessed:
                if not st.response:
                    st.outcome, st.assessed_by = "skipped", None
                elif p.type == "short-answer":
                    verdict = check_short_answer(p, st.response)
                    if verdict is not None:
                        st.outcome, st.assessed_by = ("correct" if verdict else "incorrect"), "auto"
                else:
                    chosen = [] if st.response == "none" else st.response.split(",")
                    st.outcome = "correct" if check_choices(p, chosen) else "incorrect"
                    st.assessed_by = "auto"
            self.persist(st)
        pending = [st for _, st in sorted(self.states.items()) if st.outcome is None]
        if pending:
            self.say()
            self.say(f"{len(pending)} question(s) cannot be checked by machine. For each: "
                     "c/p/i/u to assess, k if you did not attempt it, r answer, s solution, "
                     "o source, q to stop.")
            stop = False
            for st in pending:
                if stop:
                    break
                self.r.problem_dir = Path(st.problem.path).parent if st.problem.path else None
                self.say(r.style(f"Question {st.seq + 1}", "bold") + r.style(
                    f"  {st.problem.type} · {availability(st.problem)}", "dim"))
                while True:
                    key = self.wait_key(None)
                    if key in SELF_OUTCOMES:
                        st.outcome, st.assessed_by = SELF_OUTCOMES[key], "self"
                        self.say(f"  {MARKS[st.outcome]} {st.outcome}")
                        break
                    if key == "k":
                        st.outcome = "skipped"
                        break
                    if key == "r":
                        self.clear_prompt()
                        print_answer(self.app, st.problem)
                    elif key == "s":
                        self.clear_prompt()
                        if print_solution(self.app, st.problem):
                            st.solution_viewed = True
                    elif key == "o":
                        self.clear_prompt()
                        open_source(self.app, st.problem)
                    elif key in ("q", "eof"):
                        stop = True
                        break
                self.persist(st)
            left = [st for st in pending if st.outcome is None]
            for st in left:
                st.outcome, st.assessed_by = "uncertain", None
                self.persist(st)
            if left:
                self.say(r.style(f"{len(left)} question(s) left unassessed are recorded as "
                                 "uncertain; `mtrain reassess` can change that later.", "dim"))
        self.say()
        self.say(r.style("Results", "bold"))
        for index in range(len(self.queue)):
            st = self.states[index]
            p = st.problem
            line = f"  {index + 1:>2}  {MARKS[st.outcome]} {st.outcome or '—':<10}"
            if p.auto_checkable:
                key = ", ".join(p.correct_choices) if p.correct_choices is not None \
                    else p.accepted_answers[0]
                line += f" yours: {st.response or '—':<8} key: {key or 'none'}"
            elif st.assessed_by == "self":
                line += " self-assessed"
            self.say(line)

    def summary(self) -> None:
        r = self.r
        if self.view:
            return
        states = [st for _, st in sorted(self.states.items()) if st.visits]
        rows = [st.as_row() for st in states]
        judged = [row for row in rows if row["outcome"] in ("correct", "partial", "incorrect",
                                                             "uncertain")]
        self.say()
        self.say(r.style("Examination summary" if self.exam else "Session summary", "bold"))
        if not rows:
            self.say("  No problems were shown.")
            return
        skipped = sum(1 for row in rows if row["outcome"] in ("skipped", "abandoned"))
        unjudged = sum(1 for row in rows if row["outcome"] is None)
        line = f"  Problems   {len(rows)} shown · {len(judged)} assessed"
        if skipped:
            line += f" · {skipped} skipped"
        if unjudged:
            line += f" · {unjudged} not assessed"
        self.say(line)
        if judged:
            counts = {o: sum(1 for row in judged if row["outcome"] == o)
                      for o in ("correct", "partial", "incorrect", "uncertain")}
            solo = sum(1 for row in judged if independent(row))
            text = f"  Results    {counts['correct']} correct"
            if counts["correct"]:
                text += f" ({solo} unaided, {counts['correct'] - solo} with help)"
            text += "".join(f" · {counts[o]} {o}" for o in ("partial", "incorrect", "uncertain")
                            if counts[o])
            self.say(text)
            auto = sum(1 for row in judged if row["assessed_by"] == "auto")
            own = sum(1 for row in judged if row["assessed_by"] == "self")
            ungraded = len(judged) - auto - own
            self.say(f"  Assessed   {auto} checked against a stored key · "
                     f"{own} by your own judgement"
                     + (f" · {ungraded} left ungraded" if ungraded else ""))
        if self.exam:
            checked = [row for row in rows if row["assessed_by"] == "auto"]
            if checked:
                right = sum(1 for row in checked if row["outcome"] == "correct")
                self.say(f"  Objective  {right} of {len(checked)} answered questions correct "
                         "(blank ones are not counted as wrong)")
            self.say(r.style("  This is mtrain's tally, not the examination's official grading.",
                             "dim"))
        if self.show_timer:
            solve_times = [row["solve_seconds"] for row in judged if row["solve_seconds"] > 0]
            text = f"  Time       {format_duration(self.active.elapsed)} active"
            if solve_times:
                text += f" · median {format_duration(statistics.median(solve_times))} solving per problem"
            self.say(text)
        if self.record:
            self.say(r.style(f"  Saved as session #{self.session_id}.", "dim"))
        else:
            self.say(r.style("  Not recorded.", "dim"))


def monotonic() -> float:
    return time.monotonic()

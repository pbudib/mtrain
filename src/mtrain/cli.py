"""The mtrain command: argument parsing, the menu, and one function per command."""
from __future__ import annotations

import argparse
import json
import os
import random
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from importlib import resources
from pathlib import Path

from . import __version__, bank as bankmod, config as configmod, importing, stats as statsmod, tex
from .bank import Filter
from .config import format_duration, parse_duration
from .render import Renderer, find_helper
from .session import Session, monotonic, show_problem
from .store import OUTCOMES, Store
from .ui import Keys, TopicMenu, has_live_menu, select_menu


class App:
    """What every command needs, created on first use."""

    def __init__(self, cfg=None, keys=None, clock=None, out=None):
        self.cfg = cfg or configmod.load()
        self.keys = keys or Keys()
        self.clock = clock or monotonic
        self.out = out
        self._bank = self._store = self._renderer = None

    @property
    def bank(self) -> bankmod.Bank:
        if self._bank is None:
            self._bank = bankmod.load(self.cfg.bank, configmod.cache_dir() / "bank-index.json")
        return self._bank

    def reload_bank(self) -> None:
        self._bank = None

    @property
    def store(self) -> Store:
        if self._store is None:
            self._store = Store(self.cfg.database)
        return self._store

    @property
    def renderer(self) -> Renderer:
        if self._renderer is None:
            self._renderer = Renderer(self.cfg, self.out)
            if self._renderer.notice:
                print(self._renderer.notice, file=sys.stderr)
        return self._renderer

    def close(self) -> None:
        if self._renderer:
            self._renderer.close()
        if self._store:
            self._store.close()


class UserError(Exception):
    """Something the user can fix; shown without a traceback."""


# -- shared argument handling -----------------------------------------------

def add_filters(parser: argparse.ArgumentParser) -> None:
    g = parser.add_argument_group("selection")
    g.add_argument("-t", "--topic", action="append", default=[], metavar="TOPIC",
                   help="topic id such as analysis or algebra.groups (repeatable; includes subtopics)")
    g.add_argument("-s", "--source", action="append", default=[], metavar="SOURCE",
                   help="institution, examination or category, or part of one (repeatable)")
    g.add_argument("--type", action="append", default=[], choices=bankmod.TYPES, metavar="TYPE",
                   help="problem type: " + ", ".join(bankmod.TYPES))
    g.add_argument("--year", action="append", default=[], type=int, metavar="YEAR")
    g.add_argument("--level", action="append", default=[], metavar="LEVEL",
                   help="e.g. masters, phd")
    g.add_argument("--difficulty", metavar="N[-M]", help="difficulty 1-5 or a range; "
                   "problems without a difficulty are then left out")
    g.add_argument("--all", action="store_true", dest="include_unreviewed",
                   help="include problems whose text still needs review")


def resolve_topic(app: App, query: str) -> str:
    """A topic id for what the user typed; an error suggesting close topics
    when it names neither a known topic nor one any problem uses."""
    topics = app.bank.topics
    topic = topics.resolve(query)
    used = {t for p in app.bank.problems for t in p.topic_list}
    if topics.known(topic) or any(topics.covers(topic, t) for t in used):
        return topic
    close = topics.suggest(query, used)
    raise UserError(f"Unknown topic {query!r}. "
                    + (f"Did you mean {' or '.join(close)}?" if close
                       else "`mtrain topics` lists the topics."))


def build_filter(app: App, args, use_default_topics: bool = False) -> Filter:
    topics = [resolve_topic(app, t) for t in getattr(args, "topic", [])]
    if not topics and use_default_topics:
        topics = list(app.cfg.get("practice", "topics"))
    for t in getattr(args, "type", []):
        if t not in bankmod.TYPES:
            raise UserError(f"unknown type {t!r}; choose among {', '.join(bankmod.TYPES)}")
    return Filter(
        topics=topics, sources=list(getattr(args, "source", [])),
        types=list(getattr(args, "type", [])), years=list(getattr(args, "year", [])),
        levels=list(getattr(args, "level", [])),
        difficulty=bankmod.parse_difficulty(getattr(args, "difficulty", None)),
        include_unreviewed=bool(getattr(args, "include_unreviewed", False)
                                or app.cfg.get("practice", "include_unreviewed")))


def pool_for(app: App, flt: Filter, unseen: bool = False) -> list:
    if app.bank.errors:
        print(f"note: {len(app.bank.errors)} problem file(s) could not be read; "
              "run `mtrain validate`.", file=sys.stderr)
    pool = bankmod.select(app.bank, flt)
    if unseen:
        seen = app.store.seen_ids()
        pool = [p for p in pool if p.id not in seen]
    if not pool:
        message = f"No problems match ({flt.describe()}{', unseen' if unseen else ''})."
        if not flt.include_unreviewed:
            wider = Filter(**{**flt.__dict__, "include_unreviewed": True})
            hidden = sum(1 for p in bankmod.select(app.bank, wider)
                         if p.status != "ok" and (not unseen or p.id not in seen))
            if hidden:
                message += (f" {hidden} matching problem(s) still need review; "
                            "add --all to include them.")
        if not app.bank.problems:
            message = (f"The problem bank at {app.bank.root} is empty. Run `mtrain` to start "
                       "with the sample bank or choose a folder of problems.")
        raise UserError(message)
    return pool


# -- practice, random, review, exam -----------------------------------------

def handle_unfinished(app: App) -> Session | None:
    """Before starting a recorded session: deal with one left open. Returns a
    session to resume, or None to go on and start a new one."""
    for row in app.store.active_sessions():
        attempts = app.store.attempts(session_id=row["id"])
        done = sum(1 for a in attempts if a["outcome"])
        print(f"Session #{row['id']} ({row['mode']}, started "
              f"{statsmod._local(row['started_at'])}) was left unfinished: {done} problem(s) "
              f"assessed, {format_duration(row['active_seconds'])} active.")
        print("  r resume it · f finish it as it stands · d discard it · c cancel")
        while True:
            key = app.keys.key()
            if key == "r":
                return Session.resume(app, row)
            if key == "f":
                close_session(app, row)
                break
            if key == "d":
                if app.keys.confirm(f"Delete session #{row['id']} and its {len(attempts)} "
                                    "attempt record(s)?", default=False):
                    app.store.delete_session(row["id"])
                    break
            if key in ("c", "q", "esc", "eof"):
                raise UserError("Cancelled.")
    return None


def close_session(app: App, row) -> None:
    for a in app.store.attempts(session_id=row["id"]):
        if a["outcome"] is None:
            app.store.update_attempt(a["id"], outcome="abandoned",
                                     ended_at=row["last_active_at"])
    app.store.update_session(row["id"], status="ended-early",
                             ended_at=row["last_active_at"] or row["started_at"])
    print(f"Session #{row['id']} closed.")


def cmd_random(app: App, args) -> int:
    flt = build_filter(app, args)
    pool = pool_for(app, flt, args.unseen)
    ids = [p.id for p in pool]
    random.shuffle(ids)
    return Session(app, "random", ids, record=False, label=flt.describe()).run()


def cmd_practice(app: App, args) -> int:
    record = (args.record or app.cfg.get("practice", "record")) and not args.no_record
    if record:
        resumed = handle_unfinished(app)
        if resumed:
            return resumed.run()
    flt = build_filter(app, args, use_default_topics=True)
    pool = pool_for(app, flt, args.unseen)
    try:
        duration = parse_duration(args.duration if args.duration is not None
                                  else app.cfg.get("practice", "duration"))
    except ValueError as exc:
        raise UserError(str(exc)) from None
    count = args.count if args.count is not None else (
        0 if duration else app.cfg.get("practice", "count"))
    ids = [p.id for p in pool]
    random.shuffle(ids)
    if not args.repeat:
        # Problems never met before come first; the rest follow, oldest first.
        seen = app.store.seen_ids()
        ids.sort(key=lambda pid: pid in seen)
    label = flt.describe() + (", unseen only" if args.unseen else "")
    session = Session(app, "practice", ids, record=bool(record), count_limit=count or None,
                      time_limit=duration, label=label,
                      settings={"filter": flt.describe(), "unseen": args.unseen})
    r = app.renderer
    limits = []
    if count:
        limits.append(f"{min(count, len(ids)) if count > len(ids) else count} problems")
    if duration:
        limits.append(format_duration(duration))
    r.write(r.style(f"{'Recorded practice' if record else 'Practice'} — {label} — "
                    f"{len(ids)} available"
                    + (f" — {' / '.join(limits)}" if limits else " — no limit"), "dim"))
    return session.run()


def cmd_review(app: App, args) -> int:
    chosen = [c for c in statsmod.REVIEW_REASONS if getattr(args, c, False)]
    categories = chosen or list(statsmod.DEFAULT_REVIEW)
    flt = build_filter(app, args)
    flt.include_unreviewed = True      # whatever was attempted may be reviewed
    queue = statsmod.review_queue(app.store, app.bank, categories, flt)
    r = app.renderer
    if not queue:
        r.write("Nothing to review" + (f" ({', '.join(categories)})." if chosen else
                                       ": no recorded attempt needs another look. Problems "
                                       "you get wrong, skip or solve with help in recorded "
                                       "practice come back here."))
        return 0
    if args.list:
        r.write(r.style(f"{len(queue)} problem(s) to review — " + ", ".join(categories), "bold"))
        for pid, reasons in queue:
            p = app.bank.by_id[pid]
            r.write(f"  {pid:<36} {', '.join(statsmod.REVIEW_REASONS[x] for x in reasons)}")
            r.write(r.style(f"      {p.source_label()}", "dim"))
        return 0
    record = not args.no_record
    if record:
        resumed = handle_unfinished(app)
        if resumed:
            return resumed.run()
    ids = [pid for pid, _ in queue]
    count = args.count or None
    label = "review: " + ", ".join(categories)
    r.write(r.style(f"Review — {len(ids)} problem(s), longest-waiting first — "
                    + ", ".join(categories), "dim"))
    return Session(app, "review", ids, record=record, count_limit=count, label=label,
                   settings={"categories": categories}).run()


def exam_table(app: App) -> list[tuple[str, list]]:
    return list(app.bank.exams().items())


def cmd_exams(app: App, args) -> int:
    r = app.renderer
    exams = exam_table(app)
    if not exams:
        r.write("No examinations in the bank.")
        return 0
    r.write(r.style(f"{'':>3} {'examination':<44} {'questions':>9} {'ready':>6} {'keyed':>6}",
                    "dim"))
    for n, (key, members) in enumerate(exams, 1):
        ready = sum(1 for p in members if p.status == "ok")
        keyed = sum(1 for p in members if p.auto_checkable)
        r.write(f"{n:>3} {members[0].exam_label:<44} {len(members):>9} {ready:>6} {keyed:>6}")
        r.write(r.style(f"    {key}", "dim"))
    return 0


def choose_exam(app: App, exams: list, prompt: str) -> tuple | None:
    if exams and has_live_menu(app.keys, app.renderer):
        entries = [(str(i), members[0].exam_label, f"{len(members)} questions")
                   for i, (_, members) in enumerate(exams, 1)]
        text, _ = select_menu(app.keys, app.renderer, "Examinations", entries)
    else:
        cmd_exams(app, None)
        text = app.keys.line(prompt) if exams else None
    if text and text.isdigit() and 1 <= int(text) <= len(exams):
        return exams[int(text) - 1]
    return None


def cmd_exam(app: App, args) -> int:
    r = app.renderer
    exams = exam_table(app)
    if args.list or not exams:
        return cmd_exams(app, args)
    if args.exam:
        needle = bankmod.slug(args.exam)
        hits = [(k, m) for k, m in exams if needle == k] or \
               [(k, m) for k, m in exams if needle in k]
        if len(hits) != 1:
            raise UserError(f"{args.exam!r} matches {len(hits)} examinations; "
                            "`mtrain exam --list` shows them.")
        key, members = hits[0]
    else:
        choice = choose_exam(app, exams, "Examination number (Enter cancels): ")
        if choice is None:
            return 0
        key, members = choice
    usable = [p for p in members if p.status == "ok" or args.include_unreviewed]
    left_out = len(members) - len(usable)
    if not usable:
        raise UserError(f"None of the {len(members)} questions of {members[0].exam_label} has "
                        "reviewed text yet; add --all to sit it from the raw extraction.")
    record = not args.no_record
    if record:
        resumed = handle_unfinished(app)
        if resumed:
            return resumed.run()
    try:
        duration = parse_duration(args.duration)
    except ValueError as exc:
        raise UserError(str(exc)) from None
    r.write(r.style(members[0].exam_label, "bold"))
    r.write(f"{len(usable)} questions in their original order"
            + (f" ({left_out} left out: text not yet reviewed)" if left_out else "")
            + (f", {format_duration(duration)}" if duration else ", untimed") + ".")
    r.write(r.style("Answers, hints and solutions stay hidden until you submit (q). "
                    "The result is mtrain's tally, not an official grade.", "dim"))
    return Session(app, "exam", [p.id for p in usable], record=record, time_limit=duration,
                   label=members[0].exam_label, settings={"exam": key}).run()


def cmd_resume(app: App, args) -> int:
    rows = app.store.active_sessions()
    if not rows:
        print("No unfinished session.")
        return 0
    return Session.resume(app, rows[0]).run()


# -- browsing ---------------------------------------------------------------

def topic_table(app: App, flt: Filter, empty: bool = False, *, ancestors: bool = False) -> list[tuple]:
    """(topic, ready, all, outside topics.yaml) for each topic, in the
    hierarchy's order; a parent's counts include its subtopics."""
    everything = Filter(**{**flt.__dict__, "include_unreviewed": True})
    total = bankmod.select(app.bank, everything)
    topics = app.bank.topics
    listed = list(topics.titles)
    tags = {t for p in total for t in p.topic_list}
    if ancestors:
        tags = {".".join(topic.split(".")[:depth]) for topic in tags
                for depth in range(1, topic.count(".") + 2)}
    extra = sorted(tags - set(listed))
    rows = []
    for topic in listed + extra:
        members = [p for p in total if any(topics.covers(topic, t) for t in p.topic_list)]
        if members or empty:
            rows.append((topic, sum(1 for p in members if p.status == "ok"), len(members),
                         topic in extra))
    return rows


def print_topics(app: App, rows: list[tuple], numbered: bool = False) -> None:
    r = app.renderer
    topics = app.bank.topics
    pad = "    " if numbered else ""
    r.write(r.style(f"{pad}{'topic':<44} {'ready':>6} {'all':>6}", "dim"))
    for n, (topic, ready, n_all, extra) in enumerate(rows, 1):
        depth = topic.count(".")
        name = "  " * depth + topics.title(topic)
        line = f"{name:<44} {ready:>6} {n_all:>6}"
        line = r.style(line, "bold") if depth == 0 else line
        if numbered:
            line = r.style(f"{n:>3} ", "accent") + line
        r.write(line + r.style(f"  {topic}" + ("  (not in topics.yaml)" if extra else ""), "dim"))


def cmd_topics(app: App, args) -> int:
    r = app.renderer
    flt = build_filter(app, args)
    everything = Filter(**{**flt.__dict__, "include_unreviewed": True})
    total = bankmod.select(app.bank, everything)
    ready = sum(1 for p in total if p.status == "ok")
    print_topics(app, topic_table(app, flt, args.empty))
    r.write(r.style(f"\n{ready} ready of {len(total)} problems. A parent's count includes "
                    "its subtopics; a problem may sit under several topics.", "dim"))
    return 0


def cmd_sources(app: App, args) -> int:
    r = app.renderer
    groups: dict[tuple, list] = {}
    for p in app.bank.problems:
        s = p.source
        groups.setdefault((s.get("category") or "—", s.get("institution") or "—",
                           s.get("examination") or "—", s.get("level") or "—"), []).append(p)
    r.write(r.style(f"{'category':<16} {'institution':<14} {'examination':<24} {'level':<9} "
                    f"{'years':<12} {'ready':>5} {'all':>5}", "dim"))
    for (category, institution, examination, level), members in sorted(groups.items()):
        years = sorted({p.source.get("year") for p in members if p.source.get("year")})
        span = f"{years[0]}–{years[-1]}" if len(years) > 1 else (str(years[0]) if years else "—")
        ready = sum(1 for p in members if p.status == "ok")
        r.write(f"{category:<16} {institution:<14} {examination:<24} {level:<9} {span:<12} "
                f"{ready:>5} {len(members):>5}")
    r.write(r.style("\n`mtrain exams` lists individual examinations; "
                    "`mtrain list --source NAME --year YYYY` their problems.", "dim"))
    return 0


def listing_order(problems: list) -> list:
    return sorted(problems, key=lambda p: (p.exam_key or "~", p.exam_order))


def print_listing(app: App, problems: list, first_number: int | None = None) -> None:
    """Two lines per problem; numbered from first_number when it is given."""
    r = app.renderer
    width = r.width
    for n, p in enumerate(problems, first_number or 0):
        number = f"{n:>3} " if first_number is not None else ""
        flags = ("★" if app.store.bookmarked(p.id) else " ") + ("!" if p.status != "ok" else " ")
        line = f"{number}{flags} {p.id:<34} {p.type:<16} {', '.join(p.topic_list)}"
        r.write(line[:width])
        first = tex.plain(p.statement[:300])
        r.write(r.style(f"{' ' * len(number)}     {p.source_label()} — {first}"[:width], "dim"))


def cmd_list(app: App, args) -> int:
    flt = build_filter(app, args)
    if getattr(args, "text", None):
        flt.text = args.text
        flt.include_unreviewed = True
    problems = bankmod.select(app.bank, flt)
    if getattr(args, "bookmarked", False):
        problems = [p for p in problems if app.store.bookmarked(p.id)]
    problems = listing_order(problems)
    r = app.renderer
    if not problems:
        r.write(f"No problems match ({flt.describe()}).")
        return 0
    print_listing(app, problems[:args.limit] if args.limit else problems)
    shown = min(len(problems), args.limit) if args.limit else len(problems)
    r.write(r.style(f"\n{shown} of {len(problems)} problem(s) — {flt.describe()}. "
                    "★ bookmarked, ! text needs review. `mtrain show ID` opens one.", "dim"))
    return 0


def cmd_show(app: App, args) -> int:
    try:
        p = app.bank.get(args.id)
    except KeyError as exc:
        raise UserError(str(exc.args[0])) from None
    show_problem(app, p, answer=args.answer or args.full, solution=args.solution or args.full,
                 hints=args.hints or args.full)
    r = app.renderer
    for note in app.store.notes(p.id):
        r.write(r.style(f"note {note['created_at'][:10]}: {note['text']}", "dim"))
    attempts = app.store.attempts(problem_id=p.id, finished_only=True)
    if attempts:
        r.write(r.style("attempts: " + ", ".join(
            f"{a['started_at'][:10]} {a['outcome']}" for a in attempts[-5:]), "dim"))
    return 0


# -- records ----------------------------------------------------------------

def cmd_stats(app: App, args) -> int:
    try:
        last = parse_duration(args.last)
    except ValueError as exc:
        raise UserError(str(exc)) from None
    flt = build_filter(app, args)
    flt.include_unreviewed = True
    for line in statsmod.stats_lines(app.store, app.bank, flt, last):
        app.renderer.write(line)
    return 0


def cmd_history(app: App, args) -> int:
    lines = (statsmod.session_lines(app.store, app.bank, args.session) if args.session
             else statsmod.history_lines(app.store, app.bank, args.limit))
    for line in lines:
        app.renderer.write(line)
    return 0


def cmd_reassess(app: App, args) -> int:
    row = app.store.attempt(args.attempt)
    if row is None:
        raise UserError(f"No attempt {args.attempt}; `mtrain history --session N` lists them.")
    app.store.revise(args.attempt, args.outcome, args.reason or "")
    print(f"Attempt {args.attempt} on {row['problem_id']}: {row['outcome']} → {args.outcome} "
          "(self-assessed; the earlier verdict is kept in the record).")
    return 0


def cmd_bookmark(app: App, args) -> int:
    try:
        p = app.bank.get(args.id)
    except KeyError as exc:
        raise UserError(str(exc.args[0])) from None
    app.store.set_bookmark(p.id, not args.remove, args.reason)
    print(f"{'Removed bookmark from' if args.remove else 'Bookmarked'} {p.id}.")
    return 0


def cmd_bookmarks(app: App, args) -> int:
    rows = app.store.bookmarks()
    if not rows:
        print("No bookmarks. Press b on a problem, or `mtrain bookmark ID`.")
        return 0
    r = app.renderer
    for row in rows:
        p = app.bank.by_id.get(row["problem_id"])
        r.write(f"★ {row['problem_id']:<34} {row['created_at'][:10]}  {row['reason'] or ''}")
        r.write(r.style(f"     {p.source_label() if p else '(no longer in the bank)'}", "dim"))
    return 0


def cmd_note(app: App, args) -> int:
    try:
        p = app.bank.get(args.id)
    except KeyError as exc:
        raise UserError(str(exc.args[0])) from None
    text = " ".join(args.text).strip() or app.keys.line("Note: ")
    if not text:
        return 0
    app.store.add_note(p.id, text)
    print(f"Note saved for {p.id}.")
    return 0


def cmd_notes(app: App, args) -> int:
    pid = None
    if args.id:
        try:
            pid = app.bank.get(args.id).id
        except KeyError as exc:
            raise UserError(str(exc.args[0])) from None
    rows = app.store.notes(pid)
    if not rows:
        print("No notes.")
        return 0
    for row in rows:
        scope = f" (attempt {row['attempt_id']})" if row["attempt_id"] else ""
        print(f"[{row['id']}] {row['created_at'][:10]}  {row['problem_id']}{scope}")
        print(f"     {row['text']}")
    return 0


def cmd_export(app: App, args) -> int:
    dest = Path(args.out).expanduser() if args.out else None
    if dest is not None:
        app.store.check_destination(dest)
    text = app.store.export_csv() if args.format == "csv" else \
        json.dumps(app.store.export(), indent=2, ensure_ascii=False) + "\n"
    if dest is not None:
        dest.write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        sys.stdout.write(text)
    return 0


def cmd_backup(app: App, args) -> int:
    dest = Path(args.path).expanduser() if args.path else \
        app.cfg.database.parent / "backups" / f"records-{date.today().isoformat()}.sqlite"
    if dest.is_dir():
        dest = dest / f"mtrain-records-{date.today().isoformat()}.sqlite"
    app.store.backup(dest)
    print(f"Backed up {app.cfg.database} to {dest}")
    print("To restore: quit mtrain and copy that file back over the database.")
    return 0


# -- maintaining the bank ---------------------------------------------------

TEMPLATE = """---
id: {id}
title: null
topics: [{topics}]        # e.g. [analysis.real, analysis.sequences-series]; `mtrain topics` lists them
type: {type}                # {types}
difficulty: null         # 1-5, or null
language: en
status: ok               # ok | needs-review | draft
source:
  category: original     # {categories}
  institution: null
  examination: null
  year: null
  question: null
  reference: null        # book, paper, author, page...
  url: null
# For objective problems, uncomment what applies:
# answer:
#   choices: [B]         # correct choice label(s)
#   accepted: ["1/2"]    # accepted short answers
---

## Problem



## Hints

## Answer

## Solution
"""


def run_editor(app: App, path: Path) -> None:
    command = shlex.split(app.cfg.editor) + [str(path)]
    try:
        subprocess.call(command)
    except OSError as exc:
        raise UserError(f"Could not start the editor {app.cfg.editor!r}: {exc}. "
                        "Set ui.editor in the configuration or $EDITOR.") from None


def cmd_add(app: App, args) -> int:
    root = app.cfg.bank
    ids = set(app.bank.by_id)
    new = bankmod.new_id(ids)
    topics = ", ".join(app.bank.topics.resolve(t) for t in args.topic)
    text = TEMPLATE.format(id=new, topics=topics, type=args.type or "written",
                           types=" | ".join(bankmod.TYPES),
                           categories=" | ".join(bankmod.CATEGORIES))
    with tempfile.NamedTemporaryFile("w", suffix=".md", prefix="mtrain-new-", delete=False,
                                     encoding="utf-8") as handle:
        handle.write(text)
        draft = Path(handle.name)
    while True:
        run_editor(app, draft)
        content = draft.read_text(encoding="utf-8")
        if content == text:
            draft.unlink()
            print("Nothing was written; no problem added.")
            return 0
        try:
            problem = bankmod.parse(content, draft)
            if not problem.id:
                problem.id = new
                content = bankmod.serialize(problem)
            issues = bankmod.validate(problem, app.bank.topics, root)
            if problem.id in ids:
                issues.append(bankmod.Issue("error", str(draft), "id",
                                            f"{problem.id!r} is already in the bank"))
        except bankmod.ProblemError as exc:
            issues = [bankmod.Issue("error", str(draft), "file", str(exc))]
        for issue in issues:
            print(str(issue).replace(str(draft), "new problem"))
        if not any(issue.level == "error" for issue in issues):
            break
        print("e edit again · k keep the draft and stop · d discard")
        key = app.keys.key()
        if key == "d":
            draft.unlink()
            return 1
        if key != "e":
            print(f"Draft kept at {draft}")
            return 1
    target = root / "added" / f"{problem.id}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open("x", encoding="utf-8") as handle:
            handle.write(content)
    except FileExistsError:
        raise UserError(f"{target} already exists. Draft kept at {draft}.") from None
    draft.unlink()
    print(f"Added {problem.id} → {target}")
    return 0


def cmd_edit(app: App, args) -> int:
    try:
        p = app.bank.get(args.id)
    except KeyError as exc:
        raise UserError(str(exc.args[0])) from None
    path = Path(p.path)
    run_editor(app, path)
    try:
        edited = bankmod.read(path)
    except bankmod.ProblemError as exc:
        print(f"error: {exc}")
        return 1
    issues = bankmod.validate(edited, app.bank.topics, app.bank.root)
    if edited.id != p.id:
        print(f"warning: the id changed from {p.id} to {edited.id}; records made under the old "
              "id no longer point at this problem.")
    for issue in issues:
        print(issue)
    print(f"{path}: " + ("ok" if not issues else f"{len(issues)} issue(s)"))
    return 1 if any(i.level == "error" for i in issues) else 0


def cmd_validate(app: App, args) -> int:
    if args.path:
        target = Path(args.path).expanduser()
        if not target.exists():
            raise UserError(f"{target} does not exist.")
        if target.is_file():
            try:
                problems = [bankmod.read(target)]
                issues = bankmod.validate(problems[0], app.bank.topics, app.bank.root)
            except bankmod.ProblemError as exc:
                problems, issues = [], [bankmod.Issue("error", str(target), "file", str(exc))]
            checked = 1
        else:
            other = bankmod.load(target)
            issues, checked = bankmod.validate_bank(other), len(other.problems) + len(other.errors)
    else:
        if not app.cfg.bank.is_dir():
            raise UserError(f"Problem bank directory {app.cfg.bank} does not exist.")
        issues = bankmod.validate_bank(app.bank)
        checked = len(app.bank.problems) + len(app.bank.errors)
    shown = [i for i in issues if i.level == "error" or not args.errors_only]
    for issue in shown:
        print(issue)
    errors = sum(1 for i in issues if i.level == "error")
    print(f"{checked} file(s) checked: {errors} error(s), {len(issues) - errors} warning(s).")
    return 1 if errors else 0


def cmd_import(app: App, args) -> int:
    source = Path(args.path).expanduser()
    if not source.exists():
        raise UserError(f"{source} does not exist.")
    root = app.cfg.bank
    if source.is_file() and source.suffix == ".jsonl":
        try:
            report = importing.import_legacy(source, root, force=args.force)
        except importing.MapError as exc:
            raise UserError(str(exc)) from None
    else:
        report = importing.import_markdown(source, root, force=args.force)
    app.reload_bank()
    out = importing.write_report(report, root)
    print(f"Import of {source}: {report.summary()}.")
    for message in report.rejected[:20]:
        print(f"  rejected: {message}")
    bank = app.bank
    ready = sum(1 for p in bank.problems if p.status == "ok")
    print(f"Bank: {len(bank.problems)} problems, {ready} ready for practice, "
          f"{len(bank.problems) - ready} left for manual inspection.")
    print(f"Report: {out}")
    return 1 if report.rejected else 0


# -- configuration and diagnosis --------------------------------------------

EXAMPLE_CONFIG = Path(__file__).with_name("data") / "config.example.toml"


def cmd_config(app: App, args) -> int:
    path = configmod.config_path()
    if args.init:
        if path.exists():
            print(f"{path} already exists; not overwritten.")
            return 1
        path.parent.mkdir(parents=True, exist_ok=True)
        text = EXAMPLE_CONFIG.read_text(encoding="utf-8")
        if args.bank:
            bank_path = str(Path(args.bank).expanduser().resolve())
            text = text.replace('# bank = ""', f'bank = {json.dumps(bank_path, ensure_ascii=False)}')
        path.write_text(text, encoding="utf-8")
        print(f"Wrote {path}")
        return 0
    if args.edit:
        if not path.exists():
            raise UserError(f"{path} does not exist yet; `mtrain config --init` creates it.")
        run_editor(app, path)
        return 0
    cfg = app.cfg
    print(f"configuration  {path}{'' if path.exists() else '  (not present: defaults in use)'}")
    print(f"problem bank   {cfg.bank}  ({len(app.bank.problems)} problems)")
    print(f"database       {cfg.database}{'' if cfg.database.exists() else '  (not created yet)'}")
    print(f"cache          {configmod.cache_dir()}")
    print(f"editor         {cfg.editor}")
    for section, entries in cfg.values.items():
        for key, value in entries.items():
            if section == "paths":
                continue
            print(f"{section + '.' + key:<28} {value!r}")
    for complaint in cfg.problems:
        print(f"warning: {complaint}")
    return 0


DOCTOR_SHEET = r"""Inline mathematics sits on the text line: let $f:[0,1]\to\mathbb{R}$ be continuous, $x_n \to x$ in $\ell^2$, with $\sum_{n\ge1} a_n^2 < \infty$ and $\frac{a}{b}$.

$$\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2} \qquad \lim_{n\to\infty}\sup_{x\in K}|f_n(x)-f(x)| = 0$$

$$A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}, \qquad f(x) = \begin{cases} x^2 & \text{se } x > 0 \\ -x & \text{caso contrário} \end{cases}$$

Português: afirmação, sequência, função contínua, é, ç, ã, õ.

Fallbacks, on purpose: an undefined LaTeX command is shown as text, $\foo{x} + \alpha$; damaged LaTeX is shown as source, $\frac{1}{$."""


def cmd_doctor(app: App, args) -> int:
    r = app.renderer
    t = r.term
    helper = find_helper(app.cfg.get("render", "helper"), r.backend)
    print(f"mtrain {__version__} · Python {sys.version.split()[0]}")
    print(f"terminal        {os.environ.get('TERM_PROGRAM', '?')} "
          f"{os.environ.get('TERM_PROGRAM_VERSION', '')} (TERM={os.environ.get('TERM', '?')})")
    print(f"tty             {t.is_tty}; {t.columns} columns; cell {t.cell_w}×{t.cell_h} px"
          + ("; inside tmux/screen" if t.multiplexed else ""))
    print(f"image protocol  {t.protocol or 'none detected'}")
    install = "make helper" if r.backend == "mathjax" else "make helper-termtex"
    print(f"math backend    {r.backend}")
    print(f"math helper     {helper or f'not found — run `{install}`'}")
    if helper:
        try:
            check = subprocess.run([helper, "--check"], capture_output=True, text=True, timeout=10)
            print(f"helper check    {(check.stdout if check.returncode == 0 else check.stderr).strip()}")
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"helper check    {exc}")
    print(f"render mode     {r.mode} (configured: {app.cfg.get('render', 'mode')})"
          + (f"; math colour {r.color}" if r.mode == "graphical" else ""))
    if r.notice:
        print(f"note            {r.notice}")
    print()
    print("If the mode is graphical, the lines below should show typeset formulas in the "
          "terminal's text colour, on a transparent background, at about the size of the text:")
    r.rule()
    r.markdown(DOCTOR_SHEET)
    r.rule()
    print("Too large or small: render.scale. Formulas sitting above or below the text line: "
          "render.baseline (0.70–0.85).")
    return 0


# -- the menu ---------------------------------------------------------------

PAGE = 15          # problems per page in the menu's lists

MENU_HELP = [
    ("Practice", "problems from the topics you choose, one after another; nothing is kept"),
    ("Recorded practice", "the same, kept in your records for statistics and review"),
    ("Random problem", "one problem at a time from the whole bank; nothing is kept"),
    ("Review", "problems you got wrong, skipped or solved with help, longest-waiting first"),
    ("Browse problem bank", "topics, examinations, search and bookmarks; open any problem"),
    ("Examination", "a whole examination in its original order; answers stay hidden "
                    "until you submit"),
    ("Statistics", "results of your recorded practice"),
    ("Add a problem", "write a new problem in your editor"),
]


def options(app: App, entries) -> None:
    """Menu lines: a key, a label, and an optional dim remark."""
    r = app.renderer
    for key, label, *remark in entries:
        note = remark[0] if remark else ""
        r.write(f"{r.style(key, 'accent')}  {label}" + (r.style(f"  {note}", "dim") if note else ""))


def menu(app: App, parser: argparse.ArgumentParser) -> int:
    r = app.renderer
    if not app.bank.problems and not app.bank.errors and not welcome(app):
        return 0
    redraw = True
    live = has_live_menu(app.keys, r)
    selected = 0
    while True:
        bank = app.bank
        unfinished = app.store.active_sessions()
        if redraw:
            ready = sum(1 for p in bank.problems if p.status == "ok")
            due = len(statsmod.review_queue(app.store, bank, statsmod.DEFAULT_REVIEW,
                                            Filter(include_unreviewed=True)))
            exams = len(bank.exams())
            recorded = bool(app.store.sessions(limit=1))
            bank_status = f"{ready} problems ready · {len(bank.problems)} in the bank"
            entries = [("1", "Practice"), ("2", "Recorded practice"), ("3", "Random problem"),
                       ("4", "Review", f"{due} due" if due else "nothing due yet"),
                       ("5", "Browse problem bank"),
                       ("6", "Examination", "" if exams else "none in this bank"),
                       ("7", "Statistics", "" if recorded else "nothing recorded yet"),
                       ("8", "Add a problem", f"opens {app.cfg.editor}")]
            if unfinished:
                entries.insert(0, ("r", f"Resume session #{unfinished[0]['id']}"))
            extra = [("?", "What these do"), ("q", "Quit")]
            if not live:
                r.write()
                r.write(r.style("mtrain", "bold") + r.style(f"   {bank_status}", "dim"))
                r.rule(min(r.width, 44))
                options(app, entries)
                r.write()
                options(app, extra)
        redraw = True
        if live:
            key, selected = select_menu(app.keys, r, "mtrain", entries + extra,
                                        selected=selected, subtitle=bank_status)
        else:
            key = app.keys.key()
        if key in ("q", "eof", "esc", None):
            return 0
        try:
            if key == "r" and unfinished:
                Session.resume(app, unfinished[0]).run()
            elif key in ("1", "2"):
                argv = ["practice"] + (["--record"] if key == "2" else ["--no-record"])
                topics = choose_practice_topics(app) if live else ask_topics(app)
                if topics is None:
                    continue
                for topic in topics:
                    argv += ["--topic", topic]
                count = app.keys.line(f"How many problems (Enter for "
                                      f"{app.cfg.get('practice', 'count') or 'no limit'}, "
                                      "0 for no limit): ")
                if count.isdigit():
                    argv += ["--count", count]
                dispatch(app, parser.parse_args(argv))
            elif key == "3":
                dispatch(app, parser.parse_args(["random"]))
            elif key == "4":
                dispatch(app, parser.parse_args(["review"]))
            elif key == "5":
                browse(app, parser)
            elif key == "6":
                dispatch(app, parser.parse_args(["exam"]))
            elif key == "7":
                dispatch(app, parser.parse_args(["stats"]))
            elif key == "8":
                dispatch(app, parser.parse_args(["add"]))
                app.reload_bank()
            elif key in ("?", "h"):
                r.write()
                for label, text in MENU_HELP:
                    r.write(f"{label:<20} " + r.style(text, "dim"))
                r.write(r.style("Each of these is also a command; `mtrain --help` lists them.",
                                "dim"))
            else:
                r.write(r.style("Press one of the keys shown, or ? for help.", "dim"))
                redraw = False
        except (UserError, ValueError) as exc:
            r.write(str(exc))
        except SystemExit:
            pass


def ask_topics(app: App) -> list[str]:
    """Topics for a practice session, typed as names or as numbers from the
    topic list; an empty list means every topic."""
    while True:
        text = app.keys.line("Topic (Enter for all, ? lists them): ").strip()
        if text != "?":
            break
        print_topics(app, topic_table(app, Filter()), numbered=True)
    if not text:
        return []
    words = text.replace(",", " ").split()
    if all(word.isdigit() for word in words):
        rows = topic_table(app, Filter())
        if not all(1 <= int(word) <= len(rows) for word in words):
            raise UserError(f"Choose topic numbers from 1 to {len(rows)}; ? lists them.")
        return [rows[int(word) - 1][0] for word in words]
    chosen = []
    for part in (part.strip() for part in text.split(",")):
        try:      # a title with spaces ("group theory"), else several names
            chosen.append(resolve_topic(app, part))
        except UserError:
            if len(part.split()) == 1:
                raise
            chosen += [resolve_topic(app, word) for word in part.split()]
    return chosen


def choose_practice_topics(app: App) -> list[str] | None:
    rows = topic_table(app, Filter(), ancestors=True)
    picker = TopicMenu(rows, app.bank.topics.title)
    topic = picker.choose(app.keys, app.renderer, practice=True)
    if topic is None:
        return None
    if topic == "":
        return []
    if topic == ":":
        return ask_topics(app)
    return [topic]


def browse_problem_list(app: App, problems: list, title: str) -> None:
    ids = [p.id for p in problems]
    labels = [p.title or tex.plain(p.statement[:200]) or p.id for p in problems]
    selected = 0
    while True:
        bookmarks = {row["problem_id"] for row in app.store.bookmarks()}
        entries = [(str(i), ("★ " if pid in bookmarks else "") + label,
                    pid if label != pid else "")
                   for i, (pid, label) in enumerate(zip(ids, labels), 1)]
        action, selected = select_menu(app.keys, app.renderer, title, entries, selected=selected,
                                       shortcut_keys=False, actions=("q", "p", ":", "m", "b"),
                                       footer=(": jump", "p practice"))
        if action in (None, "q"):
            return
        if action == "p":
            shuffled = ids.copy()
            random.shuffle(shuffled)
            Session(app, "practice", shuffled, label=title).run()
            continue
        if action in ("m", "b"):
            selected = min(len(ids) - 1, max(0, selected + (PAGE if action == "m" else -PAGE)))
            continue
        if action == ":":
            action = app.keys.line(f"Problem number (1–{len(ids)}): ")
            if not action.isdigit() or not 1 <= int(action) <= len(ids):
                continue
        session = Session(app, "view", ids, pos=int(action) - 1, label=title)
        session.run()
        selected = session.pos


def pick_problems(app: App, problems: list, title: str) -> None:
    """Open a problem from a scrollable menu or a numbered list on piped input."""
    r = app.renderer
    if not problems:
        r.write(f"No problems: {title}.")
        return
    if has_live_menu(app.keys, r):
        browse_problem_list(app, problems, title)
        return
    start = 0

    def page() -> int:
        chunk = problems[start:start + PAGE]
        r.write()
        r.write(r.style(title, "bold") + r.style(
            f"  {start + 1}–{start + len(chunk)} of {len(problems)}", "dim"))
        print_listing(app, chunk, first_number=start + 1)
        return start + len(chunk)

    shown = page()
    while True:
        prompt = ["number opens a problem"]
        if shown < len(problems):
            prompt.append("m more")
        if start > 0:
            prompt.append("b previous page")
        prompt += ["p practise these", "Enter goes back"]
        text = app.keys.line(" · ".join(prompt) + ": ").strip().lower()
        if text in ("", "q"):
            return
        if text == "m" and shown < len(problems):
            start = shown
        elif text == "b" and start > 0:
            start = max(0, start - PAGE)
        elif text == "p":
            ids = [p.id for p in problems]
            random.shuffle(ids)
            r.write(r.style(f"Practice — {title} — {len(ids)} problems — not recorded", "dim"))
            Session(app, "practice", ids, label=title).run()
        elif text.isdigit() and 1 <= int(text) <= len(problems):
            Session(app, "view", [p.id for p in problems], pos=int(text) - 1,
                    label=title).run()
            start = (int(text) - 1) // PAGE * PAGE
        else:
            r.write(r.style(f"Type a number from 1 to {len(problems)}, or press Enter to "
                            "go back.", "dim"))
            continue
        shown = page()


def browse(app: App, parser: argparse.ArgumentParser) -> None:
    r = app.renderer
    redraw = True
    live = has_live_menu(app.keys, r)
    selected = 0
    topic_picker = None
    entries = [("t", "Topics"), ("a", "All problems"), ("e", "Examinations"),
               ("s", "Sources"), ("f", "Find text"), ("o", "Open a problem by id"),
               ("b" if live else "k", "Bookmarks"), ("q", "Back")]
    while True:
        bank = app.bank
        if live:
            key, selected = select_menu(app.keys, r, "Browse", entries, selected=selected,
                                        subtitle=f"{len(bank.problems)} problems")
        else:
            if redraw:
                r.write()
                r.write(r.style("Browse", "bold") + r.style(f"   {len(bank.problems)} problems", "dim"))
                options(app, entries)
            key = app.keys.key()
        redraw = True
        everything = Filter(include_unreviewed=True)
        try:
            if key == "t":
                if live:
                    if topic_picker is None:
                        rows = topic_table(app, Filter(), ancestors=True)
                        topic_picker = TopicMenu(rows, bank.topics.title)
                    topic = topic_picker.choose(app.keys, r)
                else:
                    rows = topic_table(app, Filter())
                    print_topics(app, rows, numbered=True)
                    text = app.keys.line("Topic number to list its problems (Enter goes back): ")
                    topic = (rows[int(text) - 1][0] if text.isdigit() and
                             1 <= int(text) <= len(rows) else None)
                while topic:
                    flt = Filter(topics=[topic], include_unreviewed=True)
                    pick_problems(app, listing_order(bankmod.select(bank, flt)),
                                  bank.topics.path_title(topic))
                    topic = topic_picker.choose(app.keys, r) if live else None
            elif key == "a":
                pick_problems(app, listing_order(bankmod.select(bank, everything)),
                              "All problems")
            elif key == "e":
                choice = choose_exam(app, exam_table(app), "Examination number to see its "
                                     "questions (Enter goes back): ")
                if choice:
                    members = choice[1]
                    pick_problems(app, members, members[0].exam_label)
            elif key == "s":
                dispatch(app, parser.parse_args(["sources"]))
            elif key == "f":
                text = app.keys.line("Find: ")
                if text:
                    flt = Filter(text=text, include_unreviewed=True)
                    pick_problems(app, listing_order(bankmod.select(bank, flt)),
                                  f"Problems containing “{text}”")
            elif key == "o":
                ref = app.keys.line("Problem id (or part of one): ")
                hits = bank.find(ref) if ref else []
                if ref and not hits:
                    r.write(f"No problem id contains {ref!r}; f finds text in statements.")
                elif len(hits) == 1:
                    Session(app, "view", [hits[0].id], label=hits[0].id).run()
                elif hits:
                    pick_problems(app, listing_order(hits), f"Problem ids containing “{ref}”")
            elif key in ("b", "k"):
                marked = [bank.by_id[row["problem_id"]] for row in app.store.bookmarks()
                          if row["problem_id"] in bank.by_id]
                if marked:
                    pick_problems(app, marked, "Bookmarks")
                else:
                    r.write("No bookmarks yet. Press b on any problem to bookmark it.")
            elif key in ("q", "esc", "eof", None):
                return
            else:
                r.write(r.style("Press one of the keys shown.", "dim"))
                redraw = False
        except (UserError, ValueError) as exc:
            r.write(str(exc))
        except SystemExit:
            pass


# -- first run --------------------------------------------------------------

def sample_bank() -> Path:
    """A copy of the bundled sample bank in the data directory, made on first
    use and kept afterwards, so that edits to it are not lost."""
    target = configmod.data_dir() / "sample-bank"
    if not target.is_dir():
        with resources.as_file(resources.files("mtrain") / "data" / "sample-bank") as source:
            shutil.copytree(source, target)
    return target


def use_bank(app: App, folder: Path) -> None:
    """Make folder the problem bank in the configuration file."""
    r = app.renderer
    if os.environ.get("MTRAIN_BANK"):
        r.write(f"MTRAIN_BANK is set in this shell, so the configuration's bank is ignored. "
                f"Point it at {folder} or unset it.")
        return
    path = configmod.config_path()
    configmod.set_bank(path, folder, EXAMPLE_CONFIG.read_text(encoding="utf-8"))
    app.cfg = configmod.load()
    app.reload_bank()
    for complaint in app.cfg.problems:
        r.write(f"warning: {complaint}")
    ready = sum(1 for p in app.bank.problems if p.status == "ok")
    r.write(f"Problem bank: {folder} ({ready} problems ready).")
    r.write(r.style(f"Saved in {path}; `mtrain config --edit` changes it later.", "dim"))


def welcome(app: App) -> bool:
    """Shown while the bank is empty. False: the user chose to quit."""
    r = app.renderer
    r.write()
    r.write(r.style("Welcome to mtrain", "bold"))
    r.write("mtrain shows mathematics problems from a problem bank: a folder of Markdown "
            "files, one problem each.")
    r.write(f"There are no problems in {app.cfg.bank} yet.")
    r.write()
    entries = [("s", "Start with the sample bank",
                "100 problems: calculus, linear algebra, analysis, algebra"),
               ("f", "Use a folder of problems you already have"),
               ("m", "Continue to the menu"), ("q", "Quit")]
    live = has_live_menu(app.keys, r)
    selected = 0
    if not live:
        options(app, entries)
    while True:
        if live:
            key, selected = select_menu(app.keys, r, "Choose a problem bank", entries,
                                        selected=selected)
        else:
            key = app.keys.key()
        if key == "s":
            use_bank(app, sample_bank())
            return True
        if key == "f":
            text = app.keys.line("Folder: ")
            if not text:
                continue
            folder = Path(text).expanduser().resolve()
            if not folder.is_dir():
                r.write(f"{folder} is not a folder.")
                continue
            if not bankmod.problem_files(folder):
                r.write(f"No problem files (*.md) in {folder}. To bring problems in from "
                        "elsewhere, see `mtrain import --help` and docs/importing.md.")
                continue
            use_bank(app, folder)
            return True
        if key == "m":
            return True
        if key in ("q", "esc", "eof", None):
            r.write(r.style("Run `mtrain` again to choose a bank; `mtrain --help` lists "
                            "every command.", "dim"))
            return False


# -- entry point ------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mtrain", description="Mathematical training in the terminal. "
        "Run without arguments for the menu.")
    parser.add_argument("--version", action="version", version=f"mtrain {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def command(name, func, help_text, filters=False, **kwargs):
        p = sub.add_parser(name, help=help_text, description=help_text, **kwargs)
        p.set_defaults(func=func)
        if filters:
            add_filters(p)
        return p

    p = command("random", cmd_random, "show random problems, one at a time; nothing is recorded",
                filters=True)
    p.add_argument("--unseen", action="store_true", help="only problems you have not met yet")

    p = command("practice", cmd_practice, "a practice session (add --record to keep records)",
                filters=True)
    p.add_argument("-r", "--record", action="store_true", help="record the session")
    p.add_argument("--no-record", action="store_true", help="do not record, whatever the default")
    p.add_argument("-n", "--count", type=int, metavar="N", help="number of problems; 0 = no limit")
    p.add_argument("-d", "--duration", metavar="TIME", help="time limit, e.g. 90m or 1h30m")
    p.add_argument("--unseen", action="store_true", help="only problems you have not met yet")
    p.add_argument("--repeat", action="store_true",
                   help="do not prefer unseen problems; draw from the whole selection alike")

    p = command("review", cmd_review, "revisit problems that deserve another attempt",
                filters=True)
    for name, text in statsmod.REVIEW_REASONS.items():
        p.add_argument(f"--{name}", action="store_true", help=text)
    p.add_argument("--list", action="store_true", help="show the queue and why, then stop")
    p.add_argument("-n", "--count", type=int, metavar="N", help="at most N problems")
    p.add_argument("--no-record", action="store_true", help="do not record this session")

    p = command("exam", cmd_exam, "sit a whole examination in its original order")
    p.add_argument("exam", nargs="?", help="examination key or part of it; `mtrain exams` lists them")
    p.add_argument("-d", "--duration", metavar="TIME", help="time limit, e.g. 4h")
    p.add_argument("--list", action="store_true", help="list the examinations and stop")
    p.add_argument("--no-record", action="store_true", help="do not record this sitting")
    p.add_argument("--all", action="store_true", dest="include_unreviewed",
                   help="include questions whose text still needs review")

    command("resume", cmd_resume, "continue an interrupted recorded session")

    p = command("topics", cmd_topics, "the topic hierarchy with problem counts", filters=True)
    p.add_argument("--empty", action="store_true", help="also list topics with no problems")
    command("sources", cmd_sources, "where the problems come from")
    command("exams", cmd_exams, "the examinations in the bank")

    p = command("list", cmd_list, "list problems", filters=True)
    p.add_argument("--bookmarked", action="store_true")
    p.add_argument("--limit", type=int, default=0, metavar="N")
    p = command("search", cmd_list, "search statements and metadata (accents ignored)",
                filters=True)
    p.add_argument("text", help="words that must all occur")
    p.add_argument("--limit", type=int, default=0, metavar="N")

    p = command("show", cmd_show, "display one problem; this is not an attempt")
    p.add_argument("id", help="problem id, or a unique part of one")
    p.add_argument("--hints", action="store_true")
    p.add_argument("--answer", action="store_true")
    p.add_argument("--solution", action="store_true")
    p.add_argument("--full", action="store_true", help="hints, answer and solution")

    p = command("stats", cmd_stats, "statistics from recorded sessions", filters=True)
    p.add_argument("--last", metavar="TIME", help="only the last period, e.g. 30d")
    p = command("history", cmd_history, "recent recorded sessions")
    p.add_argument("--limit", type=int, default=15, metavar="N")
    p.add_argument("--session", type=int, metavar="N", help="the attempts of one session")
    p = command("reassess", cmd_reassess, "correct the verdict of a recorded attempt")
    p.add_argument("attempt", type=int, help="attempt number (see mtrain history --session N)")
    p.add_argument("outcome", choices=OUTCOMES)
    p.add_argument("--reason", help="why, for the record")

    p = command("bookmark", cmd_bookmark, "bookmark a problem")
    p.add_argument("id")
    p.add_argument("--reason")
    p.add_argument("--remove", action="store_true")
    command("bookmarks", cmd_bookmarks, "list bookmarks")
    p = command("note", cmd_note, "attach a personal note to a problem")
    p.add_argument("id")
    p.add_argument("text", nargs="*")
    p = command("notes", cmd_notes, "list personal notes")
    p.add_argument("id", nargs="?")

    p = command("add", cmd_add, "write a new problem in your editor")
    p.add_argument("-t", "--topic", action="append", default=[])
    p.add_argument("--type", choices=bankmod.TYPES)
    p = command("edit", cmd_edit, "edit a problem file, then validate it")
    p.add_argument("id")
    p = command("validate", cmd_validate, "check problem files")
    p.add_argument("path", nargs="?", help="a file or directory; default: the whole bank")
    p.add_argument("--errors-only", action="store_true")
    p = command("import", cmd_import, "import problems (Markdown files, or the acquisition JSONL)")
    p.add_argument("path")
    p.add_argument("--force", action="store_true",
                   help="overwrite files edited by hand since the last import")

    p = command("export", cmd_export, "export personal records")
    p.add_argument("--format", choices=("json", "csv"), default="json")
    p.add_argument("-o", "--out", metavar="FILE")
    p = command("backup", cmd_backup, "copy the personal database to a backup file")
    p.add_argument("path", nargs="?")
    p = command("config", cmd_config, "show the configuration and data locations")
    p.add_argument("--init", action="store_true", help="write a commented configuration file")
    p.add_argument("--bank", metavar="DIR", help="with --init: the problem bank to use")
    p.add_argument("--edit", action="store_true", help="open the configuration in the editor")
    command("doctor", cmd_doctor, "check the terminal and show a rendering test")
    return parser


def dispatch(app: App, args) -> int:
    return args.func(app, args) or 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    app = App()
    for complaint in app.cfg.problems:
        print(f"warning: {complaint}", file=sys.stderr)
    try:
        if not getattr(args, "func", None):
            return menu(app, parser)
        return dispatch(app, args)
    except UserError as exc:
        print(exc, file=sys.stderr)
        return 1
    except ValueError as exc:      # bad topic names, durations and the like
        print(exc, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print()
        return 130
    except BrokenPipeError:
        return 0
    finally:
        app.close()


if __name__ == "__main__":
    sys.exit(main())

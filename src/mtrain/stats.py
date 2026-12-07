"""Statistics and history, computed from recorded attempts.

How things are counted, stated once:

  * Only attempts from recorded sessions exist here at all.
  * "Assessed" means the outcome is correct, partial, incorrect or uncertain.
    Skipped and abandoned attempts are reported separately and are never
    counted as incorrect; neither is "uncertain".
  * "Unaided" means correct with no hint, answer or solution seen beforehand.
  * Verdicts checked against a stored key and verdicts you gave yourself are
    counted apart wherever both appear.
  * Times are solving times (up to the assessment or to opening the
    solution), from attempts that were assessed.

No rating or score is derived from any of this.
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .bank import Bank, Filter, Topics
from .config import format_duration
from .store import Store, assisted, independent

ASSESSED = ("correct", "partial", "incorrect", "uncertain")


def since_stamp(seconds: float | None) -> str | None:
    if not seconds:
        return None
    moment = datetime.now(timezone.utc) - timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _local(stamp: str | None) -> str:
    if not stamp:
        return "—"
    moment = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M")


def _median(values) -> float | None:
    values = [v for v in values if v and v > 0]
    return statistics.median(values) if values else None


def _tally(attempts) -> dict:
    assessed = [a for a in attempts if a["outcome"] in ASSESSED]
    return {
        "attempts": len(attempts),
        "assessed": len(assessed),
        "distinct": len({a["problem_id"] for a in attempts}),
        **{o: sum(1 for a in assessed if a["outcome"] == o) for o in ASSESSED},
        "unaided": sum(1 for a in assessed if independent(a)),
        "helped": sum(1 for a in assessed if a["outcome"] == "correct" and assisted(a)),
        "auto": sum(1 for a in assessed if a["assessed_by"] == "auto"),
        "self": sum(1 for a in assessed if a["assessed_by"] == "self"),
        "skipped": sum(1 for a in attempts if a["outcome"] == "skipped"),
        "abandoned": sum(1 for a in attempts if a["outcome"] == "abandoned"),
        "median": _median(a["solve_seconds"] for a in assessed),
        "mean": (statistics.fmean([a["solve_seconds"] for a in assessed if a["solve_seconds"] > 0])
                 if any(a["solve_seconds"] > 0 for a in assessed) else None),
    }


def recovered(attempts) -> int:
    """Problems answered incorrectly (or only partially) at some point and
    answered correctly at a later attempt."""
    history = defaultdict(list)
    for a in attempts:
        if a["outcome"] in ASSESSED:
            history[a["problem_id"]].append(a["outcome"])
    count = 0
    for outcomes in history.values():
        for i, outcome in enumerate(outcomes):
            if outcome in ("incorrect", "partial") and "correct" in outcomes[i + 1:]:
                count += 1
                break
    return count


def _table(rows: list[list[str]], header: list[str]) -> list[str]:
    widths = [max(len(str(row[i])) for row in [header, *rows]) for i in range(len(header))]
    def fmt(row):
        return "  " + "  ".join(str(cell).ljust(widths[i]) if i == 0 else str(cell).rjust(widths[i])
                                 for i, cell in enumerate(row)).rstrip()
    return [fmt(header)] + [fmt(row) for row in rows]


def _group_row(name: str, attempts, in_bank: int | None) -> list[str]:
    t = _tally(attempts)
    return [name, str(t["attempts"]), f"{t['distinct']}/{in_bank}" if in_bank is not None
            else str(t["distinct"]), f"{t['correct']}/{t['assessed']}", str(t["unaided"]),
            format_duration(t["median"]) if t["median"] else "—"]


def stats_lines(store: Store, bank: Bank, flt: Filter | None = None,
                last_seconds: float | None = None) -> list[str]:
    flt = flt or Filter(include_unreviewed=True)
    attempts = store.attempts(since=since_stamp(last_seconds), finished_only=True)
    restricted = bool(flt.topics or flt.sources or flt.types or flt.years or flt.levels
                      or flt.difficulty)
    if restricted:
        attempts = [a for a in attempts if a["problem_id"] in bank.by_id
                    and flt.matches(bank.by_id[a["problem_id"]])]
    pool = [p for p in bank.problems if flt.matches(p)]
    scope = flt.describe() if restricted else "all problems"
    period = f"last {format_duration(last_seconds)}" if last_seconds else "all time"
    lines = [f"Recorded practice — {scope}, {period}", ""]
    if not attempts:
        lines.append("  No recorded attempts yet. Choose Recorded practice in the menu, or run "
                     "`mtrain practice --record`.")
        return lines
    t = _tally(attempts)
    session_ids = {a["session_id"] for a in attempts}
    active = sum(s["active_seconds"] for s in store.sessions() if s["id"] in session_ids)
    lines.append(f"  Time          {format_duration(active)} active in {len(session_ids)} "
                 f"session{'s' if len(session_ids) != 1 else ''}"
                 + (" (whole sessions that touch this selection)" if restricted else ""))
    extra = ", ".join(f"{t[k]} {k}" for k in ("skipped", "abandoned") if t[k])
    lines.append(f"  Attempts      {t['attempts']} on {t['distinct']} distinct problems"
                 + (f"  ({extra}; not counted below)" if extra else ""))
    lines.append(f"  Assessed      {t['assessed']}: {t['correct']} correct · {t['partial']} partial"
                 f" · {t['incorrect']} incorrect · {t['uncertain']} uncertain")
    lines.append(f"  Correct       {t['unaided']} unaided · {t['helped']} after a hint, "
                 f"answer or solution")
    ungraded = t["assessed"] - t["auto"] - t["self"]
    lines.append(f"  Verdicts      {t['auto']} checked against a stored key · "
                 f"{t['self']} self-assessed" + (f" · {ungraded} left ungraded" if ungraded else ""))
    if t["median"]:
        lines.append(f"  Solving time  median {format_duration(t['median'])} · "
                     f"mean {format_duration(t['mean'])} per assessed attempt")
    lines.append(f"  Recovered     {recovered(attempts)} problem(s) first missed, later correct")
    attempted_in_pool = len({a["problem_id"] for a in attempts} & {p.id for p in pool})
    if pool:
        lines.append(f"  Coverage      {attempted_in_pool} of {len(pool)} problems attempted "
                     f"({100 * attempted_in_pool // len(pool)}%)")

    header = ["", "attempts", "problems", "correct", "unaided", "median"]
    by_topic = defaultdict(list)
    by_source = defaultdict(list)
    by_type = defaultdict(list)
    for a in attempts:
        p = bank.by_id.get(a["problem_id"])
        if p is None:
            by_source["(no longer in the bank)"].append(a)
            continue
        for topic in {t_.split(".")[0] for t_ in p.topic_list}:
            by_topic[topic].append(a)
        by_source[p.exam_label.rsplit(" · ", 1)[0] if p.exam_key else
                  (p.source.get("category") or "unknown")].append(a)
        by_type[p.type].append(a)
    topic_pool = defaultdict(set)
    for p in pool:
        for topic in {t_.split(".")[0] for t_ in p.topic_list}:
            topic_pool[topic].add(p.id)
    rows = [_group_row(bank.topics.title(topic), by_topic[topic], len(topic_pool.get(topic, ())))
            for topic in sorted(by_topic, key=lambda k: -len(by_topic[k]))]
    lines += ["", "By topic (a problem with several topics counts under each)"] + _table(rows, header)
    untouched = sorted((topic for topic in topic_pool if topic not in by_topic),
                       key=lambda k: -len(topic_pool[k]))
    if untouched:
        lines.append("  Not yet attempted: " + ", ".join(
            f"{bank.topics.title(t_)} ({len(topic_pool[t_])})" for t_ in untouched))
    rows = [_group_row(name, group, None)
            for name, group in sorted(by_source.items(), key=lambda kv: -len(kv[1]))]
    lines += ["", "By source"] + _table(rows, header)
    rows = [_group_row(name, group, None)
            for name, group in sorted(by_type.items(), key=lambda kv: -len(kv[1]))]
    lines += ["", "By problem type"] + _table(rows, header)

    months = defaultdict(list)
    for a in attempts:
        months[a["started_at"][:7]].append(a)
    if len(months) > 1:
        rows = [_group_row(month, months[month], None) for month in sorted(months)[-6:]]
        lines += ["", "By month"] + _table(rows, header)

    again = len(review_queue(store, bank, DEFAULT_REVIEW, flt))
    lines += ["", f"  {again} problem(s) in this selection currently deserve another attempt "
              "— see `mtrain review --list`.",
              "  Problems differ widely in difficulty; compare these figures with care."]
    return lines


def history_lines(store: Store, bank: Bank, limit: int = 15) -> list[str]:
    sessions = store.sessions(limit=limit)
    if not sessions:
        return ["No recorded sessions yet."]
    marks = {"correct": "✓", "partial": "◐", "incorrect": "✗", "uncertain": "?"}
    lines = []
    for s in sessions:
        attempts = store.attempts(session_id=s["id"])
        tally = "  ".join(f"{sum(1 for a in attempts if a['outcome'] == o)}{mark}"
                          for o, mark in marks.items())
        state = "" if s["status"] == "completed" else f"  [{s['status']}]"
        lines.append(f"#{s['id']:<4} {_local(s['started_at'])}  {s['mode']:<8} "
                     f"{format_duration(s['active_seconds']):>8}  {len(attempts):>2} problems  "
                     f"{tally}{state}")
        if s["label"]:
            lines.append(f"      {s['label']}")
    lines.append("")
    lines.append("`mtrain history --session N` lists the attempts of one session.")
    return lines


def session_lines(store: Store, bank: Bank, session_id: int) -> list[str]:
    s = store.session(session_id)
    if s is None:
        return [f"No session #{session_id}."]
    lines = [f"Session #{s['id']} — {s['mode']}, {s['status']}",
             f"  started {_local(s['started_at'])}, ended {_local(s['ended_at'])}, "
             f"{format_duration(s['active_seconds'])} active",
             f"  selection: {s['label'] or '—'}", ""]
    header = ["attempt", "problem", "outcome", "by", "help", "solving", "reading"]
    rows = []
    for a in store.attempts(session_id=session_id):
        helps = []
        if a["hints_used"]:
            helps.append(f"{a['hints_used']} hint{'s' if a['hints_used'] > 1 else ''}")
        if a["answer_revealed"]:
            helps.append("answer")
        if a["solution_revealed"]:
            helps.append("solution")
        rows.append([f"{a['id']}", a["problem_id"], a["outcome"] or "in progress",
                     a["assessed_by"] or "—", ", ".join(helps) or "—",
                     format_duration(a["solve_seconds"]), format_duration(a["review_seconds"])])
    if rows:
        widths = [max(len(row[i]) for row in [header, *rows]) for i in range(len(header))]
        for row in [header, *rows]:
            lines.append("  " + "  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())
    for a in store.attempts(session_id=session_id):
        for rev in store.revisions(a["id"]):
            lines.append(f"  attempt {a['id']}: {rev['old_outcome']} → {rev['new_outcome']} on "
                         f"{_local(rev['changed_at'])}"
                         + (f" ({rev['reason']})" if rev["reason"] else ""))
        for note in store.db.execute("SELECT * FROM notes WHERE attempt_id = ?", (a["id"],)):
            lines.append(f"  attempt {a['id']} note: {note['text']}")
    lines += ["", "`mtrain reassess ATTEMPT OUTCOME` corrects a verdict; the earlier one stays "
                  "on record."]
    return lines


# -- review selection -------------------------------------------------------

REVIEW_REASONS = {
    "incorrect": "last attempt incorrect",
    "partial": "last attempt partially correct",
    "uncertain": "last attempt uncertain",
    "skipped": "skipped or abandoned last time",
    "assisted": "last solved with a hint or the answer",
    "revealed": "solution opened before finishing",
    "bookmarked": "bookmarked",
    "solved": "solved before (attempt again)",
}
DEFAULT_REVIEW = ("incorrect", "partial", "uncertain", "skipped", "assisted", "revealed")


def review_reasons(attempt, bookmarked: bool) -> list[str]:
    """Every review category a problem falls under, judged by its most recent
    finished attempt alone. Nothing is scheduled or weighted."""
    reasons = []
    if attempt is not None:
        outcome = attempt["outcome"]
        if outcome in ("incorrect", "partial", "uncertain"):
            reasons.append(outcome)
        if outcome in ("skipped", "abandoned"):
            reasons.append("skipped")
        if attempt["solution_revealed"]:
            reasons.append("revealed")
        if outcome == "correct":
            if attempt["hints_used"] or attempt["answer_revealed"]:
                reasons.append("assisted")
            reasons.append("solved")
    if bookmarked:
        reasons.append("bookmarked")
    return reasons


def review_queue(store: Store, bank: Bank, categories, flt: Filter) -> list[tuple[str, list[str]]]:
    """(problem id, matching reasons), longest-waiting first."""
    latest = store.latest_attempts()
    marked = {row["problem_id"] for row in store.bookmarks()}
    wanted = set(categories)
    queue = []
    for pid in set(latest) | marked:
        problem = bank.by_id.get(pid)
        if problem is None or not flt.matches(problem):
            continue
        reasons = [r for r in review_reasons(latest.get(pid), pid in marked) if r in wanted]
        if reasons:
            when = (latest[pid]["started_at"], latest[pid]["id"]) if pid in latest else ("", 0)
            queue.append((when, pid, reasons))
    queue.sort()
    return [(pid, reasons) for _, pid, reasons in queue]


__all__ = ["stats_lines", "history_lines", "session_lines", "review_queue", "review_reasons",
           "REVIEW_REASONS", "DEFAULT_REVIEW", "Topics"]

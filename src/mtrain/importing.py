"""Bringing problems into the bank.

Two kinds of input are understood:

  * Markdown problem files in mtrain's own format (a file or a directory);
  * an acquisition-stage JSONL bank (`schema_version: 1`), one record per
    question, optionally with an import-map.json beside it that says how the
    short source and level codes of the records should be written out.

Imports are idempotent. A small state file in the bank (.import-state.json)
remembers what the importer last wrote for each problem, so that a later run
can update files it owns while leaving alone anything edited by hand since.
Nothing outside the bank directory is modified, and no answer, solution, date
or classification is invented: a field absent from the source stays empty.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from . import bank as bankmod
from .bank import Problem

STATE_FILE = ".import-state.json"
REPORT_FILE = "_import-report.md"
MAP_FILE = "import-map.json"

_LEGACY_TYPES = {"multiple_choice": "multiple-choice", "true_false": "multiple-select",
                 "written": "written"}
_LEGACY_TOPICS = {"linear_algebra": "algebra.linear", "real_analysis": "analysis.real",
                  "group_theory": "algebra.groups", "ring_theory": "algebra.rings",
                  "topology": "topology.general"}
_READY = ("manually_transcribed", "transcribed_from_pdf")


@dataclass
class Report:
    source: str
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    kept_local: list[str] = field(default_factory=list)      # edited by hand; not overwritten
    duplicates: list[tuple[str, str]] = field(default_factory=list)   # (dropped id, kept id)
    rejected: list[str] = field(default_factory=list)        # could not be imported, with reason
    problems: list[Problem] = field(default_factory=list)    # everything considered
    considered: int = 0

    def summary(self) -> str:
        return (f"{len(self.created)} created, {len(self.updated)} updated, "
                f"{len(self.unchanged)} unchanged, {len(self.kept_local)} kept (edited locally), "
                f"{len(self.duplicates)} merged as duplicates, {len(self.rejected)} rejected")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def content_key(p: Problem) -> str:
    """Identity of a problem's text, for conservative duplicate detection:
    the statement and choices, ignoring whitespace differences. Case matters
    in mathematical notation, including when it appears outside math spans."""
    blob = p.statement + "\n" + "\n".join(f"{label}|{body}" for label, body in p.choices)
    return _hash(re.sub(r"\s+", " ", blob).strip())


def _load_state(root: Path) -> dict:
    try:
        return json.loads((root / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(root: Path, state: dict) -> None:
    (root / STATE_FILE).write_text(json.dumps(state, indent=1, sort_keys=True) + "\n",
                                   encoding="utf-8")


def _escape_raw(text: str) -> str:
    """Unreviewed PDF text is shown verbatim: keep '$' from being read as math."""
    return text.replace("$", "\\$") if text else ""


class MapError(ValueError):
    """The import map beside an acquisition JSONL cannot be used."""


def load_map(directory: Path) -> dict:
    """Read the optional import-map.json kept beside an acquisition JSONL.

    The records name their source and level by short codes. The map says how
    to write those out, so that no particular collection is built into mtrain:

        {"sources": {"<code>": {"category": "entrance-exam",
                                "institution": "Name as it should appear",
                                "examination": "optional fixed name",
                                "level": "optional fixed level",
                                "folder": "optional/{level}-{year}"}},
         "levels":  {"<code>": {"examination": "Name", "level": "masters"}}}

    Without a map, or for a code it does not list, the code itself is used.
    A folder may use {source}, {level}, {year} and {session}."""
    path = directory / MAP_FILE
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise MapError(f"{path}: cannot be read as JSON: {exc}") from None
    if not isinstance(data, dict) or not all(
            isinstance(data.get(key, {}), dict)
            and all(isinstance(v, dict) for v in data.get(key, {}).values())
            for key in ("sources", "levels")):
        raise MapError(f"{path}: expected objects under \"sources\" and \"levels\"")
    return data


def legacy_to_problem(q: dict, sources_rel: str = "..",
                      mapping: dict | None = None) -> tuple[Problem, Path]:
    """Convert one record of the acquisition JSONL into a Problem and the
    relative path it should be stored at."""
    mapping = mapping or {}
    named = (mapping.get("sources") or {}).get(q.get("source"), {})
    ready = q.get("text_status") in _READY and bool(q.get("statement_md"))
    p = Problem(id=q["id"])
    p.type = _LEGACY_TYPES.get(q.get("type"), "written")
    if q.get("problem_type") in bankmod.TYPES:
        p.type = q["problem_type"]
    p.language = {"pt-BR": "pt", "pt": "pt", "en": "en"}.get(q.get("language"), q.get("language"))
    p.status = "ok" if ready else "needs-review"
    p.topics = [_LEGACY_TOPICS.get(t, t) for t in q.get("topics") or []]
    p.title = q.get("title") or None

    src = {"category": named.get("category", "other"),
           "institution": named.get("institution", q.get("source"))}
    level = q.get("level")
    by_level = (mapping.get("levels") or {}).get(level, {})
    src["examination"] = named.get("examination", by_level.get("examination", level))
    src["level"] = named.get("level", by_level.get("level", level))
    src["year"] = q.get("year")
    if q.get("session"):
        src["term"] = str(q["session"]).capitalize()
    section = q.get("section")
    src["section"] = section if section in ("I", "II") else None
    src["question"] = q.get("number")
    src["url"] = q.get("source_url")
    if q.get("source_pdf"):
        src["file"] = f"{sources_rel}/{q['source_pdf']}"
    src["pages"] = q.get("pages")
    p.source = src

    if ready:
        p.statement = q["statement_md"].strip()
        p.choices = [[c["label"], (c.get("text_md") or "").strip()] for c in q.get("choices") or []]
    else:
        p.statement = _escape_raw(q.get("statement_raw") or q.get("raw_text") or "").strip()
        p.choices = [[c["label"], _escape_raw(c.get("text_md") or c.get("text_raw") or "").strip()]
                     for c in q.get("choices") or []]

    answer = q.get("answer")
    if answer and answer.get("value") is not None:
        value = answer["value"]
        p.answer = {"choices": value if isinstance(value, list) else [value],
                    "status": answer.get("status")}
        if answer.get("method"):
            p.answer["note"] = "Key read from the source: " + answer["method"].replace("_", " ") + "."
    if q.get("answer_md"):
        p.answer_text = q["answer_md"].strip()
    if q.get("solution_md"):
        p.solution = q["solution_md"].strip()
    if q.get("hints_md"):
        p.hints = [h.strip() for h in q["hints_md"]]

    notes = []
    if q.get("source_note"):
        notes.append(q["source_note"])
        p.flags.append("source-note")
    if q.get("answer_extraction_note"):
        notes.append(q["answer_extraction_note"])
        p.flags.append("answer-key-unverified")
    if q.get("solution_raw") and not p.solution:
        notes.append("The source prints a solution for this question; it has not been "
                     "transcribed. Open the original with `o`.")
        p.flags.append("solution-in-source")
    if q.get("text_status") == "transcribed_from_pdf":
        notes.append("Statement transcribed from the source PDF; not yet proofread by a "
                     "person against the original.")
    if not ready:
        p.flags.append("raw-extraction")
    p.notes = "\n\n".join(notes)

    template = named.get("folder") or "{source}/{level}-{year}"
    try:
        folder = Path(template.format(source=q.get("source"), level=level, year=q.get("year"),
                                      session=q.get("session") or "").rstrip("-"))
    except (KeyError, IndexError, ValueError) as exc:
        raise ValueError(f"folder {template!r} in {MAP_FILE}: {exc}") from None
    if folder.is_absolute() or ".." in folder.parts:
        raise ValueError(f"folder {template!r} in {MAP_FILE} must stay inside the bank")
    prefix = f"{section.lower()}-" if section in ("I", "II") else ""
    return p, folder / f"{prefix}q{int(q.get('number') or 0):02d}.md"


def _place(root: Path, problem: Problem, relpath: Path, state: dict, existing: dict[str, Path],
           report: Report, force: bool) -> bool:
    path = existing.get(problem.id, root / relpath)
    if problem.id not in existing and path.exists():
        report.rejected.append(f"{problem.id}: destination {path} is already occupied")
        return False
    entry = state.get(problem.id, {})
    # Source metadata is YAML and can include values such as unquoted dates.
    if "merged_sources_yaml" in entry:
        for source in yaml.safe_load(entry["merged_sources_yaml"]):
            if source != problem.source and source not in problem.other_sources:
                problem.other_sources.append(source)
    text = bankmod.serialize(problem)
    new_hash = _hash(text)
    if path.is_file():
        current = path.read_text(encoding="utf-8")
        current_hash = _hash(current)
        if current_hash == new_hash:
            report.unchanged.append(problem.id)
        elif force or entry.get("written") == current_hash:
            path.write_text(text, encoding="utf-8")
            report.updated.append(problem.id)
        else:
            report.kept_local.append(problem.id)
            return False
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        report.created.append(problem.id)
    state[problem.id] = {**entry, "written": new_hash, "path": str(path.relative_to(root))}
    existing[problem.id] = path
    return True


def _existing_paths(root: Path) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for path in bankmod.problem_files(root) if root.is_dir() else []:
        try:
            paths.setdefault(bankmod.read(path).id, path)
        except (bankmod.ProblemError, OSError, UnicodeDecodeError):
            continue
    return paths


def import_legacy(jsonl: Path, root: Path, force: bool = False) -> Report:
    report = Report(source=str(jsonl))
    root.mkdir(parents=True, exist_ok=True)
    state = _load_state(root)
    existing = _existing_paths(root)
    rel = os.path.relpath(jsonl.resolve().parent, root.resolve())
    mapping = load_map(jsonl.resolve().parent)
    seen: dict[str, Problem] = {}
    converted: list[tuple[Problem, Path]] = []
    ids = set()
    for n, line in enumerate(jsonl.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        report.considered += 1
        try:
            record = json.loads(line)
            problem, relpath = legacy_to_problem(record, rel, mapping)
            if not isinstance(problem.id, str) or not bankmod.ID_RE.fullmatch(problem.id):
                raise ValueError(f"invalid problem id {problem.id!r}")
            if problem.id in ids:
                raise ValueError(f"repeated problem id {problem.id!r}")
            ids.add(problem.id)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            report.rejected.append(f"{jsonl.name} line {n}: {exc}")
            continue
        key = content_key(problem)
        if problem.status == "ok" and key in seen and seen[key].id != problem.id:
            # The same text from another source: one problem, two references.
            seen[key].other_sources.append(problem.source)
            report.duplicates.append((problem.id, seen[key].id))
            continue
        if problem.status == "ok":
            seen.setdefault(key, problem)
        converted.append((problem, relpath))
    for problem, relpath in converted:
        report.problems.append(problem)
        _place(root, problem, relpath, state, existing, report, force)
    _save_state(root, state)
    return report


def import_markdown(source: Path, root: Path, force: bool = False) -> Report:
    report = Report(source=str(source))
    root.mkdir(parents=True, exist_ok=True)
    state = _load_state(root)
    existing = _existing_paths(root)
    topics = bankmod.Topics.load(root)
    by_content: dict[str, set[str]] = {}
    content_by_id = {}
    assigned = {entry["id_source"]: pid for pid, entry in state.items() if "id_source" in entry}
    for pid, path in existing.items():
        try:
            key = content_key(bankmod.read(path))
            content_by_id[pid] = key
            by_content.setdefault(key, set()).add(pid)
        except (bankmod.ProblemError, OSError):
            pass
    files = [source] if source.is_file() else bankmod.problem_files(source)
    ids = set()
    for path in files:
        report.considered += 1
        try:
            problem = bankmod.read(path)
        except (bankmod.ProblemError, OSError, UnicodeDecodeError) as exc:
            report.rejected.append(str(exc))
            continue
        id_source = None
        if not problem.id:
            id_source = str(path.resolve())
            problem.id = assigned.get(id_source) or bankmod.new_id(set(existing) | set(state))
        problem.path = str(path)
        errors = [i for i in bankmod.validate(problem, topics) if i.level == "error"]
        if errors:
            report.rejected.append("\n".join(str(issue) for issue in errors))
            continue
        if problem.id in ids:
            report.rejected.append(f"{path}: repeated problem id {problem.id!r}")
            continue
        ids.add(problem.id)
        key = content_key(problem)
        if problem.id not in existing and by_content.get(key):
            kept_id = min(by_content[key])
            kept_path = existing[kept_id]
            kept = bankmod.read(kept_path)
            if problem.source and problem.source != kept.source \
                    and problem.source not in kept.other_sources:
                entry = state.get(kept_id)
                if entry and entry["written"] != _hash(kept_path.read_text(encoding="utf-8")):
                    report.kept_local.append(kept_id)
                    continue
                kept.other_sources.append(problem.source)
                merged = bankmod.serialize(kept)
                kept_path.write_text(merged, encoding="utf-8")
                if entry:
                    sources = yaml.safe_load(entry.get("merged_sources_yaml", "[]"))
                    sources.append(problem.source)
                    entry["merged_sources_yaml"] = yaml.safe_dump(sources, allow_unicode=True)
                    entry["written"] = _hash(merged)
            report.duplicates.append((problem.id, kept_id))
            continue
        problem.path = None
        rel = path.relative_to(source) if source.is_dir() else Path(path.name)
        report.problems.append(problem)
        if _place(root, problem, Path("imported") / rel, state, existing, report, force):
            if problem.id in content_by_id:
                by_content[content_by_id[problem.id]].discard(problem.id)
            content_by_id[problem.id] = key
            by_content.setdefault(key, set()).add(problem.id)
            if id_source:
                state[problem.id]["id_source"] = id_source
                assigned[id_source] = problem.id
    _save_state(root, state)
    return report


def write_report(report: Report, root: Path) -> Path:
    """A Markdown account of the bank after this import."""
    bank = bankmod.load(root)
    problems = bank.problems
    ready = [p for p in problems if p.status == "ok"]
    review = [p for p in problems if p.status != "ok"]
    lines = [
        "# Import report", "",
        f"Generated {date.today().isoformat()} by `mtrain import {report.source}`.", "",
        "## This run", "",
        f"- Records considered: {report.considered}",
        f"- Created: {len(report.created)}",
        f"- Updated: {len(report.updated)}",
        f"- Unchanged: {len(report.unchanged)}",
        f"- Kept as edited locally (not overwritten): {len(report.kept_local)}",
        f"- Merged as duplicates of another problem: {len(report.duplicates)}",
        f"- Rejected: {len(report.rejected)}", "",
        "## The bank now", "",
        f"- Problems: {len(problems)}",
        f"- Ready for practice (`status: ok`): {len(ready)}",
        f"- Left for manual inspection (needs-review or draft): {len(review)}",
        f"- Classified by topic: {sum(1 for p in problems if p.topics)}"
        f" · unclassified: {sum(1 for p in problems if not p.topics)}",
        f"- With an answer key or stored answer: {sum(1 for p in problems if p.has_answer)}",
        f"- With a stored solution: {sum(1 for p in problems if p.has_solution)}",
        f"- Flagged for attention: {sum(1 for p in problems if p.flags)}", "",
        "| Examination | Problems | Ready | Needs review | With key | With solution |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key, members in bank.exams().items():
        lines.append(f"| {members[0].exam_label} | {len(members)} "
                     f"| {sum(1 for p in members if p.status == 'ok')} "
                     f"| {sum(1 for p in members if p.status != 'ok')} "
                     f"| {sum(1 for p in members if p.has_answer)} "
                     f"| {sum(1 for p in members if p.has_solution)} |")
    kinds = Counter(p.type for p in problems)
    lines += ["", "By type: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + "."]
    flags = Counter(flag for p in problems for flag in p.flags)
    if flags:
        lines += ["", "## Flags", ""]
        meaning = {
            "raw-extraction": "text is an unreviewed PDF extraction; mathematics may be damaged",
            "source-note": "a remark about the source (typo, disputed key) is in the Notes section",
            "answer-key-unverified": "the answer key could not be read unambiguously",
            "solution-in-source": "the source prints a solution that has not been transcribed",
        }
        for flag, count in flags.most_common():
            lines.append(f"- `{flag}` ({count}): {meaning.get(flag, '')}")
    if report.duplicates:
        lines += ["", "## Duplicates merged", ""]
        lines += [f"- `{dropped}` → kept as `{kept}`" for dropped, kept in report.duplicates]
    if report.kept_local:
        lines += ["", "## Kept as edited locally", "",
                  "These files changed since the importer wrote them, so they were not "
                  "overwritten (use `--force` to replace them):", ""]
        lines += [f"- `{pid}`" for pid in report.kept_local]
    if report.rejected:
        lines += ["", "## Rejected", ""] + [f"- {message}" for message in report.rejected]
    if review:
        lines += ["", "## Left for manual inspection", "",
                  "Use `mtrain show ID` to inspect a problem or `mtrain edit ID` to correct it. "
                  "During a session, press `o` to open the source file if one is available.", ""]
        lines += [f"- `{p.id}` — {p.source_label()}" for p in sorted(review, key=lambda p: p.id)]
    issues = bankmod.validate_bank(bank)
    if issues:
        lines += ["", "## Validation", ""] + [f"- {issue}" for issue in issues]
    out = root / REPORT_FILE
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out

"""The problem bank: one Markdown file per problem, YAML front matter on top.

The format is documented in docs/problem-format.md. This module parses and
writes problem files, loads a bank directory, knows the topic hierarchy,
filters problems, and validates them. It never touches personal records.
"""
from __future__ import annotations

import difflib

import json
import random
import re
import secrets
import unicodedata
from dataclasses import asdict, dataclass, field
from importlib import resources
from pathlib import Path

import yaml

try:
    from yaml import CSafeLoader as _Loader
except ImportError:  # pure-Python PyYAML
    from yaml import SafeLoader as _Loader

from . import tex

TYPES = ("proof", "computation", "written", "short-answer",
         "multiple-choice", "multiple-select", "counterexample")
OBJECTIVE = ("multiple-choice", "multiple-select", "short-answer")
STATUSES = ("ok", "needs-review", "draft")
CATEGORIES = ("entrance-exam", "qualifying-exam", "textbook", "olympiad",
              "paper", "classic", "original", "research", "other")
SOURCE_KEYS = ("category", "institution", "examination", "level", "year", "term",
               "section", "question", "url", "file", "pages", "reference", "note")
ANSWER_KEYS = ("choices", "accepted", "status", "note")
FRONT_KEYS = ("id", "title", "topics", "type", "difficulty", "language", "status",
              "flags", "source", "other_sources", "answer")
SECTIONS = ("problem", "choices", "hints", "answer", "solution", "references", "notes")
_SECTION_ALIASES = {"statement": "problem", "hint": "hints", "reference": "references",
                    "note": "notes", "alternatives": "choices", "options": "choices"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
UNCLASSIFIED = "unclassified"


class ProblemError(ValueError):
    """A problem file that cannot be read at all."""


@dataclass
class Problem:
    id: str = ""
    title: str | None = None
    topics: list[str] = field(default_factory=list)
    type: str = "written"
    difficulty: int | None = None
    language: str | None = None
    status: str = "ok"
    flags: list[str] = field(default_factory=list)
    source: dict = field(default_factory=dict)
    other_sources: list[dict] = field(default_factory=list)
    answer: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)          # unknown front-matter keys, kept
    statement: str = ""
    choices: list[list[str]] = field(default_factory=list)   # [label, text]
    hints: list[str] = field(default_factory=list)
    answer_text: str = ""
    solution: str = ""
    references: str = ""
    notes: str = ""
    extra_sections: list[list[str]] = field(default_factory=list)  # [heading, text]
    path: str | None = None

    # -- derived -----------------------------------------------------------
    @property
    def correct_choices(self) -> list[str] | None:
        """Labels of the correct choices, or None when there is no key."""
        key = self.answer.get("choices")
        if key is None:
            return None
        return [str(k) for k in (key if isinstance(key, list) else [key])]

    @property
    def accepted_answers(self) -> list[str]:
        accepted = self.answer.get("accepted") or []
        return [str(a) for a in (accepted if isinstance(accepted, list) else [accepted])]

    @property
    def auto_checkable(self) -> bool:
        if self.type in ("multiple-choice", "multiple-select"):
            return bool(self.choices) and self.correct_choices is not None
        if self.type == "short-answer":
            return bool(self.accepted_answers)
        return False

    @property
    def has_answer(self) -> bool:
        return bool(self.answer_text.strip() or self.correct_choices is not None
                    or self.accepted_answers)

    @property
    def has_solution(self) -> bool:
        return bool(self.solution.strip())

    @property
    def topic_list(self) -> list[str]:
        return self.topics or [UNCLASSIFIED]

    @property
    def exam_key(self) -> str | None:
        s = self.source
        if not s.get("examination") or s.get("year") is None:
            return None
        return slug("-".join(str(s[k]) for k in ("institution", "examination", "year", "term")
                             if s.get(k) not in (None, "")))

    @property
    def exam_label(self) -> str:
        s = self.source
        return " · ".join(str(s[k]) for k in ("institution", "examination", "year", "term")
                          if s.get(k) not in (None, ""))

    @property
    def exam_order(self) -> tuple:
        s = self.source
        q = s.get("question")
        qnum = int(q) if isinstance(q, int) or (isinstance(q, str) and q.isdigit()) else 10**6
        return (str(s.get("section") or ""), qnum, str(q or ""), self.id)

    def source_label(self) -> str:
        s = self.source
        parts = [str(s[k]) for k in ("institution", "examination", "year", "term")
                 if s.get(k) not in (None, "")]
        if s.get("section") not in (None, ""):
            parts.append(f"Part {s['section']}")
        if s.get("question") not in (None, ""):
            parts.append(f"Q{s['question']}")
        if not parts and s.get("reference"):
            parts.append(str(s["reference"]))
        if not parts and s.get("category"):
            parts.append(str(s["category"]))
        return " · ".join(parts)

    def source_terms(self) -> set[str]:
        """Slugs a --source filter may match."""
        terms = set()
        for src in [self.source, *self.other_sources]:
            for key in ("category", "institution", "examination", "level"):
                if src.get(key):
                    terms.add(slug(str(src[key])))
        if self.exam_key:
            terms.add(self.exam_key)
        return terms

    def search_text(self) -> str:
        blob = [self.id, self.title or "", " ".join(self.topics), self.type,
                self.source_label(), self.statement,
                " ".join(text for _, text in self.choices)]
        return fold(" ".join(blob))


# -- small text helpers ---------------------------------------------------

def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def fold(text: str) -> str:
    """Lower-case and strip accents, so 'sequencia' finds 'sequência'."""
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def new_id(existing: set[str] | None = None) -> str:
    """A fresh identifier that carries no meaning, so it never needs to change."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    while True:
        candidate = "p-" + "".join(secrets.choice(alphabet) for _ in range(6))
        if not existing or candidate not in existing:
            return candidate


# -- parsing --------------------------------------------------------------

_FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)
_HEADING = re.compile(r"^##[ \t]+(.+?)[ \t]*#*[ \t]*$")
_CHOICE = re.compile(r"^[-*][ \t]+\(([A-Za-z0-9]{1,3})\)[ \t]*(.*)$")
_HINT_ITEM = re.compile(r"^(\d+)[.)][ \t]+(.*)$")


def _split_sections(body: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, list[str]]] = [("", [])]
    fenced = False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        match = None if fenced else _HEADING.match(line)
        if match:
            sections.append((match.group(1).strip(), []))
        else:
            sections[-1][1].append(line)
    return [(name, "\n".join(lines).strip("\n")) for name, lines in sections]


def _parse_choices(text: str) -> list[list[str]]:
    choices: list[list[str]] = []
    for line in text.split("\n"):
        match = _CHOICE.match(line)
        if match:
            choices.append([match.group(1), match.group(2)])
        elif choices:
            choices[-1][1] += "\n" + (line[2:] if line.startswith("  ") else line)
    return [[label, body.strip()] for label, body in choices]


def _parse_hints(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    lines = text.split("\n")
    if not _HINT_ITEM.match(lines[0]):
        return [text]
    hints: list[str] = []
    for line in lines:
        match = _HINT_ITEM.match(line)
        if match:
            hints.append(match.group(2))
        else:
            hints[-1] += "\n" + re.sub(r"^ {1,4}", "", line)
    return [h.strip() for h in hints]


def parse(text: str, path: str | Path | None = None) -> Problem:
    """Read one problem. Raises ProblemError only when the file has no usable
    front matter; everything else is left for validate() to report."""
    where = str(path) if path else "<text>"
    text = text.replace("\r\n", "\n").lstrip("﻿")
    match = _FRONT.match(text)
    if not match:
        raise ProblemError(f"{where}: no YAML front matter (the file must start with '---')")
    try:
        meta = yaml.load(match.group(1), Loader=_Loader) or {}
    except yaml.YAMLError as exc:
        raise ProblemError(f"{where}: front matter is not valid YAML: {exc}") from exc
    if not isinstance(meta, dict):
        raise ProblemError(f"{where}: front matter must be a mapping of fields")

    p = Problem(path=str(path) if path else None)
    p.id = str(meta.get("id") or "").strip()
    p.title = str(meta["title"]) if meta.get("title") is not None else None
    topics = meta.get("topics") or []
    if not isinstance(topics, (list, str)):
        raise ProblemError(f"{where}: topics must be a list of topic ids")
    p.topics = [str(t).strip() for t in ([topics] if isinstance(topics, str) else topics)]
    p.type = str(meta.get("type") or "written").strip()
    p.difficulty = meta.get("difficulty")
    p.language = meta.get("language") or None
    p.status = str(meta.get("status") or "ok").strip()
    flags = meta.get("flags") or []
    if not isinstance(flags, (list, str)):
        raise ProblemError(f"{where}: flags must be a list of markers")
    p.flags = [str(f) for f in ([flags] if isinstance(flags, str) else flags)]
    p.source = meta.get("source") if isinstance(meta.get("source"), dict) else {}
    others = meta.get("other_sources") or []
    p.other_sources = [s for s in others if isinstance(s, dict)] if isinstance(others, list) else []
    p.answer = meta.get("answer") if isinstance(meta.get("answer"), dict) else {}
    p.extra = {k: v for k, v in meta.items() if k not in FRONT_KEYS}
    if "source" in meta and not isinstance(meta["source"], dict) and meta["source"] is not None:
        p.extra["source"] = meta["source"]   # kept so validate() can complain

    for name, content in _split_sections(text[match.end():]):
        key = _SECTION_ALIASES.get(name.lower(), name.lower())
        if name == "":
            if content.strip() and not p.statement:
                p.statement = content.strip()   # body without a "## Problem" heading
        elif key == "problem":
            p.statement = content.strip()
        elif key == "choices":
            p.choices = _parse_choices(content)
        elif key == "hints":
            p.hints = _parse_hints(content)
        elif key == "answer":
            p.answer_text = content.strip()
        elif key == "solution":
            p.solution = content.strip()
        elif key == "references":
            p.references = content.strip()
        elif key == "notes":
            p.notes = content.strip()
        else:
            p.extra_sections.append([name, content.strip()])
    return p


def read(path: Path) -> Problem:
    return parse(path.read_text(encoding="utf-8"), path)


# -- writing --------------------------------------------------------------

class _Dumper(yaml.SafeDumper):
    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _ordered(mapping: dict, order: tuple[str, ...]) -> dict:
    out = {k: mapping[k] for k in order if k in mapping}
    out.update({k: v for k, v in mapping.items() if k not in out})
    return out


def serialize(p: Problem) -> str:
    meta: dict = {"id": p.id, "title": p.title, "topics": list(p.topics), "type": p.type,
                  "difficulty": p.difficulty, "language": p.language, "status": p.status}
    if p.flags:
        meta["flags"] = list(p.flags)
    meta["source"] = _ordered(p.source, SOURCE_KEYS)
    if p.other_sources:
        meta["other_sources"] = [_ordered(s, SOURCE_KEYS) for s in p.other_sources]
    if p.answer:
        meta["answer"] = _ordered(p.answer, ANSWER_KEYS)
    meta.update(p.extra)
    front = yaml.dump(meta, Dumper=_Dumper, sort_keys=False, allow_unicode=True,
                      default_flow_style=False, width=100)
    out = ["---\n" + front + "---", "", "## Problem", "", p.statement.strip()]
    if p.choices:
        out += ["", "## Choices", ""]
        for label, body in p.choices:
            lines = body.split("\n")
            out.append(f"- ({label}) {lines[0]}")
            out += [("  " + line) if line else "" for line in lines[1:]]
    out += ["", "## Hints", ""]
    if len(p.hints) == 1 and not _HINT_ITEM.match(p.hints[0]):
        out.append(p.hints[0])
    else:
        for i, hint in enumerate(p.hints, 1):
            lines = hint.split("\n")
            out.append(f"{i}. {lines[0]}")
            out += [("   " + line) if line else "" for line in lines[1:]]
    out += ["", "## Answer", "", p.answer_text.strip()]
    out += ["", "## Solution", "", p.solution.strip()]
    if p.references.strip():
        out += ["", "## References", "", p.references.strip()]
    if p.notes.strip():
        out += ["", "## Notes", "", p.notes.strip()]
    for heading, content in p.extra_sections:
        out += ["", f"## {heading}", "", content]
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n"


# -- topics ---------------------------------------------------------------

class Topics:
    """A hierarchy of dotted topic identifiers: 'analysis.real' is a child of
    'analysis'. Titles come from topics.yaml in the bank, or the built-in one."""

    def __init__(self, titles: dict[str, str]):
        self.titles = dict(titles)
        self.titles.setdefault(UNCLASSIFIED, "Unclassified")

    @classmethod
    def load(cls, bank_dir: Path | None = None) -> "Topics":
        text = None
        if bank_dir and (bank_dir / "topics.yaml").is_file():
            text = (bank_dir / "topics.yaml").read_text(encoding="utf-8")
        if text is None:
            text = resources.files("mtrain").joinpath("data/topics.yaml").read_text(encoding="utf-8")
        data = yaml.load(text, Loader=_Loader) or {}
        return cls({str(k): str(v) for k, v in data.items()})

    def known(self, topic: str) -> bool:
        return topic in self.titles

    def title(self, topic: str) -> str:
        return self.titles.get(topic) or topic.rsplit(".", 1)[-1].replace("-", " ").title()

    def path_title(self, topic: str) -> str:
        parts = topic.split(".")
        return " / ".join(self.title(".".join(parts[:i + 1])) for i in range(len(parts)))

    def resolve(self, query: str) -> str:
        """Accept an exact id, a unique last component ('groups'), or a title."""
        q = query.strip().lower()
        if q in self.titles:
            return q
        matches = [t for t in self.titles
                   if t.rsplit(".", 1)[-1] == q or slug(self.titles[t]) == slug(q)]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(f"topic {query!r} is ambiguous: {', '.join(sorted(matches))}")
        return q   # unknown topics are allowed; they simply may match nothing

    def suggest(self, query: str, others=()) -> list[str]:
        """Topics whose id, last component or title is close to query."""
        names: dict[str, str] = {}
        for topic in [*self.titles, *others]:
            for name in (topic, topic.rsplit(".", 1)[-1], slug(self.title(topic))):
                names.setdefault(name, topic)
        close = difflib.get_close_matches(slug(query), list(names), n=4, cutoff=0.6)
        return list(dict.fromkeys(names[name] for name in close))[:3]

    @staticmethod
    def covers(selected: str, topic: str) -> bool:
        return topic == selected or topic.startswith(selected + ".")


# -- loading a bank -------------------------------------------------------

@dataclass
class Bank:
    root: Path
    problems: list[Problem]
    topics: Topics
    errors: list[str] = field(default_factory=list)   # files that could not be read

    def __post_init__(self):
        self.by_id = {}
        for p in self.problems:
            self.by_id.setdefault(p.id, p)

    def find(self, ref: str) -> list[Problem]:
        """The problem with this id, or every problem whose id contains it."""
        if ref in self.by_id:
            return [self.by_id[ref]]
        needle = ref.lower()
        return [p for p in self.problems if needle in p.id.lower()]

    def get(self, ref: str) -> Problem:
        """Find a problem by id, or by a unique fragment of one."""
        hits = self.find(ref)
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise KeyError(f"no problem with id {ref!r}")
        shown = ", ".join(p.id for p in hits[:6]) + (" …" if len(hits) > 6 else "")
        raise KeyError(f"{ref!r} matches {len(hits)} problems: {shown}")

    def exams(self) -> dict[str, list[Problem]]:
        exams: dict[str, list[Problem]] = {}
        for p in self.problems:
            if p.exam_key:
                exams.setdefault(p.exam_key, []).append(p)
        for members in exams.values():
            members.sort(key=lambda p: p.exam_order)
        return dict(sorted(exams.items()))


def problem_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md")
                  if not any(part.startswith((".", "_")) for part in p.relative_to(root).parts)
                  and p.name.lower() != "readme.md")


def load(root: Path, cache_file: Path | None = None) -> Bank:
    """Read every problem under root. A cache keyed by modification time and
    size keeps start-up fast; it is rebuilt from the files whenever they change
    and can be deleted at any time."""
    root = Path(root).resolve()
    cached: dict = {}
    if cache_file and cache_file.is_file():
        try:
            blob = json.loads(cache_file.read_text(encoding="utf-8"))
            if blob.get("version") == _CACHE_VERSION and blob.get("root") == str(root):
                cached = blob["files"]
        except (OSError, ValueError, KeyError):
            cached = {}
    problems, errors, fresh, dirty = [], [], {}, False
    for path in problem_files(root) if root.is_dir() else []:
        try:
            stat = path.stat()
        except OSError as exc:
            errors.append(f"{path}: {exc}")
            continue
        key = str(path.relative_to(root))
        stamp = [stat.st_mtime_ns, stat.st_size]
        entry = cached.get(key)
        if entry and entry["stamp"] == stamp:
            if "error" in entry:
                errors.append(entry["error"])
            else:
                problems.append(Problem(**entry["problem"]))
            fresh[key] = entry
            continue
        dirty = True
        try:
            problem = read(path)
            problems.append(problem)
            fresh[key] = {"stamp": stamp, "problem": asdict(problem)}
        except (ProblemError, OSError, UnicodeDecodeError) as exc:
            errors.append(str(exc))
            fresh[key] = {"stamp": stamp, "error": str(exc)}
    if cache_file and (dirty or len(fresh) != len(cached)):
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache_file.with_suffix(".tmp")
            tmp.write_text(json.dumps({"version": _CACHE_VERSION, "root": str(root),
                                       "files": fresh}), encoding="utf-8")
            tmp.replace(cache_file)
        except (OSError, TypeError):
            # Extra YAML metadata may contain dates that JSON cannot represent.
            pass
    return Bank(root=root, problems=problems, topics=Topics.load(root), errors=errors)


_CACHE_VERSION = 2


# -- filtering ------------------------------------------------------------

@dataclass
class Filter:
    topics: list[str] = field(default_factory=list)      # any of
    sources: list[str] = field(default_factory=list)     # any of
    types: list[str] = field(default_factory=list)       # any of
    years: list[int] = field(default_factory=list)
    levels: list[str] = field(default_factory=list)
    difficulty: tuple[int, int] | None = None
    text: str | None = None
    include_unreviewed: bool = False
    ids: list[str] | None = None

    def matches(self, p: Problem) -> bool:
        if self.ids is not None and p.id not in self.ids:
            return False
        if not self.include_unreviewed and p.status != "ok":
            return False
        if self.topics and not any(Topics.covers(sel, t) for sel in self.topics
                                   for t in p.topic_list):
            return False
        if self.sources:
            terms = p.source_terms()
            wanted = [slug(s) for s in self.sources]
            if not any(w == t or w in t.split("-") or t.startswith(w + "-") for w in wanted
                       for t in terms):
                return False
        if self.types and p.type not in self.types:
            return False
        if self.years and p.source.get("year") not in self.years:
            return False
        if self.levels and slug(str(p.source.get("level") or "")) not in \
                [slug(level) for level in self.levels]:
            return False
        if self.difficulty is not None:
            if not isinstance(p.difficulty, int):
                return False
            if not self.difficulty[0] <= p.difficulty <= self.difficulty[1]:
                return False
        if self.text and not all(word in p.search_text() for word in fold(self.text).split()):
            return False
        return True

    def describe(self) -> str:
        bits = []
        if self.topics:
            bits.append("topic " + ", ".join(self.topics))
        if self.sources:
            bits.append("source " + ", ".join(self.sources))
        if self.types:
            bits.append("type " + ", ".join(self.types))
        if self.years:
            bits.append("year " + ", ".join(map(str, self.years)))
        if self.levels:
            bits.append("level " + ", ".join(self.levels))
        if self.difficulty:
            lo, hi = self.difficulty
            bits.append(f"difficulty {lo}" if lo == hi else f"difficulty {lo}–{hi}")
        if self.text:
            bits.append(f"text “{self.text}”")
        return "; ".join(bits) or "all problems"


def select(bank: Bank, flt: Filter) -> list[Problem]:
    return [p for p in bank.problems if flt.matches(p)]


def parse_difficulty(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    match = re.fullmatch(r"\s*(\d)\s*(?:[-–:]\s*(\d))?\s*", text)
    if not match:
        raise ValueError(f"cannot read difficulty {text!r} (examples: 3, 2-4)")
    lo = int(match.group(1))
    hi = int(match.group(2) or lo)
    return (min(lo, hi), max(lo, hi))


class Shuffler:
    """Hands out problems in random order without repeating one until the
    whole pool has been used."""

    def __init__(self, ids: list[str], rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.pool = list(dict.fromkeys(ids))
        self.queue: list[str] = []
        self.rounds = 0
        self.last: str | None = None

    @property
    def exhausted(self) -> bool:
        return not self.queue and self.rounds > 0

    def refill(self) -> None:
        self.queue = self.pool[:]
        self.rng.shuffle(self.queue)
        # Do not open a new round with the problem that closed the last one.
        if len(self.queue) > 1 and self.queue[-1] == self.last:
            self.queue[0], self.queue[-1] = self.queue[-1], self.queue[0]
        self.rounds += 1

    def next(self) -> str | None:
        if not self.pool:
            return None
        if not self.queue:
            if self.rounds > 0:
                return None        # caller decides whether to refill()
            self.refill()
        self.last = self.queue.pop()
        return self.last


# -- validation -----------------------------------------------------------

@dataclass
class Issue:
    level: str      # "error" | "warning"
    path: str
    field: str
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.path}: {self.field}: {self.message}"


def validate(p: Problem, topics: Topics | None = None, root: Path | None = None) -> list[Issue]:
    where = p.path or p.id or "<problem>"
    issues: list[Issue] = []

    def err(fieldname, message):
        issues.append(Issue("error", where, fieldname, message))

    def warn(fieldname, message):
        issues.append(Issue("warning", where, fieldname, message))

    if not p.id:
        err("id", "missing; every problem needs a stable identifier (mtrain add assigns one)")
    elif not ID_RE.match(p.id):
        err("id", f"{p.id!r} may only contain lower-case letters, digits, '.', '_' and '-'")
    if p.type not in TYPES:
        err("type", f"{p.type!r} is not one of: {', '.join(TYPES)}")
    if p.status not in STATUSES:
        err("status", f"{p.status!r} is not one of: {', '.join(STATUSES)}")
    if p.difficulty is not None and not (isinstance(p.difficulty, int)
                                         and not isinstance(p.difficulty, bool)
                                         and 1 <= p.difficulty <= 5):
        err("difficulty", f"{p.difficulty!r} should be an integer from 1 to 5, or null")
    if "source" in p.extra:
        err("source", "should be a mapping (category, institution, year, …)")
    year = p.source.get("year")
    if year is not None and not (isinstance(year, int) and 1000 <= year <= 2200):
        err("source.year", f"{year!r} should be a four-digit integer or null")
    category = p.source.get("category")
    if category and category not in CATEGORIES:
        warn("source.category", f"{category!r} is not one of the usual categories: "
                                f"{', '.join(CATEGORIES)}")
    for t in p.topics:
        if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)*", t):
            err("topics", f"{t!r} is not a dotted lower-case topic id such as analysis.real")
        elif topics and not topics.known(t):
            warn("topics", f"{t!r} is not listed in topics.yaml")
    if not p.statement.strip():
        err("Problem", "the statement is empty")

    labels = [label for label, _ in p.choices]
    if len(set(labels)) != len(labels):
        err("Choices", "choice labels repeat")
    if p.type in ("multiple-choice", "multiple-select") and not p.choices:
        (warn if p.status != "ok" else err)(
            "Choices", f"a {p.type} problem needs a '## Choices' section with '- (A) …' items")
    key = p.correct_choices
    if key is not None:
        unknown = [k for k in key if k not in labels]
        if unknown and p.choices:
            err("answer.choices", f"{', '.join(unknown)} not among the choice labels "
                                  f"({', '.join(labels)})")
        if p.type == "multiple-choice" and len(key) != 1:
            err("answer.choices", "a multiple-choice problem has exactly one correct choice; "
                                  "use type multiple-select for several")
    for text_field, content in (("Problem", p.statement), ("Answer", p.answer_text),
                                ("Solution", p.solution),
                                *((f"Choices ({label})", body) for label, body in p.choices),
                                *((f"Hints ({i})", h) for i, h in enumerate(p.hints, 1))):
        for problem_text in tex.check_text(content):
            (err if p.status == "ok" else warn)(text_field, problem_text)
        if root is not None:
            for target in tex.image_targets(content):
                if not re.match(r"[a-z]+://", target) and not (root / target).is_file() \
                        and not (p.path and (Path(p.path).parent / target).is_file()):
                    err(text_field, f"figure {target!r} not found (paths are relative to the "
                                    f"bank root or to the problem file)")
    return issues


def validate_bank(bank: Bank) -> list[Issue]:
    issues = [Issue("error", message.split(": ", 1)[0], "file",
                    message.split(": ", 1)[-1]) for message in bank.errors]
    seen: dict[str, str] = {}
    for p in bank.problems:
        issues += validate(p, bank.topics, bank.root)
        if p.id:
            if p.id in seen:
                issues.append(Issue("error", p.path or p.id, "id",
                                    f"{p.id!r} is already used by {seen[p.id]}"))
            else:
                seen[p.id] = p.path or p.id
    return issues

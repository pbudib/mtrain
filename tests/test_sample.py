"""The sample bank in src/mtrain/data/sample-bank is what new users see first: keep it valid,
complete and self-consistent."""
from collections import Counter
from pathlib import Path

import pytest

from mtrain import bank as bankmod
from mtrain import tex
from mtrain.session import check_choices, check_short_answer

SAMPLE = Path(__file__).resolve().parent.parent / "src" / "mtrain" / "data" / "sample-bank"


@pytest.fixture(scope="module")
def sample():
    return bankmod.load(SAMPLE)


def test_sample_bank_has_25_problems_per_area(sample):
    assert len(sample.problems) == 100
    areas = Counter(Path(p.path).parent.name for p in sample.problems)
    assert areas == {"calculus": 25, "linear-algebra": 25, "analysis": 25,
                     "abstract-algebra": 25}


def test_sample_bank_validates_without_errors_or_warnings(sample):
    assert not sample.errors
    assert [str(i) for i in bankmod.validate_bank(sample)] == []


def test_every_formula_is_drawn_by_termtex():
    for path in SAMPLE.rglob("*.md"):
        segments, problems = tex.split_math(path.read_text())
        assert not problems, path
        for kind, src in segments:
            if kind != "text":
                assert not tex.check_math(src) and not tex.unsupported_by_termtex(src), (path, src)


def test_sample_bank_shows_every_feature(sample):
    problems = sample.problems
    assert {p.type for p in problems} == {
        "proof", "computation", "written", "short-answer", "multiple-choice",
        "multiple-select", "counterexample"}
    assert {p.difficulty for p in problems} == {1, 2, 3, 4, 5}
    assert all(p.language == "en" and p.has_solution for p in problems)
    assert any(len(p.hints) == 1 for p in problems)
    assert any(len(p.hints) > 1 for p in problems)
    assert any(not p.hints for p in problems)
    assert any(p.title for p in problems) and any(p.references for p in problems)
    assert any("classic" in p.flags for p in problems)
    assert any(len(p.topics) > 1 for p in problems)
    assert any("figures/" in p.statement for p in problems)
    assert any(p.correct_choices == [] for p in problems)       # "none" is the answer
    exams = sample.exams()
    assert len(exams) == 1
    (questions,) = exams.values()
    assert [p.source["question"] for p in questions] == list(range(1, 9))


def test_answer_keys_accept_their_own_answers(sample):
    for p in sample.problems:
        if p.type == "short-answer":
            assert p.accepted_answers, p.id
            for answer in p.accepted_answers:
                assert check_short_answer(p, answer) is True, (p.id, answer)
        elif p.type in ("multiple-choice", "multiple-select"):
            labels = {label for label, _ in p.choices}
            assert p.correct_choices is not None and set(p.correct_choices) <= labels, p.id
            assert check_choices(p, list(p.correct_choices))

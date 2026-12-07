import random

import pytest

from mtrain import bank as bankmod
from mtrain.bank import Filter, Shuffler


def load(bank_dir):
    return bankmod.load(bank_dir)


def test_parses_every_part_of_a_problem(bank_dir):
    p = load(bank_dir).by_id["syn-uniform"]
    assert p.title == "Uniform convergence"
    assert p.topics == ["analysis.real", "analysis.sequences-series"]
    assert p.type == "proof" and p.difficulty == 3
    assert "$$" in p.statement and p.statement.startswith("Let $f_n")
    assert len(p.hints) == 2 and "$$f_n(1/n)" in p.hints[1]       # multi-line hint kept whole
    assert p.answer_text.startswith("Exactly")
    assert p.has_solution and p.has_answer and p.references


def test_choices_keys_and_multiline_choice(bank_dir):
    bank = load(bank_dir)
    p = bank.by_id["syn-ciclico"]
    assert [label for label, _ in p.choices] == ["A", "B", "C", "D"]
    assert "$$1,\\ 2" in p.choices[1][1]
    assert p.correct_choices == ["B"] and p.auto_checkable
    assert bank.by_id["syn-afirmacoes"].correct_choices == ["a", "c"]
    keyless = bank.by_id["syn-sem-gabarito"]
    assert keyless.correct_choices is None and not keyless.auto_checkable


def test_incomplete_problems_are_accepted(bank_dir):
    bank = load(bank_dir)
    p = bank.by_id["syn-unclassified"]
    assert p.topics == [] and p.topic_list == ["unclassified"]
    assert p.difficulty is None and not p.has_solution and not p.has_answer
    assert not [i for i in bankmod.validate(p, bank.topics) if i.level == "error"]


def test_subquestions_stay_in_the_statement(bank_dir):
    p = load(bank_dir).by_id["syn-parts"]
    for part in ("(a)", "(b)", "(c)"):
        assert part in p.statement
    assert p.hints == ["Use the Cauchy–Schwarz inequality for (c)."]


def test_round_trip_preserves_content(bank_dir):
    for p in load(bank_dir).problems:
        again = bankmod.parse(bankmod.serialize(p))
        for attr in ("id", "title", "topics", "type", "difficulty", "language", "status",
                     "source", "answer", "statement", "choices", "hints", "answer_text",
                     "solution", "references", "notes"):
            assert getattr(again, attr) == getattr(p, attr), (p.id, attr)


def test_portuguese_and_unicode_survive(bank_dir):
    p = load(bank_dir).by_id["syn-afirmacoes"]
    assert "afirmações" in p.statement and "simétrica" in p.choices[0][1]
    text = bankmod.serialize(p)
    assert "afirmações" in text and "\\u" not in text


def test_id_is_independent_of_filename_and_classification(bank_dir):
    old = bank_dir / "algebra" / "grupo-ciclico.md"
    new = bank_dir / "misc" / "renamed.md"
    text = old.read_text().replace("topics: [algebra.groups]", "topics: [number-theory]")
    old.unlink()
    new.write_text(text)
    bank = load(bank_dir)
    p = bank.by_id["syn-ciclico"]
    assert p.topics == ["number-theory"] and p.path.endswith("renamed.md")


def test_new_ids_are_fresh():
    existing = set()
    for _ in range(200):
        pid = bankmod.new_id(existing)
        assert pid not in existing and bankmod.ID_RE.match(pid)
        existing.add(pid)


def test_topic_hierarchy(bank_dir):
    bank = load(bank_dir)
    everything = Filter(include_unreviewed=True)
    analysis = Filter(topics=["analysis"], include_unreviewed=True)
    ids = {p.id for p in bankmod.select(bank, analysis)}
    assert ids == {"syn-uniform", "syn-parts", "syn-short", "syn-damaged"}
    child = {p.id for p in bankmod.select(bank, Filter(topics=["analysis.sequences-series"]))}
    assert child == {"syn-uniform", "syn-parts"}        # multi-topic problem is included
    assert not bankmod.Topics.covers("analysis.real", "analysis")   # a child does not select its parent
    assert {p.id for p in bankmod.select(bank, Filter(topics=["unclassified"]))} == {"syn-unclassified"}
    assert len(bankmod.select(bank, everything)) == 8
    assert bank.topics.resolve("groups") == "algebra.groups"
    assert bank.topics.path_title("algebra.groups") == "Algebra / Group Theory"


def test_filter_dimensions_are_independent(bank_dir):
    bank = load(bank_dir)
    def ids(**kw):
        return {p.id for p in bankmod.select(bank, Filter(**kw))}
    assert ids(sources=["entrance-exam"]) == {"syn-ciclico", "syn-afirmacoes", "syn-sem-gabarito"}
    assert ids(sources=["test-university"], types=["written"]) == {"syn-parts"}
    assert ids(years=[2020]) == {"syn-parts"}
    assert ids(levels=["masters"], topics=["algebra.groups"]) == {"syn-ciclico"}
    assert ids(difficulty=(2, 4)) == {"syn-uniform"}        # undated difficulty is left out
    assert "syn-damaged" not in ids() and "syn-damaged" in ids(include_unreviewed=True)
    assert ids(text="ciclico") == {"syn-ciclico"}           # accents folded


def test_shuffler_does_not_repeat_until_exhausted():
    ids = [f"p{i}" for i in range(7)]
    s = Shuffler(ids, random.Random(4))
    first = [s.next() for _ in range(7)]
    assert sorted(first) == sorted(ids)
    assert s.next() is None and s.exhausted         # asks before going round again
    s.refill()
    second = [s.next() for _ in range(7)]
    assert sorted(second) == sorted(ids) and second[0] != first[-1]


def test_validation_names_file_and_field(bank_dir):
    bad = bank_dir / "misc" / "bad.md"
    bad.write_text("---\nid: Bad Id\ntype: riddle\ndifficulty: 9\ntopics: [Analysis]\n"
                   "source:\n  year: twenty\nanswer:\n  choices: [Z]\n---\n\n## Problem\n\n"
                   "Text with $\\frac{1}{$ here.\n\n## Choices\n\n- (A) one\n- (B) two\n")
    issues = bankmod.validate_bank(load(bank_dir))
    mine = [i for i in issues if i.path.endswith("bad.md")]
    fields = {i.field for i in mine if i.level == "error"}
    assert {"id", "type", "difficulty", "topics", "source.year", "answer.choices",
            "Problem"} <= fields
    assert all(str(i).startswith("error: ") and "bad.md" in str(i) for i in mine
               if i.level == "error")


def test_unreadable_file_is_reported_not_fatal(bank_dir):
    (bank_dir / "misc" / "broken.md").write_text("no front matter here\n")
    (bank_dir / "misc" / "dup.md").write_text("---\nid: syn-short\n---\n\n## Problem\n\nx\n")
    bank = load(bank_dir)
    assert len(bank.errors) == 1 and "broken.md" in bank.errors[0]
    messages = [str(i) for i in bankmod.validate_bank(bank)]
    assert any("broken.md" in m and "front matter" in m for m in messages)
    assert any("already used" in m for m in messages)


def test_damaged_latex_is_flagged(bank_dir):
    bank = load(bank_dir)
    issues = bankmod.validate(bank.by_id["syn-damaged"], bank.topics)
    assert any("unbalanced braces" in i.message for i in issues)
    assert all(i.level == "warning" for i in issues)       # needs-review: flagged, not fatal


def test_cache_follows_edits(bank_dir, tmp_path):
    cache = tmp_path / "index.json"
    first = bankmod.load(bank_dir, cache)
    assert cache.is_file()
    path = bank_dir / "misc" / "short-answer.md"
    path.write_text(path.read_text().replace("Compute", "Evaluate"))
    second = bankmod.load(bank_dir, cache)
    assert second.by_id["syn-short"].statement.startswith("Evaluate")
    assert len(second.problems) == len(first.problems)


def test_extra_yaml_date_does_not_break_cached_bank(bank_dir, tmp_path):
    (bank_dir / "dated.md").write_text("---\nid: dated\ncreated: 2025-01-01\n---\nExample\n")
    bank = bankmod.load(bank_dir, tmp_path / "index.json")
    assert bank.get("dated").extra["created"].isoformat() == "2025-01-01"


def test_invalid_topic_list_is_reported_with_its_file(bank_dir):
    (bank_dir / "bad.md").write_text("---\nid: bad\ntopics: 42\n---\nExample\n")
    bank = load(bank_dir)
    assert len(bank.problems) == 8
    assert "bad.md: topics" in bank.errors[0]


def test_exams_keep_original_order(bank_dir):
    exams = load(bank_dir).exams()
    assert [p.id for p in exams["test-university-exame-sintetico-2021"]] == \
        ["syn-ciclico", "syn-afirmacoes", "syn-sem-gabarito"]


def test_difficulty_parsing():
    assert bankmod.parse_difficulty("3") == (3, 3)
    assert bankmod.parse_difficulty("2-4") == (2, 4)
    with pytest.raises(ValueError):
        bankmod.parse_difficulty("hard")

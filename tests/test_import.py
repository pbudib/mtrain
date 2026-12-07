import json

from mtrain import bank as bankmod, importing


def record(n, **over):
    base = {
        "schema_version": 1, "id": f"exam-entry-2020-main-q{n:02}", "source": "board",
        "level": "entry", "year": 2020, "section": "main", "number": n, "language": "pt-BR",
        "type": "multiple_choice", "source_url": "https://example.org/prova.pdf",
        "source_pdf": "sources/prova.pdf", "pages": [1],
        "statement_md": f"Calcule $\\int_0^{n} x\\,dx$.",
        "choices": [{"label": "A", "text_md": "$1$"}, {"label": "B", "text_md": "$2$"}],
        "answer": {"value": "A", "status": "official", "method": "printed_answer_table"},
        "solution_raw": None, "text_status": "manually_transcribed",
        "math_format": "markdown_latex", "statement_raw": "Calcule x dx.", "topics": ["real_analysis"],
    }
    base.update(over)
    return base


def write_jsonl(path, records):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))


NAMES = {
    "sources": {"board": {"category": "entrance-exam", "institution": "Examining Board"},
                "dept": {"category": "qualifying-exam", "institution": "Department",
                         "examination": "Qualifying Exam", "level": "graduate",
                         "folder": "dept/qual-{year}-{session}"}},
    "levels": {"entry": {"examination": "Entrance", "level": "masters"},
               "advanced": {"examination": "Advanced", "level": "phd"}},
}


def setup(tmp_path, records, names=NAMES):
    acquisition = tmp_path / "questions"
    acquisition.mkdir()
    jsonl = acquisition / "questions.jsonl"
    write_jsonl(jsonl, records)
    if names is not None:
        (acquisition / importing.MAP_FILE).write_text(json.dumps(names))
    return jsonl, acquisition / "bank"


def test_legacy_record_is_converted_faithfully(tmp_path):
    raw = record(2, statement_md=None, choices=None, answer=None, type="written",
                 text_status="pdf_extracted_needs_review", topics=None,
                 statement_raw="Mostre que f ´e cont´ınua e custa $5.",
                 solution_raw="Solu¸c˜ao danificada")
    jsonl, root = setup(tmp_path, [record(1, source_note="Key disputed."), raw])
    report = importing.import_legacy(jsonl, root)
    assert len(report.created) == 2 and not report.rejected
    bank = bankmod.load(root)
    good = bank.by_id["exam-entry-2020-main-q01"]
    assert good.status == "ok" and good.type == "multiple-choice"
    assert good.topics == ["analysis.real"] and good.language == "pt"
    assert good.source["institution"] == "Examining Board" and good.source["examination"] == "Entrance"
    assert good.source["category"] == "entrance-exam" and good.source["level"] == "masters"
    assert good.path.endswith("board/entry-2020/q01.md")
    assert good.source["year"] == 2020 and good.source["question"] == 1
    assert good.source["url"] == "https://example.org/prova.pdf"
    assert good.source["file"] == "../sources/prova.pdf" and good.source["pages"] == [1]
    assert good.correct_choices == ["A"] and good.answer["status"] == "official"
    assert "Key disputed." in good.notes and "source-note" in good.flags
    bad = bank.by_id["exam-entry-2020-main-q02"]
    assert bad.status == "needs-review" and "raw-extraction" in bad.flags
    assert bad.topics == [] and bad.correct_choices is None and not bad.has_solution
    assert "solution-in-source" in bad.flags          # noted, but the damaged text is not used
    assert "\\$5" in bad.statement                    # a stray dollar cannot start "math"
    assert not [i for i in bankmod.validate_bank(bank) if i.level == "error"]


def test_nothing_is_invented(tmp_path):
    jsonl, root = setup(tmp_path, [record(1, answer=None, topics=None)])
    importing.import_legacy(jsonl, root)
    p = bankmod.load(root).problems[0]
    assert p.answer == {} and p.topics == [] and p.difficulty is None
    assert p.solution == "" and p.hints == [] and p.title is None


def test_repeated_import_is_idempotent(tmp_path):
    jsonl, root = setup(tmp_path, [record(1), record(2)])
    importing.import_legacy(jsonl, root)
    snapshot = {p: p.read_text() for p in root.rglob("*.md")}
    report = importing.import_legacy(jsonl, root)
    assert (len(report.created), len(report.updated), len(report.unchanged)) == (0, 0, 2)
    assert {p: p.read_text() for p in root.rglob("*.md")} == snapshot
    assert not jsonl.parent.joinpath("sources").exists()      # nothing written outside the bank


def test_source_updates_flow_through_but_local_edits_win(tmp_path):
    jsonl, root = setup(tmp_path, [record(1), record(2)])
    importing.import_legacy(jsonl, root)
    files = {bankmod.read(p).id: p for p in root.rglob("*.md")}
    edited = files["exam-entry-2020-main-q02"]
    edited.write_text(edited.read_text().replace("difficulty: null", "difficulty: 4"))
    write_jsonl(jsonl, [record(1, statement_md="Calcule $\\int_0^1 x^2\\,dx$."),
                        record(2, statement_md="Outra versão.")])
    report = importing.import_legacy(jsonl, root)
    assert report.updated == ["exam-entry-2020-main-q01"]
    assert report.kept_local == ["exam-entry-2020-main-q02"]
    bank = bankmod.load(root)
    assert "x^2" in bank.by_id["exam-entry-2020-main-q01"].statement
    assert bank.by_id["exam-entry-2020-main-q02"].difficulty == 4
    forced = importing.import_legacy(jsonl, root, force=True)
    assert forced.updated == ["exam-entry-2020-main-q02"]


def test_moved_file_is_updated_in_place(tmp_path):
    jsonl, root = setup(tmp_path, [record(1)])
    importing.import_legacy(jsonl, root)
    original = next(root.rglob("*.md"))
    moved = root / "elsewhere.md"
    original.rename(moved)
    write_jsonl(jsonl, [record(1, statement_md="Novo enunciado.")])
    report = importing.import_legacy(jsonl, root)
    assert report.updated and len(list(root.rglob("*.md"))) == 1
    assert "Novo enunciado." in moved.read_text()


def test_identical_text_from_two_sources_is_one_problem(tmp_path):
    twin = record(1, id="other-advanced-2021-main-q05", level="advanced", year=2021, number=5)
    different = record(3)
    jsonl, root = setup(tmp_path, [record(1), twin, different])
    report = importing.import_legacy(jsonl, root)
    assert report.duplicates == [("other-advanced-2021-main-q05", "exam-entry-2020-main-q01")]
    bank = bankmod.load(root)
    assert len(bank.problems) == 2
    kept = bank.by_id["exam-entry-2020-main-q01"]
    assert kept.other_sources[0]["year"] == 2021 and kept.other_sources[0]["question"] == 5
    assert "advanced" in kept.source_terms()          # findable under either source


def test_markdown_import_assigns_ids_and_rejects_bad_files(tmp_path, bank_dir):
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    (incoming / "new.md").write_text(
        "---\ntopics: [topology.general]\ntype: proof\n---\n\n## Problem\n\n"
        "Prove that a compact Hausdorff space is normal.\n")
    (incoming / "bad.md").write_text("---\nid: x\ntype: riddle\n---\n\n## Problem\n\nHm.\n")
    (incoming / "dup.md").write_text(
        "---\nid: another-id\ntype: short-answer\n---\n\n## Problem\n\nCompute $\\int_0^1 x\\,dx$.\n")
    report = importing.import_markdown(incoming, bank_dir)
    assert len(report.created) == 1 and report.created[0].startswith("p-")
    assert any("bad.md" in m and "type" in m for m in report.rejected)
    assert report.duplicates == [("another-id", "syn-short")]
    bank = bankmod.load(bank_dir)
    assert bank.by_id[report.created[0]].topics == ["topology.general"]
    again = importing.import_markdown(incoming, bank_dir)
    assert not again.created                           # second run adds nothing


def test_report_counts(tmp_path):
    raw = record(2, statement_md=None, text_status="pdf_extracted_needs_review", topics=None,
                 answer=None)
    jsonl, root = setup(tmp_path, [record(1), raw])
    report = importing.import_legacy(jsonl, root)
    text = importing.write_report(report, root).read_text()
    assert "- Problems: 2" in text
    assert "Ready for practice (`status: ok`): 1" in text
    assert "Left for manual inspection (needs-review or draft): 1" in text
    assert "Classified by topic: 1 · unclassified: 1" in text
    assert "`exam-entry-2020-main-q02`" in text
    assert len(bankmod.load(root).problems) == 2       # the report is not mistaken for a problem


def markdown(path, pid, statement, source=""):
    path.write_text(f"---\nid: {pid}\nsource: {{reference: '{source}'}}\n---\n"
                    f"## Problem\n{statement}\n", encoding="utf-8")


def test_import_updates_generated_id_and_preserves_duplicate_credit(tmp_path):
    root = tmp_path / "destination"
    source = tmp_path / "exercise.md"
    twin = tmp_path / "twin.md"
    markdown(source, "", "Compute $f(x)$.", "Book A")
    pid, = importing.import_markdown(source, root).created
    markdown(twin, "twin", "Compute $f(x)$.", "Book B")
    assert importing.import_markdown(twin, root).duplicates == [("twin", pid)]
    assert importing.import_markdown(source, root).unchanged == [pid]
    markdown(source, "", "Compute $f(0)$.", "Book A")
    assert importing.import_markdown(source, root).updated == [pid]
    problem, = bankmod.load(root).problems
    assert problem.id == pid and problem.statement == "Compute $f(0)$."
    assert problem.other_sources == [{"reference": "Book B"}]


def test_import_indexes_only_text_actually_present_in_the_bank(tmp_path):
    root = tmp_path / "bank"
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    first = incoming / "a.md"
    markdown(first, "first", "Find $x$.")
    importing.import_markdown(incoming, root)
    markdown(first, "first", "Find $y$.")
    markdown(incoming / "b.md", "second", "Find $x$.")
    markdown(incoming / "c.md", "third", "Find $X$.")
    report = importing.import_markdown(incoming, root)
    assert report.updated == ["first"] and report.created == ["second", "third"]
    local = root / "imported" / "a.md"
    markdown(local, "first", "Edited by hand.")
    markdown(first, "first", "Find $z$.")
    markdown(incoming / "d.md", "fourth", "Find $z$.")
    report = importing.import_markdown(incoming, root)
    assert report.kept_local == ["first"] and report.created == ["fourth"]


def test_force_cannot_overwrite_another_problem_at_the_same_path(tmp_path):
    jsonl, root = setup(tmp_path, [record(1)])
    importing.import_legacy(jsonl, root)
    write_jsonl(jsonl, [record(1, id="unrelated", statement_md="Another question.")])
    report = importing.import_legacy(jsonl, root, force=True)
    assert len(report.rejected) == 1 and "already occupied" in report.rejected[0]
    assert list(bankmod.load(root).by_id) == [record(1)["id"]]


def test_source_names_come_from_the_map_beside_the_jsonl(tmp_path):
    fixed = record(4, id="dept-2021-q04", source="dept", level="whatever", year=2021,
                   session="spring", statement_md="Outro enunciado.")
    jsonl, root = setup(tmp_path, [record(1), fixed])
    importing.import_legacy(jsonl, root)
    bank = bankmod.load(root)
    named = bank.by_id["dept-2021-q04"]
    assert named.source["institution"] == "Department"
    assert named.source["examination"] == "Qualifying Exam" and named.source["level"] == "graduate"
    assert named.source["term"] == "Spring"
    assert named.path.endswith("dept/qual-2021-spring/q04.md")


def test_without_a_map_the_codes_are_used_as_they_are(tmp_path):
    jsonl, root = setup(tmp_path, [record(1)], names=None)
    importing.import_legacy(jsonl, root)
    plain = bankmod.load(root).by_id["exam-entry-2020-main-q01"]
    assert plain.source["institution"] == "board" and plain.source["category"] == "other"
    assert plain.source["examination"] == "entry" and plain.source["level"] == "entry"
    assert plain.path.endswith("board/entry-2020/q01.md")


def test_a_broken_map_stops_the_import_and_a_stray_folder_is_rejected(tmp_path):
    jsonl, root = setup(tmp_path, [record(1)], names=None)
    (jsonl.parent / importing.MAP_FILE).write_text("{not json")
    try:
        importing.import_legacy(jsonl, root)
    except importing.MapError as exc:
        assert importing.MAP_FILE in str(exc)
    else:
        raise AssertionError("a broken map was accepted")
    (jsonl.parent / importing.MAP_FILE).write_text(json.dumps(
        {"sources": {"board": {"folder": "../outside/{year}"}}}))
    report = importing.import_legacy(jsonl, root)
    assert report.rejected and not report.created
    assert not (tmp_path / "questions" / "outside").exists()

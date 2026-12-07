import json

import pytest

from conftest import output
from mtrain import cli, stats as statsmod
from mtrain.bank import Filter
from mtrain.session import Session


def practice(make_app, inputs, ids, **kw):
    app = make_app(inputs)
    Session(app, "practice", list(ids), record=True, count_limit=len(ids), **kw).run()
    return app


@pytest.fixture
def history(make_app, clock):
    """Two recorded sessions with a spread of outcomes."""
    practice(make_app, [clock.advance(60), "a", "A", "n",        # ciclico: incorrect (auto)
                        clock.advance(120), "h", "a", "c", "n",  # uniform: correct after a hint
                        "k",                                     # parts: skipped
                        clock.advance(30), "a", "u", "n"],       # sem-gabarito: uncertain
             ["syn-ciclico", "syn-uniform", "syn-parts", "syn-sem-gabarito"])
    return practice(make_app, [clock.advance(40), "a", "B", "n",  # ciclico: now correct
                               clock.advance(10), "a", "1/2", "n"],
                    ["syn-ciclico", "syn-short"])


def test_statistics_count_what_they_say(history):
    text = "\n".join(statsmod.stats_lines(history.store, history.bank))
    assert "6 on 5 distinct problems  (1 skipped; not counted below)" in text
    assert "Assessed      5: 3 correct · 0 partial · 1 incorrect · 1 uncertain" in text
    assert "Correct       2 unaided · 1 after a hint, answer or solution" in text
    assert "Verdicts      3 checked against a stored key · 2 self-assessed" in text
    assert "Recovered     1 problem(s) first missed, later correct" in text
    assert "Coverage      5 of 8 problems attempted" in text
    assert "median 40s" in text
    assert "By topic" in text and "By source" in text and "By problem type" in text
    assert "rating" not in text.lower() and "score" not in text.lower()


def test_statistics_can_be_restricted(history):
    flt = Filter(topics=["algebra"], include_unreviewed=True)
    text = "\n".join(statsmod.stats_lines(history.store, history.bank, flt))
    assert "3 on 2 distinct problems" in text and "topic algebra" in text
    assert "1 problem(s) in this selection currently deserve another attempt" in text
    empty = "\n".join(statsmod.stats_lines(history.store, history.bank,
                                           Filter(topics=["topology"], include_unreviewed=True)))
    assert "No recorded attempts yet" in empty


def test_review_queue_is_transparent(history):
    store, bank = history.store, history.bank
    everything = Filter(include_unreviewed=True)
    queue = dict(statsmod.review_queue(store, bank, statsmod.DEFAULT_REVIEW, everything))
    assert queue == {"syn-uniform": ["assisted"], "syn-parts": ["skipped"],
                     "syn-sem-gabarito": ["uncertain"]}
    # syn-ciclico was missed and then solved: it has left the default queue...
    assert "syn-ciclico" not in queue
    # ...but can be asked for again explicitly.
    solved = dict(statsmod.review_queue(store, bank, ["solved"], everything))
    assert set(solved) == {"syn-ciclico", "syn-uniform", "syn-short"}
    store.set_bookmark("syn-unclassified")
    marked = statsmod.review_queue(store, bank, ["bookmarked"], everything)
    assert marked == [("syn-unclassified", ["bookmarked"])]
    by_topic = statsmod.review_queue(store, bank, statsmod.DEFAULT_REVIEW,
                                     Filter(topics=["analysis"], include_unreviewed=True))
    assert [pid for pid, _ in by_topic] == ["syn-uniform", "syn-parts"]


def test_history_and_reassessment(history, capsys):
    lines = statsmod.history_lines(history.store, history.bank)
    assert lines[0].startswith("#2") and "2 problems" in lines[0]
    attempt = history.store.attempts(problem_id="syn-sem-gabarito")[0]
    assert cli.main(["reassess", str(attempt["id"]), "correct", "--reason", "checked with a colleague"]) == 0
    detail = "\n".join(statsmod.session_lines(history.store, history.bank, 1))
    assert "uncertain → correct" in detail and "checked with a colleague" in detail


# -- the command line -------------------------------------------------------

def test_browsing_commands(capsys):
    assert cli.main(["topics"]) == 0
    out = capsys.readouterr().out
    assert "Analysis" in out and "Group Theory" in out and "Unclassified" in out
    assert cli.main(["list", "--topic", "algebra", "--source", "test-university"]) == 0
    out = capsys.readouterr().out
    assert "syn-ciclico" in out and "syn-uniform" not in out
    assert cli.main(["search", "afirmacoes corretas"]) == 0
    assert "syn-afirmacoes" in capsys.readouterr().out
    assert cli.main(["exams"]) == 0
    assert "Exame Sintético · 2021" in capsys.readouterr().out
    assert cli.main(["sources"]) == 0
    assert "qualifying-exam" in capsys.readouterr().out


def test_show_hides_solutions_by_default_and_is_not_an_attempt(capsys, isolated):
    assert cli.main(["show", "uniform"]) == 0                 # a fragment of the id is enough
    out = capsys.readouterr().out
    assert "Determine for which values of α" in out
    assert "if and only if" not in out and "Find the maximum" not in out
    assert cli.main(["show", "syn-uniform", "--full"]) == 0
    assert "if and only if α < 1" in capsys.readouterr().out
    assert cli.main(["stats"]) == 0
    assert "No recorded attempts yet" in capsys.readouterr().out
    assert cli.main(["show", "syn-"]) == 1                    # ambiguous
    assert "matches" in capsys.readouterr().err


def test_empty_selection_explains_itself(capsys):
    assert cli.main(["random", "--topic", "topology"]) == 1
    assert "No problems match" in capsys.readouterr().err
    assert cli.main(["practice", "--topic", "analysis", "--year", "1999"]) == 1
    assert cli.main(["practice", "--duration", "soon"]) == 1
    assert "cannot read duration" in capsys.readouterr().err


def test_validate_and_edit(capsys, bank_dir):
    assert cli.main(["validate"]) == 0
    assert "0 error(s)" in capsys.readouterr().out
    (bank_dir / "misc" / "bad.md").write_text("---\nid: bad\ntype: riddle\n---\n\n## Problem\n\nx\n")
    assert cli.main(["validate"]) == 1
    assert "bad.md: type: 'riddle' is not one of" in capsys.readouterr().out
    assert cli.main(["edit", "syn-short"]) == 0               # $EDITOR is `true` in tests


def test_export_backup_bookmark_note(capsys, tmp_path):
    assert cli.main(["bookmark", "syn-uniform", "--reason", "important technique"]) == 0
    assert cli.main(["note", "syn-uniform", "try", "Dini's", "theorem"]) == 0
    capsys.readouterr()
    assert cli.main(["bookmarks"]) == 0
    assert "important technique" in capsys.readouterr().out
    assert cli.main(["notes"]) == 0
    assert "try Dini's theorem" in capsys.readouterr().out
    assert cli.main(["export"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["bookmarks"][0]["problem_id"] == "syn-uniform" and data["notes"]
    assert cli.main(["export", "--format", "csv", "--out", str(tmp_path / "a.csv")]) == 0
    assert (tmp_path / "a.csv").read_text().startswith("attempt_id,")
    assert cli.main(["backup", str(tmp_path / "b.sqlite")]) == 0
    assert (tmp_path / "b.sqlite").stat().st_size > 0


def test_record_commands_protect_the_active_database(capsys, isolated):
    assert cli.main(["bookmark", "syn-uniform"]) == 0
    database = isolated / "records.sqlite"
    alias = isolated / "alias.sqlite"
    alias.hardlink_to(database)
    for args in (["export", "-o", str(database)], ["backup", str(alias)]):
        assert cli.main(args) == 1
        assert "active records database" in capsys.readouterr().err
    assert cli.main(["bookmarks"]) == 0
    assert "syn-uniform" in capsys.readouterr().out


def test_show_finds_figures_beside_the_problem(capsys, bank_dir):
    folder = bank_dir / "misc"
    (folder / "diagram.png").touch()
    (folder / "figure.md").write_text("---\nid: figure\n---\n## Problem\n![Plot](diagram.png)\n")
    assert cli.main(["validate", str(folder / "figure.md")]) == 0
    assert cli.main(["show", "figure"]) == 0
    assert str(folder / "diagram.png") in capsys.readouterr().out


def test_validate_missing_path_and_ready_count(capsys, bank_dir):
    assert cli.main(["validate", str(bank_dir / "typo")]) == 1
    assert "does not exist" in capsys.readouterr().err
    assert cli.main(["topics", "--all"]) == 0
    assert "7 ready of 8 problems" in capsys.readouterr().out


def test_config_init_quotes_bank_path(isolated, monkeypatch):
    from mtrain import config
    path = isolated / 'Algebra "I"'
    monkeypatch.delenv("MTRAIN_BANK")
    assert cli.main(["config", "--init", "--bank", str(path)]) == 0
    assert config.load().bank == path.resolve()


def test_add_writes_a_valid_problem_with_a_new_id(monkeypatch, capsys, bank_dir, tmp_path):
    editor = tmp_path / "editor.py"
    editor.write_text(
        "#!/usr/bin/env python3\nimport sys, pathlib\np = pathlib.Path(sys.argv[1])\n"
        "p.write_text(p.read_text().replace('## Problem\\n', "
        "'## Problem\\n\\nProve that $\\\\sqrt{2}$ is irrational.\\n', 1))\n")
    editor.chmod(0o755)
    monkeypatch.setenv("EDITOR", str(editor))
    assert cli.main(["add", "--topic", "number-theory", "--type", "proof"]) == 0
    created = list((bank_dir / "added").glob("p-*.md"))
    assert len(created) == 1
    assert cli.main(["validate", "--errors-only"]) == 0
    assert cli.main(["list", "--topic", "number-theory"]) == 0
    assert created[0].stem in capsys.readouterr().out


def test_add_without_writing_adds_nothing(capsys, bank_dir):
    assert cli.main(["add"]) == 0
    assert not (bank_dir / "added").exists()


def test_config_and_doctor(capsys, isolated):
    assert cli.main(["config"]) == 0
    out = capsys.readouterr().out
    assert str(isolated / "bank") in out and "render.mode" in out
    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "render mode     text" in out and "ℝ" in out


def test_bad_configuration_is_reported_not_fatal(capsys, isolated, monkeypatch):
    path = isolated / "config.toml"
    path.write_text('[render]\nmode = 7\nwibble = 1\n[ui]\nwidth = 60\n')
    monkeypatch.setenv("MTRAIN_CONFIG", str(path))
    assert cli.main(["config"]) == 0
    captured = capsys.readouterr()
    assert "render.mode should be str" in captured.err and "unknown setting render.wibble" in captured.err
    assert "ui.width                     60" in captured.out

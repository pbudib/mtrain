"""The menu, browsing, the first-run screen and the keys a session offers."""
import io

import pytest

from conftest import output
from mtrain import cli, config as configmod
from mtrain.session import Session
from mtrain.ui import Keys


def menu(app, inputs):
    app.keys.inputs = list(inputs)
    return cli.menu(app, cli.build_parser())


# -- browsing ---------------------------------------------------------------

def test_opening_a_listed_problem_moves_through_the_list(make_app):
    app = make_app()
    menu(app, ["5", "o", "syn-", "2",          # browse, open by id: a pick list; open the 2nd
               "v", "v", "n", "n",             # back to the 1st (and no further), then on
               "q", "",                        # back to the list, back to browse
               "q", "q"])
    text = output(app)
    assert "Problem ids containing “syn-”" in text
    assert "Problem 2 of " in text and "This is the first problem." in text
    assert "Session summary" not in text
    assert app.store.sessions() == [] and app.store.seen_ids() == set()   # browsing is not practice


def test_browsing_by_topic_number(make_app):
    app = make_app()
    rows = cli.topic_table(app, cli.Filter())
    number = [row[0] for row in rows].index("analysis") + 1
    menu(app, ["5", "t", str(number), "", "q", "q"])
    text = output(app)
    assert "Analysis  1–" in text and "syn-uniform" in text and "syn-ciclico" not in text


def test_last_problem_of_a_list_stays_put(make_app):
    app = make_app(["n", "q"])
    session = Session(app, "view", ["syn-uniform", "syn-parts"], pos=1)
    session.run()
    assert "That was the last one" in output(app)


def test_ambiguous_or_missing_ids_in_the_menu(make_app):
    app = make_app()
    menu(app, ["5", "o", "nothing-like-this", "q", "q"])
    assert "No problem id contains 'nothing-like-this'" in output(app)


def test_menu_explains_itself_and_ignores_stray_keys(make_app):
    app = make_app()
    menu(app, ["z", "?", "q"])
    text = output(app)
    assert text.count("Browse problem bank") == 3      # drawn twice, plus the help; not for z
    assert "Press one of the keys shown" in text
    assert "nothing due yet" in text and "nothing recorded yet" in text


# -- topics -----------------------------------------------------------------

def test_mistyped_topic_gets_a_suggestion(capsys):
    assert cli.main(["list", "--topic", "analisys"]) == 1
    assert "Did you mean analysis" in capsys.readouterr().err


def test_practice_topics_by_number_or_name(make_app):
    app = make_app()
    rows = cli.topic_table(app, cli.Filter())
    first, second = rows[0][0], rows[1][0]
    app.keys.inputs = ["1 2"]
    assert cli.ask_topics(app) == [first, second]
    app.keys.inputs = ["?", "group theory, analysis"]
    assert cli.ask_topics(app) == ["algebra.groups", "analysis"]
    app.keys.inputs = ["999"]
    with pytest.raises(cli.UserError):
        cli.ask_topics(app)


# -- first run --------------------------------------------------------------

@pytest.fixture
def empty_start(isolated, monkeypatch):
    monkeypatch.delenv("MTRAIN_BANK")
    monkeypatch.chdir(isolated)
    return isolated


def test_first_run_offers_the_sample_bank(make_app, empty_start):
    app = make_app()
    assert not app.bank.problems
    menu(app, ["s", "q"])
    text = output(app)
    assert "Welcome to mtrain" in text and "100 problems ready" in text
    saved = configmod.load()
    assert saved.bank == empty_start / "data" / "mtrain" / "sample-bank"
    assert len(app.bank.problems) == 100


def test_first_run_can_use_an_existing_folder(make_app, empty_start, bank_dir):
    app = make_app()
    menu(app, ["f", str(empty_start / "missing"), "f", str(bank_dir), "q"])
    assert "is not a folder" in output(app)
    assert configmod.load().bank == bank_dir


def test_quitting_the_first_run_screen_writes_nothing(make_app, empty_start):
    assert menu(make_app(), ["q"]) == 0
    assert not configmod.config_path().exists()


def test_set_bank_keeps_the_rest_of_the_configuration(tmp_path):
    example = cli.EXAMPLE_CONFIG.read_text()
    path = tmp_path / "config.toml"

    def bank():
        return configmod.load(path).values["paths"]["bank"]

    configmod.set_bank(path, tmp_path / "one", example)
    assert bank() == str(tmp_path / "one")
    configmod.set_bank(path, tmp_path / "two", example)
    assert path.read_text().count("bank = ") == 1 and bank() == str(tmp_path / "two")
    path.write_text("[practice]\ncount = 3\n")
    configmod.set_bank(path, tmp_path / "three", example)
    cfg = configmod.load(path)
    assert bank() == str(tmp_path / "three") and cfg.get("practice", "count") == 3
    assert not cfg.problems


# -- inside a session -------------------------------------------------------

def test_previous_problem_outside_examinations(make_app):
    app = make_app(["v", "a", "c", "n", "v", "n", "a", "c", "n"])
    session = Session(app, "practice", ["syn-uniform", "syn-parts"], record=True,
                      count_limit=2)
    session.run()
    assert "This is the first problem." in output(app)
    assert [st.visits for _, st in sorted(session.states.items())] == [2, 2]
    assert [a["outcome"] for a in app.store.attempts()] == ["correct", "correct"]


def test_help_lists_only_the_keys_that_work(make_app):
    app = make_app(["?", "q"])
    Session(app, "random", ["syn-uniform"]).run()
    text = output(app)
    assert "k  skip" not in text and "p  pause" not in text and "q  quit" in text
    app = make_app(["?", "q", "y"])
    Session(app, "practice", ["syn-uniform"], record=True).run()
    text = output(app)
    assert "k  skip" in text and "p  pause" in text and "q  end the session" in text


def test_piped_input_running_out_ends_like_an_interruption(make_app):
    app = make_app()
    app.keys = Keys(io.StringIO("h\n"))
    session = Session(app, "practice", ["syn-uniform"], record=True)
    assert session.run() == 130
    assert app.store.session(session.session_id)["status"] == "active"

"""The menu, browsing, the first-run screen and the keys a session offers."""
import io
import os
import pty

import pytest

from conftest import output
from mtrain import cli, config as configmod
from mtrain.render import text_width
from mtrain.session import Session
from mtrain.ui import Keys, TopicMenu, select_menu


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


def test_arrow_navigation_returns_to_the_current_problem(make_app, monkeypatch):
    monkeypatch.setenv("TERM", "xterm")
    app = make_app()
    app.keys.interactive = True
    app.renderer.term.is_tty = True
    menu(app, ["down"] * 4 + ["enter", "down", "enter",  # Browse → All problems
                            "down", "enter", "right", "esc",  # Open the second, then see the third
                            "enter", "esc",  # Enter reopens the third
                            "esc", "esc", "esc"])
    text = output(app)
    assert "› Browse problem bank" in text
    assert "› All problems" in text
    assert "Problem 2 of " in text
    assert text.count("Problem 3 of ") == 2
    assert app.store.seen_ids() == set()


def test_live_menu_pages_through_long_lists(make_app, monkeypatch):
    app = make_app(["pagedown", "pagedown", "home", "end", "up", "enter"])
    monkeypatch.setenv("COLUMNS", "60")
    monkeypatch.setenv("LINES", "8")
    entries = [(str(i), f"Choice {i}") for i in range(1, 21)]
    assert select_menu(app.keys, app.renderer, "Choices", entries) == ("19", 18)
    assert "6–10 / 20" in output(app)
    assert "16–20 / 20" in output(app)
    assert "\x1b[7A\r\x1b[J" in output(app)


def test_vi_navigation_replaces_the_menu_when_opening_and_returning(make_app, monkeypatch):
    monkeypatch.setenv("TERM", "xterm")
    app = make_app()
    app.keys.interactive = True
    app.renderer.term.is_tty = True
    monkeypatch.setenv("LINES", "24")
    menu(app, ["j"] * 4 + ["l", "j", "k", "j", "l", "j", "l", "j", "k", "esc",
                            "h", "h", "h"])
    text = output(app)
    # The old frame is erased before the next menu or problem is drawn.
    assert "Esc/h back\n\x1b[14A\r\x1b[JBrowse" in text
    assert "Esc/h back\n\x1b[12A\r\x1b[JAll problems" in text
    assert "Problem 3 of " in text
    assert text.count("Problem 2 of ") == 2
    assert text.endswith("\x1b[14A\r\x1b[J")


def test_vi_list_paging_and_ends(make_app, monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.setenv("LINES", "8")
    app = make_app(["G", "g", "g", "\x06", "\x06", "\x02", "l"])
    entries = [(str(i), f"Choice {i}") for i in range(1, 21)]
    assert select_menu(app.keys, app.renderer, "Choices", entries) == ("6", 5)
    assert "16–20 / 20" in output(app)


def test_menu_aligns_shortcuts_and_fits_wide_text_in_a_narrow_terminal(make_app, monkeypatch):
    monkeypatch.setenv("COLUMNS", "30")
    monkeypatch.setenv("LINES", "12")
    app = make_app(["enter"])
    entries = [("a", "Open"), ("10", "線形代数の長い問題について", "algebra")]
    assert select_menu(app.keys, app.renderer, "Topics", entries) == ("a", 0)
    frame = output(app).split("\x1b[", 1)[0].splitlines()
    assert all(text_width(line) <= 29 for line in frame)
    assert frame[2].startswith("› Open") and frame[2].endswith("[a]")
    assert frame[3].endswith("[10]") and "…" in frame[3]
    assert text_width(frame[2]) == text_width(frame[3]) == 29


def test_escape_sequences_leave_queued_keys_for_the_next_read():
    master, slave = pty.openpty()
    try:
        with os.fdopen(slave, "r") as terminal:
            keys = Keys(terminal)
            os.write(master, b"\x1b[B\x1b[6~\r")
            assert keys.key(timeout=1) == "down"
            assert keys.key(timeout=1) == "pagedown"
            assert keys.key(timeout=1) == "enter"
    finally:
        os.close(master)


# -- topics -----------------------------------------------------------------

def test_browse_topics_expands_and_returns_to_the_selected_branch(make_app, monkeypatch):
    monkeypatch.setenv("TERM", "xterm")
    app = make_app()
    app.keys.interactive = True
    app.renderer.term.is_tty = True
    menu(app, ["5", "t", "l", "j", "enter", "esc", "h", "h", "esc", "esc", "esc"])
    text = output(app)
    collapsed, expanded = text.index("▸ Analysis"), text.index("▾ Analysis")
    assert "├─ Real Analysis" not in text[collapsed:expanded]
    assert "Analysis / Real Analysis" in text
    assert text.count("› ├─ Real Analysis") >= 2
    assert "▸ Analysis" in text[text.index("Analysis / Real Analysis"):]


def test_topic_picker_folds_custom_nested_topics_and_counts_problems_once(make_app):
    app = make_app()
    app.bank.by_id["syn-uniform"].topics = ["custom.dynamics.flows", "custom.dynamics.maps"]
    rows = cli.topic_table(app, cli.Filter(), ancestors=True)
    counts = {topic: (ready, total) for topic, ready, total, _ in rows}
    assert counts["custom"] == counts["custom.dynamics"] == (1, 1)
    picker = TopicMenu(rows, app.bank.topics.title)
    picker.focus = "custom"
    app.keys.inputs = ["right", "right", " ", "right", "enter"]
    assert picker.choose(app.keys, app.renderer, practice=True) == "custom.dynamics.flows"
    assert "└─ ▾ Dynamics" in output(app) and "   ├─ Flows" in output(app)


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

import base64
import io
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from mtrain import config as configmod
from mtrain import tex
from mtrain.render import MathHelper, Renderer, Terminal, find_helper, text_width

REPO = Path(__file__).resolve().parent.parent
TEXT = ("Seja $f:[0,1]\\to\\mathbb{R}$ contínua, com $\\foo{x}$ e $\\frac{1}{$ no meio.\n\n"
        "$$\\int_0^1 f(x)\\,dx = \\frac{1}{2}$$\n\nFim da afirmação.")


def renderer(mode="auto", terminal=None, **render):
    cfg = configmod.load()
    cfg.values["render"].update({"mode": mode, **render})
    out = io.StringIO()
    return Renderer(cfg, out, terminal or Terminal(is_tty=False, columns=80)), out


def test_text_mode_typesets_in_unicode():
    r, out = renderer("text")
    r.markdown(TEXT)
    text = out.getvalue()
    assert "f:[0,1] → ℝ contínua" in text
    assert "∫₀¹ f(x) dx = 1/2" in text
    assert "Fim da afirmação." in text and "\x1b" not in text


def test_unsupported_and_damaged_math_degrade_visibly():
    r, out = renderer("text")
    r.markdown(TEXT)
    text = out.getvalue()
    assert "\\foo{x}" in text                 # unknown command: kept, not dropped
    assert "$\\frac{1}{$" in text             # damaged: shown as source


def test_raw_mode_shows_source():
    r, out = renderer("raw")
    r.markdown("Let $x^2$ be given.")
    assert "$x^2$" in out.getvalue()


def test_graphical_request_without_a_terminal_falls_back():
    r, out = renderer("graphical")
    assert r.mode == "text" and "graphical math unavailable" in r.notice
    r.markdown(TEXT)
    assert "ℝ" in out.getvalue()


def test_missing_helper_falls_back(tmp_path):
    term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol="iterm")
    r, out = renderer("graphical", term, helper=str(tmp_path / "nowhere"), color="#000000")
    assert r.mode == "text" and "helper" in r.notice
    r.markdown("Let $x^2$.")
    assert "x²" in out.getvalue()


def test_dead_helper_falls_back(tmp_path):
    fake = tmp_path / "mtrain-math"
    fake.write_text("#!/bin/sh\nexit 3\n")
    fake.chmod(0o755)
    term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol="iterm")
    r, out = renderer("graphical", term, helper=str(fake), color="#000000")
    assert r.mode == "graphical"
    r.markdown("Let $x^2$ and $$y_1$$ be given.")
    text = out.getvalue()
    assert "x²" in text and "y₁" in text and "1337" not in text


def test_wrapping_respects_width_and_wide_text():
    r, out = renderer("text", Terminal(is_tty=False, columns=40))
    r.markdown("palavra " * 30 + "ação $x_n \\to x$ fim", indent=4)
    lines = out.getvalue().rstrip("\n").split("\n")
    assert len(lines) > 5 and all(text_width(line) <= 39 for line in lines)
    assert all(line.startswith("    ") for line in lines)
    assert text_width("ação") == 4 and text_width("x̄") == 1 and text_width("数学") == 4


def test_lists_and_paragraphs_keep_their_breaks():
    r, out = renderer("text")
    r.markdown("Considere:\n\n(I) primeira;\n(II) segunda.\n\n**Pergunta** final")
    assert out.getvalue() == "Considere:\n\n(I) primeira;\n(II) segunda.\n\nPergunta final\n"


def test_rendering_never_raises():
    r, out = renderer("text")
    for nasty in ("$", "$$", "\\", "$\\begin{pmatrix}$", "![x](nowhere.png)", "*", "`", "$$\n$$",
                  "a $ b $ c $ d", "\x00", "$}{$", None):
        r.markdown(nasty)
    assert "nowhere.png" in out.getvalue()


@pytest.fixture(scope="session")
def helper_path():
    if not shutil.which("node"):
        pytest.skip("Node.js is required for graphical integration tests")
    target = REPO / "mathrender" / "helper.cjs"
    checked = subprocess.run([str(target), "--check"], capture_output=True, text=True)
    assert checked.returncode == 0, checked.stderr
    return str(target)


@pytest.fixture(scope="session")
def termtex_helper(tmp_path_factory):
    if not shutil.which("go"):
        pytest.skip("Go is required to test the optional termtex backend")
    target = tmp_path_factory.mktemp("termtex") / "mtrain-math-termtex"
    built = subprocess.run(["go", "build", "-o", str(target), "."],
                           cwd=REPO / "mathrender" / "termtex", capture_output=True, text=True)
    assert built.returncode == 0, built.stderr
    checked = subprocess.run([str(target), "--check"], capture_output=True, text=True)
    assert checked.returncode == 0, checked.stderr
    return str(target)


def test_helper_lookup_selects_backend_specific_executables(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    for name in ("mtrain-math", "mtrain-mathjax", "mtrain-math-termtex"):
        path = tmp_path / name
        path.touch(mode=0o755)
    assert find_helper() == str(tmp_path / "mtrain-mathjax")
    assert find_helper(backend="termtex") == str(tmp_path / "mtrain-math-termtex")
    assert find_helper(str(tmp_path / "mtrain-math"), backend="termtex") == str(tmp_path / "mtrain-math")


def test_selected_termtex_backend_renders_and_preserves_unsupported_commands(termtex_helper):
    term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol="iterm")
    r, out = renderer("graphical", term, backend="termtex", helper=termtex_helper, color="#202020")
    try:
        assert r.mode == "graphical"
        r.markdown(r"Try $x^2$ and $\foo{x} + \alpha$.")
        assert out.getvalue().count("1337;File=") == 1
        assert r"\foo{x} + α" in out.getvalue()
    finally:
        r.close()


def png_size(b64):
    data = base64.b64decode(b64)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_helper_fills_whole_cells(helper_path):
    helper = MathHelper(helper_path)
    base = {"cw": 9, "ch": 19, "em": 18.0, "color": "#112233", "max_cols": 60, "baseline": 0.78}
    inline, repeat, display, wide, empty = helper.render([
        {**base, "tex": "x^2", "display": False},
        {**base, "tex": "x^2", "display": False},
        {**base, "tex": r"\int_0^1 \frac{a}{b}\,dx", "display": True},
        {**base, "tex": "+".join(["x_{%d}" % i for i in range(80)]), "display": True},
        {**base, "tex": "", "display": False},
    ])
    assert inline["ok"] and inline["rows"] == 1
    assert repeat is inline
    assert png_size(inline["png"]) == (inline["cols"] * 9, 19)
    assert display["ok"] and display["rows"] >= 2
    assert png_size(display["png"]) == (display["cols"] * 9, display["rows"] * 19)
    assert wide["ok"] and wide["cols"] <= 60          # scaled down to fit the line
    assert not empty["ok"]
    again = helper.render([{**base, "tex": "x^2", "display": False}])
    assert again[0] is inline                          # drawn once per process
    helper.close()


def test_latex_commands_errors_and_recovery(helper_path):
    helper = MathHelper(helper_path)
    base = {"cw": 10, "ch": 20, "em": 20.0, "color": "#123456", "max_cols": 60,
            "display": True}
    try:
        for src in ("ℝ", "α", "≤", r"\mathscr{F}", r"\overparen{AB}",
                    r"\newcommand{\myop}{\operatorname{rank}}\myop(A)",
                    r"\xrightarrow[n\to\infty]{\text{convergência}}",
                    r"\begin{aligned} a &= b+c \\ &= d \end{aligned}",
                    r"\begin{align*} a &= b+c \\ &= d \end{align*}",
                    r"x^2 % trailing comment"):
            result, = helper.render([{**base, "tex": src}])
            assert result["ok"], (src, result)
        for src in (r"\myop{x}", r"\foo{x}", r"\frac{1}{", r"\input{/etc/passwd}"):
            result, = helper.render([{**base, "tex": src}])
            assert not result["ok"] and result["error"], (src, result)
        result, = helper.render([{**base, "tex": "y^2"}])
        assert result["ok"]                       # one bad formula does not poison the helper
    finally:
        helper.close()


def test_every_sample_formula_compiles(helper_path):
    requests = set()
    sample = REPO / "src" / "mtrain" / "data" / "sample-bank"
    for path in sample.rglob("*.md"):
        segments, _ = tex.split_math(path.read_text())
        requests.update((src, kind == "display") for kind, src in segments if kind != "text")
    helper = MathHelper(helper_path)
    try:
        for src, display in sorted(requests):
            result, = helper.render([{"tex": src, "display": display, "cw": 10, "ch": 20,
                                     "em": 20.0, "max_cols": 80, "color": "#dddddd"}])
            assert result["ok"], (src, result)
    finally:
        helper.close()


def test_graphical_mode_emits_inline_images(helper_path):
    for protocol, marker in (("iterm", "\x1b]1337;File=inline=1"), ("kitty", "\x1b_Ga=T,f=100")):
        term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol=protocol)
        r, out = renderer("graphical", term, helper=helper_path, color="#202020")
        assert r.mode == "graphical"
        r.markdown(TEXT)
        text = out.getvalue()
        assert text.count(marker) == 2                 # one inline, one display formula
        assert "\\foo{x}" in text and "$\\frac{1}{$" in text    # the fallbacks still apply
        assert "contínua" in text and "Fim da afirmação." in text
        r.close()


def test_inline_text_setting(helper_path):
    term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol="iterm")
    r, out = renderer("graphical", term, helper=helper_path, color="#202020", inline="text")
    r.markdown("Let $x^2$ and\n\n$$y^2$$")
    text = out.getvalue()
    assert "x²" in text and text.count("1337;File") == 1
    r.close()


@pytest.mark.parametrize("protocol", ["iterm", "kitty"])
def test_tall_inline_math_moves_to_display(helper_path, protocol):
    term = Terminal(is_tty=True, columns=80, cell_w=10, cell_h=20, protocol=protocol)
    r, out = renderer("graphical", term, helper=helper_path, color="#202020")
    series = r"e = \displaystyle\sum_{k=0}^\infty \frac{1}{k!}"
    r.markdown(f"Use $x^2$ and the series ${series}$. Then continue.")
    lines = [s for s in out.getvalue().splitlines() if s]
    assert len(lines) == 3 and lines[2] == "Then continue."
    assert (";height=1;" if protocol == "iterm" else ",r=1,") in lines[0]
    expected, = r.helper.render([r._math_request(series + ".", True, r.width)])
    assert expected["rows"] > 1
    assert r._image_sequence(expected["png"], expected["cols"], expected["rows"]) in lines[1]
    out.seek(0)
    out.truncate()
    r.markdown(f"${series}$", indent=6, first_prefix="(a) ")
    assert "(a) " in out.getvalue()
    r.close()


@pytest.mark.parametrize("data", [b"a", b"ab", b"abc"])
def test_iterm_reports_decoded_image_size(data):
    r, _ = renderer("text")
    seq = r._image_sequence(base64.b64encode(data).decode(), 1, 1)
    assert f";size={len(data)};" in seq

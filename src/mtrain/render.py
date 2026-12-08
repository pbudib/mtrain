"""Rendering Markdown with LaTeX mathematics to a terminal.

Three ways to show a formula, tried in this order when the mode allows:

  graphical  typeset by MathJax or termtex and shown as
             an inline image, via iTerm2's image protocol or kitty's;
  text       a Unicode approximation (x² + y²);
  raw        the LaTeX source.

A formula that is structurally damaged is shown as source; one that the
selected backend cannot typeset is shown as Unicode text. Nothing here raises:
a failure anywhere degrades to the next way of showing the formula.

Problems use the terminal's normal scrolling buffer, including graphical math.
"""
from __future__ import annotations

import base64
import fcntl
import json
import os
import re
import select
import shutil
import struct
import subprocess
import sys
import termios
import tty
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import tex

RESET = "\x1b[0m"
_STYLES = {"bold": "\x1b[1m", "dim": "\x1b[2m", "italic": "\x1b[3m", "underline": "\x1b[4m",
           "reverse": "\x1b[7m",
           "accent": "\x1b[36m", "good": "\x1b[32m", "bad": "\x1b[31m", "warn": "\x1b[33m"}


def char_width(ch: str) -> int:
    if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Cf"):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def text_width(text: str) -> int:
    return sum(char_width(ch) for ch in text)


# -- the terminal -----------------------------------------------------------

@dataclass
class Terminal:
    is_tty: bool = False
    columns: int = 80
    cell_w: int = 0           # device pixels; 0 = unknown
    cell_h: int = 0
    protocol: str | None = None   # "iterm" | "kitty" | None
    multiplexed: bool = False

    @classmethod
    def detect(cls, out=None) -> "Terminal":
        out = out or sys.stdout
        term = cls()
        try:
            term.is_tty = out.isatty()
        except (AttributeError, ValueError):
            term.is_tty = False
        term.columns = shutil.get_terminal_size((80, 24)).columns
        if not term.is_tty:
            return term
        try:
            rows, cols, xpix, ypix = struct.unpack(
                "HHHH", fcntl.ioctl(out.fileno(), termios.TIOCGWINSZ, b"\0" * 8))
            if rows and cols and xpix and ypix:
                term.cell_w, term.cell_h = round(xpix / cols), round(ypix / rows)
        except (OSError, ValueError, AttributeError):
            pass
        env = os.environ
        term.multiplexed = bool(env.get("TMUX") or env.get("STY"))
        program = env.get("TERM_PROGRAM", "").lower()
        if program == "iterm.app" or env.get("LC_TERMINAL") == "iTerm2":
            term.protocol = "iterm"
        elif (env.get("KITTY_WINDOW_ID") or env.get("TERM") == "xterm-kitty"
              or "ghostty" in program or env.get("TERM") == "xterm-ghostty"):
            term.protocol = "kitty"
        elif "wezterm" in program:
            term.protocol = "iterm"      # WezTerm implements iTerm2's image protocol
        return term


def query_terminal(sequence: str, timeout: float = 0.4) -> str:
    """Send a query and collect the reply. A device-attributes request is
    appended as a sentinel, so terminals that ignore the query cost no wait."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return ""
    fd = sys.stdin.fileno()
    try:
        old = termios.tcgetattr(fd)
    except termios.error:
        return ""
    reply = b""
    try:
        tty.setcbreak(fd)
        sys.stdout.write(sequence + "\x1b[c")
        sys.stdout.flush()
        while True:
            ready, _, _ = select.select([fd], [], [], timeout)
            if not ready:
                break
            reply += os.read(fd, 256)
            if re.search(rb"\x1b\[\?[\d;]*c", reply):
                break
    except OSError:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return reply.decode("latin-1")


def terminal_foreground() -> str | None:
    """The terminal's current foreground colour as '#rrggbb', if it will say."""
    reply = query_terminal("\x1b]10;?\x07")
    match = re.search(r"\]10;rgb:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+)", reply)
    if match:
        return "#" + "".join(part[:2].rjust(2, "0") for part in match.groups())
    colorfgbg = os.environ.get("COLORFGBG", "")
    if colorfgbg:
        try:
            dark = int(colorfgbg.split(";")[-1]) < 7
            return "#d8d8d8" if dark else "#1c1c1c"
        except ValueError:
            pass
    return None


# -- the typesetting helper -------------------------------------------------

HELPER_NAMES = {"mathjax": "mtrain-mathjax", "termtex": "mtrain-math-termtex"}


def find_helper(configured: str = "", backend: str = "mathjax") -> str | None:
    if configured:
        path = Path(configured).expanduser().absolute()
        return str(path) if path.is_file() else None
    name = HELPER_NAMES[backend]
    found = shutil.which(name)
    if found:
        return found
    local = Path.home() / ".local"
    candidates = [Path(sys.executable).parent / name, local / "bin" / name]
    if backend == "mathjax":
        # The original MathJax branch installed this same script under libexec.
        candidates.append(local / "libexec" / "mtrain-mathjax" / "helper.cjs")
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


class MathHelper:
    """A long-lived mtrain-math process. Formulas already drawn in this
    process are kept in memory; nothing is cached on disk."""

    def __init__(self, path: str):
        self.path = path
        self.proc: subprocess.Popen | None = None
        self.dead = False
        self.cache: dict[tuple, dict] = {}

    def _start(self) -> None:
        self.proc = subprocess.Popen([self.path], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def render(self, requests: list[dict]) -> list[dict]:
        results = []
        for req in requests:
            key = tuple(sorted(req.items()))
            if key not in self.cache and not self.dead:
                try:
                    if self.proc is None or self.proc.poll() is not None:
                        self._start()
                    # Drain this reply before sending more work. Both pipes have bounded buffers.
                    self.proc.stdin.write((json.dumps(req) + "\n").encode())
                    self.proc.stdin.flush()
                    ready, _, _ = select.select([self.proc.stdout], [], [], 10)
                    if not ready:
                        raise TimeoutError("mtrain-math did not answer")
                    line = self.proc.stdout.readline()
                    if not line:
                        raise EOFError("mtrain-math exited")
                    self.cache[key] = json.loads(line)
                except (OSError, ValueError, TimeoutError, EOFError):
                    self.close()
                    self.dead = True
            results.append(self.cache.get(key, {"ok": False, "error": "helper unavailable"}))
        return results

    def close(self) -> None:
        if self.proc is not None:
            try:
                self.proc.stdin.close()
                self.proc.terminate()
                self.proc.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
            self.proc = None


# -- layout -----------------------------------------------------------------

@dataclass
class _Item:
    kind: str                 # word | space | image | break | par | display | figure
    text: str = ""            # what to write (may contain escape sequences)
    width: int = 0
    lines: list | None = None     # display: list of (text, width)
    rows: int = 1


_INLINE_MARKUP = re.compile(r"(\*\*[^*\n]+?\*\*|(?<![\w*])\*[^*\s][^*\n]*?\*(?![\w*])|`[^`\n]+`)")
_LIST_MARK = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)]|\([A-Za-z0-9]{1,4}\)|[a-zA-Z]\))\s+")
_HEADING = re.compile(r"^#{1,6}\s+(.*)$")


class Renderer:
    def __init__(self, cfg, out=None, terminal: Terminal | None = None):
        self.out = out or sys.stdout
        self.term = terminal or Terminal.detect(self.out)
        self.cfg = cfg
        r = cfg.values["render"]
        self.scale = float(r["scale"]) if r["scale"] else 1.0
        self.baseline = float(r["baseline"])
        self.inline = r["inline"] if r["inline"] in ("image", "text") else "image"
        self.color_setting = r["color"]
        self.color = "#808080"
        self.use_color = bool(cfg.values["ui"]["color"]) and self.term.is_tty \
            and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
        self.max_width = int(cfg.values["ui"]["width"]) or 88
        self.bank_root: Path | None = None
        self.problem_dir: Path | None = None
        self.helper: MathHelper | None = None
        self.notice: str | None = None       # why graphics are off, when they were asked for
        self.backend = r["backend"]
        if self.backend not in HELPER_NAMES:
            self.notice = f"unknown render.backend {self.backend!r}; using MathJax"
            self.backend = "mathjax"
        self.mode = self._resolve_mode(r["mode"], r["helper"])
        self.refresh_theme()

    def _resolve_mode(self, wanted: str, helper_setting: str) -> str:
        if wanted in ("text", "raw"):
            return wanted
        if wanted not in ("auto", "graphical"):
            self.notice = f"unknown render.mode {wanted!r}; using auto"
            wanted = "auto"
        reason = None
        if not self.term.is_tty:
            reason = "output is not a terminal"
        elif self.term.protocol is None:
            reason = "this terminal has no known inline-image protocol"
        elif self.term.multiplexed and wanted == "auto":
            reason = "running inside tmux/screen"
        elif not (self.term.cell_w and self.term.cell_h):
            reason = "the terminal does not report its cell size"
        else:
            path = find_helper(helper_setting, self.backend)
            if path:
                self.helper = MathHelper(path)
                return "graphical"
            reason = f"the {HELPER_NAMES[self.backend]} helper is not installed (see README)"
        if wanted == "graphical":
            self.notice = f"graphical math unavailable: {reason}; using text"
        return "text"

    def refresh_theme(self) -> None:
        """Pick the colour for typeset math. With color = "auto" the terminal
        is asked each time, so a theme change is followed."""
        if self.mode != "graphical":
            return
        if self.color_setting and self.color_setting != "auto":
            self.color = self.color_setting
            return
        self.color = terminal_foreground() or self.color

    @property
    def width(self) -> int:
        if self.term.is_tty and self.out is sys.stdout:     # follow window resizes
            self.term.columns = shutil.get_terminal_size((80, 24)).columns
        return max(20, min(self.term.columns - 1, self.max_width))

    # -- styling ----
    def style(self, text: str, *names: str) -> str:
        if not self.use_color or not names or not text:
            return text
        return "".join(_STYLES[n] for n in names) + text + RESET

    def write(self, text: str = "") -> None:
        self.out.write(text + "\n")

    def new_page(self) -> bool:
        """Scroll the current page into history and start at the top of the terminal."""
        if not self.term.is_tty or os.environ.get("TERM") == "dumb":
            return False
        # Line feeds scroll images with their text. Recheck the height after a resize.
        rows = shutil.get_terminal_size((80, 24)).lines
        self.out.write("\n" * rows + "\x1b[H\x1b[J")
        return True

    def rule(self, width: int | None = None) -> None:
        self.write(self.style("─" * (width or self.width), "dim"))

    # -- math ----
    def _math_request(self, src: str, display: bool, max_cols: int) -> dict:
        em = 2.0 * self.term.cell_w * self.scale
        return {"tex": src, "display": display, "auto_display": not display,
                "cw": self.term.cell_w, "ch": self.term.cell_h, "em": em,
                "color": self.color, "max_cols": max_cols, "baseline": self.baseline}

    def _image_sequence(self, png_b64: str, cols: int, rows: int) -> str:
        if self.term.protocol == "kitty":
            chunks = [png_b64[i:i + 4096] for i in range(0, len(png_b64), 4096)]
            out = []
            for n, chunk in enumerate(chunks):
                more = 1 if n < len(chunks) - 1 else 0
                head = f"a=T,f=100,q=2,C=1,c={cols},r={rows},m={more}" if n == 0 else f"m={more}"
                out.append(f"\x1b_G{head};{chunk}\x1b\\")
            # C=1 leaves the cursor in place; step over the cells the image covers.
            return "".join(out) + (f"\x1b[{cols}C" if cols else "")
        size = len(png_b64) * 3 // 4 - png_b64.count("=", -2)
        return (f"\x1b]1337;File=inline=1;size={size};width={cols};height={rows};"
                f"preserveAspectRatio=0:{png_b64}\x07")

    def _math_items(self, segments: list[tuple[str, str]], avail: int) -> list[_Item | None]:
        """Build math items, consuming adjacent punctuation for promoted displays."""
        items: list[_Item | None] = [None] * len(segments)
        for i, (kind, src) in enumerate(segments):
            if kind == "text":
                continue
            display = kind == "display"
            if self.mode == "raw" or tex.check_math(src):
                items[i] = self._raw_item(src, display)
            elif (self.mode == "graphical" and (display or self.inline == "image")
                  and (self.backend != "termtex" or not tex.unsupported_by_termtex(src))):
                resp, = self.helper.render([self._math_request(src, display, avail)])
                if resp.get("needs_display"):
                    # Keep punctuation with the equation when it moves out of a sentence.
                    following = (segments[i + 1][1] if i + 1 < len(segments)
                                 and segments[i + 1][0] == "text" else "")
                    suffix = re.match(r"[.,;:!?)]*", following).group()
                    resp, = self.helper.render([self._math_request(src + suffix, True, avail)])
                    if resp.get("ok"):
                        display = True
                        if suffix:
                            segments[i + 1] = ("text", following[len(suffix):])
                if resp.get("ok"):
                    seq = self._image_sequence(resp["png"], resp["cols"], resp["rows"])
                    if display:
                        items[i] = _Item("display", lines=[(seq, resp["cols"])], rows=resp["rows"])
                    else:
                        items[i] = _Item("image", seq, resp["cols"])
                else:
                    items[i] = self._text_item(src, display)
            else:
                items[i] = self._text_item(src, display)
        return items

    def _text_item(self, src: str, display: bool) -> _Item:
        try:
            text = tex.to_unicode(src, display)
        except Exception:      # the converter must never take a problem down with it
            return self._raw_item(src, display)
        if display:
            return _Item("display", lines=[(line, text_width(line)) for line in text.split("\n")])
        return _Item("word", text, text_width(text))

    def _raw_item(self, src: str, display: bool) -> _Item:
        if display:
            lines = ["$$", *src.split("\n"), "$$"]
            return _Item("display", lines=[(self.style(line, "dim"), text_width(line))
                                           for line in lines])
        text = f"${src}$"
        return _Item("word", self.style(text, "dim"), text_width(text))

    # -- text ----
    def _text_items(self, text: str) -> list[_Item]:
        items: list[_Item] = []
        text = text.replace("\\$", "$")
        paragraphs = re.split(r"\n[ \t]*\n", text)
        for n, paragraph in enumerate(paragraphs):
            if n:
                items.append(_Item("par"))
            for m, line in enumerate(paragraph.split("\n")):
                heading = _HEADING.match(line)
                if heading:
                    items.append(_Item("break"))
                    line, forced = f"**{heading.group(1)}**", True
                else:
                    forced = bool(_LIST_MARK.match(line))
                if m:
                    items.append(_Item("break") if forced or line.endswith("  ")
                                 else _Item("space", " ", 1))
                figure = tex._IMAGE.fullmatch(line.strip())
                if figure:
                    items.append(_Item("figure", figure.group(2), 0, lines=[figure.group(1)]))
                    continue
                for run in _INLINE_MARKUP.split(line):
                    if not run:
                        continue
                    styles: tuple = ()
                    if run.startswith("**") and run.endswith("**") and len(run) > 4:
                        run, styles = run[2:-2], ("bold",)
                    elif run.startswith("*") and run.endswith("*") and len(run) > 2:
                        run, styles = run[1:-1], ("italic",)
                    elif run.startswith("`") and run.endswith("`") and len(run) > 2:
                        run, styles = run[1:-1], ("dim",)
                    for piece in re.split(r"( +)", run):
                        if not piece:
                            continue
                        if piece.isspace():
                            items.append(_Item("space", " ", 1))
                        else:
                            items.append(_Item("word", self.style(piece, *styles),
                                               text_width(piece)))
        return items

    def markdown(self, text: str, indent: int = 0, first_prefix: str | None = None) -> None:
        """Write a Markdown text with mathematics, wrapped to the terminal."""
        try:
            self._markdown(text or "", indent, first_prefix)
        except Exception as exc:     # last resort: the source is always readable
            self.write(" " * indent + (first_prefix or "") + (text or ""))
            self.write(self.style(f"(rendering failed: {exc})", "dim"))

    def _markdown(self, text: str, indent: int, first_prefix: str | None) -> None:
        width = self.width
        avail = max(10, width - indent)
        segments, _ = tex.split_math(text)
        math = self._math_items(segments, avail)
        items: list[_Item] = []
        for (kind, content), item in zip(segments, math):
            if kind == "text":
                items += self._text_items(content)
            else:
                items.append(item)

        pad = " " * indent
        line: list[_Item] = []       # items on the current line
        line_w = 0
        first = True
        blank_pending = False

        def flush(force: bool = False) -> None:
            nonlocal line, line_w, first, blank_pending
            while line and line[-1].kind == "space":
                line_w -= line.pop().width
            if not line and not force:
                return
            if blank_pending:
                self.out.write("\n")
                blank_pending = False
            lead = pad
            if first and first_prefix is not None:
                lead = first_prefix.rjust(indent) if len(first_prefix) < indent else first_prefix
            first = False
            self.out.write(lead + "".join(it.text for it in line) + "\n")
            line, line_w = [], 0

        i = 0
        while i < len(items):
            it = items[i]
            if it.kind in ("par", "break"):
                flush()
                if it.kind == "par" and not first:
                    blank_pending = True
                i += 1
            elif it.kind == "display":
                flush()
                textual = it.rows == 1 and len(it.lines) >= 1 and self._is_textual(it)
                if textual and not first:
                    self.out.write("\n")
                blank_pending = False
                block_w = max(w for _, w in it.lines)
                lead = " " * (indent + max(0, (avail - block_w) // 2))
                if first and first_prefix is not None:
                    lead = first_prefix.rjust(indent) + lead[indent:]
                if not textual and self.term.protocol == "kitty":
                    # Make room first, so an image near the bottom is not cut off.
                    self.out.write("\n" * it.rows + f"\x1b[{it.rows}A")
                    self.out.write(lead + it.lines[0][0] + "\n" * it.rows)
                else:
                    for content, _ in it.lines:
                        self.out.write(lead + content + "\n")
                first = False
                blank_pending = textual
                i += 1
            elif it.kind == "figure":
                flush()
                self._figure(it.text, it.lines[0], indent, avail)
                first = False
                i += 1
            elif it.kind == "space":
                if line:
                    line.append(it)
                    line_w += 1
                i += 1
            else:
                # A chunk: adjacent words and images with no space between them.
                j = i
                chunk_w = 0
                while j < len(items) and items[j].kind in ("word", "image"):
                    chunk_w += items[j].width
                    j += 1
                if line and line_w + chunk_w > avail:
                    flush()
                line += items[i:j]
                line_w += chunk_w
                i = j
        flush()

    @staticmethod
    def _is_textual(item: _Item) -> bool:
        return not item.lines[0][0].startswith("\x1b]1337") and not item.lines[0][0].startswith("\x1b_G")

    def _figure(self, target: str, alt: str, indent: int, avail: int) -> None:
        path = None
        if not re.match(r"[a-z]+://", target):
            for base in (self.bank_root, self.problem_dir, Path.cwd()):
                if base and (Path(base) / target).is_file():
                    path = Path(base) / target
                    break
        label = f"[figure: {alt or target}]"
        if path is None or self.mode != "graphical" or path.suffix.lower() != ".png":
            where = f" — {path}" if path else f" — {target} (not found)"
            self.write(" " * indent + self.style(label + where, "dim"))
            return
        try:
            data = path.read_bytes()
            w, h = struct.unpack(">II", data[16:24])
            cols = max(1, min(avail, round(w / self.term.cell_w)))
            rows = max(1, round(h * (cols * self.term.cell_w / w) / self.term.cell_h))
            seq = self._image_sequence(base64.b64encode(data).decode(), cols, rows)
            if self.term.protocol == "kitty":
                self.out.write("\n" * rows + f"\x1b[{rows}A")
                self.out.write(" " * indent + seq + "\n" * rows)
            else:
                self.out.write(" " * indent + seq + "\n")
            if alt:
                self.write(" " * indent + self.style(alt, "dim"))
        except (OSError, struct.error, ZeroDivisionError):
            self.write(" " * indent + self.style(f"{label} — {path}", "dim"))

    def close(self) -> None:
        if self.helper:
            self.helper.close()

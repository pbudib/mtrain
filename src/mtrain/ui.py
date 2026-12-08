"""Keyboard input and scrollable terminal menus."""
from __future__ import annotations

import os
import select
import shutil
import sys
import termios
import tty

from .render import char_width


CURSOR_KEYS = {b"A": "up", b"B": "down", b"C": "right", b"D": "left",
               b"H": "home", b"F": "end"}
TILDE_KEYS = {b"1": "home", b"4": "end", b"5": "pageup", b"6": "pagedown",
              b"7": "home", b"8": "end"}


def escape_key(fd: int) -> str:
    """Read one escape sequence, leaving queued keystrokes for the next read."""
    if not select.select([fd], [], [], 0.02)[0]:
        return "esc"
    prefix = os.read(fd, 1)
    if prefix not in (b"[", b"O"):
        return "other"
    params = b""
    while len(params) < 32 and select.select([fd], [], [], 0.02)[0]:
        ch = os.read(fd, 1)
        if not ch:
            break
        if b"@" <= ch <= b"~":
            if ch == b"~":
                return TILDE_KEYS.get(params, "other")
            return CURSOR_KEYS.get(ch, "other")
        params += ch
    return "other"


class Keys:
    """Single keys without Enter, and whole lines when a sentence is needed."""

    def __init__(self, stdin=None):
        self.stdin = stdin or sys.stdin
        try:
            self.interactive = self.stdin.isatty()
        except (AttributeError, ValueError):
            self.interactive = False
        self.exhausted = False      # piped input has run out

    def key(self, timeout: float | None = None) -> str | None:
        """One key press, lower-level names for special keys ('enter', 'esc',
        'eof', 'up', 'down', 'left', 'right', 'home', 'end', 'pageup',
        'pagedown', and 'other' for any other
        escape sequence). Returns None when the timeout passes. Ctrl+C raises
        KeyboardInterrupt as usual."""
        if not self.interactive:
            line = self.stdin.readline()
            if not line:
                self.exhausted = True
                return "eof"
            line = line.strip()
            return line[:1] if line else "enter"
        fd = self.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            # Keep input the user queued while the previous menu frame was drawn.
            tty.setcbreak(fd, termios.TCSANOW)
            ready, _, _ = select.select([fd], [], [], timeout)
            if not ready:
                return None
            data = os.read(fd, 1)
            if not data:
                self.exhausted = True
                return "eof"
            if data == b"\x1b":
                return escape_key(fd)
            while True:      # complete a multi-byte UTF-8 character
                try:
                    ch = data.decode("utf-8")
                    break
                except UnicodeDecodeError:
                    if len(data) >= 4 or not select.select([fd], [], [], 0.02)[0]:
                        return "?"
                    data += os.read(fd, 1)
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, old)
        if ch in ("\r", "\n"):
            return "enter"
        if ch == "\x04":
            return "eof"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch

    def line(self, prompt: str = "") -> str:
        """A line of text; empty on end of input."""
        try:
            if self.interactive:
                return input(prompt).strip()
            sys.stdout.write(prompt)
            sys.stdout.flush()
            return self.stdin.readline().strip()
        except EOFError:
            return ""

    def confirm(self, question: str, default: bool = False) -> bool:
        sys.stdout.write(f"{question} [{'Y/n' if default else 'y/N'}] ")
        sys.stdout.flush()
        key = self.key()
        answer = default if key in ("enter", None) else key in ("y", "Y")
        sys.stdout.write(("yes" if answer else "no") + "\n")
        return answer


def has_live_menu(keys, renderer) -> bool:
    return keys.interactive and renderer.term.is_tty and os.environ.get("TERM") != "dumb"


def fit_line(text: str, width: int) -> str:
    """Keep each menu item on one physical line, including bank-supplied text."""
    used = 0
    cells = []
    for ch in text:
        ch = ch if ch.isprintable() else " "
        cell_width = char_width(ch)
        if used + cell_width > width:
            while cells and used >= width:
                used -= char_width(cells.pop())
            return "".join(cells) + "…"
        cells.append(ch)
        used += cell_width
    return "".join(cells)


def select_menu(keys, renderer, title: str, entries: list[tuple], *,
                selected: int = 0, shortcut_keys: bool = True, footer: str = "",
                actions: tuple[str, ...] = ()) -> tuple[str | None, int]:
    """Draw a temporary menu at the current cursor and erase it on exit."""
    if not entries:
        return None, 0
    selected = min(max(0, selected), len(entries) - 1)
    start = previous_rows = 0
    size = None
    redraw = True
    pending_g = False
    out = renderer.out
    shortcuts = {entry[0]: i for i, entry in enumerate(entries)} if shortcut_keys else {}
    aliases = {"j": "down", "k": "up", "h": "left", "l": "right", "G": "end",
               "\x02": "pageup", "\x06": "pagedown"}

    def erase(rows: int) -> None:
        if rows:
            out.write(f"\x1b[{rows}A\r\x1b[J")

    try:
        while True:
            current_size = shutil.get_terminal_size((80, 24))
            if current_size != size:
                size = current_size
                redraw = True
            visible = min(len(entries), 15, max(1, size.lines - 3))
            width = max(1, min(renderer.width, size.columns - 1))
            if redraw:
                start = min(max(start, selected - visible + 1), selected, len(entries) - visible)
                heading = title
                if visible < len(entries):
                    heading += f"  [{start + 1}–{start + visible} of {len(entries)}]"
                lines = [renderer.style(fit_line(heading, width), "bold")]
                for i in range(start, start + visible):
                    key, label, *note = entries[i]
                    prefix = "› " if i == selected else "  "
                    content = f"{prefix}{key}  {label}"
                    if note and note[0]:
                        content += f"  ·  {note[0]}"
                    line = fit_line(content, width)
                    lines.append(renderer.style(line, "accent", "bold") if i == selected else line)
                guide = "↑↓/jk Move · Enter/l Open · Esc/h Back"
                lines.append(renderer.style(fit_line(guide + footer, width), "dim"))
                erase(previous_rows)
                out.write("\n".join(lines) + "\n")
                out.flush()
                previous_rows = len(lines)
                redraw = False

            key = keys.key(timeout=0.25)
            if key is None:
                continue
            if key == "g" and not pending_g:
                pending_g = True
                continue
            key = "home" if key == "g" else aliases.get(key, key)
            pending_g = False
            if key in ("esc", "eof", "left"):
                return None, selected
            if key in ("enter", "right"):
                return entries[selected][0], selected
            if key in actions:
                return key, selected
            if key in shortcuts:
                return key, shortcuts[key]

            movement = {"up": -1, "down": 1, "pageup": -visible, "pagedown": visible,
                        "home": -len(entries), "end": len(entries)}
            new = min(max(0, selected + movement.get(key, 0)), len(entries) - 1)
            if key in ("pageup", "pagedown"):
                start = max(0, start + movement[key])
            redraw = new != selected
            selected = new
    finally:
        # Leave the cursor where this menu began. The next menu or prompt
        # can draw there, while output already above the menu stays visible.
        erase(previous_rows)
        out.flush()


class Scripted:
    """Keys for tests: a list of key presses and lines, consumed in order."""

    interactive = False

    def __init__(self, inputs):
        self.inputs = list(inputs)

    def _next(self, default):
        return self.inputs.pop(0) if self.inputs else default

    def key(self, timeout: float | None = None):
        value = self._next("q")
        if callable(value):       # lets a test advance its clock mid-session
            value()
            return None
        return value

    def line(self, prompt: str = "") -> str:
        return str(self._next(""))

    def confirm(self, question: str, default: bool = False) -> bool:
        return self._next("y") in ("y", "Y", True)

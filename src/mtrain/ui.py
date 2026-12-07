"""Keyboard input. One class reads the real terminal; tests substitute a
scripted one with the same three methods."""
from __future__ import annotations

import os
import select
import sys
import termios
import tty


ARROWS = {b"A": "up", b"B": "down", b"C": "right", b"D": "left"}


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
        'eof', 'up', 'down', 'left', 'right', and 'other' for any other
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
            tty.setcbreak(fd)
            ready, _, _ = select.select([fd], [], [], timeout)
            if not ready:
                return None
            data = os.read(fd, 1)
            if data == b"\x1b":
                # Read the rest of an escape sequence (arrow keys and the like),
                # so that only Esc on its own counts as Esc.
                while select.select([fd], [], [], 0.02)[0]:
                    data += os.read(fd, 16)
                return ARROWS.get(data[-1:], "other") if len(data) > 1 else "esc"
            while True:      # complete a multi-byte UTF-8 character
                try:
                    ch = data.decode("utf-8")
                    break
                except UnicodeDecodeError:
                    if len(data) >= 4 or not select.select([fd], [], [], 0.02)[0]:
                        return "?"
                    data += os.read(fd, 1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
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

"""Keyboard input and scrollable terminal menus."""
from __future__ import annotations

import os
import select
import shutil
import sys
import termios
import tty

from .render import char_width, text_width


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


def menu_frame(renderer, title: str, subtitle: str, entries: list[tuple], *,
               selected: int, start: int, visible: int, width: int, rules: bool,
               shortcut_keys: bool, footer: tuple[str, ...], tree: bool,
               emphasized: set[str] | None) -> list[str]:
    style = renderer.style
    page = f"{start + 1}–{start + visible} / {len(entries)}" if visible < len(entries) else ""
    detail = "  ·  ".join(part for part in (subtitle, page) if part)
    if text_width(title) + text_width(detail) + 2 > width:
        detail = page if width >= text_width(page) + 8 else ""
    heading_width = width - (text_width(detail) + 2 if detail else 0)
    heading = fit_line(title, heading_width)
    header = style(heading, "bold", "accent")
    if detail:
        header += " " * (width - text_width(heading) - text_width(detail)) + style(detail, "dim")
    lines = [header]
    rule = style("─" * width, "dim")
    if rules:
        lines.append(rule)

    # Reserve a stable right column so shortcuts stay aligned as the list scrolls.
    key_width = max(text_width(entry[0]) for entry in entries) + (2 if shortcut_keys else 0)
    body_width = width - key_width - 4
    for i in range(start, start + visible):
        key, label, *note = entries[i]
        emphasis = ("bold", "accent") if emphasized and key in emphasized else ()
        mark = "› " if i == selected else "  "
        if body_width < 4:
            row = fit_line(mark + label, width)
            lines.append(style(row, "bold", "reverse") if i == selected else style(row, *emphasis))
            continue
        hint = f"[{key}]" if shortcut_keys else key
        hint = " " * (key_width - text_width(hint)) + hint
        label_width = min(body_width, text_width(label))
        # Give the label priority and use remaining room for metadata.
        note_width = body_width - label_width - 3
        description = fit_line(note[0], note_width) if note and note[0] and note_width >= 6 else ""
        label = fit_line(label, body_width)
        padding = " " * (body_width - text_width(label) - (text_width(description) + 3
                                                          if description else 0))
        suffix = " · " + description if description else ""
        if i == selected:
            lines.append(style(mark + label + suffix + padding + "  " + hint, "bold", "reverse"))
        else:
            lines.append(mark + style(label, *emphasis) + style(suffix, "dim") +
                         padding + "  " + style(hint, "dim"))

    if rules:
        lines.append(rule)
    controls = (("↑↓/jk move", "←→/hl/Space fold", "Enter choose", "Esc back") if tree else
                ("↑↓/jk move", "Enter/l open", "Esc/h back"))
    controls += footer
    guide = "  ·  ".join(controls)
    if text_width(guide) > width:
        guide = "hl fold  ↵ choose  Esc back" if tree else "jk move  l open  h back"
        for hint in footer:
            if text_width(guide) + 2 + text_width(hint) <= width:
                guide += "  " + hint
    lines.append(style(fit_line(guide, width), "dim"))
    return lines


def select_menu(keys, renderer, title: str, entries: list[tuple], *,
                selected: int = 0, subtitle: str = "", shortcut_keys: bool = True,
                footer: tuple[str, ...] = (),
                actions: tuple[str, ...] = (), tree: bool = False,
                emphasized: set[str] | None = None) -> tuple[str | None, int]:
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
            rules = size.lines >= 9
            visible = min(len(entries), 15, max(1, size.lines - (5 if rules else 3)))
            width = max(1, min(renderer.width, size.columns - 1, 68))
            if redraw:
                start = min(max(start, selected - visible + 1), selected, len(entries) - visible)
                lines = menu_frame(renderer, title, subtitle, entries, selected=selected,
                                   start=start, visible=visible, width=width, rules=rules,
                                   shortcut_keys=shortcut_keys, footer=footer, tree=tree,
                                   emphasized=emphasized)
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
            if key in actions:
                return key, selected
            if key in ("esc", "eof", "left"):
                return None, selected
            if key in ("enter", "right"):
                return entries[selected][0], selected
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


class TopicMenu:
    """The visible branches and cursor of a topic picker."""

    def __init__(self, rows: list[tuple], title):
        self.title = title
        self.counts = {topic: (ready, total) for topic, ready, total, _ in rows}
        self.children: dict[str, list[str]] = {}
        for topic in self.counts:
            self.children.setdefault(topic.rpartition(".")[0], []).append(topic)
        self.expanded: set[str] = set()
        self.focus: str | None = None

    def visible_topics(self, parent: str = "", indent: str = ""):
        siblings = self.children.get(parent, [])
        for i, topic in enumerate(siblings):
            last = i == len(siblings) - 1
            connector = indent + ("└─ " if last else "├─ ") if parent else ""
            if topic in self.children:
                marker = "▾ " if topic in self.expanded else "▸ "
            else:
                marker = "" if parent else "• "
            yield topic, connector + marker + self.title(topic)
            if topic in self.expanded:
                child_indent = indent + ("   " if last else "│  ") if parent else ""
                yield from self.visible_topics(topic, child_indent)

    def choose(self, keys, renderer, *, practice: bool = False) -> str | None:
        """Return a topic id, an empty string for all, or ':' for typed topics."""
        title = "Practice topics" if practice else "Topics"
        while True:
            entries = []
            topics = {}
            roots = set()
            if practice:
                entries.append(("a", "All topics"))
                topics["a"] = ""
            for i, (topic, label) in enumerate(self.visible_topics(), 1):
                key = str(i)
                ready, total = self.counts[topic]
                entries.append((key, label, f"{ready} ready / {total} total"))
                topics[key] = topic
                if "." not in topic:
                    roots.add(key)
            if practice:
                entries.append(("t", "Type one or more topics"))
                topics["t"] = ":"
            if not entries:
                renderer.write("No topics in the bank.")
                return None
            selected = next((i for i, (key, *_) in enumerate(entries)
                             if topics[key] == self.focus), 0)
            action, selected = select_menu(
                keys, renderer, title, entries, selected=selected, tree=True,
                actions=("left", "right", " ", "q"), emphasized=roots)
            self.focus = topic = topics[entries[selected][0]]
            if action in (None, "q"):
                return None
            if action == "right":
                if topic in self.expanded:
                    self.focus = self.children[topic][0]
                elif topic in self.children:
                    self.expanded.add(topic)
            elif action == "left":
                if topic in self.expanded:
                    self.expanded.remove(topic)
                elif "." in topic:
                    self.focus = topic.rpartition(".")[0]
            elif action == " ":
                if topic in self.children:
                    self.expanded.symmetric_difference_update({topic})
            else:
                return topics[action]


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

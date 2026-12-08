"""Configuration and data paths.

Everything has a default; the configuration file is optional. Paths follow
the XDG conventions and can be overridden with environment variables:

    MTRAIN_CONFIG   configuration file
    MTRAIN_BANK     problem bank directory
    MTRAIN_DB       personal database file
"""
from __future__ import annotations

import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


def _xdg(var: str, default: str) -> Path:
    return Path(os.environ.get(var) or Path.home() / default)


def config_path() -> Path:
    if os.environ.get("MTRAIN_CONFIG"):
        return Path(os.environ["MTRAIN_CONFIG"]).expanduser()
    return _xdg("XDG_CONFIG_HOME", ".config") / "mtrain" / "config.toml"


def data_dir() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / "mtrain"


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", ".cache") / "mtrain"


DEFAULTS: dict = {
    "paths": {"bank": "", "database": ""},
    "practice": {
        "record": False,       # `mtrain practice` records only with --record unless this is true
        "count": 10,           # default number of problems; 0 = unlimited
        "duration": "",        # default time limit, e.g. "90m"; empty = none
        "topics": [],          # default topic filter
        "include_unreviewed": False,  # include problems whose text still needs review
    },
    "render": {
        "mode": "auto",        # auto | graphical | text | raw
        "backend": "mathjax",  # mathjax | termtex
        "scale": 1.0,          # size of typeset mathematics relative to the terminal font
        "color": "auto",       # auto = the terminal's own foreground; or "#rrggbb"
        "inline": "image",     # image | text: how inline math is shown in graphical mode
        "baseline": 0.78,      # text baseline, as a fraction of the cell height from the top
        "helper": "",          # override the selected backend's helper path
    },
    "ui": {
        "editor": "",          # empty = $VISUAL, $EDITOR, then vi
        "timer": "live",       # live | static | off
        "color": True,
        "clear_between_questions": True,
        "width": 88,           # widest text column
    },
}


@dataclass
class Config:
    values: dict = field(default_factory=dict)
    path: Path | None = None
    problems: list[str] = field(default_factory=list)  # complaints about the file

    def get(self, section: str, key: str):
        return self.values[section][key]

    @property
    def bank(self) -> Path:
        env = os.environ.get("MTRAIN_BANK")
        if env:
            return Path(env).expanduser()
        configured = self.values["paths"]["bank"]
        if configured:
            return Path(configured).expanduser()
        local = Path.cwd() / "questions" / "bank"
        if local.is_dir():
            return local
        return data_dir() / "bank"

    @property
    def database(self) -> Path:
        env = os.environ.get("MTRAIN_DB")
        if env:
            return Path(env).expanduser()
        configured = self.values["paths"]["database"]
        if configured:
            return Path(configured).expanduser()
        return data_dir() / "records.sqlite"

    @property
    def editor(self) -> str:
        return (self.values["ui"]["editor"] or os.environ.get("VISUAL")
                or os.environ.get("EDITOR") or "vi")


def load(path: Path | None = None) -> Config:
    path = path or config_path()
    values = {section: dict(entries) for section, entries in DEFAULTS.items()}
    cfg = Config(values=values, path=path)
    if not path.is_file():
        return cfg
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError) as exc:
        cfg.problems.append(f"{path}: {exc}; using defaults")
        return cfg
    for section, entries in raw.items():
        if section not in values or not isinstance(entries, dict):
            cfg.problems.append(f"{path}: unknown section [{section}]")
            continue
        for key, value in entries.items():
            if key not in values[section]:
                cfg.problems.append(f"{path}: unknown setting {section}.{key}")
                continue
            expected = type(DEFAULTS[section][key])
            if expected is float and isinstance(value, int) and not isinstance(value, bool):
                value = float(value)
            if not isinstance(value, expected):
                cfg.problems.append(
                    f"{path}: {section}.{key} should be {expected.__name__}; using default")
                continue
            values[section][key] = value
    return cfg


def set_bank(path: Path, bank: Path, example: str) -> None:
    """Point paths.bank at bank in the configuration file at path, writing
    the commented example there first if there is no file yet."""
    line = f"bank = {json.dumps(str(bank), ensure_ascii=False)}"
    text = path.read_text(encoding="utf-8") if path.exists() else example
    header = re.search(r"(?m)^\[paths\][ \t]*$", text)
    if header is None:
        text = f"[paths]\n{line}\n\n" + text
    else:
        start = header.end()
        following = re.search(r"(?m)^\[", text[start:])
        end = start + following.start() if following else len(text)
        section = text[start:end]
        for pattern in (r"(?m)^[ \t]*bank[ \t]*=.*$", r"(?m)^[ \t]*#[ \t]*bank[ \t]*=.*$"):
            if re.search(pattern, section):
                section = re.sub(pattern, lambda _: line, section, count=1)
                break
        else:
            section = f"\n{line}" + section
        text = text[:start] + section + text[end:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def parse_duration(text: str | None) -> float | None:
    """'90m', '1h30m', '45' (minutes), '2h' -> seconds. Empty -> None."""
    if text is None:
        return None
    text = str(text).strip().lower()
    if not text:
        return None
    if text.isdigit():
        return int(text) * 60.0
    import re
    parts = re.fullmatch(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", text)
    if not parts or not any(parts.groups()):
        raise ValueError(f"cannot read duration {text!r} (examples: 90m, 1h30m, 45)")
    d, h, m, s = (int(g or 0) for g in parts.groups())
    return d * 86400.0 + h * 3600.0 + m * 60.0 + s


def format_duration(seconds: float | None, short: bool = False) -> str:
    if seconds is None:
        return "—"
    seconds = int(round(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if short:
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"

#!/usr/bin/env python3
"""Regenerate src/mtrain/data/termtex_commands.txt from termtex's source.

termtex draws nothing for a command it does not know, and reports no error.
mtrain therefore only hands it formulas whose commands all appear in this
list; anything else falls back to Unicode text. Run this after changing the
termtex version in mathrender/termtex/go.mod:

    cd mathrender/termtex
    go mod download
    python3 ../../scripts/extract_termtex_commands.py "$(go list -m -f '{{.Dir}}' github.com/junosuarez/termtex)"
"""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1]) / "pkg" / "tex"
commands = set()
for path in src.glob("*.go"):
    if path.name.endswith("_test.go"):
        continue
    commands |= set(re.findall(r'"\\\\([A-Za-z]+)"', path.read_text()))
out = Path(__file__).resolve().parent.parent / "src" / "mtrain" / "data" / "termtex_commands.txt"
out.write_text("\n".join(sorted(commands)) + "\n")
print(f"{len(commands)} commands -> {out}")

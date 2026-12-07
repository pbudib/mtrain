# mtrain

Mathematical training in the terminal: a bank of problems kept as plain files,
practice sessions, and honest records of how they went.

mtrain is local and offline. It has no accounts, no telemetry and no AI. It
never writes a solution for you: a problem shows the answer or solution its
source supplied, or says that none is stored.

```
$ mtrain show syn-uniform
Analysis / Real Analysis · Analysis / Sequences and Series
Synthetic test problem · proof · syn-uniform
2 hints · answer stored · solution stored · difficulty 3
───────────────────────────────────────────────────────────────────────────────
Uniform convergence

Let fₙ:[0,1] → ℝ be given by

                           fₙ(x) = (n^α x)/(1+n²x²).

Determine for which values of α the sequence converges uniformly.
───────────────────────────────────────────────────────────────────────────────
```

In iTerm2 the formulas are typeset as images in the terminal's own text colour;
everywhere else they are shown as Unicode text, as above.

## Install

Requirements: Python 3.11 or later, [uv](https://docs.astral.sh/uv/), and Go
(only to build the typesetting helper; without it mtrain works in text mode).

```bash
make install
```

This builds `mtrain-math` into `~/.local/bin` and installs the `mtrain` command
with `uv tool install --editable .`, so the command runs the code in this
checkout. Make sure `~/.local/bin` is on your `PATH`. The two halves can be
installed separately with `make app` and `make helper`.

Then check the terminal:

```bash
mtrain doctor
```

`doctor` reports the detected terminal, the render mode, and prints a sheet of
test formulas. If they are too large or small, set `render.scale`; if they sit
above or below the line of text, adjust `render.baseline`.

This repository holds the program, not a problem bank. mtrain reads
`./questions/bank` when the current directory has one, and
`~/.local/share/mtrain/bank` otherwise. To use a bank from anywhere, name it in
the configuration:

```bash
mkdir -p ~/.config/mtrain && cp config.example.toml ~/.config/mtrain/config.toml
```

and set `bank = "/path/to/a/bank"` under `[paths]`. To try mtrain without a
bank of your own, point it at the small invented collection the tests use:

```bash
MTRAIN_BANK=tests/bank mtrain
```

## Starting

```bash
mtrain
```

opens the menu. Everything in it is also a command:

| Command | What it does |
|---|---|
| `mtrain random` | Random problems, one at a time. Nothing is recorded. |
| `mtrain practice` | A practice session; not recorded unless you say so. |
| `mtrain practice --record` | A recorded session: outcomes, times, hints used. |
| `mtrain review` | Problems that deserve another attempt. |
| `mtrain exam <name>` | A whole examination in its original order. |
| `mtrain resume` | Continue a recorded session that was interrupted. |
| `mtrain list`, `search`, `show` | Browse the bank. Looking is not an attempt. |
| `mtrain topics`, `sources`, `exams` | What the bank contains. |
| `mtrain stats`, `history` | What the records say. |

Selections combine freely and apply to every command that draws problems:

```bash
mtrain practice -t analysis.real -n 5 --record
mtrain practice -t algebra -s <source> --year 2016 -d 45m --record
mtrain random --type proof --level phd
mtrain search "spectral theorem"
mtrain show <id> --solution
mtrain review --incorrect --uncertain -t algebra.linear
mtrain exam <name> --duration 4h
mtrain stats --last 30d -t analysis
```

`-t` takes a topic id and includes its subtopics; `-s` matches an institution,
examination or category. `mtrain topics` and `mtrain sources` list both.

### In a session

| Key | |
|---|---|
| `a` | assess: an objective answer is checked against the key; otherwise you record your own verdict |
| `h` `r` `s` | next hint · answer · full solution (all hidden until asked for) |
| `b` `w` | bookmark · write a note |
| `o` | open the original source (PDF or URL) |
| `i` | details of the problem and the times so far |
| `k` `n` | skip · next |
| `p` | pause the clock |
| `q` | end the session |

A verdict is one of *correct*, *partial*, *incorrect*, *uncertain*; a problem
can also be *skipped* or *abandoned*. mtrain checks multiple-choice,
multiple-select and short answers when the problem stores a key; everything
else is self-assessed, and the record says which. Opening a hint, the answer or
the solution before assessing is recorded with the attempt. Time spent after
the solution is opened is counted as reading, not solving.

In an examination, answers, hints and solutions stay hidden until you submit;
`v` and `g` move between questions.

A recorded session survives Ctrl+C, a closed window or a crash: every change
is written as it happens, and `mtrain resume` picks it up.

### Review

`mtrain review` draws on the most recent attempt at each problem: incorrect,
partial, uncertain, skipped or abandoned, solved with help, or solution opened
early. `--bookmarked` and `--solved` add those. `mtrain review --list` shows
the queue and the reason for each entry. Nothing is scheduled or weighted;
mtrain does not pretend to know when you should see a problem again.

A wrong verdict can be corrected afterwards, and the correction is kept
alongside the original:

```bash
mtrain history --session 12
mtrain reassess 87 partial --reason "sign error in the last step"
```

## The problem bank

One Markdown file per problem, with YAML front matter. The format is described
in [docs/problem-format.md](docs/problem-format.md).

```bash
mtrain add -t analysis.real --type proof    # write a new problem in your editor
mtrain edit <id>                            # edit one, then validate it
mtrain validate                             # check every file
mtrain import path/to/problems              # bring in Markdown files, idempotently
```

Identifiers are stable: records refer to problems by id, so files can be moved
and renamed freely.

Importing, including from scanned or PDF source material that has to be
transcribed first, is described in [docs/importing.md](docs/importing.md).

## Rendering

`render.mode` is one of:

- `auto` (default): graphical in a terminal with inline images and the helper
  installed, text otherwise;
- `graphical`: formulas typeset by [termtex](https://github.com/junosuarez/termtex)
  as images, transparent, in the terminal's text colour, sized to whole cells;
- `text`: formulas as Unicode;
- `raw`: the LaTeX source.

A formula that termtex cannot set falls back to text, and one that is damaged
is shown as raw LaTeX: a rendering failure never hides a problem. Output
scrolls like any other program; images are generated in memory for the session
and nothing is cached on disk. Inside tmux or screen, `auto` uses text.

What has been checked:

- iTerm2 on macOS: an inline-image test sheet was confirmed to display
  correctly, and every formula of a 260-problem bank (about 3,900) produces an
  image through the helper. Formula size and baseline against the surrounding
  text in a real window were not inspected; `mtrain doctor` and
  `render.scale` / `render.baseline` are for that.
- kitty's graphics protocol is implemented but untested.
- Text mode is covered by the test suite.

## Configuration and data

| | Default | Override |
|---|---|---|
| Configuration | `~/.config/mtrain/config.toml` | `MTRAIN_CONFIG` |
| Problem bank | `./questions/bank`, else `~/.local/share/mtrain/bank` | `[paths] bank`, `MTRAIN_BANK` |
| Records | `~/.local/share/mtrain/records.sqlite` | `[paths] database`, `MTRAIN_DB` |
| Cache (an index of the bank) | `~/.cache/mtrain` | `XDG_CACHE_HOME` |

`XDG_CONFIG_HOME` and `XDG_DATA_HOME` are honoured. Every setting is optional;
[config.example.toml](config.example.toml) lists them with their defaults, and
`mtrain config` shows what is in effect.

The records are one SQLite file: sessions, attempts, corrections to verdicts,
bookmarks, notes, and which problems you have looked at. Problems are not
stored in it.

```bash
mtrain backup                      # → ~/.local/share/mtrain/backups/records-<date>.sqlite
mtrain backup ~/Documents/mtrain.sqlite
mtrain export --format json -o records.json
mtrain export --format csv -o attempts.csv
```

To restore, quit mtrain and copy a backup over the database file.

## Development

```bash
make test
```

runs the suite (93 tests) against a synthetic bank in `tests/bank`; no test
touches your records or configuration.

```
src/mtrain/      the application (argparse, sqlite3, tomllib; one dependency, PyYAML)
mathrender/      mtrain-math, the Go helper around termtex
tests/           tests and the synthetic bank
docs/            the problem format; importing and transcription
```

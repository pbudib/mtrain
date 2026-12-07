# mtrain

Practice math problems in the terminal from a bank of Markdown files. mtrain
works offline. Hints, answers and solutions come from the problem files.
Record a session to track what you solved, how long it took and where you
needed help.

## Install and try it

With Python 3.11+, Make and [uv](https://docs.astral.sh/uv/) installed, run
these commands from the checkout.

```sh
make app
MTRAIN_BANK=sample/bank mtrain
```

This opens the menu with 100 sample problems, 25 each in calculus, linear
algebra, analysis and abstract algebra. The sample exam draws eight questions
from across those subjects. To try individual commands against the same bank,
set its path for your shell session.

```sh
export MTRAIN_BANK="$PWD/sample/bank"
mtrain show calc-integral-arctan
mtrain practice -t calculus -n 3 --record
mtrain exam sample --no-record
```

Run `unset MTRAIN_BANK` when you finish with the sample. The install is
editable, so keep the checkout. If your shell can't find `mtrain`, add the
directory printed by `uv tool dir --bin` to your `PATH`.

Formulas display as Unicode text. For typeset formulas in iTerm2, kitty,
Ghostty or WezTerm, build the optional helper with `make helper` (Go 1.26.5+
toolchain). Use `make install` to build the helper and install the app together.
Run `mtrain doctor` in your terminal to preview formulas and check the render mode.
Adjust `render.scale` or `render.baseline` if the size or alignment is off.

## Use your own problem bank

mtrain looks for `./questions/bank`, then `~/.local/share/mtrain/bank`. To use
the same bank from any directory, give its path when creating your config.

```sh
mtrain config --init --bank /path/to/bank
```

If you already have a config, run `mtrain config --edit` and set `bank` under
`[paths]`. Use `MTRAIN_BANK` for a one-off override.

Each problem is a Markdown file with YAML front matter. Keep its ID when you
move or rename the file so its history stays attached.

```sh
mtrain add -t analysis.real --type proof
mtrain list -t analysis.real           # Find the ID to use with mtrain edit
mtrain import path/to/problems        # Import into the active bank
mtrain validate
```

See the [problem format](docs/problem-format.md) for a file example and the
[import guide](docs/importing.md) for bulk imports and PDF transcription.

## Practice and review

Run `mtrain` for the menu. Each session type also has a command.

```sh
mtrain random                          # One problem at a time, unrecorded
mtrain practice -t analysis -n 5 --record
mtrain exams                           # List exam keys for mtrain exam KEY
mtrain resume                          # Continue an interrupted recorded session
```

Practice is unrecorded by default. Unrecorded sessions still remember which
problems you've seen for `--unseen`. Review and exams keep attempt records
unless you pass `--no-record`. Use `mtrain topics` and `mtrain sources`
to find filters. A topic includes its subtopics. To browse individual problems,
use `mtrain list`, `mtrain search "uniform convergence"` or `mtrain show <id>`.

During practice, press `a` to check your answer against the key or grade your
own work. Press `h` for a hint, `r` for the answer, `s` for the solution and
`?` for all controls. Opening the solution switches the timer from solving to
reading. In an exam, hints and solutions stay hidden until you submit with `q`.

`mtrain review --list` shows which problems are worth another attempt and why,
based on your latest result and any help you used. Run `mtrain review` to work
through them. Use the attempt ID from your session history to correct a grade.

```sh
mtrain stats --last 30d
mtrain history --session 12            # Lists attempt IDs
mtrain reassess 87 partial --reason "sign error in the last step"
```

## Settings and records

Run `mtrain config` to see the active settings and paths. The default config
is `~/.config/mtrain/config.toml`. See the [example config](src/mtrain/data/config.example.toml)
for rendering, timer and practice settings.

Session records, bookmarks and notes are stored in
`~/.local/share/mtrain/records.sqlite`. Use `MTRAIN_DB` for a different database
or `MTRAIN_CONFIG` for a different config file.

```sh
mtrain backup ~/Documents/mtrain.sqlite
mtrain export --format json -o records.json
mtrain export --format csv -o attempts.csv
```

To restore a backup, quit mtrain and copy it over the active database. Back up
your Markdown bank separately.

## Development

`make test` uses temporary copies of the synthetic bank and a fresh records
database. It also validates all 100 sample problems and checks their answer
keys. The graphical rendering tests build the Go helper and skip if the
toolchain or its dependencies are unavailable.

## License

mtrain and its Go helper are licensed under the [Apache License 2.0](LICENSE).

Imported questions, PDFs and independently written problem banks keep their
own terms. PyYAML uses the [MIT license](https://pyyaml.org/wiki/PyYAML).
See [NOTICE](NOTICE) for the termtex and MathJax credits.

# mtrain

Practice math problems in the terminal from a bank of Markdown files. mtrain
works offline. Hints, answers and solutions come from the problem files.
Record a session to track what you solved, how long it took and where you
needed help.

## Install and try it

Install Python 3.11+ and [uv](https://docs.astral.sh/uv/), then run these commands
from the checkout.

```sh
make app
MTRAIN_BANK=sample/bank mtrain
```

This opens the menu with the sample bank: 100 problems, 25 each in calculus,
linear algebra, analysis and abstract algebra, from routine exercises to
classic theorems, and a short sample exam. The install is editable, so keep the
checkout. If your shell can't find `mtrain`, check that `~/.local/bin` is on
your `PATH`.

Formulas display as Unicode text. For typeset formulas in iTerm2, install Go
and run `make helper`, or use `make install` to build the helper and install the
app together. Run `mtrain doctor` to preview formulas and check the render mode.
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
mtrain edit <id>
mtrain import path/to/problems
mtrain validate
```

See the [problem format](docs/problem-format.md) for a file example and the
[import guide](docs/importing.md) for bulk imports and PDF transcription.

## Practice and review

Run `mtrain` for the menu. Each session type also has a command.

```sh
mtrain random                          # One problem at a time, unrecorded
mtrain practice -t analysis -n 5 --record
mtrain exam <name> --duration 4h       # Use mtrain exams to list names
mtrain resume                          # Continue an interrupted recorded session
```

Practice is unrecorded by default. Use `mtrain topics` and `mtrain sources`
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

`make test` runs the suite against the synthetic fixtures in `tests/bank`, and
checks that every problem in `sample/bank` validates and that its answer keys
accept their own answers.

## License

mtrain and its Go helper are licensed under the [Apache License 2.0](LICENSE).

Imported questions, PDFs and independently written problem banks keep their
own terms. PyYAML uses the [MIT license](https://pyyaml.org/wiki/PyYAML).
See [NOTICE](NOTICE) for the termtex and MathJax credits.

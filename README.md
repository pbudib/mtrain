# mtrain

Practice math problems in the terminal from a bank of Markdown files. mtrain
works offline. Hints, answers and solutions come from the problem files.
Record a session to track what you solved, how long it took and where you
needed help.

## Install and try it

On macOS or Linux, you'll need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).
Clone the repository and install the `mtrain` command. uv downloads Python 3.12
if needed.

```sh
git clone https://github.com/pbudib/mtrain.git
cd mtrain
uv tool install --python 3.12 .
```

Then run `mtrain`. The first time, it offers a sample bank of 100 problems in
calculus, linear algebra, analysis and algebra: press **s** to use it. The menu
should then show **100 problems ready**. Press **3** to try a random problem or
**1** to start a practice session, and **?** to see what each entry does.

If your shell can't find `mtrain` after installation, run `uv tool update-shell`
and open a new terminal.

## Practice and review

In the menu, choose **Practice** to start solving. Press `h` for a hint,
`a` to check your answer or grade your work, `n` for the next problem and `v`
for the previous one. Press `?` for all controls. You can also start a session from the command line.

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
choose **Browse problem bank** in the menu: pick a topic, an examination or a
search result by number to open it, then move through the list with `n` and `v`.
From the command line, use `mtrain list`, `mtrain search "uniform convergence"`
or `mtrain show <id>`.

Moving between questions starts a fresh terminal screen. Scroll up to revisit
earlier work, or press Ctrl+L to bring the current question back to the top.
For continuous output, set `clear_between_questions = false` under `[ui]`.

Press `r` for the answer or `s` for the solution during practice.
Opening the solution switches the timer from solving to
reading. In an exam, hints and solutions stay hidden until you submit with `q`.

`mtrain review --list` shows which problems are worth another attempt and why,
based on your latest result and any help you used. Run `mtrain review` to work
through them. Use the attempt ID from your session history to correct a grade.

```sh
mtrain stats --last 30d
mtrain history --session 12            # Lists attempt IDs
mtrain reassess 87 partial --reason "sign error in the last step"
```

## Use your own problem bank

If you already have a folder of problems, press **f** on the first-run screen
instead of **s** and give its path.

To switch from the sample to your own collection later, run `mtrain config --edit`.
Under `[paths]`, change `bank` to the full path of the folder containing your
problems. Save the file, then run `mtrain config` to check the path and problem
count. You can also use `MTRAIN_BANK` to choose a bank for a single command.

To write a problem, run `mtrain add`. It opens a Markdown template in your
editor. Keep the problem's ID when you move or rename its file so its history
stays attached.

For a whole problem set, you can give an AI assistant the original and the
[problem format](docs/problem-format.md) and ask for one Markdown file per
exercise.

```sh
mtrain import path/to/problems
mtrain validate
```

For figures, repeat imports and the PDF transcription example, see the
[import guide](docs/importing.md).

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

Formulas display as Unicode text. For typeset formulas in iTerm2, kitty,
Ghostty or WezTerm, open a terminal in the mtrain folder and build the optional helper with
`make helper` (requires Make and a Go 1.26.5+ toolchain).
Run `mtrain doctor` in your terminal to preview formulas and check the render mode.
Adjust `render.scale` or `render.baseline` if the size or alignment is off.

## Development

From a checkout, `make app` installs an editable copy for development.
`make test` uses temporary copies of the synthetic bank and a fresh records
database. It also validates all 100 sample problems (bundled with the package
in `src/mtrain/data/sample-bank`) and checks their answer
keys. The graphical rendering tests build the Go helper and skip if the
toolchain or its dependencies are unavailable.

## License

mtrain and its Go helper are licensed under the [Apache License 2.0](LICENSE).

Imported questions, PDFs and independently written problem banks keep their
own terms. PyYAML uses the [MIT license](https://pyyaml.org/wiki/PyYAML).
See [NOTICE](NOTICE) for the termtex and MathJax credits.

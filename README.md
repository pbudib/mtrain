# mtrain

Practice math problems in the terminal from a bank of Markdown files. mtrain
works offline. Hints, answers and solutions come from the problem files.
Record a session to track what you solved, how long it took and where you
needed help.

This checkout is the **`latex-renderer`** version. See the installation choices below.

## Choose an installation

There are two versions, on separate branches. Both provide the same practice
commands and use the same problem-bank format, configuration and session records.
The difference is how graphical formulas are typeset.

| Branch | Graphical renderer | Requirements for graphical math |
| --- | --- | --- |
| [`main`](https://github.com/pbudib/mtrain/tree/main) | termtex, linked into the helper | Make and Go 1.26.5+ to build; no TeX installation |
| [`latex-renderer`](https://github.com/pbudib/mtrain/tree/latex-renderer) | System LaTeX + dvipng; no termtex dependency | Make and Go 1.22+ to build, plus TeX Live/MacTeX with latex and dvipng |

The termtex version has lower rendering overhead. The LaTeX version supports
LaTeX with `amsmath` and `amssymb`, including custom macros; uncached formulas
require a LaTeX compilation. Both cache rendered formulas during a session and
fall back to Unicode text when a formula cannot be rendered graphically.

On macOS or Linux, install Git and
[uv](https://docs.astral.sh/uv/getting-started/installation/), then choose one
of the commands below. uv downloads Python 3.12 if needed. Both versions work
in text mode without Go or TeX; the graphical helper is optional.

### Option 1: termtex

```sh
git clone --branch main https://github.com/pbudib/mtrain.git
cd mtrain
uv tool install --python 3.12 .
```

### Option 2: LaTeX

```sh
git clone --branch latex-renderer https://github.com/pbudib/mtrain.git
cd mtrain
uv tool install --python 3.12 .
```

These are alternative installations of the same `mtrain` command. If you
already have one installed, use the switching instructions below.

### Typeset math (optional)

Graphical math works in iTerm2, kitty, Ghostty and WezTerm. Install the build
requirements listed for your chosen branch above.

For **`latex-renderer`**, also install a TeX Live or MacTeX distribution providing
`latex` and `dvipng`, with the `amsmath`, `amssymb`, `fontenc` and `preview`
LaTeX packages. On Debian/Ubuntu:

```sh
sudo apt install dvipng texlive-latex-extra texlive-fonts-recommended
```

On macOS, [MacTeX](https://tug.org/mactex/) includes these components; make sure
`/Library/TeX/texbin` is on your PATH. The LaTeX helper has no third-party Go
dependencies and works offline once TeX is installed.

For **either branch**, build its helper from the checkout:

```sh
make helper
mtrain doctor
```

The default helper location is `~/.local/bin/mtrain-math`. On `latex-renderer`,
installation also checks the complete LaTeX-to-image pipeline. `mtrain doctor`
previews formulas and reports the render mode. Adjust `render.scale` or
`render.baseline` if size or alignment is off.

### Switch an existing installation

From your existing checkout, choose the branch and install both matching parts:

```sh
git fetch origin
git switch latex-renderer              # Or: git switch main
uv tool install --force --python 3.12 .
make helper
mtrain doctor
```

Install the selected branch's graphical requirements first. If you only use
text mode, skip `make helper` and set `mode = "text"` under `[render]` in your
configuration. Switching branches alone does not replace an installed app or
helper. If you configured `render.helper` explicitly, update that binary or
point the setting at the newly built helper.

Both versions use the same configuration and records paths; switching does
not require moving your bank or migrating your practice history.

## Try it

Run `mtrain`. The first time, it offers a sample bank of 100 problems in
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

## Development

From a checkout, `make app` installs an editable copy for development.
`make test` uses temporary copies of the synthetic bank and a fresh records
database. It also validates all 100 sample problems (bundled with the package
in `src/mtrain/data/sample-bank`) and checks their answer
keys. The graphical rendering tests build the Go helper, render every distinct
formula in the sample bank, and skip if Go, `latex` or `dvipng` is unavailable.
With those tools present, a build failure or missing LaTeX package fails the tests.

## License

mtrain and its Go helper are licensed under the [Apache License 2.0](LICENSE).

Imported questions, PDFs and independently written problem banks keep their
own terms. PyYAML uses the [MIT license](https://pyyaml.org/wiki/PyYAML).
LaTeX and dvipng are external programs with their own licenses; see [NOTICE](NOTICE).

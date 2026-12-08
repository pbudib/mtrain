# The problem format

A problem is one UTF-8 Markdown file with YAML front matter. The bank is a
directory of `*.md` files. mtrain scans subdirectories and skips READMEs and
paths beginning with a dot or underscore inside the bank. Run `mtrain add`
to open a template in your editor and `mtrain validate` to check the bank.

```markdown
---
id: sequences-cesaro-01
title: Cesàro means
topics: [analysis.sequences-series]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: textbook
  reference: "Lecture notes, chapter 3, exercise 7"
---

## Problem

Let $(x_n)$ be a real sequence with $x_n \to a$. Show that
$$\frac{x_1 + \cdots + x_n}{n} \to a.$$

## Hints

1. Reduce to the case $a = 0$.
2. Split the sum at an index beyond which $|x_k| < \varepsilon$.

## Solution

Assume $a = 0$ and fix $\varepsilon > 0$ …
```

## Front matter

| Field | Meaning |
|---|---|
| `id` | Required and unique. Start with a lower-case letter or digit. The rest may also contain `.`, `_` and `-`. Keep this ID when moving or editing the file so its history stays attached. |
| `title` | Optional. |
| `topics` | A list of dotted topic ids, most specific first, e.g. `analysis.real`. Empty means unclassified. |
| `type` | `proof`, `computation`, `written`, `short-answer`, `multiple-choice`, `multiple-select`, `counterexample`. |
| `difficulty` | An integer from 1 to 5, or `null`. Never guessed by mtrain. |
| `language` | e.g. `en`, `pt`. |
| `status` | `ok` (drawn for practice), `needs-review` (kept and browsable, left out of practice unless `--all`), `draft`. |
| `flags` | Free-form markers such as `source-note`, shown in the problem details. |
| `source` | Where the problem comes from; see below. |
| `other_sources` | Further sources of the same problem, in the same shape. Filled when an import finds a duplicate. |
| `answer` | Machine-checkable key; see below. |

Unknown fields are kept when a file is rewritten.

### `source`

All optional: `category` (`entrance-exam`, `qualifying-exam`, `textbook`,
`olympiad`, `paper`, `classic`, `original`, `research`, `other`),
`institution`, `examination`, `level`, `year`, `term`, `section`, `question`,
`url`, `file` (a path relative to the bank root, e.g. the original PDF),
`pages`, `reference`, `note`.

Problems that share `institution`, `examination`, `year` and `term` form an
examination for `mtrain exam`, ordered by `section` and `question`.

### `answer`

```yaml
answer:
  choices: [B]          # multiple-choice: exactly one label
  # choices: [a, c]     # multiple-select: every correct label
  # choices: []         # multiple-select: none is correct (type "none" to answer)
  # accepted: ["1/2", "0.5"]   # short-answer
  status: official      # optional: where the key comes from
  note: "Key read from the printed solution."
```

A multiple-choice or multiple-select problem with `choices` and a
`## Choices` section is checked automatically. A short answer is compared with
`accepted` after trimming; two plain numbers are compared by value. If mtrain
cannot tell whether a short answer is right it says so and leaves the verdict
to you. Everything else is self-assessed.

Leave `answer` out when the source gives no key. Do not fill it from memory.

## Sections

Second-level headings, all optional except the statement:

| Heading | Contents |
|---|---|
| `## Problem` | The statement. (`## Statement` is accepted.) |
| `## Choices` | One item per choice: `- (A) text`. Labels are one to three letters or digits, as the source prints them. Continuation lines belong to the item above. |
| `## Hints` | A numbered list; each item is one hint, revealed one at a time. Unnumbered text is a single hint. |
| `## Answer` | The final answer in words or formulas, shown with `r`. |
| `## Solution` | The full solution, shown with `s`. |
| `## References` | Citations. |
| `## Notes` | Remarks about the problem or its source. |

Other headings are preserved but not shown in sessions. Hints, answer and
solution are never displayed until asked for.

## Mathematics

Inline `$…$`, display `$$…$$`, in LaTeX. A literal dollar sign is `\$`.
Use display math for a formula that deserves its own line in every render mode.
In graphical mode, mtrain also gives an inline formula its own line when
fitting it into one terminal row would make it too small to read.

The validator reports unbalanced delimiters, braces and `\left`/`\right`, and
`\begin`/`\end` mismatches: as errors for a problem marked `ok`, as warnings
otherwise. On the [`latex-renderer` branch](https://github.com/pbudib/mtrain/tree/latex-renderer),
graphical math uses LaTeX with `amsmath` and `amssymb`, including
matrices, cases and aligned equations. A formula LaTeX cannot compile (for
example, an undefined command or an unavailable package) is shown as Unicode
text instead of an image. No command allowlist is imposed. `mtrain show <id>`
is the quick way to look at the result. The
[`main` branch](https://github.com/pbudib/mtrain/tree/main) uses termtex and its
supported-command list instead. Installation and switching instructions are
in the [README](../README.md#choose-an-installation).

## Figures

```markdown
![Five discs in the complex plane](figures/gershgorin.png)
```

Put the image on a line of its own. mtrain looks for the path under the bank
root first, then beside the problem file. Graphical mode displays PNGs inline.
Text mode and other image formats show the caption and path. Run
`mtrain validate` after moving a problem or a figure to check the reference.

## Topics

`mtrain topics --empty` lists the known topic ids. A bank can define its own
hierarchy in a `topics.yaml` at its root, replacing the built-in one
(`src/mtrain/data/topics.yaml` shows the shape). A topic id that is not listed
is a warning, not an error, and still works as a filter.

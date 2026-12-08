# Importing and transcription

If you have a folder of Markdown exercises, check that each file follows the
[problem format](problem-format.md). Run `mtrain config` to see which bank
will receive them.

Import only from sources you trust. If you downloaded a bank, review its
Markdown, figures, source attachments, and symbolic links before opening or
importing it. `mtrain validate` checks the problem format and figure paths.
It does not perform a security review of the bank.

## Markdown files

```bash
mtrain import path/to/file-or-directory
```

For a directory, the importer looks for `*.md` recursively. It skips READMEs
and names beginning with a dot or underscore. It validates each problem and
writes new ones under `<bank>/imported/`, preserving subdirectories. Copy
referenced figures separately and run `mtrain validate` to check their paths.

The bank's `.import-state.json` tracks what the importer last wrote. Keep it
with the bank when making a backup.

- **Identity.** An explicit `id` lets you move either file and keep importing
  updates. For a new file without an ID, mtrain assigns one and remembers the
  source path. Copy the assigned ID into the source front matter before moving
  that file, or before updating an ID-less source imported by an older version.
- **Local edits.** Reimporting a changed source updates its bank copy if the
  copy still matches the last import. If you edited the copy, the report lists
  it under “Kept as edited locally.” Use `--force` to replace those edits
  with the source version.
- **Duplicates.** When a new ID has the same statement and choices as an
  existing problem, the importer can append its source to `other_sources`.
  Comparison ignores differences in whitespace and preserves capitalization,
  which matters for mathematical symbols.
- **Filename collisions.** If a new problem would occupy another problem's
  file, the import reports the conflict. Give the incoming Markdown file a
  different name or place it in a subdirectory of the directory you import.

Every run rewrites `<bank>/_import-report.md` with what happened and what the
bank now holds.

## Example workflow for rebuilding an exam bank from PDFs

One exam collection keeps its PDFs, transcriptions and conversion scripts
together in a separate `questions/` repository. Its scripts produce a JSONL
file with one record per question, which `mtrain import` can read. The layout
and rebuild commands below are specific to that collection.

```
questions/
  sources/          the original PDFs, exactly as downloaded
  manifest.json     where each came from, with SHA-256 hashes
  raw/              page-by-page text extracted from the PDFs
  curated/          overrides: checked answers and transcriptions (JSON)
  transcriptions/   statements typed from the PDFs, one text file per examination
  build_bank.py     raw + curated → questions.jsonl, questions.md, summary.json
  tools/            PDF text extraction; transcriptions → curated overrides
  questions.jsonl   the acquisition-stage bank, one record per question
  import-map.json   how the records' source and level codes are written out
  bank/             the mtrain problem bank made from it
```

Keep the PDFs, manifest, transcriptions, hand-written overrides and import
map. From the directory containing `questions/`, rebuild the derived files
and import them into the collection's bank.

```bash
python3 questions/tools/transcriptions_to_curated.py   # transcriptions/*.txt → curated/transcribed-*.json
python3 questions/build_bank.py                        # → questions.jsonl
MTRAIN_BANK=questions/bank mtrain import questions/questions.jsonl
MTRAIN_BANK=questions/bank mtrain validate
```

The records name their source and level by short codes. An optional
`import-map.json` beside the JSONL says how to write those out, so that no
particular collection is built into mtrain:

```json
{
  "sources": {
    "board": {"category": "entrance-exam", "institution": "Examining Board"},
    "dept":  {"category": "qualifying-exam", "institution": "Department",
              "examination": "Qualifying Exam", "level": "graduate",
              "folder": "dept/qual-{year}-{session}"}
  },
  "levels": {
    "entry": {"examination": "Entrance", "level": "masters"}
  }
}
```

A source may fix its `examination` and `level`; otherwise they come from the
record's level code through `levels`. `folder` is where the problem files go
inside the bank, and may use `{source}`, `{level}`, `{year}` and `{session}`;
the default is `{source}/{level}-{year}`. A code the map does not list is used
as it stands.

The importer maps each record to a problem file and preserves institution,
examination, level, year, section, question number, language, statement,
choices, the official answer, the printed solution, the source URL, the PDF and
its pages. It invents nothing: a field the source does not supply stays empty.
A record whose text is still the raw PDF extraction becomes a `needs-review`
problem with the extracted text kept verbatim, so nothing is lost and nothing
damaged is offered for practice.

### Why transcription

Text extracted from a mathematical PDF is not LaTeX: fractions, exponents,
integrals and matrices come out scrambled, and two-column pages interleave. So
statements are typed from the PDF pages into `questions/transcriptions/`.

A transcription file is plain text:

```
# comments before the first record

=== some-exam-2020-main-q03
topics: algebra.linear
answer: a
answer_method: printed_key
--- statement
Let $T \colon V \to V$ be linear with $T^2 = T + I$. Then
--- choices
(a) $T$ is invertible and $T^{-1} = T - I$.
(b) $T$ need not be invertible.
--- answer
--- solution
```

A record starts with `===` and the id the question has in `questions.jsonl`.
The header lines are `topics:` and, optionally, `answer:`, `answer_method:`
(how the key was read), `type:` (overrides the problem type, e.g. `proof`),
`select: many` (several choices may be correct) and `note:` (a remark about the
source). The `--- answer` and `--- solution` parts may be empty or left out.

`answer:` takes a choice label; for a select-all-that-apply question, several
(`a, c`) or `none`. The converter refuses a key that is not among the choice
labels. When `answer:` is omitted, the key already extracted from the PDF, if
any, is kept.

The rules for a transcription:

- **As printed.** Wording, notation and choice labels follow the source,
  including its slips; a slip that matters is described in a `note:`.
- **Keys only from the source.** A key is recorded only where the PDF prints or
  marks it. Examinations published without a key have none. An "official"
  answer means what the printed key says, not an independent check of the
  mathematics.
- **Solutions only from the source.** Printed solutions are transcribed;
  nothing is written to fill a gap.
- **Topics are editorial.** They are assigned while transcribing and may be
  wrong; correct them in the transcription file and regenerate.
- **Not yet proofread.** Each transcribed problem carries the note "Statement
  transcribed from the source PDF; not yet proofread by a person against the
  original." Remove the note from a problem once you have checked it against
  the PDF (`o` in a session opens it).

To correct a transcribed problem, edit the transcription file and rerun the
four commands above; the importer updates the bank file. Editing the bank file
directly also works, and later imports will then leave that file alone.

### Adding an examination

1. Put the PDF in `questions/sources/` and its provenance in `manifest.json`.
2. Extract its text into `questions/raw/` (`questions/tools/extract_pdf.swift`,
   macOS) and teach `build_bank.py` the paper's numbering if it is a new family
   of examination.
3. Type the statements into `questions/transcriptions/<id>.txt`.
4. Regenerate as above and read the import report.

Figures are cropped from the PDF into `questions/bank/figures/` as PNG and
referenced from the statement.

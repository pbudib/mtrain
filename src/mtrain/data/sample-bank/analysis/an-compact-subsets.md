---
id: an-compact-subsets
topics: [analysis.real, topology.metric-spaces]
type: multiple-select
difficulty: 2
language: en
status: ok
source:
  category: original
  institution: mtrain
  examination: Sample Examination
  year: 2026
  question: 6
  reference: mtrain sample bank
answer:
  choices: []
  note: "None of the sets is compact: answer “none”."
---

## Problem

Which of the following subsets of $\mathbb{R}$ (with its usual metric) are
compact? Select all that apply; it may be that none is.

## Choices

- (a) $(0, 1]$
- (b) $\mathbb{Q} \cap [0, 1]$
- (c) $[0, \infty)$
- (d) $\{1/n : n = 1, 2, 3, \dots\}$

## Hints

By the Heine–Borel theorem, a subset of $\mathbb{R}$ is compact if and only if
it is closed and bounded.

## Answer

None of them.

## Solution

- (a) Not closed: $1/n \to 0 \notin (0,1]$.
- (b) Not closed: rationals in $[0,1]$ converge to $1/\sqrt2 \notin \mathbb{Q}$.
- (c) Not bounded.
- (d) Not closed: $1/n \to 0$, which is not in the set. (Adding $0$ would make
  it compact.)

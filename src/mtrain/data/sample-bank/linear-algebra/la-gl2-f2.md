---
id: la-gl2-f2
topics: [algebra.linear, algebra.groups]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["6"]
---

## Problem

How many invertible $2 \times 2$ matrices are there with entries in the
field $\mathbb{F}_2 = \{0, 1\}$?

## Hints

Count the choices for the first column, then for a second column independent
of it.

## Answer

$6$

## Solution

A matrix is invertible exactly when its columns are linearly independent. The
first column can be any of the $2^2 - 1 = 3$ nonzero vectors; the second can be
any vector outside the span of the first, which has $2$ elements, giving
$4 - 2 = 2$ choices. So there are $3 \cdot 2 = 6$ invertible matrices.

## Notes

This group $GL_2(\mathbb{F}_2)$ permutes the three nonzero vectors of
$\mathbb{F}_2^2$, and is isomorphic to $S_3$.

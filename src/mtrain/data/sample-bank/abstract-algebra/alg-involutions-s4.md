---
id: alg-involutions-s4
topics: [algebra.groups]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["9"]
---

## Problem

How many elements of order $2$ are there in the symmetric group $S_4$?

## Hints

An element of order $2$ is a product of disjoint transpositions.

## Answer

$9$

## Solution

A permutation has order $2$ exactly when its cycle type consists of
$2$-cycles and fixed points. In $S_4$ these are the $\binom42 = 6$
transpositions and the $3$ products of two disjoint transpositions
$(1\,2)(3\,4)$, $(1\,3)(2\,4)$, $(1\,4)(2\,3)$: $9$ in all.

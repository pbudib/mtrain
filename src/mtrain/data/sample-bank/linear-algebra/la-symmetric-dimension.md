---
id: la-symmetric-dimension
topics: [algebra.linear]
type: multiple-choice
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [B]
---

## Problem

What is the dimension of the vector space of real symmetric $3 \times 3$
matrices?

## Choices

- (A) $3$
- (B) $6$
- (C) $9$
- (D) $5$

## Hints

A symmetric matrix is determined by its entries on and above the diagonal.

## Answer

(B)

## Solution

A symmetric matrix is determined freely by its $3$ diagonal entries and the
$3$ entries above the diagonal. The matrices $E_{ii}$ and
$E_{ij} + E_{ji}$ ($i < j$) form a basis, so the dimension is $6$; in general
it is $\frac{n(n+1)}{2}$.

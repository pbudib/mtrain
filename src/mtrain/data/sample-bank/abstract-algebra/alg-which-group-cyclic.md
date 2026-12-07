---
id: alg-which-group-cyclic
topics: [algebra.groups]
type: multiple-choice
difficulty: 1
language: en
status: ok
source:
  category: original
  institution: mtrain
  examination: Sample Examination
  year: 2026
  question: 7
  reference: mtrain sample bank
answer:
  choices: [B]
---

## Problem

Which of the following groups is cyclic?

## Choices

- (A) $\mathbb{Z}_2 \times \mathbb{Z}_2$
- (B) $\mathbb{Z}_2 \times \mathbb{Z}_3$
- (C) the symmetric group $S_3$
- (D) the quaternion group $Q_8$

## Hints

A cyclic group is abelian, and a cyclic group of order $n$ has an element of
order $n$.

## Answer

(B)

## Solution

In $\mathbb{Z}_2 \times \mathbb{Z}_3$ the element $(1, 1)$ has order
$\operatorname{lcm}(2,3) = 6$, so it generates the group. In
$\mathbb{Z}_2\times\mathbb{Z}_2$ every element has order at most $2 < 4$.
$S_3$ and $Q_8$ are not abelian, so they are not cyclic.

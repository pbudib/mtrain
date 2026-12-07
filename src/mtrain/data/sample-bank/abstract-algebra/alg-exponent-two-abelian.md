---
id: alg-exponent-two-abelian
topics: [algebra.groups]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $G$ be a group in which $x^2 = e$ for every $x \in G$. Prove that $G$ is
abelian.

## Hints

The hypothesis says that every element is its own inverse. Apply this to
$ab$.

## Solution

From $x^2 = e$ we get $x = x^{-1}$ for every $x$. For $a, b \in G$,
$$ab = (ab)^{-1} = b^{-1}a^{-1} = ba.$$

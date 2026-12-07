---
id: alg-order-of-permutation
topics: [algebra.groups]
type: short-answer
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["6"]
---

## Problem

What is the order of the permutation $(1\,2\,3)(4\,5)$ in the symmetric group
$S_5$?

## Hints

The order of a product of disjoint cycles is the least common multiple of
the cycle lengths.

## Answer

$6$

## Solution

The cycles $(1\,2\,3)$ and $(4\,5)$ are disjoint, so they commute, and
$\big((1\,2\,3)(4\,5)\big)^k = (1\,2\,3)^k(4\,5)^k$ is the identity exactly
when $3 \mid k$ and $2 \mid k$. The order is $\operatorname{lcm}(3, 2) = 6$.

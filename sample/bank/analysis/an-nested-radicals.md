---
id: an-nested-radicals
topics: [analysis.sequences-series]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $a_1 = \sqrt2$ and $a_{n+1} = \sqrt{2 + a_n}$ for $n \ge 1$. Prove that
$(a_n)$ converges and find its limit.

## Hints

1. Show by induction that $0 < a_n < 2$ for all $n$.
2. Show that the sequence is increasing: $a_{n+1}^2 - a_n^2 = (2 - a_n)(1 + a_n)$.
3. If $a_n \to L$, then $L = \sqrt{2 + L}$.

## Answer

The limit is $2$.

## Solution

*Bounded.* $0 < a_1 = \sqrt 2 < 2$, and if $0 < a_n < 2$ then
$0 < a_{n+1} = \sqrt{2 + a_n} < \sqrt4 = 2$.

*Increasing.* $a_{n+1}^2 - a_n^2 = 2 + a_n - a_n^2 = (2 - a_n)(1 + a_n) > 0$,
and both terms are positive, so $a_{n+1} > a_n$.

By the monotone convergence theorem, $a_n \to L$ for some $L \in [\sqrt 2, 2]$.
Letting $n \to \infty$ in $a_{n+1}^2 = 2 + a_n$ gives $L^2 = 2 + L$, so
$(L-2)(L+1) = 0$, and $L > 0$ forces $L = 2$.

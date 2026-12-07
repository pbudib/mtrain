---
id: an-compact-closed-bounded
topics: [topology.metric-spaces]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $K$ be a compact subset of a metric space $(X, d)$. Prove that $K$ is
closed and bounded.

## Hints

1. Bounded: cover $K$ by the balls $B(x_0, n)$, $n = 1, 2, \dots$
2. Closed: for $p \notin K$, separate $p$ from each $x \in K$ by balls of
   radius $d(x, p)/2$.

## Solution

We may assume $K \neq \emptyset$.

*Bounded.* Fix $x_0 \in X$. The balls $B(x_0, n)$ cover $X$, so finitely many
cover $K$, and then $K \subseteq B(x_0, N)$ for the largest $N$ among them.

*Closed.* Let $p \notin K$. For $x \in K$ let $r_x = d(x,p)/2 > 0$. The balls
$B(x, r_x)$ cover $K$; take a finite subcover $B(x_1, r_{x_1}), \dots, B(x_m, r_{x_m})$
and let $r = \min_i r_{x_i} > 0$. If $y \in B(p, r) \cap B(x_i, r_{x_i})$, then
$d(x_i, p) \le d(x_i, y) + d(y, p) < r_{x_i} + r_{x_i} = d(x_i, p)$, which is
impossible. So $B(p, r)$ misses $K$, and $X \setminus K$ is open.

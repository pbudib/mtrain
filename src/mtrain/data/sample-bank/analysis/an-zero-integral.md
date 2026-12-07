---
id: an-zero-integral
topics: [analysis.real]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f: [a, b] \to \mathbb{R}$ be continuous with $f \ge 0$ and
$\int_a^b f(x)\,dx = 0$. Prove that $f(x) = 0$ for all $x \in [a, b]$.

## Hints

If $f(c) > 0$, continuity keeps $f$ above $f(c)/2$ on a small interval.

## Solution

Suppose $f(c) > 0$ for some $c \in [a,b]$. By continuity there is $\delta > 0$
such that $f(x) > f(c)/2$ for $x \in J := [c - \delta, c + \delta] \cap [a, b]$,
an interval of positive length $\ell$ (we may take $\delta < b - a$). Since
$f \ge 0$ elsewhere,
$$\int_a^b f \ge \int_J f \ge \ell\cdot\frac{f(c)}{2} > 0,$$
a contradiction. So $f \equiv 0$.

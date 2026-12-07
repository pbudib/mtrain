---
id: an-closed-bounded-not-compact
topics: [topology.metric-spaces]
type: counterexample
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Give an example of a metric space containing a closed and bounded subset
that is not compact. Justify your example.

## Hints

1. Try $\mathbb{R}$ with the discrete metric: $d(x,y) = 1$ whenever $x \neq y$.
2. Another example: the closed unit ball of the sequence space $\ell^2$.

## Answer

The whole space $\mathbb{R}$ with the discrete metric, or the closed unit ball
of $\ell^2$.

## Solution

Let $X = \mathbb{R}$ with $d(x,y) = 1$ for $x \ne y$ and $d(x, x) = 0$. The set
$X$ is closed in itself and bounded (every distance is at most $1$). The open
balls $B(x, \tfrac12) = \{x\}$ cover $X$, and since $X$ is infinite no finite
subfamily covers it. So $X$ is not compact.

In $\ell^2$, the unit vectors $e_n$ lie in the closed unit ball, which is
closed and bounded, and $\|e_m - e_n\| = \sqrt 2$ for $m \neq n$. So $(e_n)$ has
no Cauchy, hence no convergent, subsequence, and the ball is not (sequentially)
compact.

## Notes

In $\mathbb{R}^n$ with the usual metric, closed and bounded sets are compact
(Heine–Borel); the examples show that this depends on the space.

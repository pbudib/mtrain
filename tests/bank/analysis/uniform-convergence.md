---
id: syn-uniform
title: Uniform convergence
topics:
  - analysis.real
  - analysis.sequences-series
type: proof
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: Synthetic test problem
---

## Problem

Let $f_n:[0,1]\to\mathbb{R}$ be given by

$$
f_n(x)=\frac{n^\alpha x}{1+n^2x^2}.
$$

Determine for which values of $\alpha$ the sequence converges uniformly.

## Hints

1. Find the maximum of $f_n$ on $[0,1]$.
2. The maximum is attained at $x = 1/n$:
   $$f_n(1/n) = \tfrac12 n^{\alpha-1}.$$

## Answer

Exactly for $\alpha < 1$.

## Solution

Since $f_n \to 0$ pointwise and $\sup_x f_n(x) = \tfrac12 n^{\alpha-1}$, the
convergence is uniform if and only if $\alpha<1$.

## References

Synthetic; compare any first course in analysis.

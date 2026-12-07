---
id: an-powers-not-uniform
topics: [analysis.real, analysis.sequences-series]
type: written
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f_n(x) = x^n$ on $[0, 1]$.

(a) Find the pointwise limit $f$ of $(f_n)$.

(b) Does $f_n \to f$ uniformly on $[0, 1]$? On $[0, a]$ for a fixed $a < 1$?
Explain.

## Hints

A uniform limit of continuous functions is continuous.

## Answer

(a) $f(x) = 0$ for $0 \le x < 1$ and $f(1) = 1$.

(b) Not uniformly on $[0,1]$; uniformly on $[0,a]$ for every $a < 1$.

## Solution

(a) For $0 \le x < 1$, $x^n \to 0$; and $1^n = 1$.

(b) The functions $f_n$ are continuous but $f$ is not, so the convergence
cannot be uniform on $[0,1]$. Directly: $\sup_{[0,1)}|x^n - 0| = 1$ for every
$n$. On $[0, a]$ with $a < 1$, $\sup_{[0,a]}|x^n - 0| = a^n \to 0$, so the
convergence is uniform there.

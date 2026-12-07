---
id: an-weierstrass-m-test
topics: [analysis.sequences-series, analysis.real]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that the series
$$\sum_{n=1}^\infty \frac{\sin nx}{n^2}$$
converges uniformly on $\mathbb{R}$, and that its sum is a continuous
function.

## Hints

1. Bound each term by a constant $M_n$ with $\sum M_n < \infty$.
2. Apply the Cauchy criterion for uniform convergence.

## Solution

For all $x$, $\left|\frac{\sin nx}{n^2}\right| \le \frac{1}{n^2} =: M_n$, and
$\sum M_n$ converges. Let $S_N(x)$ be the partial sums. For $N > K$ and all $x$,
$$|S_N(x) - S_K(x)| \le \sum_{n=K+1}^{N}\frac{1}{n^2},$$
which is less than any given $\varepsilon > 0$ once $K$ is large, because the
tail of a convergent series tends to $0$. So $(S_N)$ is uniformly Cauchy, hence
uniformly convergent (Weierstrass M-test). Each $S_N$ is continuous, and a
uniform limit of continuous functions is continuous.

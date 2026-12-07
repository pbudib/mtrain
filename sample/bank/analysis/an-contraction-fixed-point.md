---
id: an-contraction-fixed-point
topics: [analysis.real]
type: proof
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f: \mathbb{R} \to \mathbb{R}$ be differentiable with $|f'(x)| \le q$ for
all $x$, where $q < 1$ is a constant. Prove that $f$ has exactly one fixed
point.

## Hints

1. By the mean value theorem, $|f(x) - f(y)| \le q|x - y|$.
2. For existence, iterate: $x_{n+1} = f(x_n)$ from any $x_0$, and show that
   $(x_n)$ is a Cauchy sequence.

## Solution

By the mean value theorem, $|f(x) - f(y)| \le q|x-y|$ for all $x, y$.

*Uniqueness.* If $f(x) = x$ and $f(y) = y$ with $x \neq y$, then
$|x - y| = |f(x) - f(y)| \le q|x - y| < |x-y|$, a contradiction.

*Existence.* Fix $x_0$ and let $x_{n+1} = f(x_n)$. Then
$|x_{n+1} - x_n| \le q^n|x_1 - x_0|$, so for $m > n$
$$|x_m - x_n| \le \sum_{k=n}^{m-1} q^k|x_1 - x_0| \le \frac{q^n}{1-q}|x_1 - x_0| \longrightarrow 0.$$
Thus $(x_n)$ is Cauchy and converges to some $L$. Since $f$ is continuous,
$L = \lim x_{n+1} = \lim f(x_n) = f(L)$.

## Notes

The condition cannot be weakened to $|f'(x)| < 1$: the function
$f(x) = x + \frac{1}{1 + e^x}$ has $0 < f'(x) < 1$ and no fixed point.

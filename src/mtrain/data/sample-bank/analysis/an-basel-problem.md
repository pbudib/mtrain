---
id: an-basel-problem
title: The Basel problem
topics: [analysis.sequences-series, analysis.real]
type: proof
difficulty: 4
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Basel problem
---

## Problem

Prove that
$$\sum_{n=1}^\infty \frac{1}{n^2} = \frac{\pi^2}{6}.$$
You may use Parseval's identity for square-integrable functions on
$(-\pi, \pi)$:
$$\frac1\pi\int_{-\pi}^{\pi} |f(x)|^2\,dx = \frac{a_0^2}{2} + \sum_{n=1}^\infty \left(a_n^2 + b_n^2\right),$$
where $a_n$, $b_n$ are the Fourier coefficients of $f$.

## Hints

1. Apply Parseval's identity to $f(x) = x$.
2. Since $f$ is odd, all $a_n$ vanish; integrate by parts to find $b_n$.

## Answer

The sum is $\dfrac{\pi^2}{6}$.

## Solution

Let $f(x) = x$ on $(-\pi, \pi)$. As $f$ is odd, $a_n = 0$ for all $n \ge 0$.
Integrating by parts,
$$b_n = \frac1\pi\int_{-\pi}^{\pi} x\sin nx\,dx
= \frac1\pi\left[-\frac{x\cos nx}{n}\right]_{-\pi}^{\pi} + \frac{1}{\pi n}\int_{-\pi}^{\pi}\cos nx\,dx
= -\frac{2\cos n\pi}{n} = \frac{2(-1)^{n+1}}{n}.$$
On the other side, $\frac1\pi\int_{-\pi}^{\pi}x^2\,dx = \frac{2\pi^2}{3}$.
Parseval's identity gives
$$\frac{2\pi^2}{3} = \sum_{n=1}^\infty \frac{4}{n^2},
\qquad\text{so}\qquad \sum_{n=1}^\infty\frac{1}{n^2} = \frac{\pi^2}{6}.$$

## References

The problem of summing $\sum 1/n^2$ was posed by Pietro Mengoli in 1650 and
solved by Leonhard Euler in 1734.

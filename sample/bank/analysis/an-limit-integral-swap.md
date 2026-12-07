---
id: an-limit-integral-swap
topics: [analysis.real]
type: computation
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f_n(x) = n x e^{-nx^2}$ on $[0, 1]$. Compute
$$\lim_{n\to\infty} \int_0^1 f_n(x)\,dx \qquad\text{and}\qquad \int_0^1 \lim_{n\to\infty} f_n(x)\,dx.$$
Why does this not contradict the theorem on uniform convergence and integrals?

## Hints

1. An antiderivative of $nxe^{-nx^2}$ is $-\frac12 e^{-nx^2}$.
2. For the last question, look at the maximum of $f_n$, at $x = 1/\sqrt{2n}$.

## Answer

The first limit is $\tfrac12$; the second integral is $0$. The convergence is
not uniform.

## Solution

$\int_0^1 f_n = \left[-\tfrac12 e^{-nx^2}\right]_0^1 = \tfrac12(1 - e^{-n}) \to \tfrac12$.

Pointwise, $f_n(0) = 0$, and for $x > 0$, $nxe^{-nx^2} \to 0$ because the
exponential decay beats the factor $n$. So $\int_0^1 \lim f_n = 0 \neq \tfrac12$.

There is no contradiction: the theorem needs uniform convergence, and here
$\max_{[0,1]} f_n = f_n\big(1/\sqrt{2n}\big) = \sqrt{n/2}\,e^{-1/2} \to \infty$,
so $f_n \not\to 0$ uniformly.

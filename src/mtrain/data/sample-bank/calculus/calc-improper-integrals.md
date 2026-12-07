---
id: calc-improper-integrals
topics: [calculus.integrals]
type: multiple-select
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [a, b, e]
---

## Problem

Which of the following improper integrals converge? Select all that apply.

## Choices

- (a) $\displaystyle\int_1^\infty \frac{dx}{x^2}$
- (b) $\displaystyle\int_0^1 \frac{dx}{\sqrt{x}}$
- (c) $\displaystyle\int_1^\infty \frac{dx}{x}$
- (d) $\displaystyle\int_0^1 \frac{dx}{x^2}$
- (e) $\displaystyle\int_0^\infty e^{-x}\,dx$

## Hints

$\int_1^\infty x^{-p}\,dx$ converges exactly when $p > 1$, and
$\int_0^1 x^{-p}\,dx$ exactly when $p < 1$.

## Answer

(a), (b) and (e).

## Solution

- (a) $\int_1^R x^{-2}\,dx = 1 - \frac1R \to 1$: converges.
- (b) $\int_\varepsilon^1 x^{-1/2}\,dx = 2 - 2\sqrt\varepsilon \to 2$: converges.
- (c) $\int_1^R x^{-1}\,dx = \ln R \to \infty$: diverges.
- (d) $\int_\varepsilon^1 x^{-2}\,dx = \frac1\varepsilon - 1 \to \infty$: diverges.
- (e) $\int_0^R e^{-x}\,dx = 1 - e^{-R} \to 1$: converges.

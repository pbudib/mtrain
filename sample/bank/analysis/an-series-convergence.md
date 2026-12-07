---
id: an-series-convergence
topics: [analysis.sequences-series]
type: multiple-select
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [a, b, e]
---

## Problem

Which of the following series converge? Select all that apply.

## Choices

- (a) $\displaystyle\sum_{n=1}^\infty \frac{1}{n^{3/2}}$
- (b) $\displaystyle\sum_{n=1}^\infty \frac{(-1)^n}{\sqrt n}$
- (c) $\displaystyle\sum_{n=1}^\infty \frac{1}{n^{1 + 1/n}}$
- (d) $\displaystyle\sum_{n=1}^\infty \sin\frac1n$
- (e) $\displaystyle\sum_{n=1}^\infty \frac{n^2}{2^n}$

## Hints

1. For (c), note that $n^{1/n} \to 1$.
2. For (c) and (d), compare with $\sum 1/n$ using the limit comparison test.

## Answer

(a), (b) and (e).

## Solution

- (a) Converges: a $p$-series with $p = \frac32 > 1$.
- (b) Converges by the alternating series test: $1/\sqrt n$ decreases to $0$.
- (c) Diverges: $\dfrac{1/n^{1+1/n}}{1/n} = \dfrac{1}{n^{1/n}} \to 1$, and $\sum 1/n$ diverges.
- (d) Diverges: $\dfrac{\sin(1/n)}{1/n} \to 1$, and $\sum 1/n$ diverges.
- (e) Converges by the ratio test: $\dfrac{(n+1)^2/2^{n+1}}{n^2/2^n} \to \dfrac12 < 1$.
  (Its sum is $6$.)

---
id: an-not-uniformly-continuous
topics: [analysis.real]
type: counterexample
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Give an example of a continuous function on the open interval $(0, 1)$ that
is not uniformly continuous, and justify it.

## Hints

A function that is unbounded near $0$ will do.

## Answer

$f(x) = 1/x$.

## Solution

$f(x) = 1/x$ is continuous on $(0,1)$. Take $x_n = \frac1n$ and
$y_n = \frac1{n+1}$ for $n \ge 2$. Then
$|x_n - y_n| = \frac{1}{n(n+1)} \to 0$, but
$|f(x_n) - f(y_n)| = |n - (n+1)| = 1$ for every $n$. So for $\varepsilon = 1$
no $\delta > 0$ works, and $f$ is not uniformly continuous.

## Notes

By the Heine–Cantor theorem this cannot happen on a closed bounded interval.

---
id: calc-epsilon-delta-square
topics: [calculus.limits]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove from the $\varepsilon$–$\delta$ definition that
$$\lim_{x\to 2} x^2 = 4.$$

## Hints

1. Factor: $|x^2 - 4| = |x - 2|\,|x + 2|$.
2. First require $|x - 2| < 1$; this bounds $|x + 2|$.

## Solution

Let $\varepsilon > 0$ and put $\delta = \min\{1, \varepsilon/5\}$. Suppose
$0 < |x - 2| < \delta$. Since $|x - 2| < 1$ we have $1 < x < 3$, so
$|x + 2| < 5$. Therefore
$$|x^2 - 4| = |x-2|\,|x+2| < 5|x-2| < 5\cdot\frac{\varepsilon}{5} = \varepsilon.$$
As $\varepsilon > 0$ was arbitrary, $\lim_{x\to 2} x^2 = 4$.

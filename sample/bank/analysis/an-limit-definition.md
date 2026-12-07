---
id: an-limit-definition
topics: [analysis.sequences-series]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove from the definition of the limit that
$$\lim_{n\to\infty} \frac{n}{n+1} = 1.$$

## Hints

$\left|\frac{n}{n+1} - 1\right| = \frac{1}{n+1}$.

## Solution

Let $\varepsilon > 0$. By the Archimedean property there is an integer
$N > 1/\varepsilon$. For $n \ge N$,
$$\left|\frac{n}{n+1} - 1\right| = \frac{1}{n+1} < \frac1N < \varepsilon.$$

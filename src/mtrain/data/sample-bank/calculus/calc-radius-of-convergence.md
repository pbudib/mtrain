---
id: calc-radius-of-convergence
topics: [calculus.series]
type: short-answer
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["e", "\\mathrm{e}"]
---

## Problem

Find the radius of convergence of the power series
$$\sum_{n=1}^{\infty} \frac{n!}{n^n}\, x^n.$$

## Hints

1. Use the ratio test on the coefficients $a_n = n!/n^n$.
2. $\dfrac{a_{n+1}}{a_n} = \left(\dfrac{n}{n+1}\right)^n$.

## Answer

$R = e$

## Solution

With $a_n = n!/n^n$,
$$\frac{a_{n+1}}{a_n} = \frac{(n+1)!}{(n+1)^{n+1}}\cdot\frac{n^n}{n!}
= \frac{n^n}{(n+1)^n} = \frac{1}{(1 + 1/n)^n} \longrightarrow \frac1e.$$
Hence the radius of convergence is $R = \lim |a_n / a_{n+1}| = e$.

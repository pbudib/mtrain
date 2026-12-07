---
id: calc-limit-compound-interest
topics: [calculus.limits, calculus.series]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["e^2", "e^{2}", "\\mathrm{e}^2", "\\mathrm{e}^{2}", "exp(2)", "\\exp(2)"]
---

## Problem

Compute
$$\lim_{n\to\infty} \left(1 + \frac{2}{n}\right)^{n}.$$

## Hints

1. Take logarithms: study $n \ln\!\left(1 + \frac{2}{n}\right)$.
2. Use $\lim_{t\to 0} \frac{\ln(1+t)}{t} = 1$ with $t = 2/n$.

## Answer

$e^2$

## Solution

Write $a_n = \left(1 + \frac2n\right)^n = \exp\!\big(n\ln(1 + \tfrac2n)\big)$.
With $t = 2/n \to 0$,
$$n \ln\!\left(1 + \frac2n\right) = 2\cdot\frac{\ln(1+t)}{t} \longrightarrow 2.$$
Since the exponential function is continuous, $a_n \to e^2$.

## Notes

The answer is checked against a few common spellings such as `e^2` and
`exp(2)`. Anything else, for example a decimal approximation, is left for you
to judge.

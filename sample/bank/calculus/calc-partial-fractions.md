---
id: calc-partial-fractions
topics: [calculus.integration-techniques]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Compute $\displaystyle\int \frac{dx}{x^2 - 1}$.

## Hints

Write $\frac{1}{x^2-1} = \frac{A}{x-1} + \frac{B}{x+1}$.

## Answer

$\dfrac12 \ln\left|\dfrac{x-1}{x+1}\right| + C$

## Solution

From $1 = A(x+1) + B(x-1)$, putting $x = 1$ gives $A = \frac12$ and putting
$x = -1$ gives $B = -\frac12$. Hence, on each interval avoiding $\pm 1$,
$$\int \frac{dx}{x^2-1} = \frac12\ln|x-1| - \frac12\ln|x+1| + C
= \frac12\ln\left|\frac{x-1}{x+1}\right| + C.$$

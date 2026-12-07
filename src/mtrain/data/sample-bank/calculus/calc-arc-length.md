---
id: calc-arc-length
topics: [calculus.integral-applications]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["14/3"]
---

## Problem

Find the length of the curve $y = \frac23 x^{3/2}$ for $0 \le x \le 3$.

## Hints

The arc length is $\displaystyle\int_0^3 \sqrt{1 + (y')^2}\,dx$, and here
$y' = \sqrt{x}$.

## Answer

$\tfrac{14}{3}$

## Solution

Since $y' = x^{1/2}$, we get $1 + (y')^2 = 1 + x$ and
$$L = \int_0^3 \sqrt{1+x}\,dx = \left[\tfrac23(1+x)^{3/2}\right]_0^3
= \tfrac23(8 - 1) = \tfrac{14}{3}.$$

---
id: calc-area-between-curves
topics: [calculus.integral-applications]
type: short-answer
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["1/6"]
---

## Problem

Find the area of the region $R$ enclosed by the line $y = x$ and the parabola
$y = x^2$, shown below.

![The region R between y = x and y = x², from (0,0) to (1,1)](figures/area-between-curves.png)

## Hints

The curves meet where $x = x^2$, that is at $x = 0$ and $x = 1$; on $[0, 1]$
the line lies above the parabola.

## Answer

$\tfrac16$

## Solution

The curves intersect at $x = 0$ and $x = 1$, and $x \ge x^2$ on $[0,1]$. So
$$\operatorname{area}(R) = \int_0^1 (x - x^2)\,dx = \frac12 - \frac13 = \frac16.$$

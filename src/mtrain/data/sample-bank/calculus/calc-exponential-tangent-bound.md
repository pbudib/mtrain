---
id: calc-exponential-tangent-bound
topics: [calculus.derivative-applications]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that $e^x \ge 1 + x$ for every real number $x$, with equality only at
$x = 0$.

## Hints

1. Study $g(x) = e^x - 1 - x$.
2. Where is $g'$ negative, and where is it positive?

## Solution

Let $g(x) = e^x - 1 - x$. Then $g'(x) = e^x - 1$, which is negative for
$x < 0$ and positive for $x > 0$. So $g$ is strictly decreasing on
$(-\infty, 0]$ and strictly increasing on $[0, \infty)$, and its minimum is
$g(0) = 0$, attained only at $0$. Hence $e^x - 1 - x \ge 0$, with equality
only at $x = 0$.

## Notes

Geometrically: the graph of the convex function $e^x$ lies above its tangent
line $y = 1 + x$ at $0$.

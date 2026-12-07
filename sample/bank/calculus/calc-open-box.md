---
id: calc-open-box
title: The open box
topics: [calculus.derivative-applications]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: classic
  reference: A classic optimisation problem
answer:
  accepted: ["128"]
---

## Problem

Equal squares of side $x$ are cut from the four corners of a $12 \times 12$
square sheet of cardboard, and the sides are folded up to make an open box.
What is the largest possible volume of the box?

## Hints

The volume is $V(x) = x(12 - 2x)^2$ for $0 \le x \le 6$.

## Answer

$128$, attained at $x = 2$.

## Solution

$V(x) = x(12-2x)^2$ on $[0, 6]$. Then
$$V'(x) = (12-2x)^2 - 4x(12-2x) = (12-2x)(12-6x),$$
which vanishes at $x = 2$ and $x = 6$. Since $V(0) = V(6) = 0$ and
$V(2) = 2\cdot 8^2 = 128$, the maximum volume is $128$.

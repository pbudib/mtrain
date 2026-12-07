---
id: calc-sliding-ladder
title: The sliding ladder
topics: [calculus.derivative-applications]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: classic
  reference: A classic related-rates problem
answer:
  accepted: ["3/4", "0.75"]
---

## Problem

A ladder $10$ m long leans against a vertical wall. Its foot slides away
from the wall along the floor at $1$ m/s. How fast, in m/s, is the top of the
ladder sliding down the wall when the foot is $6$ m from the wall?

## Hints

1. Let $x$ be the distance from the foot to the wall and $y$ the height of
   the top, so $x^2 + y^2 = 100$.
2. Differentiate with respect to time and solve for $dy/dt$.

## Answer

$\tfrac34$ m/s

## Solution

Differentiating $x^2 + y^2 = 100$ with respect to $t$ gives
$2x\,\dot x + 2y\,\dot y = 0$. When $x = 6$, $y = \sqrt{100 - 36} = 8$, and
$\dot x = 1$, so
$$\dot y = -\frac{x\,\dot x}{y} = -\frac{6}{8} = -\frac34.$$
The top slides down at $\frac34$ m/s.

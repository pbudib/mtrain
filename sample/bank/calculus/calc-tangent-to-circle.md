---
id: calc-tangent-to-circle
topics: [calculus.derivatives]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Use implicit differentiation to find the equation of the tangent line to the
circle $x^2 + y^2 = 25$ at the point $(3, 4)$.

## Answer

$y = -\tfrac34 x + \tfrac{25}{4}$, that is, $3x + 4y = 25$.

## Solution

Differentiating $x^2 + y^2 = 25$ with respect to $x$ gives $2x + 2y\,y' = 0$,
so $y' = -x/y$. At $(3,4)$ the slope is $-\frac34$, and the tangent line is
$$y - 4 = -\frac34 (x - 3), \qquad\text{that is,}\qquad 3x + 4y = 25.$$

---
id: calc-linear-ode
topics: [calculus.differential-equations, ode]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Solve the initial value problem $y' + y = x$, $y(0) = 0$.

## Hints

1. Multiply by the integrating factor $e^x$: the left side becomes $(e^x y)'$.
2. You will need $\int x e^x\,dx = (x-1)e^x + C$.

## Answer

$y = x - 1 + e^{-x}$

## Solution

Multiplying by $e^x$ gives $(e^x y)' = x e^x$, so
$e^x y = (x - 1)e^x + C$ and $y = x - 1 + Ce^{-x}$. From $y(0) = -1 + C = 0$
we get $C = 1$, hence $y = x - 1 + e^{-x}$. Check: $y' + y = 1 - e^{-x} + x - 1 + e^{-x} = x$.

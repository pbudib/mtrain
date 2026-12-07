---
id: calc-integral-x-exp-x
topics: [calculus.integration-techniques]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Compute $\displaystyle\int x e^x \, dx$.

## Hints

Integrate by parts with $u = x$ and $dv = e^x\,dx$.

## Answer

$(x - 1)e^x + C$

## Solution

With $u = x$, $dv = e^x\,dx$, we have $du = dx$ and $v = e^x$, so
$$\int x e^x\,dx = x e^x - \int e^x\,dx = x e^x - e^x + C = (x-1)e^x + C.$$
Check: $\frac{d}{dx}(x-1)e^x = e^x + (x-1)e^x = x e^x$.

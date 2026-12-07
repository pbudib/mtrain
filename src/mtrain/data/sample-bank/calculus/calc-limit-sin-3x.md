---
id: calc-limit-sin-3x
topics: [calculus.limits]
type: short-answer
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["3"]
---

## Problem

Compute
$$\lim_{x\to 0} \frac{\sin 3x}{x}.$$

## Hints

Substitute $u = 3x$ and use $\lim_{u\to 0} \frac{\sin u}{u} = 1$.

## Answer

$3$

## Solution

For $x \neq 0$,
$$\frac{\sin 3x}{x} = 3\cdot\frac{\sin 3x}{3x}.$$
As $x \to 0$ we have $u = 3x \to 0$, and $\frac{\sin u}{u} \to 1$. Hence the
limit is $3 \cdot 1 = 3$.

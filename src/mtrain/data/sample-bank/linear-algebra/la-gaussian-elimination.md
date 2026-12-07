---
id: la-gaussian-elimination
topics: [algebra.linear]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Solve the linear system
$$\begin{aligned} x + y + z &= 6 \\ 2y + 5z &= -4 \\ 2x + 5y - z &= 27 \end{aligned}$$

## Hints

Eliminate $x$ from the third equation using the first, then eliminate $y$.

## Answer

$x = 5$, $y = 3$, $z = -2$.

## Solution

Subtracting twice the first equation from the third gives $3y - 3z = 15$,
that is $y = z + 5$. Substituting into the second equation:
$2(z + 5) + 5z = -4$, so $7z = -14$ and $z = -2$. Then $y = 3$, and from the
first equation $x = 6 - 3 + 2 = 5$.

Check: $5 + 3 - 2 = 6$, $\;6 - 10 = -4$, $\;10 + 15 + 2 = 27$.

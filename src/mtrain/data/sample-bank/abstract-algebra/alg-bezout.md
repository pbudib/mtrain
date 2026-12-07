---
id: alg-bezout
topics: [number-theory, algebra.rings]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Find $d = \gcd(252, 198)$ and integers $x, y$ with $252x + 198y = d$.

## Hints

Run the Euclidean algorithm, then substitute back.

## Answer

$d = 18$, and for example $x = 4$, $y = -5$.

## Solution

$$\begin{aligned}
252 &= 1\cdot198 + 54 \\
198 &= 3\cdot54 + 36 \\
54 &= 1\cdot36 + 18 \\
36 &= 2\cdot18
\end{aligned}$$
so $d = 18$. Back-substituting:
$$18 = 54 - 36 = 54 - (198 - 3\cdot54) = 4\cdot54 - 198 = 4(252 - 198) - 198 = 4\cdot252 - 5\cdot198.$$
Check: $1008 - 990 = 18$. All solutions are $x = 4 + 11t$, $y = -5 - 14t$,
$t \in \mathbb{Z}$.

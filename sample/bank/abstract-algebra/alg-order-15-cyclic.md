---
id: alg-order-15-cyclic
topics: [algebra.groups]
type: proof
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that every group of order $15$ is cyclic.

## Hints

1. Use the Sylow theorems to count the Sylow $3$- and $5$-subgroups.
2. If $P, Q$ are normal subgroups with $P \cap Q = \{e\}$, their elements
   commute: look at $xyx^{-1}y^{-1}$.

## Solution

By the Sylow theorems, the number $n_3$ of Sylow $3$-subgroups divides $5$ and
is $\equiv 1 \pmod 3$, so $n_3 = 1$; the number $n_5$ divides $3$ and is
$\equiv 1 \pmod 5$, so $n_5 = 1$. Hence the Sylow subgroups $P$ (order $3$) and
$Q$ (order $5$) are normal, and $P \cap Q = \{e\}$ by Lagrange.

For $x \in P$, $y \in Q$: $xyx^{-1}y^{-1} = x(yx^{-1}y^{-1}) \in P$ and
$= (xyx^{-1})y^{-1} \in Q$, so it is $e$ and $xy = yx$. If $P = \langle x\rangle$
and $Q = \langle y\rangle$, then $xy$ has order $\operatorname{lcm}(3,5) = 15$
(as $x, y$ commute and $\langle x\rangle \cap \langle y\rangle = \{e\}$), so $G$
is cyclic.

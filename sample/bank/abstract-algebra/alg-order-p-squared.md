---
id: alg-order-p-squared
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

Let $p$ be a prime. Prove that every group of order $p^2$ is abelian.

## Hints

1. Use the class equation to show that the centre $Z(G)$ is nontrivial.
2. If $|Z(G)| = p$, what is the order of $G/Z(G)$?

## Solution

The class equation reads $|G| = |Z(G)| + \sum_i [G : C_G(x_i)]$, the sum
running over representatives of the conjugacy classes with more than one
element. Each index $[G : C_G(x_i)]$ is a divisor of $p^2$ greater than $1$,
hence divisible by $p$. Since $p \mid |G|$, also $p \mid |Z(G)|$, so
$|Z(G)| \in \{p, p^2\}$.

If $|Z(G)| = p$, then $G/Z(G)$ has order $p$ and is cyclic, so $G$ is abelian;
but then $Z(G) = G$ has order $p^2$, a contradiction. Hence $|Z(G)| = p^2$,
that is, $G$ is abelian.

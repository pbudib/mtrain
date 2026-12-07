---
id: alg-maximal-ideal-field
topics: [algebra.rings]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $R$ be a commutative ring with $1$ and $M$ an ideal of $R$. Prove that
$M$ is maximal if and only if $R/M$ is a field.

## Hints

1. For $a \notin M$, the set $M + Ra$ is an ideal containing $M$ and $a$.
2. Conversely, if $M \subsetneq I$, pick $a \in I \setminus M$ and use an inverse
   of $a + M$.

## Solution

($\Rightarrow$) Since $M \neq R$, $R/M$ is a commutative ring with
$1 + M \ne 0 + M$. Let $a \notin M$. Then $M + Ra$ is an ideal strictly
containing $M$, so $M + Ra = R$ by maximality, and $1 = m + ra$ for some
$m \in M$, $r \in R$. Thus $(r + M)(a + M) = 1 + M$: every nonzero element of
$R/M$ is invertible.

($\Leftarrow$) Since $R/M$ is a field, $1 \notin M$, so $M \ne R$. Let
$M \subsetneq I$ be an ideal and $a \in I \setminus M$. There is $b$ with
$(a+M)(b+M) = 1 + M$, that is $ab - 1 \in M \subseteq I$. As $ab \in I$, we get
$1 = ab - (ab - 1) \in I$, so $I = R$. Hence $M$ is maximal.

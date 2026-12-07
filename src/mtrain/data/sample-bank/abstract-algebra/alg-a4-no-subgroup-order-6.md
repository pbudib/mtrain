---
id: alg-a4-no-subgroup-order-6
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

Prove that the alternating group $A_4$, of order $12$, has no subgroup of
order $6$. (So the converse of Lagrange's theorem is false.)

## Hints

1. A subgroup of order $6$ would have index $2$, hence be normal.
2. If $H$ has index $2$, then $g^2 \in H$ for every $g$. Which elements of
   $A_4$ are squares?

## Solution

Suppose $H \le A_4$ has order $6$. Its index is $2$, so it is normal and
$A_4/H$ has order $2$; hence $(gH)^2 = H$, that is $g^2 \in H$, for every
$g \in A_4$. Each $3$-cycle $\sigma$ has order $3$, so $\sigma = \sigma^4 = (\sigma^2)^2$
is a square and lies in $H$. But $A_4$ contains eight $3$-cycles, more than
$|H| = 6$. This contradiction shows that no such $H$ exists.

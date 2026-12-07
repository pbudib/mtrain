---
id: alg-abelian-groups-order-72
topics: [algebra.groups]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["6"]
---

## Problem

How many abelian groups of order $72$ are there, up to isomorphism?

## Hints

1. $72 = 2^3\cdot 3^2$.
2. By the structure theorem, abelian groups of order $p^k$ correspond to the
   partitions of $k$.

## Answer

$6$

## Solution

An abelian group of order $72$ is the product of its Sylow subgroups, of
orders $8$ and $9$. There are $3$ abelian groups of order $8$
($\mathbb{Z}_8$, $\mathbb{Z}_4 \times \mathbb{Z}_2$, $\mathbb{Z}_2^3$; partitions
$3$, $2+1$, $1+1+1$) and $2$ of order $9$ ($\mathbb{Z}_9$, $\mathbb{Z}_3^2$).
So there are $3 \cdot 2 = 6$.

---
id: la-rank-nullity
title: The rank–nullity theorem
topics: [algebra.linear]
type: proof
difficulty: 2
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The rank–nullity theorem
---

## Problem

Let $T: V \to W$ be a linear map, where $V$ is finite-dimensional. Prove that
$$\dim \ker T + \dim \operatorname{im} T = \dim V.$$

## Hints

1. Start from a basis $u_1, \dots, u_k$ of $\ker T$ and extend it to a basis
   $u_1, \dots, u_k, w_1, \dots, w_m$ of $V$.
2. Show that $Tw_1, \dots, Tw_m$ is a basis of $\operatorname{im} T$.

## Solution

Take a basis $u_1,\dots,u_k$ of $\ker T$ and extend it to a basis
$u_1,\dots,u_k,w_1,\dots,w_m$ of $V$, so $\dim V = k + m$. We show that
$Tw_1, \dots, Tw_m$ is a basis of $\operatorname{im} T$.

*Spanning.* Any $v \in V$ is $v = \sum a_i u_i + \sum b_j w_j$, and
$Tv = \sum b_j\,Tw_j$ because $Tu_i = 0$.

*Independence.* If $\sum b_j\,Tw_j = 0$, then $\sum b_j w_j \in \ker T$, so
$\sum b_j w_j = \sum a_i u_i$ for some scalars $a_i$. As the $u_i$ and $w_j$
together are independent, all $b_j$ (and $a_i$) are $0$.

Hence $\dim\operatorname{im} T = m$ and $\dim\ker T + \dim\operatorname{im} T = k + m = \dim V$.

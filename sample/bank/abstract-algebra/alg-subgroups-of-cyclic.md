---
id: alg-subgroups-of-cyclic
topics: [algebra.groups]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that every subgroup of a cyclic group is cyclic.

## Hints

1. Let $G = \langle g\rangle$ and $H \le G$, $H \neq \{e\}$. Let $m$ be the least
   positive integer with $g^m \in H$.
2. Use division with remainder to show $H = \langle g^m\rangle$.

## Solution

Let $G = \langle g \rangle$ and $H \le G$. If $H = \{e\}$, it is cyclic. Otherwise
$H$ contains some $g^k$ with $k \ne 0$, and then also $g^{-k}$, so there is a
least positive $m$ with $g^m \in H$. Clearly $\langle g^m\rangle \subseteq H$.
Conversely, let $g^k \in H$ and divide: $k = qm + r$ with $0 \le r < m$. Then
$g^r = g^k(g^m)^{-q} \in H$, so $r = 0$ by the minimality of $m$, and
$g^k = (g^m)^q \in \langle g^m\rangle$. Hence $H = \langle g^m \rangle$.

---
id: alg-order-30-sylow
topics: [algebra.groups]
type: proof
difficulty: 4
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $G$ be a group of order $30$. Prove that $G$ has a normal subgroup of
order $5$.

## Hints

1. Show that $n_5 \in \{1, 6\}$ and $n_3 \in \{1, 10\}$, and that they cannot
   both be large, by counting elements of orders $3$ and $5$.
2. So $G$ has a normal Sylow subgroup $P$ of order $3$ or $5$. Then $PQ$, for $Q$
   a Sylow subgroup of the other order, is a subgroup of order $15$.
3. A subgroup of index $2$ is normal, and a group of order $15$ is cyclic.

## Solution

$30 = 2\cdot3\cdot5$. By the Sylow theorems $n_5 \mid 6$, $n_5 \equiv 1 \pmod 5$,
so $n_5 \in \{1, 6\}$; and $n_3 \mid 10$, $n_3 \equiv 1 \pmod 3$, so
$n_3 \in \{1, 10\}$. Distinct subgroups of prime order meet trivially, so if
$n_5 = 6$ and $n_3 = 10$ there would be $6\cdot 4 = 24$ elements of order $5$
and $10 \cdot 2 = 20$ of order $3$, more than $30$. So some Sylow $3$-subgroup
or Sylow $5$-subgroup is normal.

Let $P_3$ and $P_5$ be Sylow subgroups of orders $3$ and $5$, one of them
normal. Then $H = P_3P_5$ is a subgroup, of order $15$ because
$P_3 \cap P_5 = \{e\}$. It has index $2$, so it is normal, and it is cyclic
(every group of order $15$ is). A cyclic group has exactly one subgroup of each
order dividing its order, so $P_5$ is the only subgroup of order $5$ in $H$.
For $g \in G$, $gP_5g^{-1} \subseteq gHg^{-1} = H$ has order $5$, hence equals
$P_5$. So $P_5$ is normal in $G$.

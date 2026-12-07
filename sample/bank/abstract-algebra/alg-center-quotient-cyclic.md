---
id: alg-center-quotient-cyclic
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

Let $Z(G)$ be the centre of a group $G$. Prove that if $G/Z(G)$ is cyclic,
then $G$ is abelian.

## Hints

If $gZ(G)$ generates $G/Z(G)$, every element of $G$ has the form $g^k z$ with
$k \in \mathbb{Z}$ and $z \in Z(G)$.

## Solution

Write $Z = Z(G)$ and let $G/Z = \langle gZ\rangle$. Every $x \in G$ lies in some
coset $g^kZ$, so $x = g^kz$ with $z \in Z$. For $x = g^kz$ and $y = g^lw$
($z, w \in Z$), since $z, w$ are central and powers of $g$ commute,
$$xy = g^kzg^lw = g^{k+l}zw = g^lwg^kz = yx.$$

## Notes

So $G/Z(G)$ is never a nontrivial cyclic group: if it is cyclic, then $G$ is
abelian and $G/Z(G)$ is trivial.

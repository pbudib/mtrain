---
id: alg-galois-group-cube-root
topics: [algebra.galois, algebra.fields]
type: short-answer
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["6"]
---

## Problem

Let $K$ be the splitting field of $x^3 - 2$ over $\mathbb{Q}$. What is the
order of the Galois group $\operatorname{Gal}(K/\mathbb{Q})$?

## Hints

1. The roots are $\sqrt[3]2$, $\omega\sqrt[3]2$, $\omega^2\sqrt[3]2$ with
   $\omega = e^{2\pi i/3}$, so $K = \mathbb{Q}(\sqrt[3]2, \omega)$.
2. Use the tower $\mathbb{Q} \subseteq \mathbb{Q}(\sqrt[3]2) \subseteq K$.

## Answer

$6$ (the group is isomorphic to $S_3$).

## Solution

$K = \mathbb{Q}(\sqrt[3]2, \omega)$. We have $[\mathbb{Q}(\sqrt[3]2):\mathbb{Q}] = 3$.
Since $\mathbb{Q}(\sqrt[3]2) \subset \mathbb{R}$ and $\omega \notin \mathbb{R}$
is a root of $x^2 + x + 1$, we get $[K : \mathbb{Q}(\sqrt[3]2)] = 2$. So
$[K : \mathbb{Q}] = 6$, and since $K$ is the splitting field of a separable
polynomial, $|\operatorname{Gal}(K/\mathbb{Q})| = [K:\mathbb{Q}] = 6$. The group
permutes the three roots faithfully, so it is isomorphic to $S_3$.

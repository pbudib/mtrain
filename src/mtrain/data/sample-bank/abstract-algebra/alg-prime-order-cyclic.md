---
id: alg-prime-order-cyclic
topics: [algebra.groups]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that every group of prime order $p$ is cyclic.

## Hints

Take any $g \neq e$ and apply Lagrange's theorem to $\langle g\rangle$.

## Solution

Let $|G| = p$ and choose $g \ne e$ (possible since $p \ge 2$). By Lagrange's
theorem $|\langle g\rangle|$ divides $p$, and it is greater than $1$, so it
equals $p$. Hence $\langle g\rangle = G$.

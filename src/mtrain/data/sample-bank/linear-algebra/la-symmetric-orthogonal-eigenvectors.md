---
id: la-symmetric-orthogonal-eigenvectors
topics: [algebra.linear]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $A$ be a real symmetric matrix. Prove that eigenvectors of $A$ for
distinct eigenvalues are orthogonal.

## Hints

Compute $\langle Au, v\rangle$ in two ways, using $\langle Au, v\rangle = \langle u, Av\rangle$.

## Solution

Let $Au = \lambda u$ and $Av = \mu v$ with $\lambda \ne \mu$. With the standard
inner product, symmetry gives $\langle Au, v\rangle = (Au)^{T}v = u^{T}A v = \langle u, Av\rangle$.
Hence $\lambda\langle u, v\rangle = \mu\langle u, v\rangle$, so
$(\lambda - \mu)\langle u, v\rangle = 0$ and $\langle u, v\rangle = 0$.

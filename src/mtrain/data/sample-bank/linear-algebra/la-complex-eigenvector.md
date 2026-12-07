---
id: la-complex-eigenvector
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

Let $V \neq \{0\}$ be a finite-dimensional complex vector space and
$T: V \to V$ linear. Prove that $T$ has an eigenvector.

## Hints

Use the fundamental theorem of algebra on the characteristic polynomial.

## Solution

Choose a basis and let $A$ be the matrix of $T$, of size $n = \dim V \ge 1$.
The characteristic polynomial $\det(xI - A)$ has degree $n \ge 1$, so by the
fundamental theorem of algebra it has a root $\lambda \in \mathbb{C}$. Then
$\det(\lambda I - A) = 0$, so $T - \lambda I$ is not injective: there is
$v \ne 0$ with $Tv = \lambda v$.

## Notes

Over $\mathbb{R}$ the statement fails: the rotation of $\mathbb{R}^2$ by
$90^\circ$ has no eigenvector.

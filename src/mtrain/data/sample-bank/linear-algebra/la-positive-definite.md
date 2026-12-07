---
id: la-positive-definite
topics: [algebra.linear]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

For which real numbers $a$ is the matrix
$$\begin{pmatrix} 1 & a & 0 \\ a & 1 & a \\ 0 & a & 1 \end{pmatrix}$$
positive definite?

## Hints

Use Sylvester's criterion: a real symmetric matrix is positive definite if and
only if all its leading principal minors are positive.

## Answer

Exactly when $|a| < \dfrac{1}{\sqrt2}$.

## Solution

The leading principal minors are
$$1, \qquad 1 - a^2, \qquad \det = 1\cdot(1 - a^2) - a\cdot(a - 0) = 1 - 2a^2.$$
All are positive exactly when $a^2 < \frac12$ (which implies $a^2 < 1$), that
is $|a| < \frac{1}{\sqrt 2}$.

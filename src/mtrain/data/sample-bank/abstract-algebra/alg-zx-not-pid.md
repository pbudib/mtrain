---
id: alg-zx-not-pid
topics: [algebra.rings]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that the ideal $(2, x)$ of $\mathbb{Z}[x]$ is not principal. Hence
$\mathbb{Z}[x]$ is not a principal ideal domain.

## Hints

1. $(2, x)$ consists of the polynomials with even constant term.
2. If $(2, x) = (f)$, then $f$ divides $2$; what can $f$ be?

## Solution

$I = (2, x) = \{2g + xh\}$ is the set of integer polynomials with even constant
term. In particular $1 \notin I$. Suppose $I = (f)$. Since $2 \in I$, $2 = fg$
for some $g$; comparing degrees, $f$ is a constant dividing $2$, so
$f \in \{\pm1, \pm2\}$. If $f = \pm1$, then $I = \mathbb{Z}[x] \ni 1$, which is
false. If $f = \pm 2$, every element of $I$ has even coefficients, but
$x \in I$. Both cases are impossible, so $I$ is not principal.

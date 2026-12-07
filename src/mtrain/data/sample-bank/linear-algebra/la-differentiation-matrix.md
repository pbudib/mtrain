---
id: la-differentiation-matrix
topics: [algebra.linear]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $P_3$ be the space of real polynomials of degree at most $3$, and
$D: P_3 \to P_3$ the differentiation map $Dp = p'$.

(a) Write the matrix of $D$ in the basis $1, x, x^2, x^3$.

(b) Show that $D^4 = 0$, and find the eigenvalues and eigenvectors of $D$.

## Answer

(a) $\begin{pmatrix} 0 & 1 & 0 & 0 \\ 0 & 0 & 2 & 0 \\ 0 & 0 & 0 & 3 \\ 0 & 0 & 0 & 0\end{pmatrix}$

(b) The only eigenvalue is $0$; the eigenvectors are the nonzero constant
polynomials.

## Solution

(a) $D1 = 0$, $Dx = 1$, $Dx^2 = 2x$, $Dx^3 = 3x^2$; these coordinate vectors
are the columns of the matrix above.

(b) Differentiating a polynomial of degree at most $3$ four times gives $0$,
so $D^4 = 0$. If $Dp = \lambda p$ with $p \ne 0$, then
$0 = D^4p = \lambda^4 p$, so $\lambda = 0$. The eigenvectors for $0$ are the
nonzero $p$ with $p' = 0$, the nonzero constants.

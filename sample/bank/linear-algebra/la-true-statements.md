---
id: la-true-statements
topics: [algebra.linear]
type: multiple-select
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [a, c, e]
---

## Problem

Let $A$ and $B$ be real $n \times n$ matrices, $n \ge 2$. Which of the
following statements are always true? Select all that apply.

## Choices

- (a) $\det(AB) = \det A \cdot \det B$.
- (b) $\det(A + B) = \det A + \det B$.
- (c) $A$ and $A^{T}$ have the same eigenvalues.
- (d) Every real square matrix is diagonalisable over $\mathbb{C}$.
- (e) If $A^2 = A$, then every eigenvalue of $A$ is $0$ or $1$.

## Answer

(a), (c) and (e).

## Solution

- (a) True: the determinant is multiplicative.
- (b) False: for $A = B = I$, $\det(2I) = 2^n \neq 2$.
- (c) True: $\det(A^{T} - \lambda I) = \det\big((A - \lambda I)^{T}\big) = \det(A - \lambda I)$,
  so they have the same characteristic polynomial.
- (d) False: $\begin{pmatrix} 0 & 1 \\ 0 & 0\end{pmatrix}$ (padded with zeros
  for larger $n$) is nonzero but has only the eigenvalue $0$, so it is not
  diagonalisable.
- (e) True: if $Av = \lambda v$ with $v \ne 0$, then
  $\lambda v = Av = A^2 v = \lambda^2 v$, so $\lambda^2 = \lambda$.

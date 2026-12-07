---
id: la-ab-ba-charpoly
topics: [algebra.linear]
type: proof
difficulty: 4
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $A$ and $B$ be $n \times n$ matrices over a field. Prove that $AB$ and
$BA$ have the same characteristic polynomial.

## Hints

1. If $A$ is invertible, then $BA = A^{-1}(AB)A$.
2. In general, compare the $2n \times 2n$ matrices
   $\begin{pmatrix} AB & 0 \\ B & 0\end{pmatrix}$ and
   $\begin{pmatrix} 0 & 0 \\ B & BA\end{pmatrix}$.
3. Both products with $\begin{pmatrix} I & A \\ 0 & I\end{pmatrix}$ (on the right
   of the first, on the left of the second) give the same matrix.

## Solution

Let $X = \begin{pmatrix} I & A \\ 0 & I\end{pmatrix}$, which is invertible, and
$$M = \begin{pmatrix} AB & 0 \\ B & 0\end{pmatrix}, \qquad
N = \begin{pmatrix} 0 & 0 \\ B & BA\end{pmatrix}.$$
Block multiplication gives
$$MX = \begin{pmatrix} AB & ABA \\ B & BA\end{pmatrix} = XN,$$
so $N = X^{-1}MX$ and $M$, $N$ have the same characteristic polynomial. Both are
block triangular, so
$$\det(xI - M) = \det(xI - AB)\,x^n, \qquad \det(xI - N) = x^n \det(xI - BA).$$
Hence $x^n\det(xI - AB) = x^n\det(xI - BA)$ as polynomials, and cancelling
$x^n$ (polynomials over a field have no zero divisors) gives the result.

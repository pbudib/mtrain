---
id: la-matrix-power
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

Let
$$A = \begin{pmatrix} 4 & -2 \\ 1 & 1 \end{pmatrix}.$$
Find a formula for $A^n$, $n \ge 1$.

## Hints

1. The eigenvalues of $A$ are $2$ and $3$.
2. With eigenvectors as the columns of $P$, $A = PDP^{-1}$ and
   $A^n = PD^nP^{-1}$.

## Answer

$$A^n = \begin{pmatrix} 2\cdot 3^n - 2^n & 2^{n+1} - 2\cdot 3^n \\ 3^n - 2^n & 2^{n+1} - 3^n \end{pmatrix}$$

## Solution

The characteristic polynomial is $\lambda^2 - 5\lambda + 6 = (\lambda-2)(\lambda-3)$.
Eigenvectors: $(1,1)$ for $2$ and $(2,1)$ for $3$. With
$$P = \begin{pmatrix} 1 & 2 \\ 1 & 1\end{pmatrix}, \quad
P^{-1} = \begin{pmatrix} -1 & 2 \\ 1 & -1\end{pmatrix}, \quad
D = \begin{pmatrix} 2 & 0 \\ 0 & 3\end{pmatrix},$$
we get
$$A^n = PD^nP^{-1} = \begin{pmatrix} 2^n & 2\cdot 3^n \\ 2^n & 3^n\end{pmatrix}
\begin{pmatrix} -1 & 2 \\ 1 & -1\end{pmatrix}
= \begin{pmatrix} 2\cdot 3^n - 2^n & 2^{n+1} - 2\cdot 3^n \\ 3^n - 2^n & 2^{n+1} - 3^n \end{pmatrix}.$$
For $n = 1$ this gives back $A$.

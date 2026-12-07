---
id: la-eigen-2x2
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

Find the eigenvalues and eigenvectors of
$$A = \begin{pmatrix} 2 & 1 \\ 1 & 2 \end{pmatrix}.$$

## Hints

The characteristic polynomial is $\det(A - \lambda I) = (2 - \lambda)^2 - 1$.

## Answer

$\lambda = 1$ with eigenvectors the nonzero multiples of $(1, -1)$;
$\lambda = 3$ with eigenvectors the nonzero multiples of $(1, 1)$.

## Solution

$(2-\lambda)^2 - 1 = (\lambda - 1)(\lambda - 3)$, so the eigenvalues are $1$
and $3$. For $\lambda = 1$, $A - I = \begin{pmatrix} 1 & 1 \\ 1 & 1\end{pmatrix}$
has kernel spanned by $(1,-1)$. For $\lambda = 3$,
$A - 3I = \begin{pmatrix} -1 & 1 \\ 1 & -1\end{pmatrix}$ has kernel spanned by
$(1,1)$.

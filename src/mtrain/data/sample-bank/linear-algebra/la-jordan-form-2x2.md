---
id: la-jordan-form-2x2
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

Find the Jordan form $J$ of
$$A = \begin{pmatrix} 3 & 1 \\ -1 & 1 \end{pmatrix}$$
and an invertible matrix $P$ with $P^{-1}AP = J$.

## Hints

1. The characteristic polynomial is $(\lambda - 2)^2$.
2. $A - 2I \neq 0$, so $A$ is not diagonalisable. Pick $v_2$ with
   $(A - 2I)v_2 \neq 0$ and set $v_1 = (A - 2I)v_2$.

## Answer

$J = \begin{pmatrix} 2 & 1 \\ 0 & 2\end{pmatrix}$, for example with
$P = \begin{pmatrix} 1 & 1 \\ -1 & 0\end{pmatrix}$.

## Solution

$\operatorname{tr} A = 4$ and $\det A = 4$, so the characteristic polynomial
is $\lambda^2 - 4\lambda + 4 = (\lambda-2)^2$. Since
$A - 2I = \begin{pmatrix} 1 & 1 \\ -1 & -1\end{pmatrix} \ne 0$, $A$ is not
$2I$, so $J = \begin{pmatrix} 2 & 1 \\ 0 & 2\end{pmatrix}$.

Take $v_2 = (1, 0)$ and $v_1 = (A - 2I)v_2 = (1, -1)$; then $Av_1 = 2v_1$
(because $(A-2I)^2 = 0$) and $Av_2 = v_1 + 2v_2$. So with $P = (v_1\;v_2)$,
$$AP = \begin{pmatrix} 2 & 3 \\ -2 & -1\end{pmatrix} = PJ.$$

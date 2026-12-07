---
id: la-inverse-2x2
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

Find the inverse of
$$A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}.$$

## Hints

For $ad - bc \neq 0$,
$\begin{pmatrix} a & b \\ c & d\end{pmatrix}^{-1} = \frac{1}{ad - bc}\begin{pmatrix} d & -b \\ -c & a\end{pmatrix}$.

## Answer

$$A^{-1} = \begin{pmatrix} -2 & 1 \\ \tfrac32 & -\tfrac12 \end{pmatrix}$$

## Solution

$\det A = 4 - 6 = -2$, so
$$A^{-1} = -\frac12\begin{pmatrix} 4 & -2 \\ -3 & 1\end{pmatrix}
= \begin{pmatrix} -2 & 1 \\ \tfrac32 & -\tfrac12 \end{pmatrix}.$$
Check: $\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}\begin{pmatrix} -2 & 1 \\ \tfrac32 & -\tfrac12 \end{pmatrix}
= \begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}$.

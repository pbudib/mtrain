---
id: la-ab-ba-not-similar
topics: [algebra.linear]
type: counterexample
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Find $2 \times 2$ matrices $A$ and $B$ such that $AB$ and $BA$ are not
similar.

## Hints

Look for $A, B$ with $AB \ne 0$ but $BA = 0$: the only matrix similar to $0$
is $0$ itself.

## Answer

$A = \begin{pmatrix} 1 & 0 \\ 0 & 0\end{pmatrix}$,
$B = \begin{pmatrix} 0 & 1 \\ 0 & 0\end{pmatrix}$.

## Solution

With these matrices,
$$AB = \begin{pmatrix} 0 & 1 \\ 0 & 0\end{pmatrix}, \qquad
BA = \begin{pmatrix} 0 & 0 \\ 0 & 0\end{pmatrix}.$$
If $AB = P\,(BA)\,P^{-1}$ for an invertible $P$, then $AB = 0$, which is false.
So $AB$ and $BA$ are not similar.

## Notes

They always have the same characteristic polynomial (see
`la-ab-ba-charpoly`), and if $A$ or $B$ is invertible they are similar.

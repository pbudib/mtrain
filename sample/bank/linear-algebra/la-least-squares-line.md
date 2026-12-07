---
id: la-least-squares-line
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

Find the least-squares line $y = a + bx$ for the data points
$$(0, 1), \quad (1, 3), \quad (2, 4), \quad (3, 4).$$

## Hints

Solve the normal equations $X^{T}X \begin{pmatrix} a \\ b \end{pmatrix} = X^{T} y$,
where the rows of $X$ are $(1, x_i)$.

## Answer

$y = \tfrac32 + x$

## Solution

Here $X^{T}X = \begin{pmatrix} 4 & 6 \\ 6 & 14 \end{pmatrix}$ and
$X^{T}y = \begin{pmatrix} 12 \\ 23 \end{pmatrix}$, since
$\sum y_i = 12$ and $\sum x_i y_i = 0 + 3 + 8 + 12 = 23$. The system
$$4a + 6b = 12, \qquad 6a + 14b = 23$$
gives $a = 3 - \frac32 b$, then $18 + 5b = 23$, so $b = 1$ and $a = \frac32$.

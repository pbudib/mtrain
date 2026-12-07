---
id: la-vandermonde
title: The Vandermonde determinant
topics: [algebra.linear]
type: proof
difficulty: 3
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Vandermonde determinant
---

## Problem

Prove that for any $x_1, \dots, x_n$ in a field,
$$\det\begin{pmatrix}
1 & x_1 & x_1^2 & \cdots & x_1^{n-1} \\
1 & x_2 & x_2^2 & \cdots & x_2^{n-1} \\
\vdots & \vdots & \vdots & & \vdots \\
1 & x_n & x_n^2 & \cdots & x_n^{n-1}
\end{pmatrix} = \prod_{1 \le i < j \le n} (x_j - x_i).$$

## Hints

1. Use induction on $n$.
2. For $j = n, n-1, \dots, 2$ in this order, subtract $x_1$ times column $j-1$
   from column $j$.
3. Row $i$ then becomes $\big(1,\ (x_i - x_1),\ x_i(x_i - x_1),\ \dots,\ x_i^{n-2}(x_i - x_1)\big)$.

## Solution

Write $V(x_1, \dots, x_n)$ for the determinant; for $n = 1$ it is $1$, the empty
product. Let $n \ge 2$. Replacing column $j$ by (column $j$) $- x_1\cdot$(column $j-1$),
for $j = n$ down to $2$, does not change the determinant, and turns the entry
$x_i^{j-1}$ into $x_i^{j-1} - x_1x_i^{j-2} = x_i^{j-2}(x_i - x_1)$. The first
row becomes $(1, 0, \dots, 0)$. Expanding along it, and taking the factor
$x_i - x_1$ out of row $i$ for $i = 2, \dots, n$,
$$V(x_1,\dots,x_n) = \prod_{i=2}^{n}(x_i - x_1)\; V(x_2, \dots, x_n).$$
By induction $V(x_2,\dots,x_n) = \prod_{2 \le i < j \le n}(x_j - x_i)$, which
gives the formula.

## Notes

A consequence: the matrix is invertible exactly when the $x_i$ are distinct,
so there is a unique polynomial of degree less than $n$ through $n$ points
with distinct abscissae.

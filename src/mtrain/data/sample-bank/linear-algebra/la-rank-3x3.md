---
id: la-rank-3x3
topics: [algebra.linear]
type: short-answer
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["2"]
---

## Problem

What is the rank of
$$\begin{pmatrix} 1 & 2 & 3 \\ 4 & 5 & 6 \\ 7 & 8 & 9 \end{pmatrix}?$$

## Answer

$2$

## Solution

Subtracting the first row from the second and third rows gives rows
$(1,2,3)$, $(3,3,3)$, $(6,6,6)$. The last row is twice the second, and the
first two are not proportional. So the rank is $2$. (Equivalently: the
middle row is the average of the other two, and the first two rows are
independent.)

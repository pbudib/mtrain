---
id: la-nilpotent-inverse
topics: [algebra.linear]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $N$ be a square matrix with $N^k = 0$ for some $k \ge 1$. Prove that
$I - N$ is invertible, with inverse $I + N + N^2 + \cdots + N^{k-1}$.

## Hints

Think of the geometric series $\frac{1}{1-x} = 1 + x + x^2 + \cdots$, and
multiply out.

## Solution

Let $S = I + N + \cdots + N^{k-1}$. Then
$$(I - N)S = (I + N + \cdots + N^{k-1}) - (N + N^2 + \cdots + N^k) = I - N^k = I,$$
and in the same way $S(I - N) = I$. Hence $I - N$ is invertible with inverse $S$.

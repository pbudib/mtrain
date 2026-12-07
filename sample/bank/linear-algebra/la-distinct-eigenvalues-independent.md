---
id: la-distinct-eigenvalues-independent
topics: [algebra.linear]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $T$ be a linear operator on a vector space $V$, and let $v_1, \dots, v_k$
be eigenvectors of $T$ for pairwise distinct eigenvalues
$\lambda_1, \dots, \lambda_k$. Prove that $v_1, \dots, v_k$ are linearly
independent.

## Hints

1. Use induction on $k$.
2. Apply $T - \lambda_k I$ to a relation $c_1 v_1 + \cdots + c_k v_k = 0$.

## Solution

Induction on $k$. For $k = 1$, $v_1 \ne 0$ is independent. Suppose the claim
holds for $k - 1$ vectors and $c_1 v_1 + \cdots + c_k v_k = 0$. Applying
$T - \lambda_k I$, which sends $v_i$ to $(\lambda_i - \lambda_k)v_i$, gives
$$\sum_{i=1}^{k-1} c_i(\lambda_i - \lambda_k) v_i = 0.$$
By the induction hypothesis $c_i(\lambda_i - \lambda_k) = 0$ for $i < k$, and
since $\lambda_i \ne \lambda_k$, $c_i = 0$ for $i < k$. Then $c_k v_k = 0$ with
$v_k \neq 0$, so $c_k = 0$.

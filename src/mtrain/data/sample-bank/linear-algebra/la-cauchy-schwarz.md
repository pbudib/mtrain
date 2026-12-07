---
id: la-cauchy-schwarz
title: The Cauchy–Schwarz inequality
topics: [algebra.linear]
type: proof
difficulty: 2
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Cauchy–Schwarz inequality
---

## Problem

Let $V$ be a real inner product space. Prove that
$$|\langle u, v\rangle| \le \|u\|\,\|v\| \qquad \text{for all } u, v \in V,$$
with equality if and only if $u$ and $v$ are linearly dependent.

## Hints

1. If $v \neq 0$, expand $0 \le \langle u - tv, u - tv\rangle$ for real $t$.
2. Choose $t = \langle u, v\rangle / \|v\|^2$.

## Solution

If $v = 0$ both sides are $0$, and $u, v$ are dependent. Let $v \ne 0$ and
$t = \langle u, v\rangle/\|v\|^2$. Then
$$0 \le \|u - tv\|^2 = \|u\|^2 - 2t\langle u,v\rangle + t^2\|v\|^2
= \|u\|^2 - \frac{\langle u,v\rangle^2}{\|v\|^2},$$
so $\langle u,v\rangle^2 \le \|u\|^2\|v\|^2$. Equality holds exactly when
$u - tv = 0$. If $u, v$ are dependent with $v \ne 0$, then $u = sv$ for some $s$,
and both sides equal $|s|\,\|v\|^2$. Conversely, equality forces
$u = tv$. So equality holds if and only if $u$ and $v$ are dependent.

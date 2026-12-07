---
id: an-dirichlet-function
topics: [analysis.real]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f: [0,1] \to \mathbb{R}$ be $1$ at rational points and $0$ at irrational
points. Prove that $f$ is not Riemann integrable.

## Hints

Every interval of positive length contains both rational and irrational
numbers. What are the upper and lower sums?

## Solution

Let $P$ be any partition of $[0, 1]$. Each subinterval of $P$ has positive
length and so contains a rational and an irrational number; the supremum of
$f$ on it is $1$ and the infimum is $0$. Hence the upper sum is $U(f, P) = 1$
and the lower sum is $L(f, P) = 0$ for every $P$. The upper and lower integrals
are $1$ and $0$, which differ, so $f$ is not Riemann integrable.

---
id: alg-zn-field
topics: [algebra.rings, algebra.fields, number-theory]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $n \ge 2$. Prove that $\mathbb{Z}/n\mathbb{Z}$ is a field if and only if
$n$ is prime.

## Hints

1. If $n = ab$ with $1 < a, b < n$, look at $\bar a\,\bar b$.
2. If $n = p$ is prime and $p \nmid a$, use Bézout's identity.

## Solution

If $n = ab$ with $1 < a, b < n$, then $\bar a \neq 0$, $\bar b \ne 0$ but
$\bar a\bar b = \bar n = 0$; a field has no zero divisors, so
$\mathbb{Z}/n\mathbb{Z}$ is not a field.

If $n = p$ is prime, $\mathbb{Z}/p\mathbb{Z}$ is a commutative ring with
$\bar 1 \ne \bar 0$. For $\bar a \neq 0$, $p \nmid a$, so $\gcd(a, p) = 1$ and
there are integers $x, y$ with $ax + py = 1$. Then $\bar a\,\bar x = \bar 1$.
So every nonzero element is invertible, and $\mathbb{Z}/p\mathbb{Z}$ is a field.

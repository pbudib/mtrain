---
id: an-sqrt2-irrational
title: The irrationality of √2
topics: [analysis.real, number-theory]
type: proof
difficulty: 1
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: Known since antiquity
---

## Problem

Prove that there is no rational number $q$ with $q^2 = 2$.

## Hints

Suppose $q = a/b$ in lowest terms and show that $a$ and $b$ are both even.

## Solution

Suppose $q = a/b$ with integers $a, b$, $b > 0$, and $\gcd(a,b) = 1$, and
$q^2 = 2$. Then $a^2 = 2b^2$, so $a^2$ is even, and hence $a$ is even (the
square of an odd number is odd). Write $a = 2c$; then $4c^2 = 2b^2$, so
$b^2 = 2c^2$ and $b$ is even too. This contradicts $\gcd(a, b) = 1$.

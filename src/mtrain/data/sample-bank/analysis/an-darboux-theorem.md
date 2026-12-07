---
id: an-darboux-theorem
title: Darboux's theorem
topics: [analysis.real]
type: proof
difficulty: 4
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: Darboux's theorem
---

## Problem

Let $f$ be differentiable on $[a, b]$ (one-sided at the endpoints), and let
$c$ be a number strictly between $f'(a)$ and $f'(b)$. Prove that $f'(x) = c$
for some $x \in (a, b)$, even though $f'$ need not be continuous.

## Hints

1. Assume $f'(a) < c < f'(b)$ and consider $g(x) = f(x) - cx$.
2. $g$ attains a minimum on $[a, b]$. Why can it not be at $a$ or at $b$?

## Solution

Assume $f'(a) < c < f'(b)$ (otherwise replace $f$ by $-f$ and $c$ by $-c$). Let
$g(x) = f(x) - cx$, so $g'(a) < 0 < g'(b)$. As $g$ is continuous on $[a,b]$, it
attains a minimum at some $x_0$.

Since $g'(a) = \lim_{t\to a^+}\frac{g(t) - g(a)}{t - a} < 0$, we have
$g(t) < g(a)$ for $t > a$ close to $a$; so $x_0 \ne a$. Since
$g'(b) = \lim_{t\to b^-}\frac{g(t)-g(b)}{t-b} > 0$ and $t - b < 0$, we have
$g(t) < g(b)$ for $t < b$ close to $b$; so $x_0 \ne b$. Hence $x_0$ is an
interior minimum, $g'(x_0) = 0$, and $f'(x_0) = c$.

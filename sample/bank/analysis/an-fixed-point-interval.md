---
id: an-fixed-point-interval
topics: [analysis.real]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $f: [0, 1] \to [0, 1]$ be continuous. Prove that $f$ has a fixed point:
there is $c \in [0,1]$ with $f(c) = c$.

## Hints

Apply the intermediate value theorem to $g(x) = f(x) - x$.

## Solution

Let $g(x) = f(x) - x$, which is continuous on $[0,1]$. Since $f$ takes values
in $[0,1]$, $g(0) = f(0) \ge 0$ and $g(1) = f(1) - 1 \le 0$. By the
intermediate value theorem $g(c) = 0$ for some $c \in [0,1]$, that is
$f(c) = c$.

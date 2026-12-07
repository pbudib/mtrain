---
id: an-heine-cantor
title: The Heine–Cantor theorem
topics: [analysis.real]
type: proof
difficulty: 3
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Heine–Cantor theorem
---

## Problem

Prove that a continuous function $f: [a, b] \to \mathbb{R}$ is uniformly
continuous.

## Hints

1. Argue by contradiction: negate uniform continuity to get sequences
   $x_n, y_n$ with $|x_n - y_n| < 1/n$ but $|f(x_n) - f(y_n)| \ge \varepsilon$.
2. Use the Bolzano–Weierstrass theorem.

## Solution

Suppose not. Then there is $\varepsilon > 0$ such that for each $n$ there are
$x_n, y_n \in [a,b]$ with $|x_n - y_n| < 1/n$ and $|f(x_n) - f(y_n)| \ge \varepsilon$.
By Bolzano–Weierstrass, a subsequence $x_{n_k}$ converges to some $c$, and
$c \in [a, b]$ because the interval is closed. Then $y_{n_k} \to c$ as well,
since $|y_{n_k} - x_{n_k}| < 1/n_k$. By continuity of $f$ at $c$,
$f(x_{n_k}) - f(y_{n_k}) \to f(c) - f(c) = 0$, contradicting
$|f(x_{n_k}) - f(y_{n_k})| \ge \varepsilon$.

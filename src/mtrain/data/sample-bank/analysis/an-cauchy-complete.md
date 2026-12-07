---
id: an-cauchy-complete
topics: [analysis.sequences-series, analysis.real]
type: proof
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that every Cauchy sequence of real numbers converges. You may use the
Bolzano–Weierstrass theorem.

## Hints

1. A Cauchy sequence is bounded.
2. If a Cauchy sequence has a subsequence converging to $L$, the whole
   sequence converges to $L$.

## Solution

Let $(a_n)$ be Cauchy. With $\varepsilon = 1$ there is $N_0$ such that
$|a_n - a_{N_0}| < 1$ for $n \ge N_0$, so the sequence is bounded by
$\max\{|a_1|, \dots, |a_{N_0}|, |a_{N_0}| + 1\}$. By Bolzano–Weierstrass a
subsequence $a_{n_k}$ converges to some $L$.

Let $\varepsilon > 0$. Choose $N$ with $|a_m - a_n| < \varepsilon/2$ for
$m, n \ge N$, and then $k$ with $n_k \ge N$ and $|a_{n_k} - L| < \varepsilon/2$.
For $n \ge N$,
$$|a_n - L| \le |a_n - a_{n_k}| + |a_{n_k} - L| < \varepsilon.$$
So $a_n \to L$.

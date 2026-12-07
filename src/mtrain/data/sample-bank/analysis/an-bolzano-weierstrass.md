---
id: an-bolzano-weierstrass
title: The Bolzano–Weierstrass theorem
topics: [analysis.sequences-series, analysis.real]
type: proof
difficulty: 2
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Bolzano–Weierstrass theorem
---

## Problem

Prove that every bounded sequence of real numbers has a convergent
subsequence. You may use the monotone convergence theorem.

## Hints

1. Call $n$ a *peak* if $a_n \ge a_m$ for all $m > n$.
2. Show that every sequence has a monotone subsequence, considering whether
   there are infinitely many peaks or finitely many.

## Solution

We show that every real sequence $(a_n)$ has a monotone subsequence; if the
sequence is bounded, that subsequence converges by the monotone convergence
theorem.

Call $n$ a peak if $a_n \ge a_m$ for every $m > n$.

- If there are infinitely many peaks $n_1 < n_2 < \cdots$, then
  $a_{n_1} \ge a_{n_2} \ge \cdots$ is a non-increasing subsequence.
- If there are finitely many, choose $n_1$ larger than all of them. Since
  $n_1$ is not a peak, there is $n_2 > n_1$ with $a_{n_2} > a_{n_1}$; since
  $n_2$ is not a peak, there is $n_3 > n_2$ with $a_{n_3} > a_{n_2}$, and so on.
  This gives an increasing subsequence.

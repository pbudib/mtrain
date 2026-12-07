---
id: an-convergent-bounded
topics: [analysis.sequences-series]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that every convergent sequence of real numbers is bounded.

## Hints

Use the definition of convergence with $\varepsilon = 1$; only finitely many
terms are left over.

## Solution

Let $a_n \to L$. Taking $\varepsilon = 1$, there is $N$ such that
$|a_n - L| < 1$, hence $|a_n| < |L| + 1$, for all $n \ge N$. Then
$$|a_n| \le M := \max\{|a_1|, \dots, |a_{N-1}|, |L| + 1\} \quad\text{for all } n.$$

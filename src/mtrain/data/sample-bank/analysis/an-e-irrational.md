---
id: an-e-irrational
title: The irrationality of e
topics: [analysis.sequences-series, number-theory]
type: proof
difficulty: 3
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The irrationality of e
---

## Problem

Use the series
$$e = \sum_{k=0}^\infty \frac{1}{k!}$$
to prove that $e$ is irrational.

## Hints

1. Suppose $e = p/q$ with integers $p, q \ge 1$, and consider
   $x = q!\left(e - \sum_{k=0}^{q} \frac{1}{k!}\right)$.
2. Show that $x$ is an integer and that $0 < x < 1$.

## Solution

Suppose $e = p/q$ with positive integers $p, q$, and let
$$x = q!\left(e - \sum_{k=0}^{q}\frac{1}{k!}\right) = q!\,\frac pq - \sum_{k=0}^q \frac{q!}{k!}.$$
Both terms on the right are integers, so $x$ is an integer. Also
$$x = \sum_{k=q+1}^\infty \frac{q!}{k!} = \frac{1}{q+1} + \frac{1}{(q+1)(q+2)} + \cdots
< \sum_{j=1}^\infty \frac{1}{(q+1)^j} = \frac1q \le 1,$$
and $x > 0$. An integer strictly between $0$ and $1$ is impossible, so $e$ is
irrational.

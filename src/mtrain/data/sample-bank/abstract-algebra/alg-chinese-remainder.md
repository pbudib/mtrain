---
id: alg-chinese-remainder
title: Sunzi's remainder problem
topics: [number-theory, algebra.rings]
type: short-answer
difficulty: 1
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: Sunzi Suanjing (Master Sun's Mathematical Manual)
answer:
  accepted: ["23"]
---

## Problem

Find the smallest positive integer that leaves remainder $2$ when divided by
$3$, remainder $3$ when divided by $5$, and remainder $2$ when divided by $7$.

## Hints

1. The first and third conditions together say $x \equiv 2 \pmod{21}$.
2. Check $2, 23, 44, 65, 86$ against the condition modulo $5$.

## Answer

$23$

## Solution

Since $3$ and $7$ are coprime, $x \equiv 2 \pmod 3$ and $x \equiv 2 \pmod 7$
together mean $x \equiv 2 \pmod{21}$, so $x \in \{2, 23, 44, 65, 86, \dots\}$.
Modulo $5$ these are $2, 3, 4, 0, 1$; the first with remainder $3$ is $23$. By
the Chinese remainder theorem the solutions are exactly $x \equiv 23 \pmod{105}$.

## References

The problem appears in the *Sunzi Suanjing*, a Chinese mathematical text from
the 3rd to 5th century, and is the origin of the name "Chinese remainder
theorem".

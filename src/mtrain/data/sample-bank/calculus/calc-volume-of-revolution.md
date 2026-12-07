---
id: calc-volume-of-revolution
topics: [calculus.integral-applications]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["8\\pi", "8pi", "8π", "8 \\pi"]
---

## Problem

The region under the curve $y = \sqrt{x}$ for $0 \le x \le 4$ is rotated about
the $x$-axis. Find the volume of the solid obtained.

## Hints

Use discs: a slice at $x$ is a disc of radius $\sqrt{x}$.

## Answer

$8\pi$

## Solution

By the disc method,
$$V = \int_0^4 \pi\big(\sqrt{x}\big)^2\,dx = \pi\int_0^4 x\,dx = \pi\cdot\frac{16}{2} = 8\pi.$$

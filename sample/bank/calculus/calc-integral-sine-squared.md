---
id: calc-integral-sine-squared
topics: [calculus.integration-techniques]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["\\pi/4", "\\frac{\\pi}{4}", "pi/4", "π/4"]
---

## Problem

Compute
$$\int_0^{\pi/2} \sin^2 x \, dx.$$

## Hints

1. Use the identity $\sin^2 x = \frac{1 - \cos 2x}{2}$.
2. Alternatively: on $[0, \pi/2]$, the integrals of $\sin^2$ and $\cos^2$ are
   equal (substitute $x \mapsto \frac{\pi}{2} - x$), and they add up to
   $\pi/2$.

## Answer

$\dfrac{\pi}{4}$

## Solution

$$\int_0^{\pi/2}\sin^2 x\,dx = \int_0^{\pi/2}\frac{1-\cos 2x}{2}\,dx
= \left[\frac{x}{2} - \frac{\sin 2x}{4}\right]_0^{\pi/2} = \frac{\pi}{4}.$$

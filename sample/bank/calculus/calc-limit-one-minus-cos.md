---
id: calc-limit-one-minus-cos
topics: [calculus.limits]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["1/2", "0.5"]
---

## Problem

Compute
$$\lim_{x\to 0} \frac{1 - \cos x}{x^2}$$
without using L'Hôpital's rule.

## Hints

1. Multiply numerator and denominator by $1 + \cos x$.
2. The numerator becomes $1 - \cos^2 x = \sin^2 x$.

## Answer

$\tfrac12$

## Solution

For $0 < |x| < \pi$,
$$\frac{1-\cos x}{x^2} = \frac{(1-\cos x)(1+\cos x)}{x^2(1+\cos x)}
= \left(\frac{\sin x}{x}\right)^2 \cdot \frac{1}{1+\cos x}.$$
As $x\to 0$, $\frac{\sin x}{x} \to 1$ and $\frac{1}{1+\cos x} \to \frac12$, so the
limit is $\frac12$.

---
id: calc-discontinuous-derivative
topics: [calculus.derivatives, analysis.real]
type: counterexample
difficulty: 3
language: en
status: ok
source:
  category: classic
  reference: A classic example
---

## Problem

Give an example of a function $f: \mathbb{R} \to \mathbb{R}$ that is
differentiable at every point but whose derivative $f'$ is not continuous.
Justify your example.

## Hints

1. Try $f(x) = x^2 \sin(1/x)$ for $x \ne 0$, with $f(0) = 0$.
2. Compute $f'(0)$ from the definition, and $f'(x)$ for $x \neq 0$ by the usual
   rules.

## Answer

$f(x) = x^2\sin(1/x)$ for $x \neq 0$, $f(0) = 0$: $f'(0) = 0$, but $f'(x)$ has
no limit as $x \to 0$.

## Solution

Let $f(x) = x^2\sin(1/x)$ for $x \neq 0$ and $f(0) = 0$. For $x \ne 0$,
$$f'(x) = 2x\sin\frac1x - \cos\frac1x.$$
At $0$, $\left|\frac{f(h) - f(0)}{h}\right| = \left|h\sin\frac1h\right| \le |h| \to 0$,
so $f'(0) = 0$. Thus $f$ is differentiable everywhere. But
$f'$ is not continuous at $0$: along $x_k = \frac{1}{2k\pi} \to 0$ we get
$f'(x_k) = 0 - 1 = -1$, while $f'(0) = 0$.

## Notes

By Darboux's theorem a derivative cannot have a jump discontinuity, so any
such example must oscillate like this one.

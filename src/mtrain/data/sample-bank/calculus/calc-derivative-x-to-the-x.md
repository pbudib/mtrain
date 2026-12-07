---
id: calc-derivative-x-to-the-x
topics: [calculus.derivatives]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Find the derivative of $f(x) = x^x$ for $x > 0$.

## Hints

Write $x^x = e^{x\ln x}$, or differentiate $\ln f(x) = x \ln x$.

## Answer

$f'(x) = x^x(\ln x + 1)$

## Solution

For $x > 0$, $f(x) = e^{x \ln x}$. By the chain rule and the product rule,
$$f'(x) = e^{x\ln x}\cdot\frac{d}{dx}(x\ln x) = x^x\left(\ln x + x\cdot\frac1x\right)
= x^x(\ln x + 1).$$

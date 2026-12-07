---
id: calc-maclaurin-exp-sin
topics: [calculus.series]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Find the Maclaurin polynomial of degree $3$ of $f(x) = e^x \sin x$.

## Hints

Multiply the known expansions $e^x = 1 + x + \frac{x^2}{2} + \frac{x^3}{6} + \cdots$
and $\sin x = x - \frac{x^3}{6} + \cdots$, keeping terms up to $x^3$.

## Answer

$x + x^2 + \dfrac{x^3}{3}$

## Solution

Up to terms of degree $3$,
$$\left(1 + x + \frac{x^2}{2}\right)\left(x - \frac{x^3}{6}\right)
= x + x^2 + \frac{x^3}{2} - \frac{x^3}{6} + O(x^4) = x + x^2 + \frac{x^3}{3} + O(x^4).$$
Since the Maclaurin polynomial is the truncation of the series, it is
$x + x^2 + \frac{x^3}{3}$. (Directly: $f(0) = 0$, $f'(0) = 1$, $f''(0) = 2$,
$f'''(0) = 2$, and $\frac{2}{3!} = \frac13$.)

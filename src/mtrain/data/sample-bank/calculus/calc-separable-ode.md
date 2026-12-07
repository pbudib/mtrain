---
id: calc-separable-ode
topics: [calculus.differential-equations, ode]
type: computation
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Solve the initial value problem $y' = xy$, $y(0) = 2$.

## Hints

Separate variables: $\dfrac{dy}{y} = x\,dx$.

## Answer

$y = 2e^{x^2/2}$

## Solution

Where $y \neq 0$, $\frac{y'}{y} = x$, so $\ln|y| = \frac{x^2}{2} + C$ and
$y = K e^{x^2/2}$. The condition $y(0) = 2$ gives $K = 2$. So
$y = 2e^{x^2/2}$; it never vanishes, and it satisfies $y' = x\cdot 2e^{x^2/2} = xy$.
By uniqueness of solutions for this linear equation, it is the only one.

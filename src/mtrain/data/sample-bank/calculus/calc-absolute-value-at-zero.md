---
id: calc-absolute-value-at-zero
topics: [calculus.derivatives, calculus.limits]
type: multiple-choice
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [B]
---

## Problem

Let $f(x) = |x|$. Which statement about $f$ at $x = 0$ is true?

## Choices

- (A) $f$ is continuous and differentiable at $0$.
- (B) $f$ is continuous but not differentiable at $0$.
- (C) $f$ is differentiable but not continuous at $0$.
- (D) $f$ is neither continuous nor differentiable at $0$.

## Hints

Compare the one-sided limits of $\frac{f(h) - f(0)}{h}$ as $h \to 0^+$ and
$h \to 0^-$.

## Answer

(B)

## Solution

$f$ is continuous at $0$ because $\big||x| - 0\big| = |x| \to 0$. The difference
quotient is $\frac{|h|}{h}$, which equals $1$ for $h > 0$ and $-1$ for $h < 0$.
The one-sided limits differ, so $f'(0)$ does not exist. Choice (C) is
impossible in any case: differentiability at a point implies continuity there.

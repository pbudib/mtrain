---
id: calc-sine-lipschitz
topics: [calculus.derivative-applications]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  institution: mtrain
  examination: Sample Examination
  year: 2026
  question: 2
  reference: mtrain sample bank
---

## Problem

Prove that $|\sin a - \sin b| \le |a - b|$ for all real numbers $a$ and $b$.

## Hints

Apply the mean value theorem to $\sin$ on the interval between $a$ and $b$.

## Solution

If $a = b$ there is nothing to prove. Otherwise, by the mean value theorem
there is $c$ strictly between $a$ and $b$ with
$$\sin a - \sin b = \cos c\,(a - b).$$
Since $|\cos c| \le 1$, it follows that $|\sin a - \sin b| \le |a - b|$.

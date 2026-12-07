---
id: la-symmetric-real-eigenvalues
topics: [algebra.linear]
type: proof
difficulty: 2
language: en
status: ok
source:
  category: original
  institution: mtrain
  examination: Sample Examination
  year: 2026
  question: 4
  reference: mtrain sample bank
---

## Problem

Prove that every eigenvalue of a real symmetric matrix is real.

## Hints

1. Let $Av = \lambda v$ with $v \in \mathbb{C}^n$, $v \neq 0$, and consider the
   number $\bar v^{T} A v$.
2. Show that this number equals its own complex conjugate.

## Solution

Let $A$ be real symmetric and $Av = \lambda v$ with $\lambda \in \mathbb{C}$,
$v \in \mathbb{C}^n \setminus \{0\}$. Put $z = \bar v^{T}Av = \lambda\,\bar v^{T}v$.
Since $A$ is real, $\bar z = v^{T}A\bar v$; this is a $1\times1$ matrix, so it
equals its transpose $\bar v^{T}A^{T}v = \bar v^{T}Av = z$. Thus $z$ is real.
Also $\bar v^{T}v = \sum |v_i|^2$ is real and positive. Hence
$\lambda = z / \bar v^{T}v$ is real.

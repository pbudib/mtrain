---
id: alg-lagrange
title: Lagrange's theorem
topics: [algebra.groups]
type: proof
difficulty: 2
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: Lagrange's theorem
---

## Problem

Let $G$ be a finite group and $H$ a subgroup. Prove that $|H|$ divides $|G|$.

## Hints

1. Show that the left cosets $gH$ partition $G$.
2. Show that every left coset has exactly $|H|$ elements.

## Solution

Define $a \sim b$ if $a^{-1}b \in H$. This is an equivalence relation:
$a^{-1}a = e \in H$; if $a^{-1}b \in H$ then $b^{-1}a = (a^{-1}b)^{-1} \in H$;
and if $a^{-1}b, b^{-1}c \in H$ then $a^{-1}c = (a^{-1}b)(b^{-1}c) \in H$. The
class of $a$ is $\{b : a^{-1}b \in H\} = aH$, so the left cosets partition $G$.

The map $H \to gH$, $h \mapsto gh$, is surjective by definition and injective
because $gh = gh'$ implies $h = h'$. So every coset has $|H|$ elements. If
there are $k$ cosets, $|G| = k|H|$.

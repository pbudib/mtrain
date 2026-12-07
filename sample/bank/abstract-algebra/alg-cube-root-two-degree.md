---
id: alg-cube-root-two-degree
topics: [algebra.fields]
type: short-answer
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["3"]
---

## Problem

What is the degree $[\mathbb{Q}(\sqrt[3]{2}) : \mathbb{Q}]$?

## Hints

Show that $x^3 - 2$ is irreducible over $\mathbb{Q}$, for example with
Eisenstein's criterion.

## Answer

$3$

## Solution

$\sqrt[3]2$ is a root of $x^3 - 2$, which is irreducible over $\mathbb{Q}$ by
Eisenstein's criterion at $p = 2$ (or because a cubic without rational roots
is irreducible, and the only candidates $\pm1, \pm2$ are not roots). So
$x^3 - 2$ is the minimal polynomial of $\sqrt[3]2$, and the degree is $3$.

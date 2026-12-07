---
id: alg-index-two-normal
topics: [algebra.groups]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  institution: mtrain
  examination: Sample Examination
  year: 2026
  question: 8
  reference: mtrain sample bank
---

## Problem

Let $H$ be a subgroup of index $2$ in a group $G$. Prove that $H$ is normal
in $G$.

## Hints

With only two left cosets, and two right cosets, what is the coset of an
element $g \notin H$?

## Solution

If $g \in H$, then $gH = H = Hg$. If $g \notin H$, the two left cosets are $H$
and $gH$, which partition $G$, so $gH = G \setminus H$; in the same way the two
right cosets give $Hg = G \setminus H$. So $gH = Hg$ for all $g \in G$, which
means $gHg^{-1} = H$, and $H$ is normal.

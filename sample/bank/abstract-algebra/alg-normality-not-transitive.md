---
id: alg-normality-not-transitive
topics: [algebra.groups]
type: counterexample
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Give an example of a group $G$ with subgroups $K \le H \le G$ such that $K$
is normal in $H$ and $H$ is normal in $G$, but $K$ is not normal in $G$.

## Hints

1. Subgroups of index $2$ are always normal.
2. Try the dihedral group $D_4$ of order $8$, with $r$ the rotation by $90^\circ$
   and $s$ a reflection, so that $srs^{-1} = r^{-1}$.

## Answer

$G = D_4$, $H = \{e, r^2, s, r^2s\}$, $K = \{e, s\}$.

## Solution

In $D_4 = \{e, r, r^2, r^3, s, rs, r^2s, r^3s\}$, with $r^4 = s^2 = e$ and
$sr = r^{-1}s$, the set $H = \{e, r^2, s, r^2s\}$ is a subgroup ($r^2$ is
central and $(r^2s)^2 = e$). It has index $2$ in $G$, so $H \trianglelefteq G$;
and $K = \{e, s\}$ has index $2$ in $H$, so $K \trianglelefteq H$. But
$$rsr^{-1} = r(sr^{-1}) = r(rs) = r^2s \notin K,$$
so $K$ is not normal in $G$.

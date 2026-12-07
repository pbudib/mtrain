---
id: alg-special-linear-normal
topics: [algebra.groups, algebra.linear]
type: proof
difficulty: 1
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that $SL_n(\mathbb{R}) = \{A : \det A = 1\}$ is a normal subgroup of
$GL_n(\mathbb{R})$, and that $GL_n(\mathbb{R})/SL_n(\mathbb{R}) \cong \mathbb{R}^{\times}$,
the multiplicative group of nonzero reals.

## Hints

Consider the determinant as a group homomorphism and use the first
isomorphism theorem.

## Solution

$\det: GL_n(\mathbb{R}) \to \mathbb{R}^\times$ is a homomorphism because
$\det(AB) = \det A\det B$. It is surjective: $\det \operatorname{diag}(t, 1, \dots, 1) = t$.
Its kernel is $SL_n(\mathbb{R})$, so $SL_n(\mathbb{R})$ is a normal subgroup,
and by the first isomorphism theorem
$GL_n(\mathbb{R})/SL_n(\mathbb{R}) \cong \mathbb{R}^\times$.

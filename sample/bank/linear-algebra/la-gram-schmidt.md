---
id: la-gram-schmidt
topics: [algebra.linear]
type: computation
difficulty: 2
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Apply the Gram–Schmidt process, with the standard inner product, to the
vectors
$$v_1 = (1, 1, 0), \quad v_2 = (1, 0, 1), \quad v_3 = (0, 1, 1)$$
of $\mathbb{R}^3$, in this order, to obtain an orthonormal basis.

## Hints

1. $w_2 = v_2 - \frac{\langle v_2, w_1\rangle}{\langle w_1, w_1\rangle} w_1$ with $w_1 = v_1$.
2. Rescaling a $w_i$ before normalising does not change the result, and keeps
   the arithmetic simple.

## Answer

$$u_1 = \tfrac{1}{\sqrt2}(1,1,0), \quad u_2 = \tfrac{1}{\sqrt6}(1,-1,2), \quad u_3 = \tfrac{1}{\sqrt3}(-1,1,1).$$

## Solution

$w_1 = (1,1,0)$. Next,
$w_2 = (1,0,1) - \frac12(1,1,0) = \left(\frac12, -\frac12, 1\right)$, which we
rescale to $(1,-1,2)$. Then
$$w_3 = (0,1,1) - \frac{1}{2}(1,1,0) - \frac{1}{6}(1,-1,2)
= \left(-\tfrac23, \tfrac23, \tfrac23\right),$$
using $\langle v_3, (1,1,0)\rangle = 1$ and $\langle v_3, (1,-1,2)\rangle = 1$;
rescale to $(-1,1,1)$. Normalising gives $u_1, u_2, u_3$ above. They are
pairwise orthogonal: $(1,1,0)\cdot(1,-1,2) = 0$, $(1,1,0)\cdot(-1,1,1) = 0$,
$(1,-1,2)\cdot(-1,1,1) = 0$.

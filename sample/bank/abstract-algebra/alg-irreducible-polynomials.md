---
id: alg-irreducible-polynomials
topics: [algebra.rings, algebra.fields]
type: multiple-select
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  choices: [a, c, e]
---

## Problem

Which of the following polynomials are irreducible over $\mathbb{Q}$? Select
all that apply.

## Choices

- (a) $x^2 + 1$
- (b) $x^4 + 4$
- (c) $x^3 - 3x - 1$
- (d) $x^4 + x^2 + 1$
- (e) $x^5 - 6x + 3$

## Hints

1. A polynomial of degree $2$ or $3$ is irreducible over $\mathbb{Q}$ exactly
   when it has no rational root.
2. Degree $4$ polynomials can factor into two quadratics without having a
   root. Try completing the square.
3. Eisenstein's criterion.

## Answer

(a), (c) and (e).

## Solution

- (a) Irreducible: no real, hence no rational, root.
- (b) Reducible: $x^4 + 4 = (x^2+2)^2 - 4x^2 = (x^2 - 2x + 2)(x^2 + 2x + 2)$.
- (c) Irreducible: by the rational root test the only candidates are $\pm 1$,
  and $1 - 3 - 1 = -3$, $-1 + 3 - 1 = 1$ are nonzero.
- (d) Reducible: $x^4 + x^2 + 1 = (x^2+1)^2 - x^2 = (x^2 - x + 1)(x^2 + x + 1)$.
- (e) Irreducible by Eisenstein's criterion at $p = 3$: $3$ divides $-6$ and $3$,
  $9 \nmid 3$, and $3 \nmid 1$.

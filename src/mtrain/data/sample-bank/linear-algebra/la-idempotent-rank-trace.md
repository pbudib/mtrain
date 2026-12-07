---
id: la-idempotent-rank-trace
topics: [algebra.linear]
type: proof
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Let $A$ be an $n \times n$ matrix over a field with $A^2 = A$. Prove that
$\operatorname{rank} A = \operatorname{tr} A$, where the trace is read in the
field (so it is the rank modulo the characteristic).

## Hints

1. Show that $V = \ker A \oplus \operatorname{im} A$ by writing $v = (v - Av) + Av$.
2. What does $A$ do on $\operatorname{im} A$?

## Solution

Let $V = K^n$. For $v \in V$, $v = (v - Av) + Av$, and
$A(v - Av) = Av - A^2v = 0$, so $V = \ker A + \operatorname{im} A$. If
$v \in \ker A \cap \operatorname{im} A$, say $v = Aw$, then
$v = Aw = A^2w = Av = 0$. So $V = \ker A \oplus \operatorname{im} A$.

On $\operatorname{im} A$, $A$ acts as the identity: $A(Aw) = Aw$. Choose a
basis of $\operatorname{im} A$ ($r = \operatorname{rank} A$ vectors) followed
by a basis of $\ker A$. In this basis $A$ is
$\begin{pmatrix} I_r & 0 \\ 0 & 0\end{pmatrix}$, and since the trace does not
depend on the basis, $\operatorname{tr} A = r \cdot 1 = \operatorname{rank} A$.

---
id: an-continuity-at-rationals
topics: [analysis.real, topology.general]
type: proof
difficulty: 5
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
---

## Problem

Prove that there is no function $f: \mathbb{R} \to \mathbb{R}$ that is
continuous at every rational number and discontinuous at every irrational
number.

## Hints

1. Let $\omega(x) = \inf_{\delta > 0}\, \sup\{|f(y) - f(z)| : y, z \in (x - \delta, x + \delta)\}$
   be the oscillation of $f$ at $x$. Then $f$ is continuous at $x$ if and only if
   $\omega(x) = 0$.
2. Show that $G_n = \{x : \omega(x) < 1/n\}$ is open. So the set of points of
   continuity is a countable intersection of open sets.
3. Use the Baire category theorem: a countable intersection of dense open
   subsets of $\mathbb{R}$ is dense, in particular nonempty.

## Solution

Let $\omega$ be the oscillation of $f$ (hint 1); $f$ is continuous at $x$
exactly when $\omega(x) = 0$. Let $G_n = \{x : \omega(x) < 1/n\}$.

*Each $G_n$ is open.* If $\omega(x) < 1/n$, there is $\delta > 0$ such that
$|f(y) - f(z)| < 1/n$ for all $y, z \in I = (x-\delta, x+\delta)$. Every
$x' \in I$ has a small interval around it inside $I$, so $\omega(x') < 1/n$ as
well; thus $I \subseteq G_n$.

The set of points of continuity is $C = \bigcap_n G_n$. Suppose $C = \mathbb{Q}$.
Each $G_n$ contains $\mathbb{Q}$, so it is open and dense. Each
$\mathbb{R} \setminus \{q\}$, $q \in \mathbb{Q}$, is also open and dense. The
countable family $\{G_n\} \cup \{\mathbb{R}\setminus\{q\} : q \in \mathbb{Q}\}$
has intersection
$$\Big(\bigcap_n G_n\Big) \cap (\mathbb{R}\setminus\mathbb{Q}) = \mathbb{Q} \cap (\mathbb{R} \setminus \mathbb{Q}) = \emptyset,$$
contradicting the Baire category theorem. Hence no such $f$ exists.

## Notes

The reverse situation does occur: Thomae's function, $f(p/q) = 1/q$ in lowest
terms with $q > 0$ and $f = 0$ at irrationals, is continuous exactly at the
irrational numbers.

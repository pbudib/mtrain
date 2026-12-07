---
id: an-residue-integral
topics: [analysis.complex, calculus.integrals]
type: short-answer
difficulty: 3
language: en
status: ok
source:
  category: original
  reference: mtrain sample bank
answer:
  accepted: ["\\pi/2", "\\frac{\\pi}{2}", "pi/2", "π/2"]
---

## Problem

Compute
$$\int_{-\infty}^{\infty} \frac{dx}{(1 + x^2)^2}.$$

## Hints

1. Integrate $\dfrac{1}{(1+z^2)^2}$ around the boundary of the upper half-disc
   of radius $R > 1$; only the double pole at $z = i$ lies inside.
2. A real-variable check: the substitution $x = \tan\theta$ turns the
   integral into $\int_{-\pi/2}^{\pi/2}\cos^2\theta\,d\theta$.

## Answer

$\dfrac{\pi}{2}$

## Solution

Let $g(z) = \dfrac{1}{(1+z^2)^2} = \dfrac{1}{(z-i)^2(z+i)^2}$. At the double
pole $z = i$,
$$\operatorname{Res}_{z=i} g = \frac{d}{dz}\frac{1}{(z+i)^2}\Big|_{z=i}
= \frac{-2}{(2i)^3} = \frac{-2}{-8i} = \frac{1}{4i}.$$
On the semicircle $|z| = R$, $\operatorname{Im} z \ge 0$, we have
$|g(z)| \le \frac{1}{(R^2-1)^2}$, so its integral there is at most
$\frac{\pi R}{(R^2-1)^2} \to 0$. By the residue theorem,
$$\int_{-\infty}^{\infty}\frac{dx}{(1+x^2)^2} = 2\pi i\cdot\frac{1}{4i} = \frac{\pi}{2}.$$
(Check: with $x = \tan\theta$, $dx = \sec^2\theta\,d\theta$ and the integral is
$\int_{-\pi/2}^{\pi/2}\cos^2\theta\,d\theta = \frac\pi2$.)

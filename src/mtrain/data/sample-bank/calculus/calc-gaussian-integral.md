---
id: calc-gaussian-integral
title: The Gaussian integral
topics: [calculus.integrals, analysis.multivariable]
type: proof
difficulty: 4
language: en
status: ok
flags: [classic]
source:
  category: classic
  reference: The Gaussian integral
---

## Problem

Prove that
$$\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}.$$

## Hints

1. The integral converges, since $e^{-x^2} \le e^{-|x|+1}$ for all $x$. Call its
   value $I$.
2. Consider $I^2 = \displaystyle\iint_{\mathbb{R}^2} e^{-(x^2+y^2)}\,dx\,dy$.
3. Change to polar coordinates; the Jacobian $r$ makes the integral elementary.

## Answer

The value is $\sqrt{\pi}$.

## Solution

Since $x^2 \ge |x| - 1$ for all real $x$, we have $0 < e^{-x^2} \le e\cdot e^{-|x|}$,
so the integral converges; let $I$ be its value, and note $I > 0$. By Tonelli's
theorem (the integrand is positive),
$$I^2 = \int_{-\infty}^{\infty} e^{-x^2}dx \int_{-\infty}^{\infty} e^{-y^2}dy
= \iint_{\mathbb{R}^2} e^{-(x^2+y^2)}\,dx\,dy.$$
In polar coordinates $x = r\cos\theta$, $y = r\sin\theta$, with
$dx\,dy = r\,dr\,d\theta$,
$$I^2 = \int_0^{2\pi}\!\!\int_0^\infty e^{-r^2} r\,dr\,d\theta
= 2\pi \left[-\tfrac12 e^{-r^2}\right]_0^\infty = 2\pi\cdot\tfrac12 = \pi.$$
Since $I > 0$, $I = \sqrt{\pi}$.

## Notes

To avoid Tonelli's theorem, compare the integral over the square
$[-R, R]^2$ with the integrals over the discs of radius $R$ and $R\sqrt2$,
which lie inside and outside it, and let $R \to \infty$.

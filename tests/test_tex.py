from mtrain import tex


def test_split_math_kinds_and_escapes():
    segments, problems = tex.split_math(r"Seja $G$ e $$x^2$$ custa \$5, `$code$`, \(y\) e \[z\].")
    assert problems == []
    assert [(k, c) for k, c in segments if k != "text"] == \
        [("inline", "G"), ("display", "x^2"), ("inline", "y"), ("display", "z")]
    assert any(r"\$5" in c and "`$code$`" in c for k, c in segments if k == "text")


def test_unterminated_math_is_reported_and_kept_as_text():
    segments, problems = tex.split_math("price $5 and nothing else")
    assert problems and segments == [("text", "price $5 and nothing else")]


def test_structure_checks():
    assert tex.check_math(r"\frac{1}{2}") == []
    assert "unbalanced braces" in tex.check_math(r"\frac{1}{")
    assert tex.check_math(r"\begin{cases} a \end{pmatrix}")
    assert tex.check_math(r"\left( x")
    assert tex.check_math(r"\{ x \}") == []                # escaped braces are not grouping


def test_unicode_conversion_keeps_meaning():
    u = tex.to_unicode
    assert u(r"\mathbb{R}^n") == "ℝⁿ"
    assert u(r"gKg^{-1}\subset K") == "gKg⁻¹ ⊂ K"
    assert u(r"x_{n+1}") == "xₙ₊₁"
    assert u(r"\frac{a+b}{2}") == "(a+b)/2"
    assert u(r"e^{-x^2}") == "e^(-x²)"                     # nesting is not flattened
    assert u(r"\sqrt{x+1}") == "√(x+1)"
    assert u(r"x \not\in A") == "x ∉ A"
    assert u(r"\operatorname{posto}(A)") == "posto(A)"
    assert u(r"\text{se } x>0") == "se x > 0"
    assert "∑" in u(r"\sum_{n\ge 1} a_n") and "≥" in u(r"\sum_{n\ge 1} a_n")


def test_unknown_commands_are_never_dropped():
    assert tex.to_unicode(r"\foo{x} + \alpha") == r"\foo{x} + α"
    assert r"\unknowncmd" in tex.to_unicode(r"a \unknowncmd b")


def test_malformed_input_does_not_raise():
    for src in (r"\frac{1}{", "}", r"\begin{pmatrix} 1 & 2", "^", "_", r"\sqrt[", ""):
        assert isinstance(tex.to_unicode(src), str)
        assert isinstance(tex.to_unicode(src, display=True), str)


def test_display_matrix_and_cases_layout():
    out = tex.to_unicode(r"A = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}", display=True)
    assert out.split("\n") == ["A = ⎛ 1  2 ⎞", "    ⎝ 3  4 ⎠"]
    cases = tex.to_unicode(r"f(x)=\begin{cases} x & x>0 \\ -x & x \le 0\end{cases}", display=True)
    assert "⎧" in cases and "⎩" in cases and len(cases.split("\n")) == 2
    assert tex.to_unicode(r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}") == "(1, 2; 3, 4)"


def test_termtex_allowlist():
    assert tex.unsupported_by_termtex(r"\frac{a}{b} + \alpha + \mathbb{R}") == []
    assert tex.unsupported_by_termtex(r"\foo{x}") == [r"\foo"]
    assert tex.unsupported_by_termtex(r"\begin{tikzcd} a \end{tikzcd}") == ["tikzcd environment"]


def test_plain_one_line():
    assert tex.plain("Seja $G$ um\ngrupo com $x^2$") == "Seja G um grupo com x²"

"""LaTeX handling that needs no external program: finding the mathematics in
a Markdown text, checking it for damage, and approximating it in Unicode.

The Unicode conversion never drops what it does not understand: an unknown
command is shown as its source (\\foo) rather than silently disappearing.
"""
from __future__ import annotations

import re
from functools import lru_cache
from importlib import resources

# -- finding math in text ---------------------------------------------------

_DELIM = re.compile(r"\\\\|\\\$|\$\$|\$|\\\[|\\\]|\\\(|\\\)|`+")
_CLOSERS = {"$$": "$$", "$": "$", "\\[": "\\]", "\\(": "\\)"}


def split_math(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Split text into ('text' | 'inline' | 'display', content) segments.
    Returns the segments and a list of complaints (unterminated math)."""
    segments: list[tuple[str, str]] = []
    problems: list[str] = []
    pos = 0
    plain_from = 0
    while True:
        m = _DELIM.search(text, pos)
        if not m:
            break
        tok = m.group()
        if tok in ("\\$", "\\\\") or tok in ("\\]", "\\)"):
            pos = m.end()
            continue
        if tok.startswith("`"):
            close = text.find(tok, m.end())
            pos = close + len(tok) if close != -1 else m.end()
            continue
        closer = _CLOSERS[tok]
        end = _find_close(text, m.end(), closer)
        if end == -1 or (tok == "$" and "\n\n" in text[m.end():end]):
            snippet = text[m.start():m.start() + 30].replace("\n", " ")
            problems.append(f"unterminated math starting at “{snippet}”")
            pos = m.end()
            continue
        if m.start() > plain_from:
            segments.append(("text", text[plain_from:m.start()]))
        kind = "display" if tok in ("$$", "\\[") else "inline"
        segments.append((kind, text[m.end():end].strip()))
        pos = plain_from = end + len(closer)
    if plain_from < len(text):
        segments.append(("text", text[plain_from:]))
    return segments, problems


def _find_close(text: str, start: int, closer: str) -> int:
    pos = start
    while True:
        idx = text.find(closer, pos)
        if idx == -1:
            return -1
        # An escaped \$ does not close; count the backslashes before it.
        backslashes = 0
        j = idx - 1
        while j >= start and text[j] == "\\":
            backslashes += 1
            j -= 1
        if closer.startswith("$") and backslashes % 2 == 1:
            pos = idx + 1
            continue
        if closer.startswith("\\") and backslashes % 2 == 1:
            pos = idx + 1
            continue
        return idx


_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def image_targets(text: str) -> list[str]:
    return [m.group(2) for m in _IMAGE.finditer(text)]


# -- checking ---------------------------------------------------------------

_COMMAND = re.compile(r"\\([A-Za-z]+)\*?")
_ENV = re.compile(r"\\(begin|end)\s*\{([A-Za-z]+\*?)\}")


def check_math(src: str) -> list[str]:
    """Structural damage in one formula: unbalanced braces, unmatched
    environments or \\left/\\right."""
    problems = []
    depth = 0
    i = 0
    while i < len(src):
        c = src[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth < 0:
                break
        i += 1
    if depth != 0:
        problems.append("unbalanced braces")
    stack: list[str] = []
    for kind, name in _ENV.findall(src):
        if kind == "begin":
            stack.append(name)
        elif not stack or stack.pop() != name:
            problems.append(f"\\end{{{name}}} without a matching \\begin")
            stack = []
            break
    if stack:
        problems.append(f"\\begin{{{stack[-1]}}} without a matching \\end")
    lefts = len(re.findall(r"\\left(?![A-Za-z])", src))
    rights = len(re.findall(r"\\right(?![A-Za-z])", src))
    if lefts != rights:
        problems.append("\\left and \\right do not pair up")
    return problems


def check_text(text: str) -> list[str]:
    """Problems with the mathematics in a Markdown text."""
    if not text:
        return []
    segments, problems = split_math(text)
    for kind, content in segments:
        if kind == "text":
            continue
        for problem in check_math(content):
            snippet = content[:40].replace("\n", " ")
            problems.append(f"{problem} in “{snippet}{'…' if len(content) > 40 else ''}”")
    return problems


@lru_cache(maxsize=1)
def termtex_commands() -> frozenset[str]:
    data = resources.files("mtrain").joinpath("data/termtex_commands.txt").read_text()
    return frozenset(data.split())


_TERMTEX_ENVS = frozenset(
    "matrix pmatrix bmatrix Bmatrix vmatrix Vmatrix smallmatrix cases array aligned align "
    "align* gathered gather gather* equation equation* split eqnarray eqnarray* alignat "
    "alignat* subarray multline multline*".split())


def unsupported_by_termtex(src: str) -> list[str]:
    """Commands and environments termtex would silently draw nothing for."""
    known = termtex_commands()
    bad = sorted({"\\" + name for name in _COMMAND.findall(src)
                  if name not in known and name not in ("begin", "end")})
    bad += sorted({f"{name} environment" for _, name in _ENV.findall(src)
                   if name not in _TERMTEX_ENVS})
    return bad


# -- Unicode approximation --------------------------------------------------

_SYMBOLS = {
    # Greek
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "varkappa": "ϰ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "varpi": "ϖ",
    "rho": "ρ", "varrho": "ϱ", "sigma": "σ", "varsigma": "ς", "tau": "τ", "upsilon": "υ",
    "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    # big operators
    "sum": "∑", "prod": "∏", "coprod": "∐", "int": "∫", "iint": "∬", "iiint": "∭",
    "oint": "∮", "bigcup": "⋃", "bigcap": "⋂", "bigsqcup": "⨆", "bigvee": "⋁",
    "bigwedge": "⋀", "bigoplus": "⨁", "bigotimes": "⨂",
    # binary operators
    "pm": "±", "mp": "∓", "times": "×", "div": "÷", "cdot": "·", "ast": "∗", "star": "⋆",
    "circ": "∘", "bullet": "•", "cup": "∪", "cap": "∩", "sqcup": "⊔", "sqcap": "⊓",
    "vee": "∨", "lor": "∨", "wedge": "∧", "land": "∧", "setminus": "∖", "smallsetminus": "∖",
    "oplus": "⊕", "ominus": "⊖", "otimes": "⊗", "odot": "⊙", "rtimes": "⋊", "ltimes": "⋉",
    "wr": "≀", "dagger": "†", "triangleleft": "◁", "triangleright": "▷", "bmod": " mod ",
    "amalg": "⨿", "uplus": "⊎", "diamond": "⋄",
    # miscellany
    "infty": "∞", "partial": "∂", "nabla": "∇", "forall": "∀", "exists": "∃",
    "nexists": "∄", "emptyset": "∅", "varnothing": "∅", "neg": "¬", "lnot": "¬",
    "top": "⊤", "bot": "⊥", "angle": "∠", "triangle": "△", "ell": "ℓ", "hbar": "ℏ",
    "Re": "Re", "Im": "Im", "wp": "℘", "aleph": "ℵ", "beth": "ℶ", "prime": "′",
    "backslash": "\\", "surd": "√", "square": "□", "Box": "□", "blacksquare": "■",
    "qed": "∎", "dots": "…", "ldots": "…", "cdots": "⋯", "vdots": "⋮", "ddots": "⋱",
    "dotsc": "…", "dotsb": "⋯", "dotsm": "⋯", "imath": "ı", "jmath": "ȷ",
    "complement": "∁", "sharp": "♯", "flat": "♭", "natural": "♮", "degree": "°",
    "checkmark": "✓", "S": "§", "P": "¶", "copyright": "©", "pounds": "£",
    "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉",
    "lbrace": "{", "rbrace": "}", "lbrack": "[", "rbrack": "]", "vert": "|", "Vert": "‖",
    "lvert": "|", "rvert": "|", "lVert": "‖", "rVert": "‖", "mid": " | ", "colon": ":",
    "therefore": "∴", "because": "∵",
}
_RELATIONS = {
    "le": "≤", "leq": "≤", "leqslant": "≤", "ge": "≥", "geq": "≥", "geqslant": "≥",
    "ne": "≠", "neq": "≠", "equiv": "≡", "approx": "≈", "sim": "∼", "simeq": "≃",
    "cong": "≅", "propto": "∝", "ll": "≪", "gg": "≫", "prec": "≺", "succ": "≻",
    "preceq": "⪯", "succeq": "⪰", "in": "∈", "notin": "∉", "ni": "∋", "subset": "⊂",
    "supset": "⊃", "subseteq": "⊆", "supseteq": "⊇", "subsetneq": "⊊", "supsetneq": "⊋",
    "nsubseteq": "⊈", "sqsubseteq": "⊑", "sqsupseteq": "⊒", "perp": "⊥", "parallel": "∥",
    "nmid": "∤", "vdash": "⊢", "dashv": "⊣", "models": "⊨", "asymp": "≍", "doteq": "≐",
    "trianglelefteq": "⊴", "trianglerighteq": "⊵", "triangleq": "≜", "coloneqq": "≔",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "gets": "←", "leftrightarrow": "↔",
    "Rightarrow": "⇒", "Leftarrow": "⇐", "Leftrightarrow": "⇔", "implies": "⟹",
    "impliedby": "⟸", "iff": "⟺", "mapsto": "↦", "longmapsto": "⟼",
    "longrightarrow": "⟶", "longleftarrow": "⟵", "longleftrightarrow": "⟷",
    "Longrightarrow": "⟹", "Longleftarrow": "⟸", "Longleftrightarrow": "⟺",
    "hookrightarrow": "↪", "hookleftarrow": "↩", "twoheadrightarrow": "↠",
    "rightharpoonup": "⇀", "rightleftharpoons": "⇌", "uparrow": "↑", "downarrow": "↓",
    "updownarrow": "↕", "nearrow": "↗", "searrow": "↘", "swarrow": "↙", "nwarrow": "↖",
    "rightrightarrows": "⇉", "leadsto": "⇝", "rightsquigarrow": "⇝", "bowtie": "⋈",
    "xrightarrow": "→", "xleftarrow": "←",
    "lhd": "⊲", "rhd": "⊳", "unlhd": "⊴", "unrhd": "⊵",
}
_NEGATED = {"=": "≠", "∈": "∉", "⊂": "⊄", "⊆": "⊈", "≡": "≢", "∃": "∄", "∼": "≁",
            "≅": "≇", "≤": "≰", "≥": "≱", "<": "≮", ">": "≯", "∥": "∦", "|": "∤",
            "→": "↛", "⇒": "⇏", "≈": "≉", "⊃": "⊅", "≃": "≄"}
_FUNCTIONS = frozenset(
    "sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh coth log ln lg exp lim "
    "limsup liminf sup inf max min arg deg det dim gcd hom ker Pr".split())
_SPACES = {",": " ", ":": " ", ";": " ", " ": " ", "!": "", "quad": "\u00a0\u00a0",
           "qquad": "\u00a0\u00a0\u00a0\u00a0",
           "enspace": " ", "thinspace": " ", "negthinspace": "", "medspace": " ",
           "thickspace": " ", "space": " ", "hfill": "  ", "nobreak": "", "allowbreak": ""}
_IGNORED = frozenset(
    "left right big Big bigg Bigg bigl bigr Bigl Bigr biggl biggr Biggl Biggr bigm Bigm "
    "displaystyle textstyle scriptstyle scriptscriptstyle limits nolimits nonumber notag "
    "middle rm bf it cal mathstrut strut centering normalsize small large hline".split())
_TEXTUAL = frozenset("text textrm textnormal mbox hbox mathrm textup textsf mathsf texttt "
                     "mathtt mathit textit emph operatorname operatornamewithlimits "
                     "mathop mathbin mathrel mathord mathnormal boldsymbol bm".split())
_ACCENTS = {"bar": "\u0304", "overline": "\u0305", "hat": "\u0302", "widehat": "\u0302",
            "tilde": "\u0303", "widetilde": "\u0303", "vec": "\u20d7", "dot": "\u0307",
            "ddot": "\u0308", "check": "\u030c", "breve": "\u0306", "acute": "\u0301",
            "grave": "\u0300", "mathring": "\u030a", "underline": "\u0332",
            "overrightarrow": "\u20d7"}
_SUP = dict(zip("0123456789+-=()niabcdefghjklmoprstuvwxyzTABDEGHIJKLMNOPRUVW*",
                "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱᵃᵇᶜᵈᵉᶠᵍʰʲᵏˡᵐᵒᵖʳˢᵗᵘᵛʷˣʸᶻᵀᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵁⱽᵂ*"))
_SUP.update({"−": "⁻", "′": "′", "∗": "*", "∘": "°"})
_SUB = dict(zip("0123456789+-=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ"))
_SUB.update({"−": "₋"})
_BB = {"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"}
_CAL = {"B": "ℬ", "E": "ℰ", "F": "ℱ", "H": "ℋ", "I": "ℐ", "L": "ℒ", "M": "ℳ", "R": "ℛ",
        "e": "ℯ", "g": "ℊ", "o": "ℴ"}
_FRAK = {"C": "ℭ", "H": "ℌ", "I": "ℑ", "R": "ℜ", "Z": "ℨ"}


def _alphabet(text: str, special: dict, upper: int | None, lower: int | None,
              digit: int | None = None) -> str:
    out = []
    for ch in text:
        if ch in special:
            out.append(special[ch])
        elif upper and "A" <= ch <= "Z":
            out.append(chr(upper + ord(ch) - 65))
        elif lower and "a" <= ch <= "z":
            out.append(chr(lower + ord(ch) - 97))
        elif digit and "0" <= ch <= "9":
            out.append(chr(digit + ord(ch) - 48))
        else:
            out.append(ch)
    return "".join(out)


_ALPHABETS = {
    "mathbb": lambda s: _alphabet(s, _BB, 0x1D538, 0x1D552, 0x1D7D8),
    "mathcal": lambda s: _alphabet(s, _CAL, 0x1D49C, 0x1D4B6),
    "mathscr": lambda s: _alphabet(s, _CAL, 0x1D49C, 0x1D4B6),
    "mathfrak": lambda s: _alphabet(s, _FRAK, 0x1D504, 0x1D51E),
    "mathbf": lambda s: _alphabet(s, {}, 0x1D400, 0x1D41A, 0x1D7CE),
    "textbf": lambda s: _alphabet(s, {}, 0x1D400, 0x1D41A, 0x1D7CE),
}
_TOKEN = re.compile(r"\\[A-Za-z]+\*?|\\.|[{}^_&~']|\s+|.", re.S)
_MATRIX_FENCES = {"pmatrix": "()", "bmatrix": "[]", "Bmatrix": "{}", "vmatrix": "||",
                  "Vmatrix": "‖‖", "matrix": "  ", "smallmatrix": "  ", "array": "  "}


class _Converter:
    def __init__(self, src: str, display: bool):
        self.toks = _TOKEN.findall(src)
        self.i = 0
        self.display = display

    # -- token helpers ----
    def peek(self) -> str | None:
        return self.toks[self.i] if self.i < len(self.toks) else None

    def skip_space(self) -> None:
        while self.i < len(self.toks) and self.toks[self.i].isspace():
            self.i += 1

    def raw_group(self) -> str:
        """The source of the next argument: a braced group or a single token."""
        self.skip_space()
        tok = self.peek()
        if tok is None:
            return ""
        self.i += 1
        if tok != "{":
            return tok
        depth, start = 1, self.i
        while self.i < len(self.toks):
            t = self.toks[self.i]
            if t == "{":
                depth += 1
            elif t == "}":
                depth -= 1
                if depth == 0:
                    break
            self.i += 1
        raw = "".join(self.toks[start:self.i])
        self.i += 1
        return raw

    def arg(self) -> str:
        return _Converter(self.raw_group(), False).run().strip()

    def optional(self) -> str | None:
        self.skip_space()
        if self.peek() != "[":
            return None
        start = self.i + 1
        while self.i < len(self.toks) and self.toks[self.i] != "]":
            self.i += 1
        raw = "".join(self.toks[start:self.i])
        self.i += 1
        return raw

    # -- conversion ----
    def run(self) -> str:
        out: list[str] = []
        while self.i < len(self.toks):
            tok = self.toks[self.i]
            self.i += 1
            if tok.isspace():
                out.append(" ")
            elif tok == "{":
                self.i -= 1
                out.append(_Converter(self.raw_group(), self.display).run())
            elif tok == "}":
                continue
            elif tok in "^_":
                out.append(self.script(tok))
            elif tok == "~":
                out.append(" ")
            elif tok == "'":
                out.append("′")
            elif tok == "&":
                out.append("  ")
            elif tok in ("=", "<", ">"):
                out.append(f" {tok} ")
            elif tok.startswith("\\"):
                out.append(self.command(tok[1:]))
            else:
                out.append(tok)
        return _tidy("".join(out))

    def script(self, kind: str) -> str:
        raw = self.raw_group()
        body = _Converter(raw, False).run().strip().replace(" ", "")
        table = _SUP if kind == "^" else _SUB
        simple = not re.search(r"[\^_]|\\frac|\\sqrt", raw)
        if body and simple and len(body) <= 6 and all(c in table for c in body):
            return "".join(table[c] for c in body)
        if len(body) == 1:
            return kind + body
        return f"{kind}({body})"

    def command(self, name: str) -> str:
        if name and not name[0].isalpha():      # \, \\ \{ \| and friends
            return self.nonletter(name[0])
        star = name.endswith("*")
        name = name.rstrip("*")
        if name in _SYMBOLS:
            return _SYMBOLS[name]
        if name in _RELATIONS:
            sym = _RELATIONS[name]
            if name in ("xrightarrow", "xleftarrow"):
                self.optional()
                label = self.arg()
                return f" {sym}[{label}] " if label else f" {sym} "
            return f" {sym} "
        if name in _FUNCTIONS:
            return name + ("" if self.peek() in ("_", "^", "(", "{", None) else " ")
        if name in _SPACES:
            return _SPACES[name]
        if name in _IGNORED:
            if name in ("left", "right", "middle"):
                self.skip_space()
                if self.peek() == ".":
                    self.i += 1
            return ""
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            num, den = self.arg(), self.arg()
            return f"{_wrap(num)}/{_wrap(den)}"
        if name in ("binom", "dbinom", "tbinom"):
            top, bottom = self.arg(), self.arg()
            return f"C({top}, {bottom})"
        if name == "sqrt":
            index = self.optional()
            body = self.arg()
            root = "√" if index is None else {"3": "∛", "4": "∜"}.get(
                index.strip(), f"root[{to_unicode(index)}]")
            return root + (body if re.fullmatch(r"\w", body) else f"({body})")
        if name in _ALPHABETS:
            return _ALPHABETS[name](self.arg())
        if name in _TEXTUAL:
            raw = self.raw_group()
            if name in ("text", "textrm", "textnormal", "mbox", "hbox", "textup", "textsf",
                        "texttt", "textit", "emph"):
                inner, _ = split_math(raw)
                return "".join(to_unicode(c) if k != "text" else c.replace("~", " ")
                               for k, c in inner)
            return _Converter(raw, False).run()
        if name in _ACCENTS:
            body = self.arg()
            mark = _ACCENTS[name]
            if len(body) == 1:
                return body + mark
            if name in ("overline", "underline") and len(body) <= 8 and body.isalnum():
                return "".join(ch + mark for ch in body)
            return f"{name}({body})"
        if name == "not":
            self.skip_space()
            nxt = self.peek()
            if nxt is None:
                return "¬"
            self.i += 1
            target = self.command(nxt[1:]).strip() if nxt.startswith("\\") else nxt
            return f" {_NEGATED.get(target, target + chr(0x0338))} "
        if name in ("overset", "stackrel"):
            over, base = self.arg(), self.arg()
            return f"{base}^({over})"
        if name == "underset":
            under, base = self.arg(), self.arg()
            return f"{base}_({under})"
        if name in ("underbrace", "overbrace", "boxed", "fbox", "phantom", "hphantom",
                    "vphantom", "smash", "mathclap", "mathllap", "mathrlap"):
            body = self.arg()
            if "phantom" in name:
                return " " * len(body)
            return f"[{body}]" if name in ("boxed", "fbox") else body
        if name == "pmod":
            return f" (mod {self.arg()})"
        if name == "pod":
            return f" ({self.arg()})"
        if name == "mod":
            return f" mod {self.arg()}"
        if name == "tag":
            return f"{_NBSP * 4}({self.arg()})"
        if name in ("label", "color", "hspace", "vspace", "kern", "mkern", "mskip"):
            self.raw_group()
            return " " if name in ("hspace", "kern", "mkern", "mskip") else ""
        if name in ("substack",):
            return self.arg().replace("\n", ", ")
        if name == "begin":
            return self.environment(self.raw_group().strip())
        if name == "end":
            self.raw_group()
            return ""
        if not name:   # backslash followed by a non-letter
            return ""
        unknown = "\\" + name + ("*" if star else "")
        while self.peek() == "{":
            unknown += "{" + self.arg() + "}"
        return unknown

    def nonletter(self, ch: str) -> str:
        return {"\\": "\n", "{": "{", "}": "}", "|": "‖", "%": "%", "$": "$", "#": "#",
                "&": "&", "_": "_"}.get(ch, _SPACES.get(ch, "\\" + ch))

    def environment(self, env: str) -> str:
        if env in ("array", "alignat", "alignat*", "subarray"):
            self.raw_group() if self.peek() == "{" else None
        depth, start = 1, self.i
        while self.i < len(self.toks):
            t = self.toks[self.i]
            if t == "\\begin":
                depth += 1
            elif t == "\\end":
                depth -= 1
                if depth == 0:
                    break
            self.i += 1
        body = "".join(self.toks[start:self.i])
        self.i += 1
        self.raw_group()   # the {name} of \end
        rows = [[_Converter(cell, False).run().strip() for cell in _split_top(row, "&")]
                for row in _split_top(body, "\\\\") if row.strip()]
        if not rows:
            return ""
        base = env.rstrip("*")
        if base in _MATRIX_FENCES:
            left, right = _MATRIX_FENCES[base]
            if not self.display:
                inner = "; ".join(", ".join(row) for row in rows)
                return f"{left.strip() or '['}{inner}{right.strip() or ']'}"
            lines = _columns(rows)
            width = max(len(line) for line in lines)
            fences = _tall_fences(left, right, len(lines))
            return _BLOCK + "\n".join(
                f"{lf}{_NBSP}{line.ljust(width, _NBSP)}{_NBSP}{rf}".rstrip(_NBSP)
                for line, (lf, rf) in zip(lines, fences)) + _BLOCK
        if base == "cases":
            if not self.display:
                return "{ " + "; ".join("  ".join(c for c in row if c) for row in rows) + " }"
            lines = _columns(rows)
            if len(lines) == 1:
                return "{ " + lines[0]
            return _BLOCK + "\n".join(
                ("⎧" if i == 0 else "⎩" if i == len(lines) - 1 else "⎨"
                 if len(lines) == 3 and i == 1 else "⎪") + _NBSP + line
                for i, line in enumerate(lines)) + _BLOCK
        lines = [" ".join(cell for cell in row if cell) for row in rows]
        return (_BLOCK + "\n".join(lines) + _BLOCK) if self.display else "; ".join(lines)


def _split_top(src: str, sep: str) -> list[str]:
    """Split on a separator that is not inside braces or a nested environment."""
    parts, depth, env, start, i = [], 0, 0, 0, 0
    while i < len(src):
        if src.startswith("\\begin", i):
            env += 1
        elif src.startswith("\\end", i):
            env -= 1
        if src.startswith(sep, i) and depth == 0 and env == 0:
            parts.append(src[start:i])
            i += len(sep)
            start = i
            continue
        c = src[i]
        if c == "\\" and i + 1 < len(src):
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    parts.append(src[start:])
    return parts


_NBSP = "\u00a0"
_BLOCK = "\x00"     # brackets a multi-line piece (matrix, cases) inside a display formula


def _hstack(pieces: list[list[str]]) -> list[str]:
    """Set blocks of lines side by side, centred vertically on one another."""
    height = max(len(piece) for piece in pieces)
    columns = []
    for piece in pieces:
        width = max((len(line) for line in piece), default=0)
        top = (height - len(piece)) // 2
        padded = [""] * top + piece + [""] * (height - len(piece) - top)
        columns.append([line.ljust(width) for line in padded])
    return ["".join(parts).rstrip() for parts in zip(*columns)]


def _compose(text: str) -> list[str]:
    """Lay out converter output that contains blocks and line breaks."""
    rows: list[list[list[str]]] = [[]]
    for n, chunk in enumerate(text.split(_BLOCK)):
        if n % 2:                                   # a block
            rows[-1].append(chunk.split("\n"))
            continue
        for m, part in enumerate(chunk.split("\n")):
            if m:
                rows.append([])
            if part:
                rows[-1].append([part])
    lines: list[str] = []
    for row in rows:
        row = [piece for piece in row if any(line.strip() for line in piece)]
        if row:
            row[0] = [line.lstrip(" ") if len(row[0]) == 1 else line for line in row[0]]
            lines += _hstack(row)
    return lines


def _columns(rows: list[list[str]]) -> list[str]:
    """Rows of cells as lines with aligned columns (padded with no-break
    spaces, which survive the whitespace tidying and become spaces at the end)."""
    ncols = max(len(row) for row in rows)
    widths = [max(len(row[c]) if c < len(row) else 0 for row in rows) for c in range(ncols)]
    return [(_NBSP * 2).join(cell.ljust(widths[c], _NBSP)
                             for c, cell in enumerate(row)).rstrip(_NBSP) for row in rows]


def _tall_fences(left: str, right: str, n: int) -> list[tuple[str, str]]:
    pieces = {"(": "⎛⎜⎝", ")": "⎞⎟⎠", "[": "⎡⎢⎣", "]": "⎤⎥⎦", "|": "│││", "‖": "‖‖‖",
              "{": "⎧⎪⎩", "}": "⎫⎪⎭", " ": "   "}
    if n == 1:
        return [(left.strip(), right.strip())]
    def column(ch):
        top, mid, bottom = pieces.get(ch, ch * 3)
        return [top] + [mid] * (n - 2) + [bottom]
    return list(zip(column(left), column(right)))


def _wrap(expr: str) -> str:
    if re.fullmatch(r"[\w.′]+|\([^()]*\)|.", expr, re.U):
        return expr
    return f"({expr})"


def _tidy(text: str) -> str:
    return "\n".join(re.sub(r" {2,}", " ", line) for line in text.split("\n"))


def to_unicode(src: str, display: bool = False) -> str:
    """Approximate a formula in Unicode. Display formulas may span lines."""
    try:
        out = _Converter(src, display).run()
    except (IndexError, RecursionError):
        return src
    out = re.sub(r" +([,;.)\]⟩⌋⌉])", r"\1", out)
    out = re.sub(r"([(\[⟨⌊⌈]) +", r"\1", out)
    if display:
        return "\n".join(_compose(out)).replace(_NBSP, " ")
    out = out.replace(_BLOCK, " ")
    return " ".join(line.strip() for line in out.split("\n") if line.strip()).replace(_NBSP, " ")


def plain(text: str) -> str:
    """A Markdown text with its mathematics approximated in Unicode, on one
    line: for listings and search results."""
    segments, _ = split_math(text)
    out = "".join(content if kind == "text" else to_unicode(content) for kind, content in segments)
    return " ".join(out.split())

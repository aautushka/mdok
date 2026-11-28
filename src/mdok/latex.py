import re
from typing import Dict

from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock
from markdown_it.rules_inline import StateInline

# LaTeX command -> Unicode mapping
LATEX_SYMBOLS: Dict[str, str] = {
    # Arrows
    r"\leftrightarrow": "↔",
    r"\longleftrightarrow": "⟷",
    r"\Leftrightarrow": "⇔",
    r"\Longleftrightarrow": "⟺",
    r"\iff": "⟺",
    r"\rightarrow": "→",
    r"\to": "→",
    r"\longrightarrow": "⟶",
    r"\Rightarrow": "⇒",
    r"\Longrightarrow": "⟹",
    r"\implies": "⟹",
    r"\leftarrow": "←",
    r"\gets": "←",
    r"\longleftarrow": "⟵",
    r"\Leftarrow": "⇐",
    r"\Longleftarrow": "⟸",
    r"\impliedby": "⟸",
    r"\uparrow": "↑",
    r"\Uparrow": "⇑",
    r"\downarrow": "↓",
    r"\Downarrow": "⇓",
    r"\updownarrow": "↕",
    r"\Updownarrow": "⇕",
    r"\mapsto": "↦",
    r"\longmapsto": "⟼",
    r"\hookrightarrow": "↪",
    r"\hookleftarrow": "↩",
    r"\nearrow": "↗",
    r"\searrow": "↘",
    r"\swarrow": "↙",
    r"\nwarrow": "↖",
    r"\leftharpoonup": "↼",
    r"\rightharpoonup": "⇀",
    r"\leftharpoondown": "↽",
    r"\rightharpoondown": "⇁",
    r"\rightleftharpoons": "⇌",
    r"\leadsto": "↝",
    r"\nleftarrow": "↚",
    r"\nrightarrow": "↛",
    r"\nleftrightarrow": "↮",
    r"\nLeftarrow": "⇍",
    r"\nRightarrow": "⇏",
    r"\nLeftrightarrow": "⇎",
    # Relations & Comparisons
    r"\le": "≤",
    r"\leq": "≤",
    r"\leqslant": "⩽",
    r"\ge": "≥",
    r"\geq": "≥",
    r"\geqslant": "⩾",
    r"\neq": "≠",
    r"\ne": "≠",
    r"\approx": "≈",
    r"\thickapprox": "≈",
    r"\cong": "≅",
    r"\equiv": "≡",
    r"\not\equiv": "≢",
    r"\sim": "∼",
    r"\simeq": "≃",
    r"\asymp": "≍",
    r"\propto": "∝",
    r"\ll": "≪",
    r"\gg": "≫",
    r"\prec": "≺",
    r"\succ": "≻",
    r"\preceq": "≼",
    r"\succeq": "≽",
    r"\perp": "⊥",
    r"\parallel": "∥",
    r"\mid": "∣",
    r"\nmid": "∤",
    r"\models": "⊨",
    r"\vdash": "⊢",
    r"\dashv": "⊣",
    # Sets & Logic
    r"\in": "∈",
    r"\notin": "∉",
    r"\ni": "∋",
    r"\subset": "⊂",
    r"\subseteq": "⊆",
    r"\nsubseteq": "⊈",
    r"\subsetneq": "⊊",
    r"\supset": "⊃",
    r"\supseteq": "⊇",
    r"\nsupseteq": "⊉",
    r"\supsetneq": "⊋",
    r"\cup": "∪",
    r"\cap": "∩",
    r"\bigcup": "⋃",
    r"\bigcap": "⋂",
    r"\uplus": "⊎",
    r"\sqcup": "⊔",
    r"\sqcap": "⊓",
    r"\setminus": "∖",
    r"\emptyset": "∅",
    r"\varnothing": "∅",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\nexists": "∄",
    r"\neg": "¬",
    r"\lnot": "¬",
    r"\land": "∧",
    r"\wedge": "∧",
    r"\bigwedge": "⋀",
    r"\lor": "∨",
    r"\vee": "∨",
    r"\bigvee": "⋁",
    r"\oplus": "⊕",
    r"\bigoplus": "⨁",
    r"\otimes": "⊗",
    r"\bigotimes": "⨂",
    r"\ominus": "⊖",
    r"\odot": "⊙",
    r"\bigodot": "⨀",
    r"\top": "⊤",
    r"\bot": "⊥",
    r"\therefore": "∴",
    r"\because": "∵",
    # Binary operators & Calculus
    r"\times": "×",
    r"\div": "÷",
    r"\pm": "±",
    r"\mp": "∓",
    r"\cdot": "·",
    r"\centerdot": "·",
    r"\ast": "∗",
    r"\star": "⋆",
    r"\circ": "∘",
    r"\bullet": "•",
    r"\diamond": "⋄",
    r"\infty": "∞",
    r"\partial": "∂",
    r"\nabla": "∇",
    r"\int": "∫",
    r"\iint": "∬",
    r"\iiint": "∭",
    r"\oint": "∮",
    r"\sum": "∑",
    r"\prod": "∏",
    r"\coprod": "∐",
    r"\sqrt": "√",
    r"\surd": "√",
    r"\prime": "′",
    r"\dots": "…",
    r"\ldots": "…",
    r"\cdots": "⋯",
    r"\vdots": "⋮",
    r"\ddots": "⋱",
    # Delimiters & Geometry
    r"\langle": "⟨",
    r"\rangle": "⟩",
    r"\lceil": "⌈",
    r"\rceil": "⌉",
    r"\lfloor": "⌊",
    r"\rfloor": "⌋",
    r"\{": "{",
    r"\}": "}",
    r"\|": "‖",
    r"\angle": "∠",
    r"\measuredangle": "∡",
    r"\triangle": "△",
    r"\Box": "□",
    r"\square": "□",
    r"\blacksquare": "■",
    r"\checkmark": "✓",
    r"\dagger": "†",
    r"\ddagger": "‡",
    r"\ell": "ℓ",
    r"\hbar": "ℏ",
    r"\Re": "ℜ",
    r"\Im": "ℑ",
    r"\wp": "℘",
    r"\aleph": "ℵ",
    r"\degree": "°",
    r"\clubsuit": "♣",
    r"\diamondsuit": "♢",
    r"\heartsuit": "♡",
    r"\spadesuit": "♠",
    # Lowercase Greek
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ϵ",
    r"\varepsilon": "ε",
    r"\zeta": "ζ",
    r"\eta": "η",
    r"\theta": "θ",
    r"\vartheta": "ϑ",
    r"\iota": "ι",
    r"\kappa": "κ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\nu": "ν",
    r"\xi": "ξ",
    r"\pi": "π",
    r"\varpi": "ϖ",
    r"\rho": "ρ",
    r"\varrho": "ϱ",
    r"\sigma": "σ",
    r"\varsigma": "ς",
    r"\tau": "τ",
    r"\upsilon": "υ",
    r"\phi": "ϕ",
    r"\varphi": "φ",
    r"\chi": "χ",
    r"\psi": "ψ",
    r"\omega": "ω",
    # Uppercase Greek
    r"\Gamma": "Γ",
    r"\Delta": "Δ",
    r"\Theta": "Θ",
    r"\Lambda": "Λ",
    r"\Xi": "Ξ",
    r"\Pi": "Π",
    r"\Sigma": "Σ",
    r"\Upsilon": "Υ",
    r"\Phi": "Φ",
    r"\Psi": "Ψ",
    r"\Omega": "Ω",
    # Named math functions
    r"\sin": "sin",
    r"\cos": "cos",
    r"\tan": "tan",
    r"\cot": "cot",
    r"\sec": "sec",
    r"\csc": "csc",
    r"\arcsin": "arcsin",
    r"\arccos": "arccos",
    r"\arctan": "arctan",
    r"\sinh": "sinh",
    r"\cosh": "cosh",
    r"\tanh": "tanh",
    r"\log": "log",
    r"\ln": "ln",
    r"\exp": "exp",
    r"\lim": "lim",
    r"\sup": "sup",
    r"\inf": "inf",
    r"\min": "min",
    r"\max": "max",
    r"\det": "det",
    r"\dim": "dim",
    r"\ker": "ker",
    r"\gcd": "gcd",
    r"\deg": "deg",
    r"\arg": "arg",
    r"\bmod": " mod ",
    # Spacing
    r"\quad": "  ",
    r"\qquad": "    ",
    r"\,": " ",
    r"\;": " ",
    r"\:": " ",
    r"\ ": " ",
    r"\!": "",
}

BLACKBOARD_BOLD: Dict[str, str] = {
    "A": "𝔸",
    "B": "𝔹",
    "C": "ℂ",
    "D": "𝔻",
    "E": "𝔼",
    "F": "𝔽",
    "G": "𝔾",
    "H": "ℍ",
    "I": "𝕀",
    "J": "𝕁",
    "K": "𝕂",
    "L": "𝕃",
    "M": "𝕄",
    "N": "ℕ",
    "O": "𝕆",
    "P": "ℙ",
    "Q": "ℚ",
    "R": "ℝ",
    "S": "𝕊",
    "T": "𝕋",
    "U": "𝕌",
    "V": "𝕍",
    "W": "𝕎",
    "X": "𝕏",
    "Y": "𝕐",
    "Z": "ℤ",
}

SUPERSCRIPT_MAP: Dict[str, str] = {
    "0": "⁰",
    "1": "¹",
    "2": "²",
    "3": "³",
    "4": "⁴",
    "5": "⁵",
    "6": "⁶",
    "7": "⁷",
    "8": "⁸",
    "9": "⁹",
    "+": "⁺",
    "-": "⁻",
    "=": "⁼",
    "(": "⁽",
    ")": "⁾",
    "a": "ᵃ",
    "b": "ᵇ",
    "c": "ᶜ",
    "d": "ᵈ",
    "e": "ᵉ",
    "f": "ᶠ",
    "g": "ᵍ",
    "h": "ʰ",
    "i": "ⁱ",
    "j": "ʲ",
    "k": "ᵏ",
    "l": "ˡ",
    "m": "ᵐ",
    "n": "ⁿ",
    "o": "ᵒ",
    "p": "ᵖ",
    "r": "ʳ",
    "s": "ˢ",
    "t": "ᵗ",
    "u": "ᵘ",
    "v": "ᵛ",
    "w": "ʷ",
    "x": "ˣ",
    "y": "ʸ",
    "z": "ᶻ",
    "T": "ᵀ",
}

SUBSCRIPT_MAP: Dict[str, str] = {
    "0": "₀",
    "1": "₁",
    "2": "₂",
    "3": "₃",
    "4": "₄",
    "5": "₅",
    "6": "₆",
    "7": "₇",
    "8": "₈",
    "9": "₉",
    "+": "₊",
    "-": "₋",
    "=": "₌",
    "(": "₍",
    ")": "₎",
    "a": "ₐ",
    "e": "ₑ",
    "h": "ₕ",
    "i": "ᵢ",
    "j": "ⱼ",
    "k": "ₖ",
    "l": "ₗ",
    "m": "ₘ",
    "n": "ₙ",
    "o": "ₒ",
    "p": "ₚ",
    "r": "ᵣ",
    "s": "ₛ",
    "t": "ₜ",
    "u": "ᵤ",
    "v": "ᵥ",
    "x": "ₓ",
}

VULGAR_FRACTIONS: Dict[tuple[str, str], str] = {
    ("1", "2"): "½",
    ("1", "3"): "⅓",
    ("2", "3"): "⅔",
    ("1", "4"): "¼",
    ("3", "4"): "¾",
    ("1", "5"): "⅕",
    ("2", "5"): "⅖",
    ("3", "5"): "⅗",
    ("4", "5"): "⅘",
    ("1", "6"): "⅙",
    ("5", "6"): "⅚",
    ("1", "8"): "⅛",
    ("3", "8"): "⅜",
    ("5", "8"): "⅝",
    ("7", "8"): "⅞",
}

# Sort commands longest-first so \longleftrightarrow matches before \leftarrow, etc.
_SORTED_COMMANDS = sorted(LATEX_SYMBOLS.keys(), key=len, reverse=True)
_CMD_PATTERN = re.compile(
    "|".join(
        re.escape(cmd) + (r"(?![a-zA-Z])" if cmd[-1].isalpha() else "")
        for cmd in _SORTED_COMMANDS
    )
)


def _convert_super_sub(expr: str) -> str:
    """Convert ^x, ^{...}, _x, _{...} into Unicode superscripts and subscripts where possible."""

    def _replace_sup(match: re.Match[str]) -> str:
        inner = match.group(1) if match.group(1) is not None else match.group(2)
        if inner and all(ch in SUPERSCRIPT_MAP for ch in inner):
            return "".join(SUPERSCRIPT_MAP[ch] for ch in inner)
        return f"^({inner})" if len(inner) > 1 else f"^{inner}"

    def _replace_sub(match: re.Match[str]) -> str:
        inner = match.group(1) if match.group(1) is not None else match.group(2)
        if inner and all(ch in SUBSCRIPT_MAP for ch in inner):
            return "".join(SUBSCRIPT_MAP[ch] for ch in inner)
        return f"_({inner})" if len(inner) > 1 else f"_{inner}"

    expr = re.sub(r"\^(?:\{([^{}]+)\}|([0-9a-zA-Z+-]))", _replace_sup, expr)
    expr = re.sub(r"_(?:\{([^{}]+)\}|([0-9a-zA-Z+-]))", _replace_sub, expr)
    return expr


def _latex_line_to_unicode(expr: str) -> str:
    """Convert a single-line LaTeX math expression into a clean Unicode string."""
    s = expr.strip()
    if not s:
        return ""

    # Strip \left and \right sizing prefixes
    s = re.sub(r"\\(?:left|right|big|Big|bigg|Bigg)\b\s*", "", s)

    # \mathbb{R} -> ℝ
    s = re.sub(
        r"\\mathbb\{\s*([A-Z])\s*\}",
        lambda m: BLACKBOARD_BOLD.get(m.group(1), m.group(1)),
        s,
    )

    # Text/font wrappers: \text{...}, \mathrm{...}, \mathbf{...}, \operatorname{...}
    for _ in range(3):
        s = re.sub(
            r"\\(?:text|mathrm|mathbf|mathit|mathsf|mathtt|mathcal|operatorname)\{([^{}]*)\}",
            r"\1",
            s,
        )

    # \sqrt{...} -> √... or √(...)
    def _replace_sqrt(m: re.Match[str]) -> str:
        inner = _latex_line_to_unicode(m.group(1).strip())
        if len(inner) <= 1 or inner.isalnum():
            return f"√{inner}"
        return f"√({inner})"

    s = re.sub(r"\\sqrt\{([^{}]+)\}", _replace_sqrt, s)

    # \frac{a}{b} -> ½ or a/b
    def _replace_frac(m: re.Match[str]) -> str:
        num = _latex_line_to_unicode(m.group(1).strip())
        den = _latex_line_to_unicode(m.group(2).strip())
        if (num, den) in VULGAR_FRACTIONS:
            return VULGAR_FRACTIONS[(num, den)]
        num_str = f"({num})" if (" " in num or "+" in num or "-" in num) else num
        den_str = f"({den})" if (" " in den or "+" in den or "-" in den) else den
        return f"{num_str}/{den_str}"

    s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", _replace_frac, s)

    # Replace LaTeX symbol commands
    s = _CMD_PATTERN.sub(lambda m: LATEX_SYMBOLS[m.group(0)], s)

    # Superscripts and subscripts
    s = _convert_super_sub(s)

    # Clean up remaining grouping braces {x} -> x when unescaped
    s = re.sub(r"\{([^{}]*)\}", r"\1", s)

    # Collapse redundant horizontal whitespace
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s


def latex_to_unicode(expr: str) -> str:
    """Convert a single-line or multi-line LaTeX math expression into Unicode."""
    if "\n" in expr:
        lines = [_latex_line_to_unicode(ln) for ln in expr.splitlines() if ln.strip()]
        return "\n".join(lines)
    return _latex_line_to_unicode(expr)


def _math_inline_rule(state: StateInline, silent: bool) -> bool:
    """
    markdown-it inline rule for `$...$` and `$$...$$` math expressions.
    Follows Pandoc / GitHub `tex_math_dollars` delimiter rules so currency like
    `$100 and $200` is never mistaken for math.
    """
    src = state.src
    pos = state.pos
    max_pos = state.posMax

    if src[pos] != "$":
        return False

    # Check if $$...$$ or $...$
    is_double = (pos + 1 < max_pos) and (src[pos + 1] == "$")
    delim = "$$" if is_double else "$"
    delim_len = 2 if is_double else 1
    start = pos + delim_len

    if start >= max_pos:
        return False

    if not is_double:
        # Opening $ must not be followed immediately by whitespace or another $
        first_ch = src[start]
        if first_ch in (" ", "\t", "\n", "$"):
            return False
        # Opening $ must not be preceded by an alphanumeric char or $
        if pos > 0 and (src[pos - 1].isalnum() or src[pos - 1] == "$"):
            return False

    # Scan for closing delimiter
    search_pos = start
    end = -1
    while search_pos < max_pos:
        idx = src.find(delim, search_pos)
        if idx == -1:
            return False
        # Ignore escaped \$
        backslashes = 0
        k = idx - 1
        while k >= start and src[k] == "\\":
            backslashes += 1
            k -= 1
        if backslashes % 2 == 1:
            search_pos = idx + delim_len
            continue
        end = idx
        break

    if end == -1 or end == start:
        return False

    raw_expr = src[start:end]
    if "\n" in raw_expr and not is_double:
        return False

    if not is_double:
        # Closing $ must not be preceded by whitespace
        if src[end - 1] in (" ", "\t", "\n"):
            return False
        # Closing $ must not be followed by a digit or alphanumeric char (e.g. $100 and $200)
        after_idx = end + delim_len
        if after_idx < max_pos and (src[after_idx].isdigit() or src[after_idx] == "$"):
            return False
        # Purely numeric content like $100$ without operators/commands: if followed by words, keep math,
        # but if raw_expr contains spaces and no math commands/operators, be conservative
        if (
            " " in raw_expr
            and "\\" not in raw_expr
            and not any(c in raw_expr for c in "+-=<>^_*/()")
        ):
            return False

    if not silent:
        rendered = latex_to_unicode(raw_expr)
        state.pending += rendered

    state.pos = end + delim_len
    return True


def _math_block_rule(
    state: StateBlock, start_line: int, end_line: int, silent: bool
) -> bool:
    """
    markdown-it block rule for multi-line display math:
    $$
    ...
    $$
    """
    pos = state.bMarks[start_line] + state.tShift[start_line]
    max_pos = state.eMarks[start_line]
    line_text = state.src[pos:max_pos].strip()

    if not line_text.startswith("$$"):
        return False

    # Single-line $$ ... $$ block
    if len(line_text) > 2 and line_text.endswith("$$") and len(line_text) >= 4:
        if silent:
            return True
        state.line = start_line + 1
        token_open = state.push("paragraph_open", "p", 1)
        token_open.map = [start_line, state.line]
        token_inline = state.push("inline", "", 0)
        token_inline.content = line_text
        token_inline.map = [start_line, state.line]
        token_inline.children = []
        state.push("paragraph_close", "p", -1)
        return True

    if line_text != "$$":
        return False

    # Multi-line $$ ... $$
    next_line = start_line + 1
    found_close = False
    expr_lines = []
    while next_line < end_line:
        l_pos = state.bMarks[next_line] + state.tShift[next_line]
        l_max = state.eMarks[next_line]
        cur = state.src[l_pos:l_max].strip()
        if cur == "$$":
            found_close = True
            break
        expr_lines.append(cur)
        next_line += 1

    if not found_close:
        return False
    if silent:
        return True

    state.line = next_line + 1
    inner_body = "\n".join(ln for ln in expr_lines if ln.strip())
    token_open = state.push("paragraph_open", "p", 1)
    token_open.map = [start_line, state.line]
    token_inline = state.push("inline", "", 0)
    token_inline.content = f"$${inner_body}$$"
    token_inline.map = [start_line, state.line]
    token_inline.children = []
    state.push("paragraph_close", "p", -1)
    return True


def enable_latex_math(parser: MarkdownIt) -> MarkdownIt:
    """Register inline `$...$` / `$$...$$` and block `$$...$$` LaTeX math rules on a MarkdownIt parser."""
    parser.inline.ruler.after("backticks", "math_inline", _math_inline_rule)
    parser.block.ruler.before("fence", "math_block", _math_block_rule)
    return parser

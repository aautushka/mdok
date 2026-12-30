from rich.console import Console

from mdok.renderer import DocMarkdown
from mdok.theme import DEFAULT_THEME


def _render_md(markup: str, width: int = 80) -> str:
    md = DocMarkdown(markup, doc_width=width)
    console = Console(theme=DEFAULT_THEME, record=True, width=width)
    with console.capture() as capture:
        console.print(md)
    return capture.get()


def test_latex_arrows_and_bidirectional_symbols():
    output = _render_md(
        "Sync: Client $\\leftrightarrow$ Gateway $\\rightarrow$ Worker $\\Rightarrow$ DB."
    )
    assert "Client ↔ Gateway → Worker ⇒ DB." in output
    assert "\\leftrightarrow" not in output
    assert "$" not in output


def test_latex_relations_sets_and_greek():
    output = _render_md(
        "For $\\forall x \\in \\mathbb{R}$, $\\alpha \\le \\beta \\neq \\infty$ and $A \\subseteq B$."
    )
    assert "For ∀ x ∈ ℝ, α ≤ β ≠ ∞ and A ⊆ B." in output


def test_latex_superscripts_subscripts_no_emphasis_collision():
    output = _render_md("Equation: $x_1^2 + x_2^2 = r^2$ and $a_{i+1} = a_i + 1$.")
    assert "x₁² + x₂² = r²" in output
    assert "aᵢ₊₁ = aᵢ + 1" in output
    assert "_" not in output


def test_latex_fractions_and_roots():
    output = _render_md("Ratio $\\frac{1}{2}$ and $\\sqrt{x + 1}$ or $\\frac{a+b}{c}$.")
    assert "½" in output
    assert "√(x + 1)" in output
    assert "(a+b)/c" in output


def test_latex_display_math_block():
    markup = "Display equation:\n\n$$\n\\sum_{i=1}^{n} x_i \\ge \\sqrt{n}\n$$\n"
    output = _render_md(markup)
    assert "∑ᵢ₌₁ⁿ xᵢ ≥ √n" in output
    assert "$$" not in output


def test_latex_in_tables_and_headings():
    markup = (
        "## Flow $A \\leftrightarrow B$\n\n"
        "| Direction | Bound |\n"
        "| --- | --- |\n"
        "| $A \\leftrightarrow B$ | $O(n^2)$ |\n"
    )
    output = _render_md(markup)
    assert "Flow A ↔ B" in output
    assert "A ↔ B" in output
    assert "O(n²)" in output


def test_currency_and_code_not_treated_as_math():
    markup = (
        "Prices range between $100 and $200 per unit.\n\n"
        "Inline code `$\\leftrightarrow$` stays literal."
    )
    output = _render_md(markup)
    assert "$100 and $200" in output
    assert "$\\leftrightarrow$" in output


def test_extensible_arrows_and_xrightarrow():
    output = _render_md(
        "Transition $A \\xrightarrow{predicate} B$ and $C \\xleftarrow[g]{f} D$ and $E \\xRightarrow{\\alpha} F$ and $S_i \\xrightarrow{x_{i+1}} S_{i+1}$.",
        width=120,
    )
    assert "A −−predicate−−→ B" in output
    assert "C ←−−f/g−− D" in output
    assert "E ══α══⇒ F" in output
    assert "Sᵢ −−xᵢ₊₁−−→ Sᵢ₊₁" in output
    assert "\\xrightarrow" not in output


def test_standalone_and_bare_xrightarrow():
    output = _render_md(
        "Bare macro: A \\xrightarrow{predicate} B and pre-stripped \\xrightarrowpredicate here."
    )
    assert "A −−predicate−−→ B" in output
    assert "−−predicate−−→ here." in output


def test_overset_underset_and_stackrel():
    output = _render_md(
        "Map $A \\overset{predicate}{\\rightarrow} B$, $X \\stackrel{def}{=} Y$, and $\\underset{n \\to \\infty}{\\lim} a_n$."
    )
    assert "A −−predicate−−→ B" in output
    assert "X ≝ Y" in output
    assert "lim_(n → ∞) aₙ" in output


def test_accents_fonts_roots_and_combinatorics():
    output = _render_md(
        "Fonts $\\mathcal{L}$, $\\mathfrak{g}$, $\\mathbb{Z}_2$; "
        "roots $\\sqrt[3]{8} = 2$ and $\\sqrt[n]{x+1}$; "
        "combinatorics $\\binom{n}{k} \\equiv 1 \\pmod{p}$; "
        "accents $\\hat{x}, \\bar{y}, \\vec{v}$."
    )
    assert "ℒ" in output
    assert "𝔤" in output
    assert "ℤ₂" in output
    assert "∛8 = 2" in output
    assert "ⁿ√(x+1)" in output
    assert "C(n, k) ≡ 1 (mod p)" in output
    assert "x\u0302" in output
    assert "y\u0304" in output
    assert "v\u20d7" in output


def test_environments_cases_matrix_aligned():
    markup = (
        "$$\n"
        "f(x) = \\begin{cases}\n"
        "1 & \\text{if } x > 0 \\\\\n"
        "0 & \\text{otherwise}\n"
        "\\end{cases}\n"
        "$$\n\n"
        "Matrix $M = \\begin{bmatrix} a & b \\\\ c & d \\end{bmatrix}$.\n"
    )
    output = _render_md(markup)
    assert "1, if x > 0" in output
    assert "0, otherwise" in output
    assert "M = [a, b; c, d]." in output


def test_paren_and_bracket_math_delimiters():
    markup = (
        "Inline \\(x_1 \\xrightarrow{p} x_2\\), escaped \\[1\\], and block:\n\n"
        "\\[\n\\forall x \\in \\mathbb{R}, x^2 \\ge 0\n\\]\n"
    )
    output = _render_md(markup)
    assert "x₁ −−p−−→ x₂" in output
    assert "[1]" in output
    assert "∀ x ∈ ℝ, x² ≥ 0" in output


def test_box_drawing_arrow_normalized_to_math_minus():
    markup = (
        "Diagram in code block:\n\n"
        "```text\n"
        "       predicate\n"
        "    A ──────────→ B\n"
        "    C ←────────── D\n"
        "    ├───┤ X ────→ Y\n"
        "```\n\n"
        "And inline: A ──────────→ B.\n"
    )
    output = _render_md(markup)
    assert "A −−−−−−−−−−→ B" in output
    assert "C ←−−−−−−−−−− D" in output
    assert "├───┤ X −−−−→ Y" in output
    assert "──────────→" not in output

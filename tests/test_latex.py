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

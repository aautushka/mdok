from rich.console import Console

from mdok.renderer import DocMarkdown
from mdok.theme import DEFAULT_THEME

SAMPLE_ALERT_MD = """
> [!NOTE]
> This is an informative callout box.

> [!IMPORTANT]
> Critical deployment step that must be readable.

> Standard blockquote without alert tag.
"""


def test_callouts_rendering():
    md = DocMarkdown(SAMPLE_ALERT_MD)
    console = Console(theme=DEFAULT_THEME, width=90, record=True)
    segments = list(console.render(md))
    with console.capture() as capture:
        console.print(md)

    output = capture.get()
    assert "NOTE" in output
    assert "informative callout box" in output
    assert "IMPORTANT" in output
    assert "Critical deployment step" in output
    assert "Standard blockquote" in output

    # Body text inside [!IMPORTANT] must not have italic (which triggers reverse-video
    # light background in less/terminals) or dim grey styling
    important_segs = [s for s in segments if "Critical deployment step" in s.text]
    assert len(important_segs) == 1
    seg_style = important_segs[0].style
    if seg_style is not None:
        assert seg_style.italic is not True
        assert seg_style.dim is not True
        assert seg_style.bgcolor is None

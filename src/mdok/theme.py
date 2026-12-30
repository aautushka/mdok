from typing import Dict

from rich import box
from rich.box import Box
from rich.theme import Theme

# Clean Booktabs Box: top rule, header separator, bottom rule, no vertical bars.
BOOKTABS = box.HORIZONTALS

BOX_STYLES: Dict[str, Box] = {
    "booktabs": box.HORIZONTALS,
    "simple": box.SIMPLE,
    "simple_head": box.SIMPLE_HEAD,
    "minimal": box.MINIMAL,
    "rounded": box.ROUNDED,
    "none": box.ASCII,
}

# Original classic document theme
CLASSIC_THEME = Theme(
    {
        "markdown.h1": "bold bright_white underline",
        "markdown.h1.border": "dim cyan",
        "markdown.h2": "bold cyan",
        "markdown.h3": "bold white",
        "markdown.h4": "bold dim white",
        "markdown.h5": "dim cyan",
        "markdown.h6": "dim white",
        "markdown.hr": "dim bright_black",
        "markdown.item.bullet": "cyan",
        "markdown.item.number": "dim cyan",
        "markdown.block_quote": "dim white",
        "markdown.block_quote.border": "dim cyan",
        "markdown.link": "underline cyan",
        "markdown.link_url": "dim underline bright_blue",
        "markdown.link.bracket": "dim #6272a4",
        "markdown.link.file": "bold bright_cyan",
        "markdown.link.file.missing": "bold red",
        "markdown.link.image": "bold bright_cyan",
        "markdown.link.anchor": "cyan",
        "markdown.link.external": "underline bright_blue",
        "markdown.image.border": "dim cyan",
        "markdown.image.meta": "dim white",
        "markdown.table.border": "dim bright_black",
        "markdown.table.header": "bold white",
        "markdown.code": "#e0af68 on grey15",
        "markdown.code_block": "none",
        "markdown.diagram.border": "dim cyan",
        "markdown.diagram.text": "bold bright_white",
        "markdown.diagram.arrow": "cyan",
        "markdown.diagram.label": "#88c0d0",
        "markdown.diff.add": "bold bright_green",
        "markdown.diff.mod": "bold bright_yellow",
        "markdown.diff.del": "bold bright_red",
    }
)

# Subtle, low-glare document theme optimized for code-heavy technical/LLM docs
SOFT_DARK_THEME = Theme(
    {
        "markdown.h1": "bold bright_white underline",
        "markdown.h1.border": "dim cyan",
        "markdown.h2": "bold #7dcfff",
        "markdown.h3": "bold #e5e9f0",
        "markdown.h4": "bold #a9b1d6",
        "markdown.h5": "dim cyan",
        "markdown.h6": "dim white",
        "markdown.hr": "dim bright_black",
        "markdown.item.bullet": "dim cyan",
        "markdown.item.number": "dim cyan",
        "markdown.block_quote": "dim white",
        "markdown.block_quote.border": "dim cyan",
        "markdown.link": "underline #7dcfff",
        "markdown.link_url": "dim underline bright_blue",
        "markdown.link.bracket": "dim #565f89",
        "markdown.link.file": "bold #7dcfff",
        "markdown.link.file.missing": "bold #f7768e",
        "markdown.link.image": "bold #7dcfff",
        "markdown.link.anchor": "italic #7dcfff",
        "markdown.link.external": "underline #7aa2f7",
        "markdown.image.border": "dim cyan",
        "markdown.image.meta": "dim white",
        "markdown.table.border": "dim bright_black",
        "markdown.table.header": "bold #e5e9f0",
        "markdown.code": "not bold #e0af68 on #16161e",
        "markdown.code_block": "none",
        "markdown.diagram.border": "dim cyan",
        "markdown.diagram.text": "bold bright_white",
        "markdown.diagram.arrow": "cyan",
        "markdown.diagram.label": "#88c0d0",
        "markdown.diff.add": "bold #9ece6a",
        "markdown.diff.mod": "bold #e0af68",
        "markdown.diff.del": "bold #f7768e",
    }
)

DEFAULT_THEME = SOFT_DARK_THEME

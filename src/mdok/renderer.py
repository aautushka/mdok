import os
import re
from typing import Any, ClassVar, Dict, List, Optional, Tuple, Union
from urllib.parse import unquote

from markdown_it.token import Token
from rich.box import Box
from rich.cells import cell_len
from rich.console import Console, ConsoleOptions, Group, RenderResult
from rich.markdown import (
    BlockQuote,
    CodeBlock,
    Heading,
    ListElement,
    ListItem,
    Markdown,
    MarkdownContext,
    MarkdownElement,
    MarkdownIt,
    Paragraph,
    TableBodyElement,
    TableDataElement,
    TableHeaderElement,
    TableRowElement,
    UnknownElement,
)
from rich.padding import Padding
from rich.panel import Panel
from rich.segment import Segment
from rich.style import Style
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text, TextType

from mdok.canvas import rstrip_segments
from mdok.diff import DiffHunk, match_block_diff
from mdok.images import DocImageItem
from mdok.latex import enable_latex_math, normalize_box_arrows
from mdok.mermaid import MermaidDiagram, is_mermaid_flowchart, parse_mermaid_flowchart
from mdok.theme import BOOKTABS, BOX_STYLES

DIFF_GUTTER_HEAD = "█"
DIFF_GUTTER_BODY = "▊"
DIFF_GUTTER_WIDTH = 6
DIFF_MARKER_RE = re.compile(r"\x00MDOK_DIFF_(add|mod|del)_(HEAD|BODY)\x00")


def _inject_diff_markers(
    lines: List[List[Segment]], diff_kind: Optional[str]
) -> List[List[Segment]]:
    """Attach diff metadata (`Style.from_meta`) to rendered lines of a sub-element
    without changing text length, so Rich's cell-width calculations never clip text."""
    if not diff_kind:
        return lines
    out: List[List[Segment]] = []
    first = True
    for line in lines:
        stripped = rstrip_segments(line)
        if not stripped:
            out.append(line)
            continue
        tag = "HEAD" if first else "BODY"
        first = False
        meta_style = Style.from_meta({"mdok_diff": diff_kind, "mdok_diff_tag": tag})
        first_seg = line[0]
        combined_style = (
            (first_seg.style + meta_style) if first_seg.style else meta_style
        )
        new_first = Segment(first_seg.text, combined_style, first_seg.control)
        out.append([new_first] + list(line[1:]))
    return out


def calculate_smart_column_widths(
    headers: List[str],
    rows: List[List[str]],
    available_width: int,
) -> List[int]:
    """
    Calculates balanced column widths using non-linear volume-weighted allocation.

    - Every column is guaranteed at least its longest unbreakable token + padding
      (atomic badge & token preservation).
    - Unwrapped ideal widths are respected (tables that fit stay compact).
    - Surplus space is distributed via a continuous utility function weighted by
      information volume (total text / rows), ensuring prose/description columns
      receive comfortable reading widths without inflating short token columns.
    """
    col_count = len(headers)
    if col_count == 0:
        return []
    if col_count == 1:
        return [max(3, available_width)]

    min_widths = [0] * col_count
    ideal_widths = [0] * col_count
    total_lens = [0] * col_count

    num_rows = max(1, len(rows))

    badge_pattern = re.compile(r"^([\u2600-\u27bf\U0001f300-\U0001f9ff]\s*\S+)")

    def _token_min(word: str) -> int:
        subparts = [p for p in re.split(r"[-/]", word) if p]
        if subparts:
            return max(cell_len(p) for p in subparts)
        return cell_len(word)

    for c in range(col_count):
        h_text = headers[c] if c < len(headers) else ""
        body_cells = [r[c] if c < len(r) else "" for r in rows]

        b_min = 2
        badge_min = 0
        body_ideal = 0
        body_tot = 0
        has_body_content = False

        # Measure body cells: body cells define ideal width, volume, and primary min-content
        for cell in body_cells:
            plain = str(cell)
            cell_length = cell_len(plain)
            if cell_length > 0:
                has_body_content = True
            body_tot += cell_length
            lines = plain.split("\n")
            for line in lines:
                body_ideal = max(body_ideal, cell_len(line))
                badge_m = badge_pattern.match(line.strip())
                if badge_m:
                    badge_min = max(badge_min, cell_len(badge_m.group(1)))
                for word in line.split():
                    # Token min length, capped at 13 so code signatures don't starve other columns
                    b_min = max(b_min, min(_token_min(word), 13))

        # Measure header: header sets wrap boundary, but does not dictate width
        # if body content is sparse (headers can wrap / fold)
        h_min = 2
        h_ideal = 0
        h_plain = str(h_text)
        for line in h_plain.split("\n"):
            h_ideal = max(h_ideal, cell_len(line))
            badge_m = badge_pattern.match(line.strip())
            if badge_m:
                badge_min = max(badge_min, cell_len(badge_m.group(1)))
            for word in line.split():
                h_min = max(h_min, min(_token_min(word), 13))

        if has_body_content:
            # Atomic badges must never be split. Body tokens and header tokens set min width.
            # Long header tokens fold if body is sparse.
            col_min = max(badge_min, b_min, h_min)
            min_widths[c] = col_min
            ideal_widths[c] = max(min_widths[c], body_ideal, h_ideal)
            total_lens[c] = body_tot
        else:
            col_min = max(badge_min, h_min, 3)
            min_widths[c] = col_min
            ideal_widths[c] = max(min_widths[c], h_ideal)
            total_lens[c] = cell_len(h_plain)

    total_ideal = sum(ideal_widths)
    if total_ideal <= available_width:
        return ideal_widths

    sum_min = sum(min_widths)
    if sum_min >= available_width:
        deficit = sum_min - available_width
        allocated = list(min_widths)
        while deficit > 0:
            candidates = [c for c in range(col_count) if allocated[c] > 3]
            if not candidates:
                break
            best_c = max(candidates, key=lambda c: (allocated[c], -c))
            allocated[best_c] -= 1
            deficit -= 1
        return allocated

    surplus = available_width - sum_min
    extra_wanted = [ideal_widths[c] - min_widths[c] for c in range(col_count)]

    # Continuous volume-weighted utility function
    # Columns with high text volume (narratives, descriptions) receive the lion's share
    # of surplus width, while short token columns remain compact.
    weights = []
    for c in range(col_count):
        if extra_wanted[c] <= 0:
            weights.append(0.0)
        else:
            avg_vol = total_lens[c] / (num_rows + 1)
            weights.append(extra_wanted[c] * (avg_vol**1.5))

    sum_weights = sum(weights) or 1.0

    allocated = list(min_widths)
    for c in range(col_count):
        if weights[c] > 0:
            share = int(surplus * (weights[c] / sum_weights))
            allocated[c] += min(share, extra_wanted[c])

    remainder = available_width - sum(allocated)
    while remainder > 0:
        candidates = [
            (total_lens[c], extra_wanted[c] - (allocated[c] - min_widths[c]), c)
            for c in range(col_count)
            if (allocated[c] - min_widths[c]) < extra_wanted[c]
        ]
        if not candidates:
            best_c = max(range(col_count), key=lambda c: total_lens[c])
            allocated[best_c] += remainder
            break
        candidates.sort(reverse=True)
        _, can_add, best_c = candidates[0]
        step = min(remainder, max(1, can_add))
        allocated[best_c] += step
        remainder -= step

    diff = available_width - sum(allocated)
    if diff != 0:
        best_c = max(range(col_count), key=lambda c: total_lens[c])
        allocated[best_c] = max(3, allocated[best_c] + diff)

    return allocated


class DocTableElement(MarkdownElement):
    """
    Enhanced Table element with:
    - Clean Booktabs borders (or configurable box style)
    - Row separation lines to prevent multi-line rows fusing together
    - Respected column alignments (left, center, right)
    - Soft word wrapping without breaking layout
    - Smart column width budgeting (wide tables don't vertically collapse)
    """

    box_style: ClassVar[Box] = BOOKTABS
    show_lines: ClassVar[bool] = True

    def __init__(self) -> None:
        self.header: Optional[TableHeaderElement] = None
        self.body: Optional[TableBodyElement] = None

    def on_child_close(self, context: MarkdownContext, child: MarkdownElement) -> bool:
        if isinstance(child, TableHeaderElement):
            self.header = child
        elif isinstance(child, TableBodyElement):
            self.body = child
        else:
            raise RuntimeError(f"Unexpected child in table: {type(child)}")
        return False

    def get_column_data(self) -> Tuple[List[str], List[List[str]]]:
        headers: List[str] = []
        if self.header is not None and self.header.row is not None:
            for cell in self.header.row.cells:
                headers.append(DIFF_MARKER_RE.sub("", cell.content.plain))
        elif self.body is not None and self.body.rows:
            headers = [f"Col {i + 1}" for i in range(len(self.body.rows[0].cells))]

        rows: List[List[str]] = []
        if self.body is not None:
            for row in self.body.rows:
                rows.append(
                    [DIFF_MARKER_RE.sub("", cell.content.plain) for cell in row.cells]
                )
        return headers, rows

    def get_ideal_width(self) -> int:
        headers, rows = self.get_column_data()
        col_count = len(headers)
        if col_count == 0:
            return 0
        ideal_widths = [0] * col_count
        for c in range(col_count):
            h_text = headers[c] if c < len(headers) else ""
            all_cells = [h_text] + [r[c] if c < len(r) else "" for r in rows]
            c_ideal = 2
            for cell in all_cells:
                plain = str(cell)
                for line in plain.split("\n"):
                    c_ideal = max(c_ideal, cell_len(line))
            ideal_widths[c] = c_ideal + 2
        extra = max(0, col_count - 1)
        return sum(ideal_widths) + extra

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        table = Table(
            box=self.box_style,
            show_lines=self.show_lines,
            pad_edge=False,
            style="markdown.table.border",
            show_edge=False,
            collapse_padding=False,
            padding=(0, 1),
            expand=False,
        )

        headers, rows = self.get_column_data()
        column_count = len(headers)

        if self.header is not None and self.header.row is not None:
            for cell in self.header.row.cells:
                heading = cell.content.copy()
                heading.stylize("markdown.table.header")
                justify = getattr(cell, "justify", "left")
                table.add_column(
                    heading,
                    justify=justify,
                    overflow="fold",
                    no_wrap=False,
                )
        elif self.body is not None and self.body.rows:
            for cell in self.body.rows[0].cells:
                justify = getattr(cell, "justify", "left")
                table.add_column(justify=justify, overflow="fold", no_wrap=False)

        if self.body is not None:
            for row in self.body.rows:
                row_content = [cell.content for cell in row.cells]
                while len(row_content) < column_count:
                    row_content.append(Text(""))
                row_diff = getattr(row, "_diff_kind", None)
                if not row_diff:
                    for cell in row.cells:
                        cell_diff = getattr(cell, "_diff_kind", None)
                        if cell_diff:
                            row_diff = cell_diff
                            break
                row_style = (
                    Style.from_meta({"mdok_diff": row_diff}) if row_diff else None
                )
                table.add_row(*row_content[:column_count], style=row_style)

        # Apply smart column widths
        if column_count > 0:
            extra = table._extra_width
            total_padding = sum(
                table._get_padding_width(i) for i in range(column_count)
            )
            avail = max(column_count * 3, options.max_width - extra - total_padding)
            col_widths = calculate_smart_column_widths(headers, rows, avail)
            for col, w in zip(table.columns, col_widths):
                col.width = w

        yield Text("")  # Spacing before table
        yield table
        yield Text("")  # Spacing after table


BR_PATTERN = re.compile(r"(?i)<br\s*/?>")
HTML_ANCHOR_INLINE_RE = re.compile(
    r'^<a\b[^>]*\b(?:id|name)\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)[^>]*>(?:\s*</a>)?|^</a>|^<a\b[^>]*\b(?:id|name)\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)[^>]*/>',
    re.IGNORECASE,
)
HTML_ANCHOR_LINE_RE = re.compile(
    r'^(?:\s*<a\b[^>]*\b(?:id|name)\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)[^>]*>(?:\s*</a>)?\s*|\s*<a\b[^>]*\b(?:id|name)\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)[^>]*/>\s*)+$',
    re.IGNORECASE,
)


def _html_anchor_block_rule(
    state: Any, start_line: int, end_line: int, silent: bool
) -> bool:
    """Consume standalone `<a id="..."></a>` anchor lines without emitting empty paragraphs."""
    pos = state.bMarks[start_line] + state.tShift[start_line]
    max_pos = state.eMarks[start_line]
    line_text = state.src[pos:max_pos].strip()
    if not line_text.startswith("<"):
        return False
    if HTML_ANCHOR_LINE_RE.match(line_text):
        if not silent:
            state.line = start_line + 1
        return True
    return False


def _html_anchor_inline_rule(state: Any, silent: bool) -> bool:
    """Strip inline `<a id="..."></a>` / `<a name="..."></a>` bookmark tags while preserving technical `<Tag>` text."""
    src = state.src
    pos = state.pos
    if src[pos] != "<":
        return False
    m = HTML_ANCHOR_INLINE_RE.match(src[pos:])
    if not m:
        return False
    end_pos = pos + m.end()
    # If the anchor was at the start of the line/pending buffer (or preceded by space)
    # and is followed by spaces, consume one adjacent space run to avoid leading/double spaces.
    if (pos == 0 or src[pos - 1] in (" ", "\t", "\n")) and end_pos < state.posMax:
        while end_pos < state.posMax and src[end_pos] in (" ", "\t"):
            if pos > 0 and src[pos - 1] in (" ", "\t"):
                end_pos += 1
            elif pos == 0:
                end_pos += 1
            else:
                break
    state.pos = end_pos
    return True


class DocTableDataElement(TableDataElement):
    """
    Table data cell supporting <br>, <br/>, <br /> HTML line breaks
    inside table cells.
    """

    def on_enter(self, context: MarkdownContext) -> None:
        super().on_enter(context)
        self._diff_kind = getattr(self, "_diff_kind", None)

    def on_child_close(self, context: MarkdownContext, child: MarkdownElement) -> bool:
        if isinstance(child, DocImageItem):
            self.content.append_text(child.build_badge_text(context.console))
            return False
        return super().on_child_close(context, child)

    def on_text(self, context: MarkdownContext, text: TextType) -> None:
        code_style = context.console.get_style("markdown.code", default=None)
        is_code = code_style is not None and context.current_style == code_style
        if isinstance(text, str) and not is_code:
            parts = BR_PATTERN.split(text)
            if len(parts) > 1:
                for i, part in enumerate(parts):
                    if i > 0:
                        self.content.append("\n")
                    if part:
                        self.content.append(part, context.current_style)
                return
            self.content.append(text, context.current_style)
        elif isinstance(text, str):
            self.content.append(text, context.current_style)
        else:
            self.content.append_text(text)


class DocParagraph(Paragraph):
    """
    Paragraph supporting <br>, <br/>, <br /> HTML line breaks and embedded Figure Cards.
    """

    def on_enter(self, context: MarkdownContext) -> None:
        super().on_enter(context)
        self.blocks: List[Any] = []

    def on_child_close(self, context: MarkdownContext, child: MarkdownElement) -> bool:
        if isinstance(child, DocImageItem):
            if self.text.plain.strip():
                self.text.justify = None
                self.blocks.append(self.text)
                self.text = Text(justify="left")
            elif self.text.plain:
                self.text = Text(justify="left")
            self.blocks.append(child)
            return False
        return super().on_child_close(context, child)

    def on_text(self, context: MarkdownContext, text: TextType) -> None:
        code_style = context.console.get_style("markdown.code", default=None)
        is_code = code_style is not None and context.current_style == code_style
        if isinstance(text, str) and not is_code:
            parts = BR_PATTERN.split(text)
            if len(parts) > 1:
                for i, part in enumerate(parts):
                    if i > 0:
                        self.text.append("\n")
                    if part:
                        self.text.append(part, context.current_style)
                return
            self.text.append(text, context.current_style)
        elif isinstance(text, str):
            self.text.append(text, context.current_style)
        else:
            self.text.append_text(text)

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        # Standard Rich Paragraph sets justify="left" if not specified, which forces
        # line wrapping to pad trailing spaces across the full width. Setting justify to None
        # preserves clean natural wrapping without phantom trailing spaces on yank.
        self.text.justify = None
        if getattr(self, "blocks", None):
            items: List[Any] = list(self.blocks)
            if self.text.plain.strip():
                items.append(self.text)
            for idx, item in enumerate(items):
                if idx > 0:
                    yield Text("")
                yield item
        else:
            yield self.text


ALERT_TYPES = {
    "[!NOTE]": ("NOTE", "cyan", "ℹ"),
    "[!TIP]": ("TIP", "green", "💡"),
    "[!IMPORTANT]": ("IMPORTANT", "magenta", "★"),
    "[!WARNING]": ("WARNING", "#e0af68", "⚠"),
    "[!CAUTION]": ("CAUTION", "red", "✖"),
}


class DocBlockQuote(BlockQuote):
    """
    Enhanced blockquote supporting GitHub-style alert callouts:
    > [!NOTE]
    > [!TIP]
    > [!WARNING]
    > [!IMPORTANT]
    > [!CAUTION]
    """

    def on_enter(self, context: MarkdownContext) -> None:
        self.style = context.console.get_style(self.style_name, default="none")
        self.text = Text(justify="left")

    def on_leave(self, context: MarkdownContext) -> None:
        pass

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        # Check if blockquote starts with an alert marker
        raw_text = ""
        for el in self.elements:
            if hasattr(el, "text"):
                raw_text = str(el.text).strip()
                break

        first_word = raw_text.split()[0].upper() if raw_text else ""
        if first_word in ALERT_TYPES:
            label, color, icon = ALERT_TYPES[first_word]
            # Strip the marker prefix from the first element's text
            for el in self.elements:
                if hasattr(el, "text") and hasattr(el.text, "plain"):
                    idx = el.text.plain.upper().find(first_word)
                    if idx != -1:
                        cut = idx + len(first_word)
                        sliced = el.text[cut:]
                        ws_len = len(sliced.plain) - len(sliced.plain.lstrip())
                        el.text = sliced[ws_len:] if ws_len > 0 else sliced
                    break

            content_renderables = list(self.elements)
            panel = Panel(
                Group(*content_renderables),
                title=f"[{color} bold]{icon} {label}[/]",
                title_align="left",
                border_style=f"dim {color}",
                padding=(0, 1),
            )
            yield panel
        else:
            # Fall back to standard blockquote rendering
            yield from super().__rich_console__(console, options)


class DocHeading(Heading):
    """Heading rendered without trailing space padding."""

    def on_child_close(self, context: MarkdownContext, child: MarkdownElement) -> bool:
        if isinstance(child, DocImageItem):
            self.text.append_text(child.build_badge_text(context.console))
            return False
        return super().on_child_close(context, child)

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        # Standard Rich Heading centers h1 and h2 by setting text.justify="center",
        # which pads both sides with spaces across the entire options.max_width.
        # When rendered in left-aligned documents or pagers, left-aligned headings
        # without padding provide clean visual reading and zero phantom whitespace on yank.
        self.text.justify = None
        yield self.text


class DocCodeBlock(CodeBlock):
    """Code block that renders Mermaid flowcharts/graphs as visual terminal diagrams,
    falling back to a standard raw CodeBlock if parsing or rendering fails for any reason."""

    def __init__(self, lexer_name: str, theme: str) -> None:
        super().__init__(lexer_name, theme)
        self._diff_kind: Optional[str] = None
        self._token_map: Optional[Tuple[int, int]] = None
        self._diff_hunks: List[DiffHunk] = []

    def on_text(self, context: MarkdownContext, text: TextType) -> None:
        if isinstance(text, str):
            text = normalize_box_arrows(text)
        super().on_text(context, text)

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        code = str(self.text).rstrip()
        try:
            if is_mermaid_flowchart(code, self.lexer_name):
                graph = parse_mermaid_flowchart(code)
                if graph.node_order:
                    bg_style = Syntax.get_theme(self.theme).get_background_style()
                    diagram_renderable = Padding(
                        MermaidDiagram(graph), pad=1, style=bg_style, expand=True
                    )
                    rendered_segments = list(
                        console.render(diagram_renderable, options)
                    )
                    if rendered_segments:
                        yield from rendered_segments
                        return
        except Exception:
            pass

        if self._diff_hunks and self._token_map:
            # Render line-by-line diff markers for code blocks
            b_start_0, b_end_0 = self._token_map
            # For fenced code blocks (``` ... ```), line 0 of self.text is at source line b_start_0 + 2 (1-indexed)
            # For indented code blocks, line 0 of self.text is at source line b_start_0 + 1
            is_fenced = (b_end_0 - b_start_0) >= len(code.splitlines()) + 2
            content_start_1 = (b_start_0 + 2) if is_fenced else (b_start_0 + 1)

            syntax = Syntax(
                code,
                self.lexer_name,
                theme=self.theme,
                word_wrap=True,
                padding=1,
            )
            syn_lines = console.render_lines(syntax, options, pad=False)
            num_syn = len(syn_lines)
            code_lines = code.splitlines()
            # padding=1 adds 1 top padding line and 1 bottom padding line
            for idx, sline in enumerate(syn_lines):
                code_idx = idx - 1
                l_kind = None
                if 0 <= code_idx < len(code_lines):
                    src_line_1 = content_start_1 + code_idx
                    l_kind = match_block_diff(
                        (src_line_1 - 1, src_line_1), self._diff_hunks
                    )
                if l_kind and sline:
                    meta_style = Style.from_meta(
                        {"mdok_diff": l_kind, "mdok_diff_tag": "HEAD"}
                    )
                    first_seg = sline[0]
                    combined_style = (
                        (first_seg.style + meta_style)
                        if first_seg.style
                        else meta_style
                    )
                    yield Segment(first_seg.text, combined_style, first_seg.control)
                    for seg in sline[1:]:
                        yield seg
                else:
                    for seg in sline:
                        yield seg
                yield Segment.line()
            return

        yield from super().__rich_console__(console, options)


class DocLink(MarkdownElement):
    """Link element collecting inner content for custom visual styling."""

    @classmethod
    def create(cls, markdown: "Markdown", token: Token) -> "MarkdownElement":
        return cls(str(token.attrs.get("href", "")), str(token.attrs.get("title", "")))

    def __init__(self, href: str, title: str) -> None:
        self.href = href
        self.title = title
        self.text = Text()

    def on_child_close(self, context: MarkdownContext, child: MarkdownElement) -> bool:
        if isinstance(child, DocImageItem):
            self.text.append(child.label_text)
            return False
        return super().on_child_close(context, child)

    def on_text(
        self,
        context: MarkdownContext,
        text: Union[str, Text],
        node_type: Optional[str] = None,
    ) -> None:
        if isinstance(text, Text):
            self.text.append_text(text)
        else:
            self.text.append(text, context.current_style)


class DocListItem(ListItem):
    """List item that supports granular per-item and nested-list diff markers."""

    def __init__(self) -> None:
        super().__init__()
        self._diff_kind: Optional[str] = None
        self._token_map: Optional[Tuple[int, int]] = None

    def render_bullet(self, console: Console, options: ConsoleOptions) -> RenderResult:
        render_options = options.update(width=options.max_width - 3)
        lines = console.render_lines(self.elements, render_options, style=self.style)
        lines = _inject_diff_markers(lines, self._diff_kind)
        bullet_style = console.get_style("markdown.item.bullet", default="bold")
        bullet = Segment(" • ", bullet_style)
        padding = Segment(" " * 3, bullet_style)
        new_line = Segment("\n")
        for first, line in zip([True] + [False] * len(lines), lines):
            yield bullet if first else padding
            yield from line
            yield new_line

    def render_number(
        self,
        console: Console,
        options: ConsoleOptions,
        number: int,
        last_number: int,
    ) -> RenderResult:
        number_width = len(str(last_number)) + 2
        render_options = options.update(width=options.max_width - number_width)
        lines = console.render_lines(self.elements, render_options, style=self.style)
        lines = _inject_diff_markers(lines, self._diff_kind)
        number_style = console.get_style("markdown.item.number", default="bold")
        new_line = Segment("\n")
        padding = Segment(" " * number_width, number_style)
        numeral = f"{number}".rjust(number_width - 2) + ". "
        yield Segment(numeral, number_style)
        if lines:
            yield from lines[0]
            yield new_line
            for line in lines[1:]:
                yield padding
                yield from line
                yield new_line
        else:
            yield new_line


class DocMarkdown(Markdown):
    """
    Markdown renderer configured with document-grade elements and smart wide table breakout.
    """

    elements = Markdown.elements.copy()
    elements["heading_open"] = DocHeading
    elements["table_open"] = DocTableElement
    elements["td_open"] = DocTableDataElement
    elements["th_open"] = DocTableDataElement
    elements["paragraph_open"] = DocParagraph
    elements["blockquote_open"] = DocBlockQuote
    elements["fence"] = DocCodeBlock
    elements["code_block"] = DocCodeBlock
    elements["link_open"] = DocLink
    elements["image"] = DocImageItem
    elements["list_item_open"] = DocListItem

    def __init__(
        self,
        markup: str,
        code_theme: str = "nord",
        box_style: str = "booktabs",
        show_lines: bool = True,
        doc_width: Optional[int] = None,
        left_margin: int = 0,
        term_width: Optional[int] = None,
        source_path: Optional[str] = None,
        diff_hunks: Optional[List[DiffHunk]] = None,
        **kwargs,
    ) -> None:
        # Avoid calling super().__init__(markup, ...) because that invokes MarkdownIt()
        # and parses markup fully once, only for us to parse it again immediately below.
        self.markup = markup
        self.code_theme = code_theme
        self.source_path = source_path
        self.diff_hunks: List[DiffHunk] = list(diff_hunks) if diff_hunks else []
        self.diff_block_count: int = 0
        self.justify = kwargs.get("justify")
        self.style = kwargs.get("style", "none")
        self.hyperlinks = kwargs.get("hyperlinks", True)
        self.inline_code_lexer = kwargs.get("inline_code_lexer")
        self.inline_code_theme = kwargs.get("inline_code_theme")

        # Parse with html_inline and html_block disabled so technical tags
        # (like C++ templates <Tag> or XML tags <HAS-SETTER>) are preserved as plain text
        parser = (
            MarkdownIt()
            .enable("strikethrough")
            .enable("table")
            .disable("html_inline", "html_block")
        )
        enable_latex_math(parser)
        parser.block.ruler.before(
            "paragraph", "html_anchor_block", _html_anchor_block_rule
        )
        parser.inline.ruler.after(
            "backticks", "html_anchor_inline", _html_anchor_inline_rule
        )
        _orig_validate_link = parser.validateLink
        parser.validateLink = lambda url: (
            True
            if url and url.strip().lower().startswith("file:")
            else _orig_validate_link(url)
        )
        self.parsed = parser.parse(markup)

        # Configure table box style and row separation
        selected_box = BOX_STYLES.get(box_style, BOOKTABS)
        DocTableElement.box_style = selected_box
        DocTableElement.show_lines = show_lines

        self.doc_width = doc_width
        self.left_margin = left_margin
        self.term_width = term_width or doc_width
        self.has_canvas_layout = doc_width is not None
        self.links: List[Dict[str, Any]] = []

    def classify_link(self, href: str) -> Tuple[str, bool, str]:
        """
        Classify link into ('file' | 'anchor' | 'external', exists_bool, target_path).
        """
        href = (href or "").strip()
        if not href:
            return "anchor", False, ""

        # Check external protocols
        if href.startswith(
            ("http://", "https://", "mailto:", "ftp://", "ftps://", "ssh://")
        ):
            return "external", False, href

        # Check anchor only
        if href.startswith("#"):
            return "anchor", False, href

        # Local file reference
        raw_target = href.removeprefix("file://")
        file_path = unquote(raw_target.split("#", 1)[0].split("?", 1)[0])
        if not file_path:
            return "anchor", False, href

        if self.source_path:
            if os.path.isdir(self.source_path):
                base_dir = os.path.abspath(self.source_path)
            else:
                base_dir = os.path.dirname(os.path.abspath(self.source_path))
        else:
            base_dir = os.getcwd()

        if os.path.isabs(file_path):
            exists = os.path.exists(file_path)
        else:
            resolved = os.path.join(base_dir, file_path)
            exists = os.path.exists(resolved)

        return "file", exists, file_path

    def _render_top_element(
        self,
        console: Console,
        options: ConsoleOptions,
        element: MarkdownElement,
        need_new_line: bool,
        new_line_segment: Segment,
    ) -> RenderResult:
        if need_new_line:
            yield new_line_segment

        # Check for table breakout
        if isinstance(element, DocTableElement) and self.doc_width is not None:
            ideal_w = element.get_ideal_width()
            if ideal_w > self.doc_width:
                # Table wants more width than the standard document column.
                # Allow a moderate breakout to prevent suffocated columns, but strictly
                # cap it to a human-readable width (max 136 cols) to avoid unreadable
                # edge-to-edge blowout across ultrawide monitors.
                term_w = self.term_width or self.doc_width
                readable_table_cap = max(self.doc_width, 136)
                max_table_w = min(readable_table_cap, max(self.doc_width, term_w - 6))
                target_w = min(ideal_w, max_table_w)
                target_margin = (
                    max(0, (term_w - target_w) // 2) if self.left_margin > 0 else 0
                )
                elem_options = options.update_width(target_w)
                elem_margin = target_margin
            else:
                elem_options = options.update_width(self.doc_width)
                elem_margin = self.left_margin
        elif self.doc_width is not None:
            elem_options = options.update_width(self.doc_width)
            elem_margin = self.left_margin
        else:
            elem_options = options
            elem_margin = 0

        lines = console.render_lines(element, elem_options, pad=False)
        top_diff_kind = getattr(element, "_diff_kind", None)

        if self.diff_hunks:
            gutter_pad = " " * (DIFF_GUTTER_WIDTH - 1)
            lead_spaces = " " * max(0, elem_margin - DIFF_GUTTER_WIDTH)
            lead_seg = Segment(lead_spaces) if lead_spaces else None
            effective_margin = (
                elem_margin if elem_margin >= DIFF_GUTTER_WIDTH else DIFF_GUTTER_WIDTH
            )
            margin_segment = Segment(" " * effective_margin)

            prev_had_gutter = False
            for line in lines:
                stripped = rstrip_segments(line)
                if not stripped:
                    yield Segment.line()
                    prev_had_gutter = False
                    continue

                # Check if any segment in this line contains an embedded granular diff marker
                # or a table row diff meta tag
                line_diff_kind: Optional[str] = None
                line_diff_tag: Optional[str] = None
                cleaned_segments: List[Segment] = []

                for seg in stripped:
                    if seg.style and seg.style._meta and "mdok_diff" in seg.style.meta:
                        line_diff_kind = seg.style.meta["mdok_diff"]
                        line_diff_tag = seg.style.meta.get(
                            "mdok_diff_tag", "BODY" if prev_had_gutter else "HEAD"
                        )
                    cleaned_segments.append(seg)

                if not line_diff_kind and top_diff_kind:
                    line_diff_kind = top_diff_kind
                    line_diff_tag = "BODY" if prev_had_gutter else "HEAD"

                if line_diff_kind:
                    # Only emit the search-target HEAD marker ('▌') on the first line
                    # of a contiguous diff region so 'n'/'N' jumps cleanly per hunk.
                    is_head = (line_diff_tag == "HEAD") and not prev_had_gutter
                    if is_head:
                        self.diff_block_count += 1
                    style_name = f"markdown.diff.{line_diff_kind}"
                    diff_style = console.get_style(style_name, default="bold green")
                    gutter_char = DIFF_GUTTER_HEAD if is_head else DIFF_GUTTER_BODY
                    if lead_seg:
                        yield lead_seg
                    yield Segment(gutter_char, style=diff_style)
                    yield Segment(gutter_pad)
                    for seg in cleaned_segments:
                        yield seg
                    yield Segment.line()
                    prev_had_gutter = True
                else:
                    prev_had_gutter = False
                    if margin_segment:
                        yield margin_segment
                    for seg in cleaned_segments:
                        yield seg
                    yield Segment.line()
            return

        margin_prefix = " " * elem_margin if elem_margin > 0 else ""
        margin_segment = Segment(margin_prefix) if margin_prefix else None

        for line in lines:
            stripped = rstrip_segments(line)
            if margin_segment and stripped:
                yield margin_segment
                for seg in stripped:
                    yield seg
                yield Segment.line()
            elif not stripped:
                yield Segment.line()
            else:
                for seg in stripped:
                    yield seg
                yield Segment.line()

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        """Render markdown to the console, with breakout support for wide tables."""
        self.links.clear()
        self.diff_block_count = 0
        style = console.get_style(self.style, default="none")
        options = options.update(height=None)
        context = MarkdownContext(
            console,
            options,
            style,
            inline_code_lexer=self.inline_code_lexer,
            inline_code_theme=self.inline_code_theme,
        )
        tokens = self.parsed
        inline_style_tags = self.inlines
        new_line = False
        _new_line_segment = Segment.line()

        for token in self._flatten_tokens(tokens):
            node_type = token.type
            tag = token.tag

            entering = token.nesting == 1
            exiting = token.nesting == -1
            self_closing = token.nesting == 0

            if node_type == "text":
                context.on_text(normalize_box_arrows(token.content), node_type)
            elif node_type == "hardbreak":
                context.on_text("\n", node_type)
            elif node_type == "softbreak":
                context.on_text(" ", node_type)
            elif node_type == "link_open":
                context.stack.push(DocLink.create(self, token))
            elif node_type == "html_inline":
                if token.content == "<kbd>":
                    kbd_style = console.get_style("markdown.kbd", default="bold")
                    context.enter_style(kbd_style)
                elif token.content == "</kbd>":
                    context.leave_style()
                else:
                    continue
            elif node_type == "link_close":
                element = context.stack.pop()
                assert isinstance(element, DocLink)
                href = element.href
                link_text = element.text.plain.strip()
                link_type, exists, target_path = self.classify_link(href)
                if not link_text:
                    link_text = target_path or href

                bracket_style = console.get_style(
                    "markdown.link.bracket", default="dim #6272a4"
                )
                if link_type == "file":
                    if exists:
                        icon = "📄 "
                        target_style = console.get_style(
                            "markdown.link.file", default="bold bright_cyan"
                        )
                    else:
                        icon = "⚠️ "
                        target_style = console.get_style(
                            "markdown.link.file.missing", default="bold red"
                        )
                elif link_type == "anchor":
                    icon = "§ "
                    target_style = console.get_style(
                        "markdown.link.anchor", default="italic cyan"
                    )
                else:
                    icon = "🌐 "
                    target_style = console.get_style(
                        "markdown.link.external", default="underline bright_blue"
                    )

                if self.hyperlinks and href:
                    target_style = target_style + Style(link=href)

                base_dir = (
                    os.path.dirname(os.path.abspath(self.source_path))
                    if self.source_path
                    else os.getcwd()
                )
                if link_type == "file":
                    resolved_target = (
                        target_path
                        if os.path.isabs(target_path)
                        else os.path.normpath(os.path.join(base_dir, target_path))
                    )
                else:
                    resolved_target = target_path or href

                self.links.append(
                    {
                        "href": href,
                        "type": link_type,
                        "exists": exists,
                        "path": target_path,
                        "target": resolved_target,
                        "text": link_text,
                        "icon": icon.strip(),
                        "display": f"{icon}{link_text}",
                    }
                )

                context.enter_style(bracket_style)
                context.on_text("[", node_type)
                context.leave_style()

                context.enter_style(target_style)
                context.on_text(f"{icon}{link_text}", node_type)
                context.leave_style()

                context.enter_style(bracket_style)
                context.on_text("]", node_type)
                context.leave_style()
            elif (
                tag in inline_style_tags
                and node_type != "fence"
                and node_type != "code_block"
            ):
                if entering:
                    context.enter_style(f"markdown.{tag}")
                elif exiting:
                    context.leave_style()
                else:
                    context.enter_style(f"markdown.{tag}")
                    if token.content:
                        context.on_text(token.content, node_type)
                    context.leave_style()
            else:
                element_class = self.elements.get(token.type) or UnknownElement
                element = element_class.create(self, token)

                if entering or self_closing:
                    if self.diff_hunks and token.map:
                        element._token_map = tuple(token.map)
                        if isinstance(element, DocCodeBlock):
                            element._diff_hunks = self.diff_hunks
                        # Lists and tables delegate diff matching to their individual items/rows/cells
                        if not isinstance(element, (ListElement, DocTableElement)):
                            if not context.stack or isinstance(
                                element,
                                (DocListItem, TableRowElement, DocTableDataElement),
                            ):
                                element._diff_kind = match_block_diff(
                                    token.map, self.diff_hunks
                                )
                    context.stack.push(element)
                    element.on_enter(context)

                if exiting:
                    element = context.stack.pop()
                    # If a parent DocListItem has nested child DocListItems, don't mark the
                    # entire parent item if the diff only overlaps its nested sub-list.
                    if (
                        isinstance(element, DocListItem)
                        and getattr(element, "_diff_kind", None)
                        and getattr(element, "_token_map", None)
                    ):
                        own_end = element._token_map[1]
                        for child_el in element.elements:
                            if isinstance(child_el, ListElement) and getattr(
                                child_el, "_token_map", None
                            ):
                                own_end = min(own_end, child_el._token_map[0])
                        if own_end < element._token_map[1]:
                            element._diff_kind = match_block_diff(
                                (element._token_map[0], own_end), self.diff_hunks
                            )
                    should_render = not context.stack or (
                        context.stack
                        and context.stack.top.on_child_close(context, element)
                    )
                    if should_render:
                        if not context.stack:
                            yield from self._render_top_element(
                                console, options, element, new_line, _new_line_segment
                            )
                        else:
                            if new_line:
                                yield _new_line_segment
                            yield from console.render(element, context.options)
                elif self_closing:
                    context.stack.pop()
                    text = token.content
                    if text is not None:
                        element.on_text(context, text)

                    should_render = (
                        not context.stack
                        or context.stack
                        and context.stack.top.on_child_close(context, element)
                    )
                    if should_render:
                        if not context.stack:
                            yield from self._render_top_element(
                                console,
                                options,
                                element,
                                new_line and node_type != "inline",
                                _new_line_segment,
                            )
                        else:
                            if new_line and node_type != "inline":
                                yield _new_line_segment
                            yield from console.render(element, context.options)

                if exiting or self_closing:
                    element.on_leave(context)
                    new_line = element.new_line

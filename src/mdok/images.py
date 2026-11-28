import base64
import io
import os
import urllib.request
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

from markdown_it.token import Token
from PIL import Image
from rich.cells import cell_len
from rich.console import Console, ConsoleOptions, RenderResult
from rich.markdown import Markdown, MarkdownContext, MarkdownElement
from rich.segment import Segment
from rich.style import Style
from rich.text import Text


def resolve_image_source(
    src: str, source_path: Optional[str] = None
) -> Tuple[str, bool, str, str]:
    """
    Resolve an image `src` into (kind, exists, display_path, resolved_target).
    `kind` is 'remote' or 'local'.
    """
    src = (src or "").strip()
    if not src:
        return "local", False, "", ""

    if src.startswith(("http://", "https://")):
        return "remote", True, src, src

    raw_target = src.removeprefix("file://")
    file_path = unquote(raw_target.split("#", 1)[0].split("?", 1)[0])
    if not file_path:
        return "local", False, src, src

    if source_path:
        if os.path.isdir(source_path):
            base_dir = os.path.abspath(source_path)
        else:
            base_dir = os.path.dirname(os.path.abspath(source_path))
    else:
        base_dir = os.getcwd()

    if os.path.isabs(file_path):
        resolved = os.path.normpath(file_path)
    else:
        resolved = os.path.normpath(os.path.join(base_dir, file_path))

    exists = os.path.isfile(resolved)
    return "local", exists, file_path, resolved


def load_pil_image(kind: str, resolved_target: str) -> Optional[Image.Image]:
    """Load a PIL Image from a local path or remote URL, returning None on any error."""
    if not resolved_target:
        return None
    try:
        if kind == "local":
            if not os.path.isfile(resolved_target):
                return None
            with Image.open(resolved_target) as im:
                im.load()
                return im.copy()
        elif kind == "remote":
            if os.environ.get("MDOK_FETCH_REMOTE_IMAGES", "1") == "0":
                return None
            req = urllib.request.Request(
                resolved_target,
                headers={"User-Agent": "mdok/0.1 (https://github.com/aautushka/mdok)"},
            )
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = resp.read()
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                return im.copy()
    except Exception:
        return None
    return None


def render_halfblock_lines(
    img: Image.Image,
    max_cols: int,
    max_rows: int = 18,
    bg_rgb: Tuple[int, int, int] = (46, 52, 64),
) -> Tuple[List[Text], int, int]:
    """
    Convert a PIL Image into a list of Rich Text lines using Unicode upper half-blocks (▀)
    with 24-bit foreground (top pixel) and background (bottom pixel) RGB colors.

    Each terminal cell is ~1:2 (width:height), so 1 column x 2 vertical pixels per row
    preserves a 1:1 square pixel aspect ratio.
    """
    orig_w, orig_h = img.size
    if orig_w <= 0 or orig_h <= 0:
        return [], orig_w, orig_h

    # Alpha-composite RGBA/LA/palette images onto the dark document canvas background
    rgba = img.convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
    composited = Image.alpha_composite(bg, rgba).convert("RGB")

    max_px_w = max(8, max_cols)
    max_px_h = max(4, max_rows * 2)

    scale = min(max_px_w / orig_w, max_px_h / orig_h, 1.0)
    target_w = max(2, int(round(orig_w * scale)))
    target_h = max(2, int(round(orig_h * scale)))
    if target_h % 2 != 0:
        target_h += 1

    resized = composited.resize((target_w, target_h), Image.Resampling.LANCZOS)
    pixels = resized.load()
    if pixels is None:
        return [], orig_w, orig_h

    lines: List[Text] = []
    for y in range(0, target_h, 2):
        line = Text()
        run_chars = 0
        prev_colors: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None

        for x in range(target_w):
            top_px = pixels[x, y]
            bot_px = pixels[x, y + 1] if (y + 1) < target_h else bg_rgb
            cur_colors = (top_px, bot_px)
            if cur_colors == prev_colors:
                run_chars += 1
            else:
                if prev_colors is not None and run_chars > 0:
                    (tr, tg, tb), (br, bg_c, bb) = prev_colors
                    line.append(
                        "▀" * run_chars,
                        style=Style(
                            color=f"#{tr:02x}{tg:02x}{tb:02x}",
                            bgcolor=f"#{br:02x}{bg_c:02x}{bb:02x}",
                        ),
                    )
                prev_colors = cur_colors
                run_chars = 1

        if prev_colors is not None and run_chars > 0:
            (tr, tg, tb), (br, bg_c, bb) = prev_colors
            line.append(
                "▀" * run_chars,
                style=Style(
                    color=f"#{tr:02x}{tg:02x}{tb:02x}",
                    bgcolor=f"#{br:02x}{bg_c:02x}{bb:02x}",
                ),
            )
        lines.append(line)

    return lines, orig_w, orig_h


def encode_iterm2_osc1337(img: Image.Image, width_cols: int) -> str:
    """Encode a PIL Image as an iTerm2 OSC 1337 inline image escape sequence."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"\x1b]1337;File=inline=1;width={width_cols};preserveAspectRatio=1:{b64}\a"


class DocImageItem(MarkdownElement):
    """
    Document-grade Markdown image element rendering:
    1. A framed 24-bit Truecolor Unicode half-block (▀) preview card.
    2. An interactive `[🖼️ Alt Text]` caption badge registered in `DocMarkdown.links`
       so `gf` in Vim/Neovim opens the image in the system viewer (`open` / `xdg-open`)
       and OSC 8 links work in modern terminals.
    """

    new_line = True

    @classmethod
    def create(cls, markdown: Markdown, token: Token) -> "DocImageItem":
        src = str(token.attrs.get("src", "")) if token.attrs else ""
        title = str(token.attrs.get("title", "")) if token.attrs else ""
        alt = token.content or ""
        if not alt and token.children:
            alt = "".join(child.content for child in token.children if child.content)

        source_path = getattr(markdown, "source_path", None)
        hyperlinks = getattr(markdown, "hyperlinks", True)
        links = getattr(markdown, "links", None)
        return cls(
            src=src,
            alt=alt,
            title=title,
            source_path=source_path,
            hyperlinks=hyperlinks,
            links=links,
        )

    def __init__(
        self,
        src: str,
        alt: str = "",
        title: str = "",
        source_path: Optional[str] = None,
        hyperlinks: bool = True,
        links: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self.src = src
        self.alt = alt.strip()
        self.title = title.strip()
        self.source_path = source_path
        self.hyperlinks = hyperlinks

        self.kind, self.exists, self.display_path, self.resolved_target = (
            resolve_image_source(src, source_path)
        )
        fallback_name = os.path.basename(self.display_path.rstrip("/")) or self.src
        self.label_text = self.alt or self.title or fallback_name or "Image"
        self.icon = "🖼️ " if self.exists else "⚠️ "

        if links is not None:
            links.append(
                {
                    "href": self.src,
                    "type": "image",
                    "exists": self.exists,
                    "path": self.display_path,
                    "target": self.resolved_target,
                    "text": self.label_text,
                    "icon": self.icon.strip(),
                    "display": f"{self.icon}{self.label_text}",
                }
            )

    def on_text(self, context: MarkdownContext, text: Any) -> None:
        plain = text.plain if isinstance(text, Text) else str(text)
        if plain.strip() and not self.alt:
            self.alt = plain.strip()
            self.label_text = self.alt

    def build_badge_text(self, console: Console) -> Text:
        """Build the interactive `[🖼️ Alt Text]` or `[⚠️ Alt Text]` badge."""
        bracket_style = console.get_style(
            "markdown.link.bracket", default="dim #6272a4"
        )
        if self.exists:
            target_style = console.get_style(
                "markdown.link.image", default="bold bright_cyan"
            )
        else:
            target_style = console.get_style(
                "markdown.link.file.missing", default="bold red"
            )

        if self.hyperlinks and self.src:
            target_style = target_style + Style(link=self.src)

        badge = Text()
        badge.append("[", style=bracket_style)
        badge.append(f"{self.icon}{self.label_text}", style=target_style)
        badge.append("]", style=bracket_style)
        return badge

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        border_style = console.get_style("markdown.image.border", default="dim cyan")
        meta_style = console.get_style("markdown.image.meta", default="dim white")

        max_card_width = max(24, min(options.max_width, 64))
        max_img_cols = max(12, max_card_width - 4)

        badge = self.build_badge_text(console)
        img = load_pil_image(self.kind, self.resolved_target) if self.exists else None

        if img is not None:
            hb_lines, orig_w, orig_h = render_halfblock_lines(
                img, max_cols=max_img_cols, max_rows=18
            )
            if hb_lines:
                img_cols = cell_len(hb_lines[0].plain)
                dim_label = f"{orig_w}×{orig_h}"

                caption_cells = cell_len(badge.plain) + 2 + cell_len(dim_label)
                title_cells = cell_len(self.title) if self.title else 0
                inner_w = max(
                    img_cols,
                    min(max_img_cols, max(caption_cells, title_cells)),
                )

                top_border = Text(f"╭─{'─' * inner_w}─╮", style=border_style)
                sep_border = Text(f"├─{'─' * inner_w}─┤", style=border_style)
                bot_border = Text(f"╰─{'─' * inner_w}─╯", style=border_style)

                yield top_border

                if os.environ.get("MDOK_IMAGE_PROTOCOL", "").lower() == "iterm":
                    osc = encode_iterm2_osc1337(img, width_cols=img_cols)
                    yield Segment(osc)
                    yield Segment.line()
                else:
                    left_pad = max(0, (inner_w - img_cols) // 2)
                    right_pad = max(0, inner_w - img_cols - left_pad)
                    for hb in hb_lines:
                        row = Text()
                        row.append("│ ", style=border_style)
                        if left_pad:
                            row.append(" " * left_pad)
                        row.append_text(hb)
                        if right_pad:
                            row.append(" " * right_pad)
                        row.append(" │", style=border_style)
                        yield row

                yield sep_border

                cap_row = Text()
                cap_row.append("│ ", style=border_style)
                cap_row.append_text(badge)
                rem = inner_w - cell_len(badge.plain)
                if rem >= cell_len(dim_label) + 2:
                    spaces = rem - cell_len(dim_label)
                    cap_row.append(" " * spaces)
                    cap_row.append(dim_label, style=meta_style)
                elif rem > 0:
                    cap_row.append(" " * rem)
                cap_row.append(" │", style=border_style)
                yield cap_row

                if self.title and self.title != self.label_text:
                    title_text = self.title
                    if cell_len(title_text) > inner_w:
                        title_text = title_text[: max(1, inner_w - 1)] + "…"
                    title_row = Text()
                    title_row.append("│ ", style=border_style)
                    title_row.append(title_text, style=meta_style)
                    t_rem = max(0, inner_w - cell_len(title_text))
                    if t_rem:
                        title_row.append(" " * t_rem)
                    title_row.append(" │", style=border_style)
                    yield title_row

                yield bot_border
                return

        # Fallback / Missing / Remote-unfetched Figure Placeholder Card
        status_note = (
            f"({self.display_path})"
            if self.exists
            else f"(missing: {self.display_path or self.src})"
        )
        inner_content = Text()
        inner_content.append_text(badge)
        if cell_len(badge.plain) + 2 + cell_len(status_note) <= max_img_cols:
            inner_content.append(f"  {status_note}", style=meta_style)

        inner_w = max(16, cell_len(inner_content.plain))
        yield Text(f"╭─{'─' * inner_w}─╮", style=border_style)
        row = Text()
        row.append("│ ", style=border_style)
        row.append_text(inner_content)
        pad = max(0, inner_w - cell_len(inner_content.plain))
        if pad:
            row.append(" " * pad)
        row.append(" │", style=border_style)
        yield row
        yield Text(f"╰─{'─' * inner_w}─╯", style=border_style)

import os
import tempfile

from PIL import Image
from rich.console import Console

from mdok.editor import build_link_manifest, strip_ansi
from mdok.renderer import DocMarkdown
from mdok.theme import DEFAULT_THEME


def test_render_local_image_halfblock_figure_card():
    with tempfile.TemporaryDirectory() as tmpdir:
        img_path = os.path.join(tmpdir, "sample.png")
        img = Image.new("RGB", (24, 16), (0, 0, 0))
        for y in range(8):
            for x in range(24):
                img.putpixel((x, y), (255, 64, 32))
        for y in range(8, 16):
            for x in range(24):
                img.putpixel((x, y), (32, 128, 255))
        img.save(img_path)

        doc_path = os.path.join(tmpdir, "doc.md")
        content = 'Here is a figure:\n\n![Thermal Gradient](sample.png "Sensor Calibration")\n'
        md = DocMarkdown(content, source_path=doc_path, doc_width=80)

        console = Console(
            theme=DEFAULT_THEME, record=True, width=80, color_system="truecolor"
        )
        segments = list(console.render(md))
        with console.capture() as capture:
            console.print(md)
        output = strip_ansi(capture.get())

        # Contains half-block preview and interactive caption badge
        assert "▀" in output
        assert "[🖼️ Thermal Gradient]" in output
        assert "24×16" in output
        assert "Sensor Calibration" in output
        assert "╭─" in output and "╰─" in output

        # Verify truecolor foreground and background styles on half-block segments
        hb_segments = [
            s
            for s in segments
            if "▀" in s.text
            and s.style is not None
            and s.style.color is not None
            and s.style.bgcolor is not None
        ]
        assert len(hb_segments) > 0

        # Verify link registration
        assert len(md.links) == 1
        assert md.links[0]["type"] == "image"
        assert md.links[0]["exists"] is True
        assert md.links[0]["text"] == "Thermal Gradient"
        assert md.links[0]["target"] == os.path.normpath(img_path)


def test_render_transparent_rgba_image():
    with tempfile.TemporaryDirectory() as tmpdir:
        img_path = os.path.join(tmpdir, "transparent.png")
        img = Image.new("RGBA", (12, 12), (0, 255, 128, 128))
        img.save(img_path)

        doc_path = os.path.join(tmpdir, "doc.md")
        md = DocMarkdown(
            "![Alpha Overlay](transparent.png)", source_path=doc_path, doc_width=80
        )
        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        assert "▀" in output
        assert "[🖼️ Alpha Overlay]" in output
        assert "12×12" in output


def test_render_missing_image_fallback():
    with tempfile.TemporaryDirectory() as tmpdir:
        doc_path = os.path.join(tmpdir, "doc.md")
        md = DocMarkdown(
            "![Missing Diagram](does_not_exist.png)",
            source_path=doc_path,
            doc_width=80,
        )
        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        assert "[⚠️ Missing Diagram]" in output
        assert "missing: does_not_exist.png" in output
        assert len(md.links) == 1
        assert md.links[0]["type"] == "image"
        assert md.links[0]["exists"] is False


def test_render_corrupt_image_file_graceful_fallback():
    with tempfile.TemporaryDirectory() as tmpdir:
        corrupt_path = os.path.join(tmpdir, "corrupt.png")
        with open(corrupt_path, "wb") as f:
            f.write(b"not a valid png file")

        doc_path = os.path.join(tmpdir, "doc.md")
        md = DocMarkdown(
            "![Corrupt Asset](corrupt.png)", source_path=doc_path, doc_width=80
        )
        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        assert "[🖼️ Corrupt Asset]" in output
        assert "(corrupt.png)" in output


def test_image_link_manifest_for_editor_navigation():
    with tempfile.TemporaryDirectory() as tmpdir:
        img_path = os.path.join(tmpdir, "chart.png")
        Image.new("RGB", (10, 10), (100, 150, 200)).save(img_path)

        doc_path = os.path.join(tmpdir, "doc.md")
        md = DocMarkdown(
            "![Latency Histogram](chart.png)\n\n![Missing Chart](gone.png)",
            source_path=doc_path,
            doc_width=80,
        )
        console = Console(
            theme=DEFAULT_THEME, width=80, force_terminal=True, color_system="truecolor"
        )
        with console.capture() as capture:
            console.print(md)
        ansi_output = capture.get()

        links_by_line, links_by_text = build_link_manifest(ansi_output, md.links)
        assert "Latency Histogram" in links_by_text
        assert links_by_text["Latency Histogram"]["type"] == "image"
        assert links_by_text["Latency Histogram"]["exists"] is True
        assert "Missing Chart" in links_by_text
        assert links_by_text["Missing Chart"]["exists"] is False
        assert len(links_by_line) == 2


def test_image_inside_table_and_heading():
    with tempfile.TemporaryDirectory() as tmpdir:
        img_path = os.path.join(tmpdir, "badge.png")
        Image.new("RGB", (8, 8), (50, 200, 100)).save(img_path)

        doc_path = os.path.join(tmpdir, "doc.md")
        content = (
            "## Heading with ![Icon](badge.png)\n\n"
            "| Name | Preview |\n"
            "| --- | --- |\n"
            "| Item | ![Cell Preview](badge.png) |\n"
        )
        md = DocMarkdown(content, source_path=doc_path, doc_width=80)
        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        assert "[🖼️ Icon]" in output
        assert "[🖼️ Cell Preview]" in output


def test_creative_commons_pictures_example():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    example_path = os.path.join(repo_root, "examples", "pictures.md")
    with open(example_path, encoding="utf-8") as f:
        content = f.read()

    md = DocMarkdown(content, source_path=example_path, doc_width=88)
    console = Console(theme=DEFAULT_THEME, record=True, width=88)
    with console.capture() as capture:
        console.print(md)
    output = capture.get()

    assert "▀" in output
    assert "[🖼️ M87 Supermassive Black Hole]" in output
    assert "[🖼️ Tux the Linux Mascot]" in output
    assert "[🖼️ The Great Wave off Kanagawa]" in output
    assert "[⚠️ Missing Schematic Diagram]" in output

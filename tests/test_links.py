import os
import tempfile

from rich.console import Console

from mdok.renderer import DocMarkdown
from mdok.theme import DEFAULT_THEME


def test_classify_link_types():
    with tempfile.TemporaryDirectory() as tmpdir:
        existing_file = os.path.join(tmpdir, "guide.md")
        with open(existing_file, "w") as f:
            f.write("# Guide")

        doc_file = os.path.join(tmpdir, "index.md")
        md = DocMarkdown("", source_path=doc_file)

        # 1. Existing local file
        link_type, exists, path = md.classify_link("guide.md")
        assert link_type == "file"
        assert exists is True
        assert path == "guide.md"

        # 2. Missing local file
        link_type, exists, path = md.classify_link("nonexistent.md")
        assert link_type == "file"
        assert exists is False
        assert path == "nonexistent.md"

        # 3. Same-document anchor
        link_type, exists, path = md.classify_link("#installation")
        assert link_type == "anchor"
        assert exists is False

        # 4. External web link
        link_type, exists, path = md.classify_link("https://github.com/astral-sh/uv")
        assert link_type == "external"
        assert exists is False


def test_render_local_file_link_existing():
    with tempfile.TemporaryDirectory() as tmpdir:
        existing_file = os.path.join(tmpdir, "setup.md")
        with open(existing_file, "w") as f:
            f.write("# Setup")

        doc_file = os.path.join(tmpdir, "readme.md")
        content = "Please see the [Setup Guide](setup.md) for instructions."
        md = DocMarkdown(content, source_path=doc_file, doc_width=80)

        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        # Should render [📄 Setup Guide]
        assert "[📄 Setup Guide]" in output
        # Should NOT dump the raw URL in parentheses into the prose
        assert "(setup.md)" not in output


def test_render_local_file_link_missing():
    with tempfile.TemporaryDirectory() as tmpdir:
        doc_file = os.path.join(tmpdir, "readme.md")
        content = "See [Legacy Notes](missing_notes.md) here."
        md = DocMarkdown(content, source_path=doc_file, doc_width=80)

        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        # Should render warning icon for missing target
        assert "[⚠️ Legacy Notes]" in output
        assert "(missing_notes.md)" not in output


def test_render_anchor_and_external_links():
    content = (
        "Jump to [§ Quickstart](#quickstart) or visit [Website](https://example.com)."
    )
    md = DocMarkdown(content, doc_width=80)

    console = Console(theme=DEFAULT_THEME, record=True, width=80)
    with console.capture() as capture:
        console.print(md)
    output = capture.get()

    # Anchor link has § badge
    assert "§" in output
    # External link has 🌐 badge
    assert "[🌐 Website]" in output
    # Clean sentence without raw URL dumped
    assert "(https://example.com)" not in output


def test_render_empty_link_label_uses_target_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        existing_file = os.path.join(tmpdir, "config.json")
        with open(existing_file, "w") as f:
            f.write("{}")

        doc_file = os.path.join(tmpdir, "readme.md")
        content = "Config is at [](config.json)."
        md = DocMarkdown(content, source_path=doc_file, doc_width=80)

        console = Console(theme=DEFAULT_THEME, record=True, width=80)
        with console.capture() as capture:
            console.print(md)
        output = capture.get()

        assert "[📄 config.json]" in output


def test_subtle_brackets_and_distinct_text_style():
    with tempfile.TemporaryDirectory() as tmpdir:
        existing_file = os.path.join(tmpdir, "doc.md")
        with open(existing_file, "w") as f:
            f.write("# Doc")

        content = "Read the [Documentation](doc.md) here."
        md = DocMarkdown(content, source_path=existing_file, doc_width=80)
        console = Console(theme=DEFAULT_THEME, width=80)

        # Inspect rendered segments
        segments = list(console.render(md))
        # Find segment for '[' and ']'
        bracket_segs = [s for s in segments if s.text in ("[", "]")]
        assert len(bracket_segs) == 2

        # Find segment with the file link text
        link_segs = [s for s in segments if "Documentation" in s.text]
        assert len(link_segs) == 1

        bracket_style = bracket_segs[0].style
        link_style = link_segs[0].style

        # Brackets must be dimmed / subtle
        assert bracket_style.dim is True

        # Link text must be distinct (bold) and not dimmed
        assert link_style.bold is True
        assert link_style.dim is not True


def test_file_uri_links_do_not_bleed():
    with tempfile.TemporaryDirectory() as tmpdir:
        existing_py = os.path.join(tmpdir, "module.py")
        with open(existing_py, "w") as f:
            f.write("class Widget:\n    pass\n")

        existing_uri = f"file://{existing_py}#L1"
        missing_uri = "file:///nonexistent/path/to/module.py#L42"

        cases = [
            (f"Keep [Widget]({existing_uri}) as the base.", "[📄 Widget]"),
            (f"Keep [Widget]({missing_uri}) as the base.", "[⚠️ Widget]"),
            (f"- Keep [Widget]({existing_uri}) in list.", "[📄 Widget]"),
            (f"1. Keep [`Widget`]({existing_uri}) with inline code.", "[📄 Widget]"),
            (
                f"| Col1 | Col2 |\n| --- | --- |\n| Keep [Widget]({existing_uri}) | ok |",
                "[📄 Widget]",
            ),
            (f"> Keep [Widget]({existing_uri}) in quote.", "[📄 Widget]"),
        ]
        for content, expected_badge in cases:
            md = DocMarkdown(content, doc_width=80)
            console = Console(theme=DEFAULT_THEME, record=True, width=80)
            with console.capture() as capture:
                console.print(md)
            output = capture.get()
            assert "file://" not in output, (
                f"file:// bled into output for case: {content!r}\nTokens: {md.parsed}\nOutput:\n{output}"
            )
            assert expected_badge in output, (
                f"Expected {expected_badge!r} in output for case: {content!r}\nOutput:\n{output}"
            )


def test_html_anchor_id_and_name_tags_are_stripped_cleanly():
    markup = """<a id="p07-11"></a>
## <a id="sec-header"></a> Section 7.11: Memory Layout

Paragraph with inline <a id="inline-mark"></a> anchor and <a name='legacy-mark'></a> named anchor.

- List item with <a id="item-1" /> self-closing anchor
- Technical C++ type `vector<PositionedPage>` and raw <PositionedPage> stay intact
- Inline code `<a id="p07-11"></a>` stays literal

| Column | Details |
| --- | --- |
| <a id="row-1"></a> Row 1 | `std::unique_ptr<Node>` and <HAS-SETTER> |
"""
    md = DocMarkdown(markup, doc_width=88)
    console = Console(theme=DEFAULT_THEME, record=True, width=88)
    with console.capture() as capture:
        console.print(md)
    output = capture.get()

    # None of the HTML anchor tags Outside code spans should appear in rendered output
    assert '<a id="p07-11"></a>' in output  # only from the inline code bullet!
    assert output.count('<a id="p07-11"></a>') == 1
    assert "sec-header" not in output
    assert "inline-mark" not in output
    assert "legacy-mark" not in output
    assert "item-1" not in output
    assert "row-1" not in output

    # Surrounding content and technical angle-bracket tags must be preserved
    assert "Section 7.11: Memory Layout" in output
    assert "Paragraph with inline anchor and named anchor." in output
    assert "List item with self-closing anchor" in output
    assert "<PositionedPage>" in output
    assert "<HAS-SETTER>" in output
    assert "Row 1" in output

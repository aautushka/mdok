import io
import os
import re
import tempfile

from rich.console import Console

from mdok.cli import main, parse_args
from mdok.diff import DiffHunk, match_block_diff, parse_unified_diff
from mdok.pager import build_less_cmd, build_pager_cmd
from mdok.renderer import DIFF_GUTTER_BODY, DIFF_GUTTER_HEAD, DocMarkdown
from mdok.theme import DEFAULT_THEME


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)


def test_parse_unified_diff():
    raw_diff = """diff --git a/doc.md b/doc.md
index 1234567..89abcdef 100644
--- a/doc.md
+++ b/doc.md
@@ -3,0 +4,2 @@
+Added line 1
+Added line 2
@@ -10,3 +12,2 @@
-Old line
+Modified line 1
+Modified line 2
@@ -20,2 +21,0 @@
-Deleted line 1
-Deleted line 2
"""
    hunks = parse_unified_diff(raw_diff)
    assert len(hunks) == 3

    assert hunks[0] == DiffHunk(
        start_line=4, end_line=5, kind="add", old_count=0, new_count=2
    )
    assert hunks[1] == DiffHunk(
        start_line=12, end_line=13, kind="mod", old_count=3, new_count=2
    )
    assert hunks[2] == DiffHunk(
        start_line=21, end_line=21, kind="del", old_count=2, new_count=0
    )


def test_match_block_diff():
    hunks = [
        DiffHunk(start_line=3, end_line=4, kind="add", old_count=0, new_count=2),
        DiffHunk(start_line=8, end_line=9, kind="mod", old_count=1, new_count=2),
    ]
    # markdown-it token.map is 0-indexed [start, end) -> 1-indexed [start+1, end]
    # Lines 1..1 -> token.map [0, 1]
    assert match_block_diff([0, 1], hunks) is None
    # Lines 3..4 -> token.map [2, 4]
    assert match_block_diff([2, 4], hunks) == "add"
    # Lines 7..10 -> token.map [6, 10]
    assert match_block_diff([6, 10], hunks) == "mod"


def test_renderer_gutter_markers_with_margin():
    md = (
        "# Title\n\n"
        "First paragraph is unchanged.\n\n"
        "Second paragraph was modified and spans\n"
        "multiple lines in the document.\n\n"
        "Third paragraph was added.\n"
    )
    hunks = [
        DiffHunk(start_line=5, end_line=6, kind="mod", old_count=2, new_count=2),
        DiffHunk(start_line=8, end_line=8, kind="add", old_count=0, new_count=1),
    ]
    doc = DocMarkdown(
        md,
        doc_width=40,
        left_margin=6,
        term_width=60,
        diff_hunks=hunks,
    )
    buf = io.StringIO()
    console = Console(file=buf, theme=DEFAULT_THEME, width=60, force_terminal=True)
    console.print(doc)
    plain = strip_ansi(buf.getvalue())
    lines = plain.splitlines()

    # Title and first paragraph should have standard 6-space left margin
    title_line = next(l for l in lines if "Title" in l)
    assert title_line.startswith("      Title")

    first_p = next(l for l in lines if "First paragraph" in l)
    assert first_p.startswith("      First paragraph")

    # Second paragraph (wrapped across 2 lines) should have '█     ' on line 1,
    # and '▊     ' on line 2, so the text itself still starts at column 6!
    sec_p1 = next(l for l in lines if "Second paragraph" in l)
    sec_p2 = next(l for l in lines if "multiple lines" in l)
    assert sec_p1.startswith(f"{DIFF_GUTTER_HEAD}     Second paragraph")
    assert sec_p2.startswith(f"{DIFF_GUTTER_BODY}     multiple lines")

    # Third paragraph should also have '█     ' at column 0
    third_p = next(l for l in lines if "Third paragraph" in l)
    assert third_p.startswith(f"{DIFF_GUTTER_HEAD}     Third paragraph")
    assert doc.diff_block_count == 2


def test_renderer_gutter_markers_zero_margin():
    md = "Unchanged paragraph.\n\nModified paragraph.\n"
    hunks = [
        DiffHunk(start_line=3, end_line=3, kind="mod", old_count=1, new_count=1),
    ]
    doc = DocMarkdown(
        md,
        doc_width=40,
        left_margin=0,
        term_width=40,
        diff_hunks=hunks,
    )
    buf = io.StringIO()
    console = Console(file=buf, theme=DEFAULT_THEME, width=40, force_terminal=True)
    console.print(doc)
    plain = strip_ansi(buf.getvalue())
    lines = [l for l in plain.splitlines() if l.strip()]

    # When left_margin == 0 and diff is active, unchanged blocks are indented by 6 spaces
    # so they align cleanly with the 6-char gutter marker.
    assert lines[0].startswith("      Unchanged paragraph.")
    assert lines[1].startswith(f"{DIFF_GUTTER_HEAD}     Modified paragraph.")


def test_cli_diff_flag_and_pager_auto_jump(monkeypatch):
    args = parse_args(["--diff", "doc.md"])
    assert args.diff is True
    assert args.diff_staged is False
    assert args.file == "doc.md"

    args_staged = parse_args(["--diff-staged", "doc.md"])
    assert args_staged.diff_staged is True
    assert args_staged.file == "doc.md"

    # Verify less command includes diff count in prompt and jumps to DIFF_GUTTER_HEAD
    less_cmd = build_less_cmd("doc.md", search_query=DIFF_GUTTER_HEAD, diff_count=3)
    assert f"+/{DIFF_GUTTER_HEAD}" in less_cmd
    assert any("[3 diffs: n/N]" in arg for arg in less_cmd)

    # Verify end-to-end CLI invocation with mocked git diff hunks
    captured_pager = []
    captured_diff_calls = []

    def fake_build_pager_cmd(**kwargs):
        captured_pager.append(kwargs)
        return "stdout", [], {}

    def fake_get_hunks(path, staged=False):
        captured_diff_calls.append((path, staged))
        return [
            DiffHunk(start_line=3, end_line=3, kind="add", old_count=0, new_count=1)
        ]

    monkeypatch.setattr("mdok.cli.build_pager_cmd", fake_build_pager_cmd)
    monkeypatch.setattr("mdok.cli.get_file_diff_hunks", fake_get_hunks)

    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write("# Doc\n\nNew paragraph added by agent.\n")
        temp_path = f.name

    try:
        ret = main(["--diff", temp_path])
        assert ret == 0
        assert len(captured_pager) == 1
        assert captured_pager[0]["search_query"] == DIFF_GUTTER_HEAD
        assert captured_pager[0]["diff_count"] == 1
        assert captured_diff_calls[-1] == (temp_path, False)

        ret_staged = main(["--diff-staged", temp_path])
        assert ret_staged == 0
        assert captured_diff_calls[-1] == (temp_path, True)
    finally:
        os.remove(temp_path)


def test_granular_list_and_table_diff():
    md = (
        "1. First item unchanged\n"
        "   - Subitem A unchanged\n"
        "   - Subitem B added\n"
        "2. Second item unchanged\n\n"
        "| Col A | Col B |\n"
        "|---|---|\n"
        "| Row 1 unchanged | Val 1 |\n"
        "| Row 2 modified | Val 2 |\n"
    )
    hunks = [
        # Line 3 is "   - Subitem B added"
        DiffHunk(start_line=3, end_line=3, kind="add", old_count=0, new_count=1),
        # Line 9 is "| Row 2 modified | Val 2 |"
        DiffHunk(start_line=9, end_line=9, kind="mod", old_count=1, new_count=1),
    ]
    doc = DocMarkdown(
        md,
        doc_width=60,
        left_margin=4,
        term_width=70,
        diff_hunks=hunks,
    )
    buf = io.StringIO()
    console = Console(file=buf, theme=DEFAULT_THEME, width=70, force_terminal=True)
    console.print(doc)
    plain = strip_ansi(buf.getvalue())
    lines = plain.splitlines()

    first_item = next(l for l in lines if "First item unchanged" in l)
    sub_a = next(l for l in lines if "Subitem A unchanged" in l)
    sub_b = next(l for l in lines if "Subitem B added" in l)
    sec_item = next(l for l in lines if "Second item unchanged" in l)
    row_1 = next(l for l in lines if "Row 1 unchanged" in l)
    row_2 = next(l for l in lines if "Row 2 modified" in l)

    # Unchanged items/rows must NOT have the gutter marker
    assert DIFF_GUTTER_HEAD not in first_item and DIFF_GUTTER_BODY not in first_item
    assert DIFF_GUTTER_HEAD not in sub_a and DIFF_GUTTER_BODY not in sub_a
    assert DIFF_GUTTER_HEAD not in sec_item and DIFF_GUTTER_BODY not in sec_item
    assert DIFF_GUTTER_HEAD not in row_1 and DIFF_GUTTER_BODY not in row_1

    # Only Subitem B and Row 2 should have the gutter marker
    assert DIFF_GUTTER_HEAD in sub_b
    assert DIFF_GUTTER_HEAD in row_2
    assert doc.diff_block_count == 2

    # Also verify that nested list lines are NOT clipped to a narrower width than unchanged lines
    md_wrap = (
        "1. Outer numbered item:\n"
        "   - Unchanged bullet with a long line of text that wraps around to the next line cleanly.\n"
        "   - Added bullet with a long line of text that wraps around to the next line cleanly.\n"
    )
    doc_wrap = DocMarkdown(
        md_wrap,
        doc_width=60,
        left_margin=4,
        term_width=70,
        diff_hunks=[
            DiffHunk(start_line=3, end_line=3, kind="add", old_count=0, new_count=1)
        ],
    )
    buf_wrap = io.StringIO()
    console_wrap = Console(
        file=buf_wrap, theme=DEFAULT_THEME, width=70, force_terminal=True
    )
    console_wrap.print(doc_wrap)
    wrap_lines = strip_ansi(buf_wrap.getvalue()).splitlines()
    unchanged_l1 = next(l for l in wrap_lines if "Unchanged bullet" in l)
    added_l1 = next(l for l in wrap_lines if "Added bullet" in l)
    # The word "wraps" should fit on line 1 of both bullets without being clipped!
    assert "wraps" in unchanged_l1
    assert "wraps" in added_l1

    # Also verify against the exact nested list structure from SKILL.md that no right-edge
    # words (like "word_oracle.py" or "WINWORD.EXE" or "rules).") are truncated.
    skill_snippet = (
        "1. **Run a Dual-Mode (`cm14` & `cm15`, plus `cm12` when relevant) Probe in `scripts/word_oracle.py`:**\n"
        "   - **Synthetic XML / Multi-Case Batching:** Use `python3 scripts/word_oracle.py --compat 14,15 --body-xml '...'` or batch multiple cases in a single `WINWORD.EXE` invocation via repeatable `--case 'name=<xml>'`, `--cases-json <cases.json>`, or repeatable `--probe 'name=<xml>'` (add `--borders` to inspect PDFium vector border rules).\n"
    )
    doc_skill = DocMarkdown(
        skill_snippet,
        doc_width=88,
        left_margin=10,
        term_width=120,
        diff_hunks=[
            DiffHunk(start_line=2, end_line=2, kind="mod", old_count=1, new_count=1)
        ],
    )
    doc_skill_nodiff = DocMarkdown(
        skill_snippet,
        doc_width=88,
        left_margin=10,
        term_width=120,
    )
    buf_s1 = io.StringIO()
    buf_s2 = io.StringIO()
    Console(file=buf_s1, theme=DEFAULT_THEME, width=120, force_terminal=True).print(
        doc_skill
    )
    Console(file=buf_s2, theme=DEFAULT_THEME, width=120, force_terminal=True).print(
        doc_skill_nodiff
    )
    lines_diff = [
        l.replace(DIFF_GUTTER_HEAD, " ").replace(DIFF_GUTTER_BODY, " ").strip()
        for l in strip_ansi(buf_s1.getvalue()).splitlines()
        if l.strip()
    ]
    lines_nodiff = [
        l.strip() for l in strip_ansi(buf_s2.getvalue()).splitlines() if l.strip()
    ]
    assert lines_diff == lines_nodiff

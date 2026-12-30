import os
import re
import subprocess
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class DiffHunk:
    """
    Represents a changed region in the new file (1-indexed inclusive line numbers).
    For pure deletions (new_count == 0), start_line == end_line == anchor line in new file
    (0 if deleted at the very top of the file).
    """

    start_line: int
    end_line: int
    kind: str  # "add", "mod", "del"
    old_count: int = 0
    new_count: int = 0

    def overlaps(self, block_start_0: int, block_end_0: int) -> bool:
        """
        Check if this hunk overlaps a markdown-it block.
        markdown-it token.map is [block_start_0, block_end_0) (0-indexed, half-open),
        which corresponds to 1-indexed inclusive lines [block_start_0 + 1, block_end_0].
        """
        b_start = block_start_0 + 1
        b_end = max(b_start, block_end_0)

        if self.kind == "del":
            # Pure deletion at line `start_line`: attach to the block containing or immediately following it
            anchor = max(1, self.start_line)
            return b_start <= anchor <= b_end or (anchor < b_start)

        return not (self.end_line < b_start or self.start_line > b_end)


HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def parse_unified_diff(diff_text: str) -> List[DiffHunk]:
    """
    Parse git unified diff output (with -U0) into a list of DiffHunk objects.
    Splits mixed modification/addition hunks so that replaced lines are marked 'mod'
    (yellow) and pure net-new lines are marked 'add' (green). Also trims pure blank
    lines from the edges of hunks so they don't spill into adjacent blocks.
    """
    lines = diff_text.splitlines()
    hunks: List[DiffHunk] = []
    idx = 0
    n = len(lines)

    def _emit_span(start_1: int, span_lines: List[str], kind: str, old_c: int) -> None:
        count = len(span_lines)
        if count == 0:
            return
        lead_trim = 0
        while lead_trim < count and not span_lines[lead_trim].strip():
            lead_trim += 1
        trail_trim = 0
        while (
            trail_trim < (count - lead_trim)
            and not span_lines[count - 1 - trail_trim].strip()
        ):
            trail_trim += 1
        if lead_trim + trail_trim >= count:
            return
        s_line = start_1 + lead_trim
        e_line = start_1 + count - 1 - trail_trim
        hunks.append(
            DiffHunk(
                start_line=s_line,
                end_line=e_line,
                kind=kind,
                old_count=old_c,
                new_count=e_line - s_line + 1,
            )
        )

    while idx < n:
        m = HUNK_HEADER_RE.match(lines[idx])
        if not m:
            idx += 1
            continue

        old_count = int(m.group(2)) if m.group(2) is not None else 1
        new_start = int(m.group(3))
        new_count = int(m.group(4)) if m.group(4) is not None else 1
        idx += 1

        minus_lines: List[str] = []
        plus_lines: List[str] = []
        while idx < n and not lines[idx].startswith(("@@ ", "diff --git ")):
            hline = lines[idx]
            if hline.startswith("-") and not hline.startswith("---"):
                minus_lines.append(hline[1:])
            elif hline.startswith("+") and not hline.startswith("+++"):
                plus_lines.append(hline[1:])
            idx += 1

        if old_count == 0 and new_count > 0:
            _emit_span(new_start, plus_lines or ["x"] * new_count, "add", 0)
        elif new_count == 0 and old_count > 0:
            hunks.append(
                DiffHunk(
                    start_line=new_start,
                    end_line=new_start,
                    kind="del",
                    old_count=old_count,
                    new_count=0,
                )
            )
        else:
            # Mixed hunk (old_count > 0 and new_count > 0):
            # If we have the actual '+' lines and new_count > old_count, figure out which
            # lines are modified vs newly added.
            if len(plus_lines) == new_count and new_count > old_count:
                # Check if minus_lines match the prefix or suffix, or split after old_count
                mod_lines = plus_lines[:old_count]
                add_lines = plus_lines[old_count:]
                _emit_span(new_start, mod_lines, "mod", old_count)
                _emit_span(new_start + old_count, add_lines, "add", 0)
            else:
                _emit_span(new_start, plus_lines or ["x"] * new_count, "mod", old_count)

    return hunks


def get_file_diff_hunks(
    file_path: str,
    staged: bool = False,
) -> List[DiffHunk]:
    """
    Query git for unstaged changes (`git diff -U0`) or staged changes
    (`git diff -U0 --staged`) for a given file path.
    Returns empty list if not in a git repo, untracked, or no changes.
    """
    if not file_path or file_path == "-":
        return []
    abs_path = os.path.abspath(os.path.expanduser(file_path))
    if not os.path.isfile(abs_path):
        return []

    cwd = os.path.dirname(abs_path)
    try:
        git_cmd = ["git", "diff", "-U0"]
        if staged:
            git_cmd.append("--staged")
        git_cmd.extend(["--", abs_path])

        res = subprocess.run(
            git_cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if res.returncode == 0 and res.stdout.strip():
            return parse_unified_diff(res.stdout)
    except Exception:
        pass

    return []


def match_block_diff(
    token_map: Optional[Tuple[int, int] | List[int]],
    hunks: List[DiffHunk],
) -> Optional[str]:
    """
    Given a markdown-it block token.map [start_0, end_0] and a list of DiffHunks,
    return the dominant diff kind ('mod', 'add', 'del') if the block overlaps any hunk,
    or None if unchanged.
    """
    if not token_map or not hunks or len(token_map) < 2:
        return None

    b_start_0, b_end_0 = token_map[0], token_map[1]
    b_start = b_start_0 + 1
    b_end = max(b_start, b_end_0)

    matched_kinds = []
    for h in hunks:
        if h.kind == "del":
            anchor = max(1, h.start_line)
            if b_start <= anchor <= b_end:
                matched_kinds.append("del")
        else:
            if not (h.end_line < b_start or h.start_line > b_end):
                matched_kinds.append(h.kind)

    if not matched_kinds:
        return None
    if "mod" in matched_kinds or ("add" in matched_kinds and "del" in matched_kinds):
        return "mod"
    if "add" in matched_kinds:
        return "add"
    return "del"

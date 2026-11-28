import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from rich.cells import cell_len
from rich.console import Console, ConsoleOptions, RenderResult
from rich.text import Text

FLOWCHART_HEADER_RE = re.compile(
    r"^\s*(?:flowchart|graph)(?:\s+(TD|TB|BT|LR|RL))?\s*;?\s*$",
    re.IGNORECASE,
)

DIRECTIVE_PREFIX_RE = re.compile(
    r"^\s*(?:%%|style\s+|classDef\s+|class\s+|click\s+|linkStyle\s+|direction\s+|subgraph\b|end\b)",
    re.IGNORECASE,
)

BR_TAG_RE = re.compile(r"(?i)<br\s*/?>")


@dataclass
class MermaidNode:
    id: str
    label: str
    shape: str = "rect"  # 'rect', 'round', 'diamond', 'circle'


@dataclass
class MermaidEdge:
    src: str
    dst: str
    label: str = ""
    style: str = "solid"  # 'solid', 'dotted', 'thick'


@dataclass
class MermaidGraph:
    direction: str = "TD"
    nodes: Dict[str, MermaidNode] = field(default_factory=dict)
    node_order: List[str] = field(default_factory=list)
    edges: List[MermaidEdge] = field(default_factory=list)

    def ensure_node(
        self,
        node_id: str,
        label: Optional[str] = None,
        shape: Optional[str] = None,
    ) -> MermaidNode:
        if node_id not in self.nodes:
            self.nodes[node_id] = MermaidNode(
                id=node_id,
                label=label if label is not None else node_id,
                shape=shape or "rect",
            )
            self.node_order.append(node_id)
        else:
            if label is not None:
                self.nodes[node_id].label = label
            if shape is not None:
                self.nodes[node_id].shape = shape
        return self.nodes[node_id]


def is_mermaid_flowchart(code: str, lexer_name: str = "") -> bool:
    """Return True if the code block represents a Mermaid flowchart/graph."""
    lines = [
        ln.strip()
        for ln in code.splitlines()
        if ln.strip() and not ln.strip().startswith("%%")
    ]
    if not lines:
        return False
    if FLOWCHART_HEADER_RE.match(lines[0]):
        return True
    if lexer_name.lower() == "mermaid" and any(
        FLOWCHART_HEADER_RE.match(ln) for ln in lines[:3]
    ):
        return True
    return False


def _clean_label(raw: str) -> str:
    txt = raw.strip()
    if len(txt) >= 2 and (
        (txt[0] == '"' and txt[-1] == '"') or (txt[0] == "'" and txt[-1] == "'")
    ):
        txt = txt[1:-1]
    txt = BR_TAG_RE.sub("\n", txt)
    txt = (
        txt.replace(r"\r\n", "\n")
        .replace(r"\n", "\n")
        .replace(r"\t", " ")
        .replace(r"\"", '"')
        .replace(r"\'", "'")
    )
    txt = (
        txt.replace("&quot;", '"')
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    return "\n".join(part.strip() for part in txt.split("\n")).strip()


def _has_balanced_delimiters(s: str) -> bool:
    """Return True if quotes and brackets in `s` are balanced."""
    in_quote: Optional[str] = None
    stack: List[str] = []
    matching = {"]": "[", ")": "(", "}": "{"}
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_quote = ch
        elif ch in "[({":
            stack.append(ch)
        elif ch in "])}":
            if not stack or stack[-1] != matching[ch]:
                return False
            stack.pop()
        i += 1
    return in_quote is None and not stack


def _parse_single_node_expr(
    expr: str,
) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
    """
    Parse a single node token like:
      S1["Step 1: Foo"]
      A(Rounded)
      B{Decision}
      C((Circle))
      D
    Returns (node_id, label_or_None, shape_or_None).
    """
    s = expr.strip()
    if not s or not _has_balanced_delimiters(s):
        return None
    # Strip trailing :::class annotations
    s = re.sub(r":::[\w-]+\s*$", "", s).strip()

    m_id = re.match(r"^([A-Za-z0-9_.-]+)\s*(.*)$", s, re.DOTALL)
    if not m_id:
        return None
    node_id = m_id.group(1)
    rest = m_id.group(2).strip()
    if not rest:
        return node_id, None, None

    shape_pairs = [
        ("([", "])", "round"),
        ("[(", ")]", "round"),
        ("[[", "]]", "rect"),
        ("((", "))", "circle"),
        ("{{", "}}", "diamond"),
        ("[", "]", "rect"),
        ("(", ")", "round"),
        ("{", "}", "diamond"),
        (">", "]", "rect"),
    ]
    for open_tok, close_tok, shape in shape_pairs:
        if rest.startswith(open_tok) and rest.endswith(close_tok):
            inner = rest[len(open_tok) : len(rest) - len(close_tok)].strip()
            if not inner or not _has_balanced_delimiters(inner):
                return None
            # If inner starts with a quote, that quote must close at the very end of inner
            if inner[0] in ('"', "'"):
                q = inner[0]
                if inner[-1] != q:
                    return None
                # Ensure the opening quote doesn't close early before the end
                idx = 1
                while idx < len(inner) - 1:
                    if inner[idx] == "\\":
                        idx += 2
                        continue
                    if inner[idx] == q:
                        return None
                    idx += 1
            return node_id, _clean_label(inner), shape

    return None


_ARROW_PATTERNS = [
    # Inline labeled arrows: -- label -->, -. label .->, == label ==>
    (re.compile(r"^--\s+(.+?)\s+-->\s*(?:\|([^|]*)\|\s*)?"), "solid"),
    (re.compile(r"^--\s+(.+?)\s+---\s*(?:\|([^|]*)\|\s*)?"), "solid"),
    (re.compile(r"^-\.\s*(.+?)\s*\.->\s*(?:\|([^|]*)\|\s*)?"), "dotted"),
    (re.compile(r"^==\s+(.+?)\s+==>\s*(?:\|([^|]*)\|\s*)?"), "thick"),
    # Standard arrows with optional |label|
    (re.compile(r"^<--+>\s*(?:\|([^|]*)\|\s*)?"), "bidir"),
    (re.compile(r"^<-\.+->\s*(?:\|([^|]*)\|\s*)?"), "bidir"),
    (re.compile(r"^<==+>\s*(?:\|([^|]*)\|\s*)?"), "bidir"),
    (re.compile(r"^-\.+->\s*(?:\|([^|]*)\|\s*)?"), "dotted"),
    (re.compile(r"^-\.-\s*(?:\|([^|]*)\|\s*)?"), "dotted"),
    (re.compile(r"^==+>\s*(?:\|([^|]*)\|\s*)?"), "thick"),
    (re.compile(r"^===+\s*(?:\|([^|]*)\|\s*)?"), "thick"),
    (re.compile(r"^--+>\s*(?:\|([^|]*)\|\s*)?"), "solid"),
    (re.compile(r"^--+[ox]\s*(?:\|([^|]*)\|\s*)?"), "solid"),
    (re.compile(r"^---+\s*(?:\|([^|]*)\|\s*)?"), "solid"),
]


def _find_next_arrow(line: str) -> Optional[Tuple[int, int, str, str]]:
    """
    Scan `line` outside quotes and brackets to find the first edge arrow operator.
    Returns (start_idx, end_idx, edge_label, edge_style) or None.
    """
    in_quote: Optional[str] = None
    depth_sq = 0
    depth_paren = 0
    depth_brace = 0
    i = 0
    n = len(line)

    while i < n:
        ch = line[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue

        if ch in ('"', "'"):
            in_quote = ch
            i += 1
            continue
        if ch == "[":
            depth_sq += 1
            i += 1
            continue
        if ch == "]":
            depth_sq = max(0, depth_sq - 1)
            i += 1
            continue
        if ch == "(":
            depth_paren += 1
            i += 1
            continue
        if ch == ")":
            depth_paren = max(0, depth_paren - 1)
            i += 1
            continue
        if ch == "{":
            depth_brace += 1
            i += 1
            continue
        if ch == "}":
            depth_brace = max(0, depth_brace - 1)
            i += 1
            continue

        if depth_sq == 0 and depth_paren == 0 and depth_brace == 0:
            tail = line[i:]
            for regex, style in _ARROW_PATTERNS:
                m = regex.match(tail)
                if m:
                    groups = [g for g in m.groups() if g is not None]
                    lbl = _clean_label(groups[0]) if groups else ""
                    return i, i + m.end(), lbl, style

        i += 1

    return None


def _split_top_level(text: str, sep: str) -> List[str]:
    """Split `text` by single-character `sep` outside of quotes and brackets."""
    parts: List[str] = []
    cur: List[str] = []
    in_quote: Optional[str] = None
    depth = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_quote:
            cur.append(ch)
            if ch == "\\" and i + 1 < n:
                cur.append(text[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_quote = ch
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            cur.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def parse_mermaid_flowchart(code: str) -> MermaidGraph:
    """Parse Mermaid flowchart/graph source into a MermaidGraph."""
    graph = MermaidGraph()
    header_seen = False

    raw_lines = code.splitlines()
    logical_lines: List[str] = []
    buf = ""
    for raw_line in raw_lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("%%"):
            continue
        if buf:
            buf = f"{buf}\n{stripped}"
        else:
            buf = stripped
        if _has_balanced_delimiters(buf):
            logical_lines.append(buf)
            buf = ""
    if buf:
        logical_lines.append(buf)

    for line in logical_lines:
        if not header_seen:
            m_hdr = FLOWCHART_HEADER_RE.match(line)
            if m_hdr:
                direction = (m_hdr.group(1) or "TD").upper()
                if direction == "TB":
                    direction = "TD"
                graph.direction = direction
                header_seen = True
                continue

        if DIRECTIVE_PREFIX_RE.match(line):
            continue

        for stmt in _split_top_level(line, ";"):
            stmt = stmt.strip()
            if not stmt or DIRECTIVE_PREFIX_RE.match(stmt):
                continue

            # Split statement into chain of node-groups and arrows
            segments: List[str] = []
            arrows: List[Tuple[str, str]] = []
            rem = stmt
            while True:
                found = _find_next_arrow(rem)
                if not found:
                    segments.append(rem)
                    break
                s_idx, e_idx, edge_lbl, edge_style = found
                segments.append(rem[:s_idx])
                arrows.append((edge_lbl, edge_style))
                rem = rem[e_idx:]

            parsed_groups: List[List[str]] = []
            for seg in segments:
                group_ids: List[str] = []
                for item in _split_top_level(seg, "&"):
                    parsed_node = _parse_single_node_expr(item)
                    if not parsed_node:
                        raise ValueError(
                            f"Unparseable Mermaid node expression: {item!r}"
                        )
                    nid, nlabel, nshape = parsed_node
                    graph.ensure_node(nid, nlabel, nshape)
                    group_ids.append(nid)
                if group_ids:
                    parsed_groups.append(group_ids)

            if arrows and len(parsed_groups) != len(arrows) + 1:
                raise ValueError(f"Incomplete Mermaid edge statement: {stmt!r}")

            for idx, (edge_lbl, edge_style) in enumerate(arrows):
                if idx < len(parsed_groups) and idx + 1 < len(parsed_groups):
                    for u in parsed_groups[idx]:
                        for v in parsed_groups[idx + 1]:
                            actual_style = (
                                "solid" if edge_style == "bidir" else edge_style
                            )
                            graph.edges.append(
                                MermaidEdge(
                                    src=u, dst=v, label=edge_lbl, style=actual_style
                                )
                            )
                            if edge_style == "bidir":
                                graph.edges.append(
                                    MermaidEdge(
                                        src=v, dst=u, label=edge_lbl, style=actual_style
                                    )
                                )

    return graph


def _wrap_text_lines(text: str, max_inner_width: int) -> List[str]:
    """Word-wrap text to fit within `max_inner_width` columns."""
    max_w = max(4, max_inner_width)
    out_lines: List[str] = []

    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            out_lines.append("")
            continue
        cur = ""
        for word in words:
            w_len = cell_len(word)
            if not cur:
                if w_len <= max_w:
                    cur = word
                else:
                    chunk = ""
                    for ch in word:
                        if cell_len(chunk + ch) > max_w and chunk:
                            out_lines.append(chunk)
                            chunk = ch
                        else:
                            chunk += ch
                    cur = chunk
            else:
                if cell_len(cur) + 1 + w_len <= max_w:
                    cur = f"{cur} {word}"
                else:
                    out_lines.append(cur)
                    if w_len <= max_w:
                        cur = word
                    else:
                        chunk = ""
                        for ch in word:
                            if cell_len(chunk + ch) > max_w and chunk:
                                out_lines.append(chunk)
                                chunk = ch
                            else:
                                chunk += ch
                        cur = chunk
        if cur:
            out_lines.append(cur)

    return out_lines or [""]


def _analyze_dag_and_layers(
    graph: MermaidGraph,
) -> Tuple[List[List[str]], Dict[str, int], Set[int]]:
    """
    Identify back-edges via DFS cycle detection, assign longest-path topological ranks,
    and return (layers, node_rank_map, back_edge_indices).
    """
    if not graph.node_order:
        return [], {}, set()

    # 1. Detect back-edges in declaration order: an edge u -> v is a back-edge
    # if u == v or u is already reachable from v in the forward DAG built so far.
    dag_adj: Dict[str, List[str]] = {nid: [] for nid in graph.node_order}
    in_deg: Dict[str, int] = {nid: 0 for nid in graph.node_order}
    back_edge_indices: Set[int] = set()

    def _is_reachable(start_node: str, target_node: str) -> bool:
        stack = [start_node]
        seen: Set[str] = set()
        while stack:
            curr = stack.pop()
            if curr == target_node:
                return True
            if curr in seen:
                continue
            seen.add(curr)
            stack.extend(dag_adj.get(curr, []))
        return False

    for idx, edge in enumerate(graph.edges):
        u, v = edge.src, edge.dst
        if u not in dag_adj or v not in dag_adj:
            continue
        if u == v or _is_reachable(v, u):
            back_edge_indices.add(idx)
        else:
            if v not in dag_adj[u]:
                dag_adj[u].append(v)
                in_deg[v] += 1

    ranks: Dict[str, int] = {nid: 0 for nid in graph.node_order}
    queue: List[str] = [nid for nid in graph.node_order if in_deg[nid] == 0]
    if not queue:
        queue = [graph.node_order[0]]

    q_idx = 0
    while q_idx < len(queue):
        u = queue[q_idx]
        q_idx += 1
        for v in dag_adj.get(u, []):
            ranks[v] = max(ranks[v], ranks[u] + 1)
            in_deg[v] -= 1
            if in_deg[v] == 0:
                queue.append(v)

    if graph.direction in ("BT", "RL"):
        max_r = max(ranks.values()) if ranks else 0
        for nid in ranks:
            ranks[nid] = max_r - ranks[nid]

    layers_map: Dict[int, List[str]] = {}
    for nid in graph.node_order:
        r = ranks[nid]
        layers_map.setdefault(r, []).append(nid)

    # Order nodes within each layer by barycenter of parent positions to minimize crossings
    ordered_ranks = sorted(layers_map.keys())
    pos_in_layer: Dict[str, float] = {}
    final_layers: List[List[str]] = []

    for r_i, r in enumerate(ordered_ranks):
        layer_nodes = layers_map[r]
        if r_i > 0 and len(layer_nodes) > 1:

            def _barycenter(nid: str) -> Tuple[float, int]:
                parents = [
                    pos_in_layer[e.src]
                    for idx, e in enumerate(graph.edges)
                    if idx not in back_edge_indices
                    and e.dst == nid
                    and e.src in pos_in_layer
                ]
                orig_idx = graph.node_order.index(nid)
                if parents:
                    return (sum(parents) / len(parents), orig_idx)
                return (float(orig_idx), orig_idx)

            layer_nodes = sorted(layer_nodes, key=_barycenter)

        for idx_in_l, nid in enumerate(layer_nodes):
            pos_in_layer[nid] = (
                idx_in_l / max(1, len(layer_nodes) - 1) if len(layer_nodes) > 1 else 0.5
            )
        final_layers.append(layer_nodes)

    return final_layers, ranks, back_edge_indices


def _render_box_lines(
    node: MermaidNode,
    box_width: int,
    has_bottom_out: bool = False,
    align: str = "center",
    extra_notes: Optional[List[str]] = None,
) -> List[Tuple[str, str, str]]:
    """
    Build box lines for `node`:
    - ('border', full_border_str, '')
    - ('content', left_b, inner_padded, right_b)
    - ('note', left_b, note_padded, right_b)
    """
    inner_w = max(4, box_width - 4)
    wrapped = _wrap_text_lines(node.label, inner_w)

    tl, tr, bl, br = "╭", "╮", "╰", "╯"
    horiz_len = inner_w + 2
    mid = horiz_len // 2

    top_bar = list("─" * horiz_len)
    bot_bar = list("─" * horiz_len)
    if has_bottom_out and 0 <= mid < horiz_len:
        bot_bar[mid] = "┬"

    top_str = f"{tl}{''.join(top_bar)}{tr}"
    bot_str = f"{bl}{''.join(bot_bar)}{br}"

    rows: List[Tuple[str, str, str]] = [("border", top_str, "")]
    for ln in wrapped:
        ln_cells = cell_len(ln)
        pad_total = max(0, inner_w - ln_cells)
        if align == "left":
            padded = ln + (" " * pad_total)
        else:
            left_pad = pad_total // 2
            right_pad = pad_total - left_pad
            padded = (" " * left_pad) + ln + (" " * right_pad)
        rows.append(("content", "│ ", padded, " │"))

    if extra_notes:
        for note in extra_notes:
            for n_ln in _wrap_text_lines(note, inner_w):
                n_cells = cell_len(n_ln)
                pad_total = max(0, inner_w - n_cells)
                lpad = pad_total // 2
                rpad = pad_total - lpad
                padded = (" " * lpad) + n_ln + (" " * rpad)
                rows.append(("note", "│ ", padded, " │"))

    rows.append(("border", bot_str, ""))
    return rows


class MermaidDiagram:
    """Rich renderable for a parsed Mermaid flowchart."""

    def __init__(self, graph: MermaidGraph) -> None:
        self.graph = graph

    def _can_render_horizontal(
        self, layers: List[List[str]], back_edges: Set[int], max_width: int
    ) -> bool:
        if self.graph.direction not in ("LR", "RL"):
            return False
        if back_edges:
            return False
        if not layers or any(len(layer) > 1 for layer in layers):
            return False
        total_w = 0
        for idx, layer in enumerate(layers):
            node = self.graph.nodes[layer[0]]
            label_w = max((cell_len(ln) for ln in node.label.split("\n")), default=4)
            box_w = label_w + 4
            total_w += box_w
            if idx + 1 < len(layers):
                next_id = layers[idx + 1][0]
                edge_lbl = next(
                    (
                        e.label
                        for e in self.graph.edges
                        if e.src == layer[0] and e.dst == next_id
                    ),
                    "",
                )
                conn_w = (cell_len(edge_lbl) + 6) if edge_lbl else 5
                total_w += conn_w
        return total_w <= max_width

    def _render_horizontal_chain(
        self,
        layers: List[List[str]],
        console: Console,
        max_width: int,
    ) -> RenderResult:
        border_style = console.get_style("markdown.diagram.border", default="dim cyan")
        text_style = console.get_style(
            "markdown.diagram.text", default="bold bright_white"
        )
        arrow_style = console.get_style("markdown.diagram.arrow", default="cyan")
        label_style = console.get_style("markdown.diagram.label", default="#88c0d0")

        box_widths: List[int] = []
        box_lines_list: List[List[str]] = []
        connectors: List[str] = []

        for idx, layer in enumerate(layers):
            nid = layer[0]
            node = self.graph.nodes[nid]
            lines = [ln.strip() for ln in node.label.split("\n")] or [nid]
            w = max(cell_len(ln) for ln in lines) + 4
            box_widths.append(w)
            box_lines_list.append(lines)
            if idx + 1 < len(layers):
                next_id = layers[idx + 1][0]
                edge_lbl = next(
                    (
                        e.label
                        for e in self.graph.edges
                        if e.src == nid and e.dst == next_id
                    ),
                    "",
                )
                connectors.append(edge_lbl)

        max_inner_h = max(len(lines) for lines in box_lines_list)
        total_h = max_inner_h + 2
        mid_row = total_h // 2

        for r in range(total_h):
            row_text = Text()
            for idx, (w, lines) in enumerate(zip(box_widths, box_lines_list)):
                inner_w = w - 4
                has_right = idx + 1 < len(layers)
                if r == 0:
                    row_text.append(f"╭{'─' * (inner_w + 2)}╮", style=border_style)
                elif r == total_h - 1:
                    row_text.append(f"╰{'─' * (inner_w + 2)}╯", style=border_style)
                else:
                    content_idx = r - 1
                    txt = lines[content_idx] if content_idx < len(lines) else ""
                    pad = max(0, inner_w - cell_len(txt))
                    lpad = pad // 2
                    rpad = pad - lpad
                    left_b = "│ "
                    right_b = " ├" if (r == mid_row and has_right) else " │"
                    row_text.append(left_b, style=border_style)
                    row_text.append((" " * lpad) + txt + (" " * rpad), style=text_style)
                    row_text.append(right_b, style=border_style)

                if has_right:
                    lbl = connectors[idx]
                    conn_w = (cell_len(lbl) + 5) if lbl else 4
                    if r == mid_row:
                        if lbl:
                            row_text.append("─", style=arrow_style)
                            row_text.append(f" {lbl} ", style=label_style)
                            row_text.append("─►", style=arrow_style)
                        else:
                            row_text.append("───►", style=arrow_style)
                    else:
                        row_text.append(" " * conn_w)

            yield row_text

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        max_width = max(24, options.max_width)
        layers, _, back_edge_indices = _analyze_dag_and_layers(self.graph)
        if not layers:
            return

        if self._can_render_horizontal(layers, back_edge_indices, max_width):
            for t in self._render_horizontal_chain(layers, console, max_width):
                yield self._center_line(t, max_width)
            return

        border_style = console.get_style("markdown.diagram.border", default="dim cyan")
        text_style = console.get_style(
            "markdown.diagram.text", default="bold bright_white"
        )
        arrow_style = console.get_style("markdown.diagram.arrow", default="cyan")
        label_style = console.get_style("markdown.diagram.label", default="#88c0d0")

        # Split overly wide layers into sub-layers that fit comfortably side-by-side
        expanded_layers: List[List[str]] = []
        for layer in layers:
            if len(layer) <= 1:
                expanded_layers.append(layer)
            else:
                max_per_row = max(1, (max_width + 2) // 20)
                if len(layer) <= max_per_row:
                    expanded_layers.append(layer)
                else:
                    for i in range(0, len(layer), max_per_row):
                        expanded_layers.append(layer[i : i + max_per_row])

        node_to_layer_idx: Dict[str, int] = {}
        for l_idx, layer in enumerate(expanded_layers):
            for nid in layer:
                node_to_layer_idx[nid] = l_idx

        # Identify non-adjacent edges (back-edges / cycles and skip-layer jumps)
        # so they can be annotated clearly inside the source box
        extra_notes_by_node: Dict[str, List[str]] = {
            nid: [] for nid in self.graph.node_order
        }
        adjacent_out_nodes: Set[str] = set()

        for e_idx, edge in enumerate(self.graph.edges):
            u, v = edge.src, edge.dst
            if u not in node_to_layer_idx or v not in node_to_layer_idx:
                continue
            lu, lv = node_to_layer_idx[u], node_to_layer_idx[v]
            target_title = self.graph.nodes[v].label.split("\n")[0].strip()
            if len(target_title) > 22:
                target_title = target_title[:19] + "..."

            if e_idx in back_edge_indices or lv <= lu:
                prefix = f"↺ {edge.label} → " if edge.label else "↺ → "
                extra_notes_by_node[u].append(f"{prefix}{target_title}")
            elif lv == lu + 1:
                adjacent_out_nodes.add(u)
            else:
                # Skip-layer forward edge (lv > lu + 1)
                prefix = f"↳ {edge.label} → " if edge.label else "↳ → "
                extra_notes_by_node[u].append(f"{prefix}{target_title}")

        # Also annotate disambiguated fan-out only when multiple active sources in
        # layer l_idx connect selectively to multiple targets in layer l_idx + 1
        for l_idx in range(len(expanded_layers) - 1):
            cur_l = expanded_layers[l_idx]
            nxt_l = expanded_layers[l_idx + 1]
            active_cur = [
                u
                for u in cur_l
                if any(
                    e_i not in back_edge_indices and e.src == u and e.dst in nxt_l
                    for e_i, e in enumerate(self.graph.edges)
                )
            ]
            if len(active_cur) > 1 and len(nxt_l) > 1:
                for u in active_cur:
                    adj_edges_u = [
                        e
                        for e_i, e in enumerate(self.graph.edges)
                        if e_i not in back_edge_indices
                        and e.src == u
                        and e.dst in nxt_l
                    ]
                    for e in adj_edges_u:
                        t_lbl = self.graph.nodes[e.dst].label.split("\n")[0].strip()
                        if len(t_lbl) > 18:
                            t_lbl = t_lbl[:15] + "..."
                        tag = f"→ {e.label}: {t_lbl}" if e.label else f"→ {t_lbl}"
                        if tag not in extra_notes_by_node[u]:
                            extra_notes_by_node[u].append(tag)

        # Identify upward cyclic back-edges (lu > lv) so we can allocate side rail gutters
        upward_cycles: List[Tuple[int, int, MermaidEdge, bool]] = []
        for e_idx in sorted(back_edge_indices):
            edge = self.graph.edges[e_idx]
            u, v = edge.src, edge.dst
            if u in node_to_layer_idx and v in node_to_layer_idx:
                lu, lv = node_to_layer_idx[u], node_to_layer_idx[v]
                if lu > lv:
                    layer_u = expanded_layers[lu]
                    layer_v = expanded_layers[lv]
                    u_rel = (
                        layer_u.index(u) / (len(layer_u) - 1)
                        if len(layer_u) > 1
                        else 0.5
                    )
                    v_rel = (
                        layer_v.index(v) / (len(layer_v) - 1)
                        if len(layer_v) > 1
                        else 0.5
                    )
                    prefer_right = (u_rel + v_rel) / 2.0 > 0.5
                    upward_cycles.append((lv, lu, edge, prefer_right))

        rail_gutter = 6 if upward_cycles else 0
        inner_max_width = max(24, max_width - (rail_gutter * 2))

        # Compute unified width for single-node layers
        single_node_ideal_widths = []
        for layer in expanded_layers:
            if len(layer) == 1:
                nid = layer[0]
                node = self.graph.nodes[nid]
                for ln in node.label.split("\n"):
                    single_node_ideal_widths.append(cell_len(ln.strip()) + 4)
                for note in extra_notes_by_node.get(nid, []):
                    single_node_ideal_widths.append(cell_len(note) + 4)

        unified_single_width = min(
            inner_max_width,
            max(single_node_ideal_widths + [24]),
        )
        step_like_count = sum(
            1
            for nid in self.graph.node_order
            if re.match(
                r"^(?:step\s*\d+|phase\s*\d+|\d+[.):])\b",
                self.graph.nodes[nid].label.strip(),
                re.IGNORECASE,
            )
        )
        single_align = (
            "left"
            if step_like_count >= max(2, len(self.graph.node_order) // 2)
            else "center"
        )

        output_lines: List[Text] = []
        layer_mid_row: Dict[int, int] = {}
        layer_left_x: Dict[int, int] = {}
        layer_right_x: Dict[int, int] = {}

        num_layers = len(expanded_layers)
        for l_idx, layer in enumerate(expanded_layers):
            has_next = l_idx + 1 < num_layers
            next_layer = expanded_layers[l_idx + 1] if has_next else []
            start_row_idx = len(output_lines)

            if len(layer) == 1:
                nid = layer[0]
                node = self.graph.nodes[nid]
                box_w = unified_single_width
                pad_left = rail_gutter + max(0, (inner_max_width - box_w) // 2)
                layer_left_x[l_idx] = pad_left
                layer_right_x[l_idx] = pad_left + box_w - 1

                has_out = has_next and (
                    nid in adjacent_out_nodes
                    or any(
                        node_to_layer_idx.get(e.dst, -1) > l_idx
                        for e_i, e in enumerate(self.graph.edges)
                        if e_i not in back_edge_indices and e.src == nid
                    )
                )
                box_rows = _render_box_lines(
                    node,
                    box_w,
                    has_bottom_out=has_out,
                    align=single_align,
                    extra_notes=extra_notes_by_node.get(nid),
                )
                for row in box_rows:
                    t = Text(" " * pad_left)
                    if row[0] == "border":
                        t.append(row[1], style=border_style)
                    elif row[0] == "note":
                        t.append(row[1], style=border_style)
                        t.append(row[2], style=label_style)
                        t.append(row[3], style=border_style)
                    else:
                        t.append(row[1], style=border_style)
                        t.append(row[2], style=text_style)
                        t.append(row[3], style=border_style)
                    output_lines.append(t)
            else:
                k = len(layer)
                gap = 2
                avail_for_boxes = max(k * 10, inner_max_width - gap * (k - 1))
                col_w = max(10, avail_for_boxes // k)
                total_row_w = k * col_w + (k - 1) * gap
                row_pad_left = rail_gutter + max(
                    0, (inner_max_width - total_row_w) // 2
                )
                layer_left_x[l_idx] = row_pad_left
                layer_right_x[l_idx] = row_pad_left + total_row_w - 1

                rendered_cols = []
                for nid in layer:
                    node = self.graph.nodes[nid]
                    has_out = has_next and (
                        nid in adjacent_out_nodes
                        or any(
                            node_to_layer_idx.get(e.dst, -1) > l_idx
                            for e_i, e in enumerate(self.graph.edges)
                            if e_i not in back_edge_indices and e.src == nid
                        )
                    )
                    rendered_cols.append(
                        _render_box_lines(
                            node,
                            col_w,
                            has_bottom_out=has_out,
                            align="center",
                            extra_notes=extra_notes_by_node.get(nid),
                        )
                    )
                max_rows = max(len(c) for c in rendered_cols)
                for col_rows in rendered_cols:
                    while len(col_rows) < max_rows:
                        inner_w = col_w - 4
                        col_rows.insert(-1, ("content", "│ ", " " * inner_w, " │"))

                for r_i in range(max_rows):
                    t = Text(" " * row_pad_left)
                    for c_idx, col_rows in enumerate(rendered_cols):
                        if c_idx > 0:
                            t.append(" " * gap)
                        row = col_rows[r_i]
                        if row[0] == "border":
                            t.append(row[1], style=border_style)
                        elif row[0] == "note":
                            t.append(row[1], style=border_style)
                            t.append(row[2], style=label_style)
                            t.append(row[3], style=border_style)
                        else:
                            t.append(row[1], style=border_style)
                            t.append(row[2], style=text_style)
                            t.append(row[3], style=border_style)
                    output_lines.append(t)

            end_row_idx = len(output_lines) - 1
            layer_mid_row[l_idx] = (start_row_idx + end_row_idx) // 2

            if has_next:
                for conn_t in self._render_layer_connector(
                    layer,
                    next_layer,
                    l_idx,
                    node_to_layer_idx,
                    back_edge_indices,
                    unified_single_width,
                    inner_max_width,
                    arrow_style,
                    label_style,
                ):
                    if rail_gutter > 0:
                        shifted = Text(" " * rail_gutter)
                        shifted.append_text(conn_t)
                        output_lines.append(shifted)
                    else:
                        output_lines.append(conn_t)

        if upward_cycles:
            self._apply_cycle_rails(
                output_lines,
                upward_cycles,
                layer_mid_row,
                layer_left_x,
                layer_right_x,
                max_width,
                arrow_style,
            )

        yield from output_lines

    @staticmethod
    def _center_line(line: Text, max_width: int) -> Text:
        pad = max(0, (max_width - cell_len(line.plain)) // 2)
        if pad > 0:
            out = Text(" " * pad)
            out.append_text(line)
            return out
        return line

    def _apply_cycle_rails(
        self,
        output_lines: List[Text],
        upward_cycles: List[Tuple[int, int, MermaidEdge, bool]],
        layer_mid_row: Dict[int, int],
        layer_left_x: Dict[int, int],
        layer_right_x: Dict[int, int],
        max_width: int,
        arrow_style,
    ) -> None:
        left_used_rows: Set[int] = set()
        right_used_rows: Set[int] = set()

        for lv, lu, _, prefer_right in upward_cycles:
            row_dst = layer_mid_row.get(lv)
            row_src = layer_mid_row.get(lu)
            if row_dst is None or row_src is None or row_src <= row_dst:
                continue

            span_rows = set(range(row_dst, row_src + 1))
            side: Optional[str] = None
            if prefer_right:
                if not (span_rows & right_used_rows):
                    side = "right"
                elif not (span_rows & left_used_rows):
                    side = "left"
            else:
                if not (span_rows & left_used_rows):
                    side = "left"
                elif not (span_rows & right_used_rows):
                    side = "right"

            if side == "left":
                left_used_rows |= span_rows
                min_left = min(layer_left_x.get(k, 6) for k in range(lv, lu + 1))
                rx = max(0, min_left - 5)
                for r in range(row_dst, row_src + 1):
                    line = output_lines[r]
                    plain = line.plain
                    lead_ws = len(plain) - len(plain.lstrip(" "))
                    if r == row_dst:
                        target_x = min(lead_ws, layer_left_x.get(lv, lead_ws))
                        if target_x > rx + 1:
                            arm_len = target_x - rx - 2
                            rail_str = (" " * rx) + "╭" + ("─" * arm_len) + "►"
                            new_line = Text(rail_str[:rx], style=None)
                            new_line.append(rail_str[rx:], style=arrow_style)
                            new_line.append_text(line[target_x:])
                            output_lines[r] = new_line
                    elif r == row_src:
                        src_x = min(lead_ws, layer_left_x.get(lu, lead_ws))
                        if src_x > rx:
                            arm_len = src_x - rx - 1
                            rail_str = (" " * rx) + "╰" + ("─" * arm_len)
                            new_line = Text(rail_str[:rx], style=None)
                            new_line.append(rail_str[rx:], style=arrow_style)
                            new_line.append_text(line[src_x:])
                            output_lines[r] = new_line
                    else:
                        if lead_ws > rx:
                            new_line = Text(" " * rx)
                            new_line.append("│", style=arrow_style)
                            new_line.append_text(line[rx + 1 :])
                            output_lines[r] = new_line
            elif side == "right":
                right_used_rows |= span_rows
                max_right = max(
                    layer_right_x.get(k, max_width - 7) for k in range(lv, lu + 1)
                )
                rx = min(max_width - 1, max_right + 5)
                for r in range(row_dst, row_src + 1):
                    line = output_lines[r]
                    cur_len = cell_len(line.plain)
                    if r == row_dst:
                        if rx > cur_len + 1:
                            arm_len = rx - cur_len - 1
                            line.append("◄" + ("─" * arm_len) + "╮", style=arrow_style)
                    elif r == row_src:
                        if rx > cur_len:
                            arm_len = rx - cur_len
                            line.append(("─" * arm_len) + "╯", style=arrow_style)
                    else:
                        if rx > cur_len:
                            line.append(" " * (rx - cur_len))
                            line.append("│", style=arrow_style)

    def _box_centers(
        self, layer: List[str], unified_single_width: int, max_width: int
    ) -> List[int]:
        if len(layer) == 1:
            pad_left = max(0, (max_width - unified_single_width) // 2)
            return [pad_left + (unified_single_width // 2)]
        k = len(layer)
        gap = 2
        avail_for_boxes = max(k * 10, max_width - gap * (k - 1))
        col_w = max(10, avail_for_boxes // k)
        total_row_w = k * col_w + (k - 1) * gap
        row_pad_left = max(0, (max_width - total_row_w) // 2)
        return [row_pad_left + i * (col_w + gap) + (col_w // 2) for i in range(k)]

    def _render_layer_connector(
        self,
        src_layer: List[str],
        dst_layer: List[str],
        src_layer_idx: int,
        node_to_layer_idx: Dict[str, int],
        back_edge_indices: Set[int],
        unified_single_width: int,
        max_width: int,
        arrow_style,
        label_style,
    ) -> RenderResult:
        all_src_centers = self._box_centers(src_layer, unified_single_width, max_width)
        all_dst_centers = self._box_centers(dst_layer, unified_single_width, max_width)

        # Filter to active sources in src_layer that actually have edges going downward,
        # and active targets in dst_layer that have incoming forward edges.
        active_src_indices = [
            i
            for i, u in enumerate(src_layer)
            if any(
                node_to_layer_idx.get(e.dst, -1) > src_layer_idx
                for e_i, e in enumerate(self.graph.edges)
                if e_i not in back_edge_indices and e.src == u
            )
        ]
        if not active_src_indices:
            active_src_indices = list(range(len(src_layer)))

        active_dst_indices = [
            j
            for j, v in enumerate(dst_layer)
            if any(
                node_to_layer_idx.get(e.src, 999999) <= src_layer_idx
                for e_i, e in enumerate(self.graph.edges)
                if e_i not in back_edge_indices and e.dst == v
            )
        ]
        if not active_dst_indices:
            active_dst_indices = list(range(len(dst_layer)))

        src_centers = [all_src_centers[i] for i in active_src_indices]
        dst_centers = [all_dst_centers[j] for j in active_dst_indices]

        # Collect edge labels per active target in dst_layer
        dst_labels: Dict[int, str] = {}
        for j in active_dst_indices:
            v = dst_layer[j]
            lbls = [
                e.label
                for e_i, e in enumerate(self.graph.edges)
                if e_i not in back_edge_indices
                and e.src in src_layer
                and e.dst == v
                and e.label
            ]
            if lbls:
                dst_labels[all_dst_centers[j]] = "/".join(dict.fromkeys(lbls))

        if (
            len(src_centers) == 1
            and len(dst_centers) == 1
            and src_centers[0] == dst_centers[0]
        ):
            c = src_centers[0]
            line1 = Text(" " * c)
            line1.append("│", style=arrow_style)
            lbl = dst_labels.get(c, "")
            if lbl:
                line1.append(f" {lbl}", style=label_style)
            yield line1

            line2 = Text(" " * c)
            line2.append("▼", style=arrow_style)
            yield line2
            return

        all_pts = sorted(set(src_centers + dst_centers))
        left_pt = all_pts[0]
        right_pt = all_pts[-1]
        width = right_pt + 2

        bar = [" "] * width
        src_set = set(src_centers)
        dst_set = set(dst_centers)
        for x in range(left_pt, right_pt + 1):
            up = x in src_set
            down = x in dst_set
            left = x > left_pt
            right = x < right_pt
            if up and down and left and right:
                bar[x] = "┼"
            elif up and down and left:
                bar[x] = "┤"
            elif up and down and right:
                bar[x] = "├"
            elif up and down:
                bar[x] = "│"
            elif up and left and right:
                bar[x] = "┴"
            elif up and left:
                bar[x] = "╯"
            elif up and right:
                bar[x] = "╰"
            elif down and left and right:
                bar[x] = "┬"
            elif down and left:
                bar[x] = "╮"
            elif down and right:
                bar[x] = "╭"
            else:
                bar[x] = "─"

        yield Text("".join(bar).rstrip(), style=arrow_style)

        if dst_labels:
            lbl_line = Text()
            cursor = 0
            for idx, dc in enumerate(dst_centers):
                if dc > cursor:
                    lbl_line.append(" " * (dc - cursor))
                    cursor = dc
                lbl_line.append("│", style=arrow_style)
                cursor += 1
                lbl = dst_labels.get(dc, "")
                if lbl:
                    next_dc = (
                        dst_centers[idx + 1]
                        if idx + 1 < len(dst_centers)
                        else max_width
                    )
                    avail_lbl = max(0, next_dc - cursor - 1)
                    tag = f" {lbl}"
                    if cell_len(tag) > avail_lbl >= 4:
                        tag = tag[: avail_lbl - 1] + "…"
                    if cell_len(tag) <= avail_lbl:
                        lbl_line.append(tag, style=label_style)
                        cursor += cell_len(tag)
            yield lbl_line

        arrows = [" "] * width
        for dc in dst_centers:
            arrows[dc] = "▼"
        yield Text("".join(arrows).rstrip(), style=arrow_style)

from rich.console import Console

from mdok.renderer import DocMarkdown
from mdok.theme import DEFAULT_THEME


def _render_md(markup: str, width: int = 88) -> str:
    md = DocMarkdown(markup, doc_width=width)
    console = Console(theme=DEFAULT_THEME, record=True, width=width)
    with console.capture() as capture:
        console.print(md)
    return capture.get()


def test_mermaid_fenced_flowchart_td_pipeline():
    markup = """# Deployment Pipeline

```mermaid
flowchart TD
    P1["Step 1: Validate Config & Schema (DONE)"] --> P2["Step 2: Build Artifacts in builder.py (DONE)"]
    P2 --> P3["Step 3: Bind _context & Initialize Runner (DONE)"]
    P3 --> P4["Step 4: Delegate .execute() & __call__ to Worker"]
    P4 --> P5["Step 5: Publish Release Package"]
```
"""
    output = _render_md(markup, width=88)

    # Raw mermaid syntax must not bleed into output
    assert "flowchart TD" not in output
    assert "-->" not in output
    assert 'P1["' not in output

    # All step labels must be rendered inside Unicode boxes with arrows
    assert "Step 1: Validate Config & Schema (DONE)" in output
    assert "Step 2: Build Artifacts in builder.py (DONE)" in output
    assert "Step 3: Bind _context & Initialize Runner (DONE)" in output
    assert "Step 4: Delegate .execute() & __call__ to Worker" in output
    assert "Step 5: Publish Release Package" in output
    assert "╭" in output and "╰" in output
    assert "▼" in output


def test_mermaid_indented_code_block_flowchart():
    markup = """Here is an indented chart:

      flowchart TD
          A["Phase 1: Parse Input (DONE)"] --> B["Phase 2: Transform AST"]
          B --> C["Phase 3: Emit Code"]
"""
    output = _render_md(markup, width=80)

    assert "flowchart TD" not in output
    assert "-->" not in output
    assert "Phase 1: Parse Input (DONE)" in output
    assert "Phase 2: Transform AST" in output
    assert "Phase 3: Emit Code" in output
    assert "▼" in output


def test_mermaid_branching_and_labeled_edges():
    markup = """```mermaid
flowchart TD
    Start["Receive Request"] --> Auth{"Authenticated?"}
    Auth -->|yes| Handler["Process Payload"]
    Auth -->|no| Reject["Return 401"]
    Handler --> Done["Log Response"]
    Reject --> Done
```"""
    output = _render_md(markup, width=80)

    assert "flowchart TD" not in output
    assert "-->" not in output
    assert "Receive Request" in output
    assert "Authenticated?" in output
    assert "Process Payload" in output
    assert "Return 401" in output
    assert "Log Response" in output
    assert "yes" in output
    assert "no" in output
    assert "▼" in output


def test_mermaid_horizontal_flowchart_lr():
    markup = """```mermaid
flowchart LR
    Src["Source"] -->|parse| IR["Intermediate"] -->|emit| Out["Binary"]
```"""
    output = _render_md(markup, width=88)

    assert "flowchart LR" not in output
    assert "-->" not in output
    assert "Source" in output
    assert "Intermediate" in output
    assert "Binary" in output
    assert "parse" in output
    assert "emit" in output
    assert "►" in output


def test_mermaid_long_labels_wrap_cleanly_within_doc_width():
    markup = """```mermaid
flowchart TD
    S1["Step 1: Define Core Interfaces & Predicates (DONE)"] --> S2["Step 2: Move Proxy Helpers Out of core.py into adapter.py (DONE)"]
    S2 --> S3["Step 3: Extract navigation.py, collections.py & Trim Controller"]
```"""
    output = _render_md(markup, width=60)

    assert "flowchart TD" not in output
    assert "-->" not in output
    for line in output.splitlines():
        assert len(line) <= 60, f"Line exceeded doc_width=60 ({len(line)}): {line!r}"
    assert "Step 1:" in output
    assert "Step 2:" in output
    assert "Step 3:" in output
    assert "▼" in output


def test_mermaid_renders_inside_code_block_background():
    markup = """```mermaid
flowchart TD
    A["Stage 1"] --> B["Stage 2"]
```"""
    md = DocMarkdown(markup, doc_width=80)
    console = Console(theme=DEFAULT_THEME, width=80)
    segments = list(console.render(md))

    # Find segments containing diagram box characters and text
    diagram_segs = [s for s in segments if "Stage 1" in s.text or "╭" in s.text]
    assert diagram_segs
    for seg in diagram_segs:
        assert seg.style is not None
        assert seg.style.bgcolor is not None, (
            f"Expected code block background color on segment: {seg!r}"
        )


def test_mermaid_complex_interconnected_architecture():
    markup = """```mermaid
flowchart TD
    subgraph Ingress
        Client["Client Request"] --> EdgeGW["API Gateway & Rate Limiter"]
        EdgeGW -->|blocked| Reject["429 Too Many Requests"]
        EdgeGW -->|allowed| Auth{"Token Valid?"}
    end

    subgraph CoreServices
        Auth -->|invalid| Unauth["401 Unauthorized"]
        Auth -->|valid| Router["Request Router"]
        EdgeGW -.->|cached| FastResp["Edge Cache Hit"]

        Router -->|read| QuerySvc["Query Service"]
        Router -->|write| CmdSvc["Command Service"]
        Router -->|batch| WorkerPool["Async Worker Pool"]

        QuerySvc --> ReadReplica[("Read Replica DB")]
        QuerySvc --> CacheLayer[("Redis Cache")]
        CmdSvc --> PrimaryDB[("Primary DB")]
        CmdSvc --> EventBus[["Kafka Event Bus"]]
        WorkerPool --> PrimaryDB
        WorkerPool --> EventBus
    end

    subgraph PostProcessing
        ReadReplica --> Aggregator["Response Aggregator"]
        CacheLayer --> Aggregator
        PrimaryDB --> Aggregator
        EventBus --> AuditLog["Audit & Telemetry Sink"]
        EventBus -->|retry| WorkerPool
        Aggregator -->|validate| Validator{"Schema OK?"}
        Validator -->|pass| FastResp
        Validator -->|fail| Router
        FastResp --> ClientOut["200 OK Response"]
    end
```"""
    output = _render_md(markup, width=100)

    # Raw mermaid syntax must not appear
    assert "flowchart TD" not in output
    assert "subgraph" not in output
    assert "-->" not in output
    assert "-.->" not in output

    # Every node in the 16-node interconnected graph must be rendered
    expected_nodes = [
        "Client Request",
        "API Gateway & Rate Limiter",
        "429 Too Many Requests",
        "Token Valid?",
        "401 Unauthorized",
        "Request Router",
        "Query Service",
        "Command Service",
        "Async Worker Pool",
        "Read Replica DB",
        "Redis Cache",
        "Primary DB",
        "Kafka Event Bus",
        "Response Aggregator",
        "Audit & Telemetry Sink",
        "Schema OK?",
        "Edge Cache Hit",
        "200 OK Response",
    ]
    for label in expected_nodes:
        assert label in output, (
            f"Missing node {label!r} in rendered complex chart:\n{output}"
        )

    # Verify back-edges (cycles) and skip-layer jumps are annotated
    assert "↺ fail → Request Router" in output
    assert "↺ retry" in output
    assert "↳ cached → Edge Cache Hit" in output
    assert "┤" in output and "┴" in output and "┬" in output

    # Verify no line overflows width=100
    for line in output.splitlines():
        assert len(line) <= 100, f"Line exceeded width 100 ({len(line)}): {line!r}"


def test_mermaid_cyclic_links_and_return_rails():
    markup = """```mermaid
flowchart TD
    Plan["1. Draft Plan"] --> Code["2. Implement Changes"]
    Code --> Test{"3. Run Test Suite"}
    Test -->|failed| Code
    Test -->|design flaw| Plan
    Test -->|passed| Deploy["4. Deploy to Production"]
    Deploy <-->|healthcheck| Monitor["5. Live Monitor"]
```"""
    output = _render_md(markup, width=88)

    assert "1. Draft Plan" in output
    assert "2. Implement Changes" in output
    assert "3. Run Test Suite" in output
    assert "4. Deploy to Production" in output
    assert "5. Live Monitor" in output

    # Cycle annotations and visual return rail arrows must be rendered
    assert "↺ failed → 2. Implement Changes" in output
    assert "↺ design flaw → 1. Draft Plan" in output
    assert "↺ healthcheck → 4. Deploy to Produc..." in output
    assert "╭───►" in output
    assert "◄───╮" in output


def test_mermaid_fallback_to_raw_codeblock_on_malformed_syntax():
    malformed_cases = [
        # Dangling arrow with missing target node
        """```mermaid
flowchart TD
    A["Valid Node"] -->
```""",
        # Unclosed bracket / quote in node definition
        """```mermaid
flowchart TD
    A["Unclosed bracket --> B["Target"]
```""",
        # Empty flowchart with no nodes
        """```mermaid
flowchart TD
```""",
        # Non-flowchart mermaid diagram type
        """```mermaid
pie title Pets
    "Dogs" : 42
    "Cats" : 58
```""",
    ]

    for markup in malformed_cases:
        output = _render_md(markup, width=80)
        # Must fall back to raw text in the code block without crashing
        assert "╭─" not in output
        assert "▼" not in output
        if "pie title" in markup:
            assert "pie title Pets" in output
            assert '"Dogs" : 42' in output
        else:
            assert "flowchart TD" in output


def test_mermaid_fallback_to_raw_codeblock_on_render_exception(monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("Simulated layout engine failure")

    monkeypatch.setattr("mdok.mermaid.MermaidDiagram.__rich_console__", _boom)

    markup = """```mermaid
flowchart TD
    A["AlphaNode"] --> B["BetaNode"]
```"""
    output = _render_md(markup, width=80)

    # Should gracefully fall back to rendering the raw mermaid source in a CodeBlock
    assert "flowchart TD" in output
    assert 'A["AlphaNode"] --> B["BetaNode"]' in output
    assert "╭" not in output


def test_mermaid_chart_only_uses_codeblock_bgcolor():
    with open("examples/mermaid_charts.md") as f:
        markup = f.read()
    md = DocMarkdown(markup, doc_width=88)
    console = Console(theme=DEFAULT_THEME, width=88, color_system="truecolor")
    segments = list(console.render(md))
    bgcolors = {
        seg.style.bgcolor.name
        for seg in segments
        if seg.style and seg.style.bgcolor is not None
    }
    # Only grey15 (inline code) and #2e3440 (nord code block background) should exist
    assert bgcolors <= {"grey15", "#2e3440"}, (
        f"Unexpected background colors: {bgcolors}"
    )

    # Ensure diagram segments inside the #2e3440 code block never use italic,
    # which triggers reverse-video (inverted background) in less and Vim +terminal
    for seg in segments:
        if seg.style and seg.style.bgcolor and seg.style.bgcolor.name == "#2e3440":
            assert not seg.style.italic, (
                f"Italic style inside diagram triggers standout in pagers: {seg!r}"
            )


def test_mermaid_multiline_escaped_newline_labels_in_subgraphs():
    markup = """```mermaid
flowchart LR
    subgraph G0["Phase 0: Ingest & Codec State"]
        SRC["StreamBuffer\\n(RingQueue + Index)"]
        COD["CodecRegistry &\\nDecoder (FFmpeg)"]
    end

    subgraph G1["Phase 1: Demux & Track Extraction"]
        DMX["ContainerDemuxer &\\nTimebaseMap"]
        TRK["TrackGraph\\n(RawPacket, AudioFrame,\\nVideoSlice, SubtitleCue)"]
    end

    subgraph G2["Phase 2: Transcode ( ~60-75% of GPU )"]
        ENC["Filter & Resample\\n(ScaledFrame, ToneMap,\\n64B MotionVector)"]
        MUX["BitrateController & Muxer\\n(EncodedChunk, SegmentBuffer,\\nKeyframeIndex)"]
    end

    subgraph G3["Phase 3: Packaging & Manifest"]
        PKG["SegmentPackager & PlaylistState\\n(Variants, Captions, BandwidthBudget,\\nDiscontinuity, WindowSync)"]
        OUT["ManifestResult\\n(vector<MediaSegment>)"]
    end

    subgraph G4["Phase 4: Delivery Boundary"]
        CDN["Compact HLS -> EdgeWorker -> WebPlayer\\nOR Native MP4 (archive.mp4)"]
    end

    SRC --> DMX
    DMX --> TRK
    TRK --> ENC
    COD --> ENC
    ENC --> MUX
    MUX --> PKG
    PKG --> OUT
    OUT --> CDN
```"""
    output = _render_md(markup, width=100)

    # Literal \n escape sequences must be split into real lines, never printed verbatim
    assert "\\n" not in output
    assert "flowchart LR" not in output
    assert "subgraph" not in output

    # Verify multi-line segments appear on separate lines inside boxes
    assert "StreamBuffer" in output
    assert "(RingQueue + Index)" in output
    assert "CodecRegistry &" in output
    assert "Decoder (FFmpeg)" in output
    assert "TrackGraph" in output
    assert "VideoSlice, SubtitleCue)" in output
    assert "ManifestResult" in output
    assert "(vector<MediaSegment>)" in output
    assert "OR Native MP4 (archive.mp4)" in output

    # Ensure lines that had \n between them are actually on distinct output rows
    lines = output.splitlines()
    assert not any("StreamBuffer" in ln and "(RingQueue + Index)" in ln for ln in lines)
    assert not any(
        "ManifestResult" in ln and "(vector<MediaSegment>)" in ln for ln in lines
    )

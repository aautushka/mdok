# Mermaid Architecture & Workflow Diagrams

This showcase demonstrates how `mdok` renders Mermaid flowcharts (`flowchart TD` and `flowchart LR`) directly inside shaded code block canvases, complete with branching/merging topologies, skip-layer bypass annotations (`↳`), and cyclic feedback return rails (`↺` / `╭───►` / `◄───╮`).

---

## 1. Distributed Event-Driven Architecture

A multi-tier system topology featuring ingress rate limiting, authentication, fan-out across read/write/batch services, a 4-node data and messaging layer, skip-layer edge caching, and retry feedback loops:

```mermaid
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
```

---

## 2. Iterative CI/CD Release Loop

A release workflow with overlapping feedback cycles and bidirectional health monitoring:

```mermaid
flowchart TD
    Plan["Step 1: Draft Architecture Spec"] --> Code["Step 2: Implement Feature Branch"]
    Code --> Test{"Step 3: Run Verification Suite"}
    Test -->|unit failure| Code
    Test -->|spec mismatch| Plan
    Test -->|green| Stage["Step 4: Deploy to Staging Canary"]
    Stage <-->|telemetry| Prod["Step 5: Promote to Production"]
```

---

## 3. Horizontal Compiler Pipeline (`LR`)

Compact left-to-right flowcharts render horizontally when they fit within the document reading width:

```mermaid
flowchart LR
    Source["Source Code"] -->|parse| AST["Typed AST"] -->|emit| Binary["Native Binary"]
```

> [!TIP]
> If a Mermaid code block contains unsupported diagram types or malformed syntax, `mdok` automatically falls back to displaying the syntax-highlighted raw Mermaid source.

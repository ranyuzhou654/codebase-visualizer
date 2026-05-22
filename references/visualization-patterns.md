# Visualization Patterns

This file explains why each page uses the visualization it uses, and what makes a good versus bad version of each. Read it if you want to understand the design — but the renderer enforces all the technical choices, so you mostly just need to fill the JSONs well.

## The four visualizations and why

### 1. Architecture diagram — Mermaid `graph` (top-down)

**Why Mermaid graph:** modules are ~5–25 nodes with directed dependency edges. This is exactly what `graph TD` is designed for. The diagram renders deterministically, supports clickable nodes (which we wire up to module pages), and stays readable up to ~30 nodes.

**Why not D3 force-directed for this:** force-directed graphs look impressive but are poor at reading "what depends on what" because positions are arbitrary. For 5–25 stable modules, a top-down layered layout reads better.

**What good looks like:** modules are grouped roughly by layer (routes at top, services in middle, data at bottom). Edges flow downward without crossing too much. Edge styles distinguish kinds (solid for calls, dashed for "uses data from").

**What bad looks like:** every module connected to every other; no clear flow direction; modules named after files rather than concepts.

### 2. API endpoint table + detail page

**Why a table on the index:** developers scan APIs by method and path. A table with `Method | Path | Summary | Auth` is the densest readable format. We add filter inputs above for method, path-prefix, and auth-required.

**Why per-endpoint detail pages instead of expanding rows:** detail pages can be linked to (e.g. from a flow page or a function page). Expandable rows can't.

**What good looks like:** every endpoint has a one-line summary that tells you *what it's for*, not *what it does syntactically*. The detail page's `internal_calls` section gives 2–4 functions worth following next.

**What bad looks like:** summaries that paraphrase the function name ("Gets users" for `GET /users`); empty `internal_calls`; missing side effects.

### 3. Flow sequence diagrams — Mermaid `sequenceDiagram`

**Why Mermaid sequence:** sequence diagrams are the right tool for cross-module time-ordered interactions. They show "who calls whom, in what order, with what data." For 5–15 step flows across 3–6 actors, they're hard to beat.

**Why not BPMN or activity diagrams:** those are designed for business processes with rich gateway logic. Backend flows usually don't need that — a few steps with maybe one branch suffices, and a sequence diagram is more code-engineer-friendly.

**What good looks like:** actors are at the right level of granularity — "AuthService" not "verify_token". Steps include the actual function/method name being called, so a reader can search the codebase. Outcomes section covers the unhappy paths too.

**What bad looks like:** every step is one function call (too granular); actors include the database for every step regardless of relevance; "success" is the only outcome listed.

### 4. Function call graph — D3 force-directed (lazily revealed)

**Why D3 force-directed here:** function call graphs are dense, irregular, and have no natural layering. Force-directed handles this. We make it interactive — click a node to highlight its in- and out-edges, drag to reorganize, search to focus.

**Why a separate graph from the architecture diagram:** the architecture diagram is for "which modules depend on which" (5–25 nodes, stable). The call graph is for "which functions call which" (often 50–300 nodes, exploratory). They serve different reader questions.

**What good looks like:** the inclusion bar was honest — only significant functions appear, so the graph fits on a screen with meaningful clusters. Clicking a node reveals a side panel with the function summary and source link.

**What bad looks like:** every helper function included; thousands of nodes; no way to find anything without panning forever.

## Cross-cutting principles

**Click-through is sacred.** Every visualization, every table cell, every name mentioned in prose should be a link wherever there's a destination. A reader's path through the site is `architecture diagram → click auth module → see its public API → click verify_token → see the function detail → see who calls it → click that endpoint → see the flow that uses it`. This chain only works if every link is wired.

**Search is the safety net.** Lunr indexes all module purposes, endpoint summaries, function summaries, and flow descriptions. If a reader doesn't know where to start, they search. The renderer handles indexing automatically — but if your summaries are vague, search will be useless.

**Color is structural, not decorative.** The site uses color for kind (module/endpoint/function/flow), method (GET green, POST blue, DELETE red), and depth (current page vs links). Don't try to add semantics through additional colors in the JSON.

**Density per page.** Each page should fit comfortably on one laptop screen for its primary content. Long pages get a table of contents. Don't try to fit the whole repo into one page — that's what the site as a whole is for.

## When to deviate

If the project is genuinely a CRUD service with no interesting flows, the Flows section will be thin. That's correct and honest. Don't pad it with fake complexity.

If the project has 200 endpoints, the API table needs the filters working hard. Consider grouping endpoints by URL prefix in the table (a `grouping` field on each endpoint — optional, see the schema doc).

If the project has 3 modules total, the architecture diagram will look sparse. That's fine. The visualization fits the project; the project doesn't fit the visualization.

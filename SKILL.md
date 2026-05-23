---
name: codebase-visualizer
description: Generate a richly interactive multi-page HTML documentation site from a backend code repository, so a newcomer can quickly understand architecture, modules, API endpoints, data flow, and core business logic. Use this skill whenever the user wants to "understand", "explore", "onboard onto", "visualize", "document", or "make sense of" an unfamiliar backend codebase — including phrases like "help me read this repo", "show me how this project works", "generate docs for this code", "visualize this codebase", or Chinese requests such as "读懂这个仓库", "梳理这个项目", "生成中文代码文档", "中文可视化这个代码库". Trigger this even if the user does not say the word "visualize" explicitly. If the user asks for Chinese output, route to the bundled `codebase-visualizer-zh/` variant.
---

# Codebase Visualizer

Turns a backend code repository into an interactive multi-page HTML documentation site. The site is the deliverable: a newcomer should be able to open `index.html` and answer "what is this project, what are its modules, what API does it expose, how does the main business flow work, and where do I look for X" within 30 minutes.

## Language variants

This root skill is the discoverable entry point. The nested `codebase-visualizer-zh/` directory is a bundled Chinese variant, not a separately auto-discovered skill in this layout.

- If the user asks for English or does not specify a language, use this root workflow, scripts, references, and templates.
- If the user asks for Chinese output, use `codebase-visualizer-zh/SKILL.md` as the workflow guide, `codebase-visualizer-zh/scripts/` for scan/render, `codebase-visualizer-zh/references/` for schema and analysis guidance, and `codebase-visualizer-zh/assets/` for templates/static assets.
- The JSON contract is identical in both variants; only agent-facing guidance and generated-site language change.

## What this skill produces

A static site at `<output-root>/<repo-name>-docs/` with these pages. Use the host environment's preferred output directory when one exists, such as `/mnt/user-data/outputs/` in hosted runtimes.

- **Overview** (`index.html`) — high-level architecture diagram, module list, tech stack, entry points
- **Modules** (`modules/<name>.html`) — one page per significant module: purpose, exported functions, dependencies, dependents
- **APIs** (`apis/index.html` + `apis/<endpoint>.html`) — every HTTP endpoint with method, path, params, response shape, internal call chain
- **Flows** (`flows/<name>.html`) — sequence diagrams for core business flows (signup, order placement, etc.)
- **Functions** (`functions/index.html`) — searchable index of significant functions, with an interactive call graph
- **Search** — full-text search across the whole site (Lunr.js, client-side)

All pages share a sidebar, breadcrumbs, and cross-links. Click a function name anywhere → jump to its definition page. Click a module in the architecture diagram → jump to that module's page.

## The workflow — four phases

The job is structured as **scan → understand → render → deliver**. Phases 1 and 3 are scripts (deterministic). Phase 2 is where the analyzing agent does the real cognitive work — reading code and producing structured JSON. Phase 4 is just presenting files.

Treat the four phase outputs as a contract. As long as the JSON files in phase 2 conform to the schema, the renderer will produce a working site. So: focus the agent's effort on *understanding the code well* and *filling the JSON faithfully*, not on writing HTML.

Use a writable working directory for intermediate files. Replace `<repo-name>` with the target repository's directory name.

```bash
WORKDIR="${TMPDIR:-/tmp}/codebase-visualizer-<repo-name>"
mkdir -p "$WORKDIR/extraction"
```

### Phase 1 — Scan the repo

Run the scan script first. It gives a map of the territory before reading anything in depth.

```bash
python /path/to/codebase-visualizer/scripts/scan_repo.py <repo-path> --out "$WORKDIR/repo-scan.json"
```

This produces `repo-scan.json` with:
- File tree (respecting `.gitignore`, skipping `node_modules`, `venv`, `vendor`, `dist`, `build`, etc.)
- Language distribution and total LOC
- Detected framework(s) — FastAPI, Flask, Django, Express, Nest, Spring, Gin, etc.
- Candidate entry-point files (`main.py`, `app.py`, `server.js`, `cmd/server/main.go`, etc.)
- Dependency manifests (`requirements.txt`, `package.json`, `pom.xml`, `go.mod`)
- File counts by type, so the scale can be assessed

Read this file before doing anything else. It tells you (a) what scale you're dealing with, (b) which language hints to load, (c) where to start reading.

### Phase 2 — Understand the code, produce four JSONs

This is the heart of the skill. Read the scan, decide on a strategy based on repo size (see "Scale-adaptive strategy" below), then produce four JSON files in `$WORKDIR/extraction/`:

| File | Drives | Schema |
|---|---|---|
| `architecture.json` | Overview page, module list, dependency graph | see `references/extraction-schema.md` |
| `endpoints.json` | API pages | same |
| `flows.json` | Business flow sequence diagrams | same |
| `functions.json` | Function index + call graph | same |

**Before extracting**, load the relevant language hint file from `references/language-hints/` based on what `scan_repo.py` detected. The hint files tell you *where* to look for routes, controllers, services, models in each framework — this is the kind of knowledge that saves you from reading the whole repo blindly.

The full schema with examples is in `references/extraction-schema.md`. Read it before starting Phase 2.

### Phase 3 — Render the site

Once the four JSONs are written, run:

```bash
python /path/to/codebase-visualizer/scripts/build_site.py \
  --extraction-dir "$WORKDIR/extraction" \
  --scan "$WORKDIR/repo-scan.json" \
  --out <output-root>/<repo-name>-docs
```

This script reads the JSONs, applies Jinja2 templates, generates all HTML pages, copies static assets (CSS/JS), and builds the Lunr search index. It is **deterministic and self-contained** — do not write HTML by hand.

**Dependencies:** `build_site.py` requires `jinja2`. If it's not installed:
```bash
pip install jinja2 --break-system-packages
```

If the script reports validation errors against the schema, fix the JSON and re-run. Do not edit the generated HTML to paper over bad input. Add `--strict` to fail hard on any validation error.

### Phase 4 — Deliver

Share or link to `<repo-name>-docs/index.html` as the primary file using the host environment's file-delivery mechanism, and offer a short pitch of what the user will find on each page. No long postamble.

## Scale-adaptive strategy

Pick the strategy from the scan's file count and total LOC. Be honest about scale — if you try to read everything in a 500-file repo, you will run out of context or lose focus.

**Small (<50 source files, <5k LOC)**: Read everything. Every significant function goes into `functions.json`. The call graph can show intra-module edges too.

**Medium (50–500 source files, 5k–50k LOC)**: Read by module. Identify modules from the directory structure and the framework's conventions (e.g. for FastAPI, each `routers/*.py` is likely a module; for Spring, each package under the main one). For each module, read its public surface (exports, route handlers, service classes) thoroughly; only sample its internal helpers. The call graph shows **cross-module edges only**, with intra-module calls collapsed inside the module node.

**Large (500+ source files or 50k+ LOC)**: Prioritize ruthlessly. Use the scan's dependency analysis to find the **core modules** — those that (a) are imported by many others, (b) live near the entry point, (c) define route handlers. Do deep analysis on those (typically 10–20 modules). Other modules get a one-paragraph summary card with no function-level detail. Tell the user up front that this is what you're doing and why, so they can ask for deep dives on specific modules later.

In all cases, the scan_repo.py output includes a `suggested_strategy` field — use it as a starting point, override if you have a reason to.

## What goes in each JSON, briefly

This is the executive summary. **Always read `references/extraction-schema.md` for the full schema before extracting** — it has field-level definitions and worked examples.

- **architecture.json** — `modules[]` (each with `id`, `name`, `path`, `purpose`, `key_files[]`, `public_api[]`) and `dependencies[]` (directed edges `{from, to, kind}` where `kind` is `imports` / `calls` / `inherits` / `uses_data_from`). This drives the Mermaid architecture diagram and the module index.

- **endpoints.json** — `endpoints[]` with `method`, `path`, `handler` (file:line), `summary`, `params[]` (path/query/body/header), `response_shape`, `auth_required`, `internal_calls[]` (which functions/services it calls). One endpoint per route, in the order routes are registered.

- **flows.json** — `flows[]` where each flow has a `name`, `trigger` (e.g. "POST /api/orders"), `steps[]` (each `{actor, action, target, note}` for the sequence diagram), and `code_refs[]` linking steps to file:line ranges. Pick 3–8 flows that represent the project's core value. **Don't invent flows** — if the project is a simple CRUD service, "create a thing / update a thing / delete a thing" may be the actual flows.

- **functions.json** — `functions[]` (each with `id`, `name`, `module_id`, `signature`, `file`, `line`, `summary`, `is_public`, `complexity_hint`) and `calls[]` (directed edges `{from_id, to_id}`). For medium/large repos, only include functions that meet a significance bar (public, called from multiple places, contains business logic, or longer than ~30 lines).

## Quality bar — what makes the site genuinely useful

The temptation is to fill the JSONs with everything you can extract syntactically. Resist this — a noisy site is worse than a focused one. Aim for:

- **Purpose-driven module descriptions.** "Handles user authentication via JWT, including login, refresh, and password reset" beats "Contains AuthService class with 8 methods."
- **Honest summaries on functions.** If the function's purpose is unclear from the code, say so rather than paraphrasing the name back.
- **Real flows, not synthetic ones.** A flow should answer "how does X happen end-to-end" where X is something a user or operator actually cares about.
- **Cross-references everywhere.** When you mention a function, module, or endpoint in a summary, write its ID in the JSON so the renderer can hyperlink it. The schema doc shows the markup.

## When the scan reveals something unexpected

- **No framework detected, but it's clearly a backend** — read `references/language-hints/generic.md` and proceed by reading entry points and following imports.
- **Multiple services in one repo (monorepo)** — generate one site per service under `outputs/<repo-name>-docs/<service>/`, plus a top-level index linking them. Check with the user before doing this if there are more than ~3 services.
- **It's not actually a backend** (frontend app, CLI tool, library) — the skill still works in degraded mode: skip `endpoints.json`, fill the others, and flag to the user that the "APIs" section will be empty or replaced with "CLI commands" / "exported API" as appropriate.

## After delivering

Briefly invite the user to ask follow-ups like "go deeper on the auth module" or "add a flow for X" — these can produce updates to the JSONs and a site re-render without redoing the scan.

## Reference files — when to load each

- `references/extraction-schema.md` — **always load before Phase 2.** Full JSON schema + worked examples.
- `references/analysis-strategy.md` — load if the scan suggests medium or large scale, or if the repo structure is unusual.
- `references/visualization-patterns.md` — load if you want to understand why each visualization type was chosen and the principles for using them well. Not strictly needed if you just want to produce the JSONs.
- `references/language-hints/<lang>.md` — load the one(s) matching the framework(s) detected by the scan. These are short and specific.

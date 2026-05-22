# Analysis Strategy

Load this if the scan reports medium or large scale, or if the repo structure looks unusual (monorepo, microservices, generated code mixed with hand-written, etc.).

## The core problem

In a large repo, you cannot read everything. Even if you could, the resulting site would drown the reader. Your job is to **decide what's worth surfacing** so the site has signal-to-noise close to what a thoughtful senior engineer would produce after a week of exploration.

## Priority signals — where to spend reading budget

Use these signals to rank what to read deeply. From most to least valuable:

1. **Entry points** — `main.py`, `app.py`, `server.js`, `cmd/*/main.go`, `Application.java`. Read in full. They reveal framework, top-level wiring, registered routers.
2. **Route registration sites** — wherever the framework's "register this router" calls happen. These give you the full API surface in one pass.
3. **Top-imported modules** — modules that appear in many other files' imports. The scan script ranks these; trust the ranking.
4. **Service / business-logic layers** — usually a `services/`, `domain/`, `core/`, or `usecase/` directory. This is where the interesting code lives.
5. **Data models** — `models/`, `entities/`, `schema/`. Read enough to know what entities exist and how they relate.
6. **Auth and middleware** — readers always want to know "how is this secured?"
7. **Config and startup hooks** — `config.py`, `settings.py`, environment variable usage. Cheap to read, high information.

Skip or skim:
- Generated code (often clearly labelled, often huge)
- Migrations directories (skim for entity names, don't read each one)
- Test files (note coverage as a signal of which modules are well-tested; don't analyse contents)
- Vendor directories, even if not in `.gitignore`
- Anything in `static/`, `templates/`, `assets/` for backend purposes

## Module identification

A "module" in `architecture.json` is a **logical** unit, not a file. Use these heuristics in order:

1. **The framework's conventions.** FastAPI/Flask: each `routers/*.py` or `blueprints/*.py` is typically one module. Spring: each `@Configuration` class roots a module; each top-level package under your base often is one. Django: each app is one module. Nest: each `*.module.ts` declares one.
2. **Directory structure under `src/`** (or equivalent). One subdirectory typically = one module. Combine subdirectories only if they're clearly one concept split for organization.
3. **Cohesion of purpose.** If a directory contains unrelated things, split it. If multiple directories implement one concept, merge.

Aim for **5–25 modules**. If you find yourself going over 25, you're probably modelling files as modules — group up. If you have fewer than 5, the repo is either very small (fine, accept it) or you're modelling too coarsely (split).

## When to stop reading

You have enough to write a module entry when you can answer:
- What is this module's single-sentence purpose?
- What does it export to the outside world (public API)?
- What does it depend on?
- Is there anything weird, surprising, or worth flagging?

You don't need to understand every line. **A good summary that acknowledges what you didn't read is better than a thorough-looking summary that's wrong.**

## Choosing flows

A flow exists when there's an interesting **end-to-end story across multiple modules**. Signals:

- The trigger crosses a module boundary multiple times
- There's branching ("if user exists, do X, else do Y") at the application level, not just within one function
- It produces side effects beyond the immediate response (emails, queue messages, audit logs)
- It's the kind of thing a product manager would describe in a feature spec

A flow does *not* exist when:
- It's a single function call that does one thing
- It's a pure data transform within one module
- It's so trivial that a sequence diagram would have 2 steps

**Where to find flow candidates:**
- The most important POST endpoints (signup, checkout, payment, etc.)
- Background workers and scheduled jobs — these are often more interesting than HTTP endpoints
- Webhook handlers
- Anything mentioned in the README

If after honest searching you find only 1–2 flows worth diagramming, that's the truth of the project. Don't manufacture flows.

## Monorepo handling

If the scan reveals multiple services (multiple `package.json`s, multiple `go.mod`s, or a clear `services/foo/`, `services/bar/` structure):

1. **Confirm with the user** before generating. Ask: "I see N services in this repo: [list]. Should I generate documentation for all of them, a subset, or a single combined view?"
2. **Generate one site per service** under `<repo-name>-docs/<service>/`, each with its own four JSONs. Then add a top-level `index.html` that links to each service site and shows a high-level inter-service diagram if you can identify inter-service calls (HTTP clients pointing at sibling services, shared queue topics).
3. **Don't merge their modules into one architecture diagram** unless they truly share code. Separate services with separate diagrams is clearer than one tangled mega-diagram.

## Generated, vendored, and third-party code

These typically should not appear in the JSON at all:
- gRPC / Protobuf generated stubs
- OpenAPI generated clients
- Database migration files (one summary line in the data module is fine)
- Vendored dependencies
- Embedded admin panels (mention in the project summary, don't enumerate)

If a generated file contains business logic mixed in (e.g. an OpenAPI controller with hand-written method bodies), treat the hand-written parts as primary and note that the scaffolding is generated.

## Working in passes

For large repos, work in **two passes**:

**Pass 1 (breadth):** Read entry points and route registration. Produce a draft `architecture.json` with module names, paths, and one-sentence purposes. Don't fill `public_api` yet. Don't extract endpoints or functions.

**Pass 2 (depth):** For each module in your draft, read its public surface and fill in `public_api`. For each route discovered in pass 1, write its endpoint entry. Identify functions worth indexing. Build flows last, after you understand modules and endpoints.

This is much better than trying to do depth-first on each module — you'll constantly hit references to other modules you haven't analysed yet, and you'll make worse decisions about what's important.

## Sanity checks before rendering

Before invoking `build_site.py`, do a final read of your four JSONs and ask:

- Does the module list look like the repo's organisation, or does it look invented?
- Does every endpoint have at least one entry in `internal_calls`? (If many don't, you skipped the part that gives readers the most value.)
- Does each flow's actors list match the steps?
- Are there functions in the call graph that aren't in the function list? (Validation will catch this, but better to fix in your head.)
- If a curious newcomer opened this site, would they be able to find the answer to "where does X happen"?

If any answer is "no", do another pass before rendering.

# Generic Backend Hints

Load this when no specific framework was detected, or for languages not covered by other hint files (Ruby, Rust, C#, PHP, etc.).

## Finding the entry point

Look for one of these patterns:

- A file named `main`, `app`, `server`, `index`, `run` (with appropriate extension)
- A file that calls `listen`, `serve`, `start`, `run` on something
- A file referenced by the package manifest (`package.json` "main", `pyproject.toml` script, `Cargo.toml` binary, `Gemfile` entry, etc.)
- A `Dockerfile` or `Procfile` — its `CMD` / `web:` line tells you what runs

Read the entry point in full. It almost always reveals the framework (even if it's a hand-rolled one), the port, the registered handlers, and key middleware.

## Finding routes when no framework was detected

Search for these patterns regardless of language:

- HTTP method strings in handler registration: `"GET"`, `"POST"`, `"PUT"`, `"DELETE"`
- URL path strings starting with `/`
- Common framework function names across languages: `route`, `handle`, `endpoint`, `get`, `post`, `mount`, `register`

Trace each match back to the handler function. That handler is your endpoint.

## When it's not a typical web service

The skill still produces useful output even for:

- **gRPC services:** `.proto` files define the API surface. Treat each RPC method as an endpoint with `method: "RPC"` and `path: ServiceName.MethodName`.
- **Message-driven services:** queue consumers and message handlers are the "endpoints." Use `method: "CONSUMER"` and `path: queue_or_topic_name`.
- **CLI tools:** subcommands are endpoints. `method: "CLI"`, `path: command_name`.
- **Libraries:** there are no endpoints. Skip `endpoints.json` (write an empty `endpoints: []`) and put the public API in `architecture.json` module entries.

In all these cases, mention the situation in the project summary so readers aren't confused by the "APIs" section.

## Domain-specific signals

For any backend, these are usually the highest-value reads:

- `README.md` and `CONTRIBUTING.md` — read first if present, even before the entry point
- `config/` or `settings.*` files — reveal environment, integrations, feature flags
- Database migrations — list the entity names; ignore the DDL details
- `tests/` directory structure — mirrors the source structure and confirms module boundaries
- Any `docs/` directory — may contain prior architecture documentation worth using as input

## When you have no idea what something does

If you reach a piece of code you can't understand:

- Read its tests if any exist — tests document intent
- Read where it's called from — sometimes a function is clearer from its callsites than its body
- Check the commit history if you can — function names sometimes lie but commit messages rarely do
- **Document the uncertainty honestly** in the summary, e.g. "Purpose unclear: the function appears to merge user data but the merge strategy isn't documented and there are no tests."

Honesty is more useful to the reader than fabricated confidence.

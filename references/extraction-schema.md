# Extraction Schema

This is the contract between Phase 2 (understanding code) and Phase 3 (rendering the site). Each of the four JSON files below has a defined shape. If the renderer rejects your JSON, fix the JSON to match the schema — do not modify the renderer or the templates.

## Table of contents

1. [General principles](#general-principles)
2. [IDs and cross-references](#ids-and-cross-references)
3. [`architecture.json`](#architecturejson)
4. [`endpoints.json`](#endpointsjson)
5. [`flows.json`](#flowsjson)
6. [`functions.json`](#functionsjson)
7. [Worked example — a small FastAPI repo](#worked-example)

---

## General principles

**File:line references.** Wherever a field expects a code location, use `path/relative/to/repo/root.py:42` or a range `path/...:42-87`. The renderer turns these into "view source" links.

**Markdown in prose fields.** Fields like `purpose`, `summary`, `note` accept inline Markdown. Backtick code, links, and bold are fine. Don't use headings.

**Linking to other entities in prose.** To make a cross-reference from a prose field, use double-bracket syntax: `[[module:auth]]`, `[[endpoint:POST /login]]`, `[[function:auth.verify_token]]`, `[[flow:user-signup]]`. The renderer rewrites these into anchors. **Use IDs, not display names.**

**Empty is fine, missing is not.** If a list has no items, write `[]`. Don't omit the key. The renderer validates against the schema and will error on missing required fields.

**Be honest about uncertainty.** If you couldn't determine a return type, write `"response_shape": "unknown"` (string, not null). If a function's purpose isn't clear from reading it, write `"summary": "Purpose unclear from code — appears to handle X, but Y is undocumented."` This is much better than confabulating.

---

## IDs and cross-references

Every module, endpoint, flow, and function has an `id` field. IDs are how the renderer wires up cross-links. Rules:

- **module id**: lowercase, hyphenated, derived from the module's logical name. Examples: `auth`, `user-service`, `payment-providers`. Not a path.
- **endpoint id**: `METHOD /path` exactly as registered. Example: `POST /api/users/{id}`. Path params keep their braces.
- **flow id**: lowercase, hyphenated, descriptive. Examples: `user-signup`, `order-checkout`, `password-reset`.
- **function id**: `<module_id>.<function_name>`, optionally with a class: `<module_id>.<ClassName>.<method>`. Example: `auth.verify_token`, `user-service.UserRepository.find_by_email`.

IDs must be unique within their type. The renderer will fail validation on duplicates.

---

## `architecture.json`

Drives the **Overview page** (architecture diagram + module list) and the **Module pages**.

### Shape

```json
{
  "project": {
    "name": "string — repo display name",
    "summary": "string — 1-3 sentences. What does this project do?",
    "tech_stack": ["string", ...],
    "entry_points": [
      {"file": "path:line", "description": "string"}
    ]
  },
  "modules": [
    {
      "id": "module-id",
      "name": "Display Name",
      "path": "src/auth/",
      "purpose": "string — 1-3 sentences. What is this module responsible for?",
      "key_files": ["src/auth/jwt.py", "src/auth/middleware.py"],
      "public_api": [
        {"name": "verify_token", "kind": "function", "summary": "string"},
        {"name": "AuthMiddleware", "kind": "class", "summary": "string"}
      ],
      "notes": "string — optional. Any caveats, gotchas, or design choices worth flagging."
    }
  ],
  "dependencies": [
    {
      "from": "module-id",
      "to": "module-id",
      "kind": "imports" | "calls" | "inherits" | "uses_data_from",
      "note": "string — optional. Why does this dependency exist?"
    }
  ]
}
```

### Notes

- `kind` on dependencies affects the edge style in the Mermaid diagram. `imports` is a solid arrow; `calls` is solid with a thicker line; `inherits` is a hollow arrow; `uses_data_from` is dashed.
- `public_api[].kind` is one of: `function`, `class`, `constant`, `type`. The renderer uses this for the icon next to the name.
- Don't create modules for things that aren't logically modules. A file with three utility functions isn't a module. Group related files into one module.
- Aim for **5–25 modules** in most cases. Fewer than 5 is usually under-decomposed; more than 25 is usually noise unless the project is genuinely large.

---

## `endpoints.json`

Drives the **APIs index** and one **API detail page** per endpoint.

### Shape

```json
{
  "endpoints": [
    {
      "id": "POST /api/users",
      "method": "GET" | "POST" | "PUT" | "PATCH" | "DELETE" | "OPTIONS" | "HEAD",
      "path": "/api/users",
      "summary": "string — one-liner. What does this endpoint do?",
      "description": "string — optional, longer. Use Markdown for detail.",
      "handler": "src/routes/users.py:42",
      "module_id": "user-service",
      "auth_required": true | false | "string — describe the auth requirement",
      "params": [
        {
          "name": "id",
          "in": "path" | "query" | "body" | "header" | "cookie",
          "type": "string | integer | object | ...",
          "required": true | false,
          "description": "string"
        }
      ],
      "request_body_shape": "string — JSON-ish description of body, or 'none'",
      "response_shape": "string — JSON-ish description of success response, or 'unknown'",
      "status_codes": [
        {"code": 200, "description": "Success"},
        {"code": 404, "description": "User not found"}
      ],
      "internal_calls": [
        {"function_id": "user-service.UserService.create", "purpose": "creates the user record"},
        {"function_id": "auth.hash_password", "purpose": "hashes incoming password"}
      ],
      "side_effects": ["sends welcome email via SMTP", "writes to audit log"],
      "notes": "string — optional"
    }
  ]
}
```

### Notes

- **List endpoints in route-registration order**, not alphabetically. This usually reflects logical groupings the developers intended.
- `request_body_shape` and `response_shape` can be informal — readable JSON-ish strings are fine. Example: `"{ id: string, email: string, created_at: ISO8601 }"`. Don't try to be a JSON Schema generator.
- `internal_calls` is the most valuable field for understanding flow. Spend effort here. Even 2–3 calls per endpoint gives the reader the "thread to pull".
- `side_effects` covers things that aren't visible in the response: email, queue messages, audit logs, cache invalidation. These often matter more than the response shape for understanding the system.

---

## `flows.json`

Drives the **Flow pages** with Mermaid sequence diagrams.

### Shape

```json
{
  "flows": [
    {
      "id": "user-signup",
      "name": "User Signup",
      "summary": "string — 1-2 sentences. What does this flow accomplish?",
      "trigger": "POST /api/users",
      "actors": ["Client", "API", "AuthService", "UserRepository", "EmailService"],
      "steps": [
        {
          "from": "Client",
          "to": "API",
          "action": "POST /api/users { email, password }",
          "note": "string — optional",
          "code_ref": "src/routes/users.py:42-55"
        },
        {
          "from": "API",
          "to": "AuthService",
          "action": "hash_password(password)",
          "code_ref": "src/auth/passwords.py:12"
        }
      ],
      "outcomes": [
        {"condition": "success", "description": "201 with user object; welcome email queued"},
        {"condition": "duplicate email", "description": "409 conflict"}
      ],
      "related_endpoints": ["POST /api/users"],
      "related_modules": ["auth", "user-service", "email"]
    }
  ]
}
```

### Notes

- **`actors` must list every actor that appears in `steps`** in the order they first appear. The renderer uses this to lay out the swim lanes.
- **`from` and `to` in steps must come from the `actors` list.** Typos here will silently produce wrong diagrams.
- Pick **3–8 flows** for a typical project. Each flow should be something a stakeholder cares about ("user signs up", "order is placed and fulfilled", "subscription renews"). Don't make a flow for every endpoint.
- For purely-CRUD projects with no interesting flows, it's OK to have 2–3 flows like "create / read / update for the main entity". Note this honestly in the project summary.

---

## `functions.json`

Drives the **Functions index** with an interactive call graph.

### Shape

```json
{
  "functions": [
    {
      "id": "auth.verify_token",
      "name": "verify_token",
      "module_id": "auth",
      "signature": "verify_token(token: str) -> User | None",
      "file": "src/auth/jwt.py",
      "line": 42,
      "summary": "string — 1-3 sentences",
      "is_public": true | false,
      "complexity_hint": "trivial" | "simple" | "moderate" | "complex"
    }
  ],
  "calls": [
    {
      "from_id": "auth.verify_token",
      "to_id": "auth.decode_jwt",
      "note": "string — optional"
    }
  ]
}
```

### Notes

- **Inclusion bar.** In medium/large repos, include a function only if it meets at least one of: (a) it's part of a module's `public_api`, (b) it's called from outside its module, (c) it contains real business logic (not just glue or trivial getters), (d) it's longer than ~30 lines. The function index should be informative, not exhaustive.
- `complexity_hint` is a rough qualitative judgment, not cyclomatic complexity. Use `trivial` for one-liners, `simple` for short straight-line logic, `moderate` for typical business functions, `complex` for ones that warrant extra reader attention.
- `calls` only needs edges *between functions that are both in `functions`*. Calls to external libraries or to omitted helpers don't go in the graph.
- The call graph rendering will hide nodes with no edges and no high significance. So if `functions` includes a function that isn't called by anything in the graph and doesn't call anything, it'll appear in the index but not the graph. That's fine.

---

## Worked example

A tiny FastAPI repo with one resource (todos) and JWT auth. The four files might look like:

### `architecture.json`

```json
{
  "project": {
    "name": "Tiny Todo API",
    "summary": "A small FastAPI service exposing CRUD for todos with JWT-based authentication.",
    "tech_stack": ["Python 3.11", "FastAPI", "SQLAlchemy", "PostgreSQL", "PyJWT"],
    "entry_points": [
      {"file": "app/main.py:1", "description": "FastAPI app instantiation and router registration"}
    ]
  },
  "modules": [
    {
      "id": "api",
      "name": "API Routes",
      "path": "app/routers/",
      "purpose": "Defines all HTTP routes. Routers are thin — they delegate to services.",
      "key_files": ["app/routers/todos.py", "app/routers/auth.py"],
      "public_api": [
        {"name": "todos_router", "kind": "constant", "summary": "FastAPI router for /todos endpoints"},
        {"name": "auth_router", "kind": "constant", "summary": "FastAPI router for /auth endpoints"}
      ]
    },
    {
      "id": "auth",
      "name": "Authentication",
      "path": "app/auth/",
      "purpose": "JWT token issuance and verification. Provides a FastAPI dependency [[function:auth.get_current_user]] used by protected routes.",
      "key_files": ["app/auth/jwt.py", "app/auth/passwords.py", "app/auth/dependencies.py"],
      "public_api": [
        {"name": "get_current_user", "kind": "function", "summary": "FastAPI dependency that resolves the User from the Authorization header"},
        {"name": "create_access_token", "kind": "function", "summary": "Issues a signed JWT for a given user"},
        {"name": "verify_password", "kind": "function", "summary": "bcrypt password check"}
      ]
    },
    {
      "id": "services",
      "name": "Business Services",
      "path": "app/services/",
      "purpose": "Business logic for todos. Orchestrates database access and enforces ownership rules.",
      "key_files": ["app/services/todo_service.py"],
      "public_api": [
        {"name": "TodoService", "kind": "class", "summary": "CRUD operations for todos, scoped to a user"}
      ]
    },
    {
      "id": "data",
      "name": "Data Layer",
      "path": "app/data/",
      "purpose": "SQLAlchemy models and session management.",
      "key_files": ["app/data/models.py", "app/data/session.py"],
      "public_api": [
        {"name": "User", "kind": "class", "summary": "User ORM model"},
        {"name": "Todo", "kind": "class", "summary": "Todo ORM model"},
        {"name": "get_db", "kind": "function", "summary": "FastAPI dependency yielding a DB session"}
      ]
    }
  ],
  "dependencies": [
    {"from": "api", "to": "auth", "kind": "calls", "note": "Routes use auth.get_current_user as a dependency"},
    {"from": "api", "to": "services", "kind": "calls"},
    {"from": "services", "to": "data", "kind": "uses_data_from"},
    {"from": "auth", "to": "data", "kind": "uses_data_from", "note": "Resolves users by ID"}
  ]
}
```

### `endpoints.json` (excerpt)

```json
{
  "endpoints": [
    {
      "id": "POST /auth/login",
      "method": "POST",
      "path": "/auth/login",
      "summary": "Exchange email+password for a JWT access token.",
      "handler": "app/routers/auth.py:18",
      "module_id": "api",
      "auth_required": false,
      "params": [
        {"name": "credentials", "in": "body", "type": "object", "required": true, "description": "{ email, password }"}
      ],
      "request_body_shape": "{ email: string, password: string }",
      "response_shape": "{ access_token: string, token_type: 'bearer' }",
      "status_codes": [
        {"code": 200, "description": "Authenticated; token returned"},
        {"code": 401, "description": "Invalid credentials"}
      ],
      "internal_calls": [
        {"function_id": "auth.verify_password", "purpose": "bcrypt-compares the submitted password"},
        {"function_id": "auth.create_access_token", "purpose": "signs the JWT"}
      ],
      "side_effects": []
    },
    {
      "id": "GET /todos",
      "method": "GET",
      "path": "/todos",
      "summary": "List the current user's todos.",
      "handler": "app/routers/todos.py:12",
      "module_id": "api",
      "auth_required": true,
      "params": [],
      "request_body_shape": "none",
      "response_shape": "[ { id: int, title: string, done: bool, created_at: ISO8601 } ]",
      "status_codes": [{"code": 200, "description": "OK"}],
      "internal_calls": [
        {"function_id": "services.TodoService.list_for_user", "purpose": "fetches todos scoped to the authenticated user"}
      ],
      "side_effects": []
    }
  ]
}
```

### `flows.json` (excerpt)

```json
{
  "flows": [
    {
      "id": "login",
      "name": "User Login",
      "summary": "Client exchanges credentials for a JWT.",
      "trigger": "POST /auth/login",
      "actors": ["Client", "API", "AuthModule", "Database"],
      "steps": [
        {"from": "Client", "to": "API", "action": "POST /auth/login { email, password }", "code_ref": "app/routers/auth.py:18"},
        {"from": "API", "to": "Database", "action": "SELECT user WHERE email = ?", "code_ref": "app/routers/auth.py:22"},
        {"from": "API", "to": "AuthModule", "action": "verify_password(submitted, stored_hash)", "code_ref": "app/auth/passwords.py:8"},
        {"from": "API", "to": "AuthModule", "action": "create_access_token(user.id)", "code_ref": "app/auth/jwt.py:14"},
        {"from": "API", "to": "Client", "action": "200 { access_token }"}
      ],
      "outcomes": [
        {"condition": "success", "description": "JWT returned, valid for 24h"},
        {"condition": "wrong password or unknown email", "description": "401 with generic error to avoid user enumeration"}
      ],
      "related_endpoints": ["POST /auth/login"],
      "related_modules": ["auth", "api", "data"]
    }
  ]
}
```

### `functions.json` (excerpt)

```json
{
  "functions": [
    {
      "id": "auth.create_access_token",
      "name": "create_access_token",
      "module_id": "auth",
      "signature": "create_access_token(user_id: int, expires_in: int = 86400) -> str",
      "file": "app/auth/jwt.py",
      "line": 14,
      "summary": "Builds a JWT payload with sub=user_id and exp, signs with HS256 using the configured secret.",
      "is_public": true,
      "complexity_hint": "simple"
    },
    {
      "id": "auth.get_current_user",
      "name": "get_current_user",
      "module_id": "auth",
      "signature": "get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User",
      "file": "app/auth/dependencies.py:8",
      "line": 8,
      "summary": "FastAPI dependency. Decodes the JWT, fetches the user from DB. Raises 401 on any failure.",
      "is_public": true,
      "complexity_hint": "moderate"
    }
  ],
  "calls": [
    {"from_id": "auth.get_current_user", "to_id": "auth.decode_jwt"}
  ]
}
```

Notice how the four files cross-reference each other through IDs and `[[type:id]]` markup. That's the substrate the renderer turns into a navigable site.

# Go Framework Hints

Load this when the scan detects Gin, Echo, Chi, Fiber, or net/http-based services.

## Entry points

Typical Go service layouts:
- `cmd/<service>/main.go` — service entry, used in projects following golang-standards/project-layout
- `main.go` at root — for simpler projects
- `cmd/server/main.go` plus shared packages in `internal/` or `pkg/`

The entry usually does: parse config → wire dependencies → register handlers → start server. Read it in full.

## Gin

**Routes:** `r := gin.Default()`, then `r.GET("/path", handler)` or via groups `v1 := r.Group("/v1"); v1.GET(...)`. Groups give you natural module boundaries.

**Middleware:** `r.Use(...)` for global; `group.Use(...)` for scoped. Auth middleware here gates entire groups.

**Handlers:** `func(c *gin.Context)` signature. Body parsing via `c.ShouldBindJSON(&dto)` where `dto` is a struct with `json:` and `binding:` tags. Use the struct as the request shape.

## Echo

**Routes:** `e := echo.New()`, then `e.POST("/path", handler, middleware...)`. The handler signature is `func(c echo.Context) error`. Groups: `g := e.Group("/api")`.

**Middleware and binding:** similar pattern to Gin. `c.Bind(&dto)` for body parsing.

## Chi / standard library

**Routes:** more explicit — `r.Get("/path", handler)` or `http.HandleFunc(...)`. The handler is `func(w http.ResponseWriter, r *http.Request)`.

**No magic binding:** body is parsed manually with `json.NewDecoder(r.Body).Decode(&dto)`. Read the handler's first ~20 lines to find the dto.

## Module identification in Go

Go's package structure is your module structure. Common layouts:

- `internal/<feature>/` — each is one module. Often contains `handler.go`, `service.go`, `repository.go`.
- `pkg/<lib>/` — shared libraries.
- `domain/<entity>/`, `usecase/<feature>/` — for clean-architecture projects.

Don't treat every file as a module. A `service.go` file inside `internal/auth/` is part of the `auth` module.

## Concurrency patterns

Go projects often have goroutines, channels, and worker pools. Flag these in module notes:

- **Background workers:** functions called as `go worker(...)` from `main.go` or service startup. Treat each long-running worker as a flow candidate.
- **Channels for cross-module communication:** if module A writes to a channel that module B reads, that's a `uses_data_from` dependency.

## Interfaces

In Go, interfaces are usually defined where they're consumed, not where they're implemented. When tracing calls, search for the interface name to find implementations. List both interface and implementations in the module's `public_api`.

# Node.js Framework Hints

Load this when the scan detects Express, Nest, Koa, Fastify, or other Node web frameworks.

## Express

**Entry point:** `const app = express()` typically in `app.js`, `server.js`, or `src/index.js`. Look for `app.use(...)` to find mounted routers and middleware.

**Routes:** `app.get('/path', handler)`, `router.post(...)`, etc. Routers are often defined in `routes/*.js` files and mounted with `app.use('/prefix', router)`.

**Middleware:** middleware order matters — read `app.use(...)` calls in order to understand the request pipeline. Auth middleware (e.g. `passport.authenticate(...)`, custom JWT verifiers) is critical for `auth_required` fields.

**Data shapes:** typically informal — read what the handler destructures from `req.body`. If using `express-validator` or similar, schemas may be explicit.

## NestJS

**Entry point:** `bootstrap()` in `main.ts`, which loads the root `AppModule`. Each `*.module.ts` declares a Nest module — these usually map 1:1 to modules in `architecture.json`.

**Routes:** `@Controller('path')` classes with `@Get()`, `@Post()`, etc. methods. The full path is the controller path + method path.

**Dependency injection:** look at constructor parameters in controllers and services. These give you the dependency graph cleanly — every injected service is a `calls` edge.

**Data shapes:** DTO classes with `class-validator` decorators. These are precise — use them for `request_body_shape`.

**Guards:** `@UseGuards(AuthGuard)` — these set `auth_required: true`.

## Koa, Fastify, Hapi

Similar in spirit to Express. The route registration mechanism differs but the analysis approach is the same: find route registration, identify middleware/decorators that gate access, follow handlers into services.

## TypeScript-specific

Type annotations on handlers, services, and DTOs are gold. Lift signatures from `.ts` files directly into `signature` fields. Interfaces declared in `types/` or `interfaces/` often define the system's domain — note them in the relevant module's `public_api` even if they're not classes.

## Common Node patterns

- **Async/await everywhere:** flag any `.then()` chains as legacy or notable.
- **Error handling middleware:** the function with `(err, req, res, next)` signature. Worth noting in the project summary.
- **Environment-driven config:** `process.env.*` usage in a `config.js` or via `dotenv`. Worth a short module entry.
- **Workers and queues:** look for `bull`, `bullmq`, `agenda`, or `worker_threads` usage. These are flows worth diagramming.

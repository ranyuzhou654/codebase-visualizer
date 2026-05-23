# Node.js 框架提示

扫描检测到 Express、Nest、Koa、Fastify 或其他 Node Web 框架时加载。

## Express

**入口点：** `const app = express()` 通常在 `app.js`、`server.js` 或 `src/index.js`。找 `app.use(...)`，它会暴露 mounted routers 和 middleware。

**路由：** `app.get('/path', handler)`、`router.post(...)` 等。Routers 常在 `routes/*.js`，并通过 `app.use('/prefix', router)` 挂载。

**中间件：** 顺序很重要。按顺序读 `app.use(...)`，理解 request pipeline。认证中间件（如 `passport.authenticate(...)`、自定义 JWT verifier）对 `auth_required` 很关键。

**数据形态：** 通常非形式化；读 handler 如何从 `req.body` 解构。如果用了 `express-validator` 等，schema 可能更明确。

## NestJS

**入口点：** `main.ts` 中的 `bootstrap()`，加载 root `AppModule`。每个 `*.module.ts` 声明 Nest module，通常和 `architecture.json` 模块一一对应。

**路由：** `@Controller('path')` 类和 `@Get()`、`@Post()` 等方法。完整路径是 controller path + method path。

**依赖注入：** 看 controller 和 service 的构造函数参数。这能干净地给出依赖图；每个注入 service 都是一条 `calls` 边。

**数据形态：** 带 `class-validator` decorator 的 DTO 类。用它们填写 `request_body_shape`。

**Guard：** `@UseGuards(AuthGuard)` 表示 `auth_required: true`。

## Koa、Fastify、Hapi

思路类似 Express。路由注册机制不同，但分析方法一样：找到 route registration，识别控制访问的 middleware/decorator，追 handler 到 service。

## TypeScript 特定信号

handler、service、DTO 上的类型标注很有价值。直接把 `.ts` 文件签名提到 `signature` 字段。`types/` 或 `interfaces/` 中的接口常定义领域模型，即使不是 class，也应在相关模块的 `public_api` 中说明。

## 常见 Node 模式

- **大量 async/await：** 若出现 `.then()` 链，可能是旧风格或值得提示。
- **错误处理中间件：** 带 `(err, req, res, next)` 签名的函数。项目摘要中值得说明。
- **环境驱动配置：** `config.js` 或 `dotenv` 中的 `process.env.*`。可作为配置模块。
- **Worker 和队列：** 找 `bull`、`bullmq`、`agenda` 或 `worker_threads`。这些常是值得画图的流程。

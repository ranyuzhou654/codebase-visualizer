# 抽取 Schema

这是第 2 阶段（理解代码）和第 3 阶段（渲染站点）之间的契约。下面四份 JSON 文件都有固定形状。如果 renderer 拒绝你的 JSON，修 JSON 以符合 schema，不要修改 renderer 或模板。

## 目录

1. [通用原则](#通用原则)
2. [ID 和交叉引用](#id-和交叉引用)
3. [`architecture.json`](#architecturejson)
4. [`endpoints.json`](#endpointsjson)
5. [`flows.json`](#flowsjson)
6. [`functions.json`](#functionsjson)
7. [示例：小型 FastAPI 仓库](#示例小型-fastapi-仓库)

---

## 通用原则

**File:line 引用。** 任何代码位置字段都使用 `path/relative/to/repo/root.py:42` 或范围 `path/...:42-87`。renderer 会把它们显示为源码位置。

**说明字段使用中文。** `purpose`、`summary`、`description`、`note` 等 prose 字段默认写中文。代码标识符、路径、HTTP 方法、库名和 schema 字段名保持原样。

**Markdown 可用。** prose 字段支持行内 Markdown。可以用反引号包代码、链接和粗体；不要使用标题。

**在文字中链接其他实体。** 用双中括号语法：`[[module:auth]]`、`[[endpoint:POST /login]]`、`[[function:auth.verify_token]]`、`[[flow:user-signup]]`。renderer 会改写为链接。**使用 ID，不要使用显示名。**

**可以为空，不可缺失。** 如果某个列表没有项目，写 `[]`。不要省略 key。renderer 会按 schema 校验，缺必需字段会报错。

**诚实表达不确定性。** 如果无法确定返回类型，写 `"response_shape": "unknown"`。如果函数目的不清楚，写 `"summary": "从代码无法确定用途；看起来在处理 X，但 Y 没有文档说明。"`。这比编造更好。

---

## ID 和交叉引用

每个 module、endpoint、flow、function 都有 `id`。ID 用于生成链接。规则：

- **module id**：小写、短横线，从逻辑模块名生成。例：`auth`、`user-service`、`payment-providers`。不要用路径。
- **endpoint id**：精确写作 `METHOD /path`。例：`POST /api/users/{id}`。路径参数保留花括号。
- **flow id**：小写、短横线、描述性。例：`user-signup`、`order-checkout`、`password-reset`。
- **function id**：`<module_id>.<function_name>`，类方法可写 `<module_id>.<ClassName>.<method>`。例：`auth.verify_token`、`user-service.UserRepository.find_by_email`。

同一类型内 ID 必须唯一。重复 ID 会导致校验失败。

---

## `architecture.json`

驱动**总览页**（架构图 + 模块列表）和**模块页**。

### 形状

```json
{
  "project": {
    "name": "string — 仓库显示名",
    "summary": "string — 1-3 句中文说明。项目做什么？",
    "tech_stack": ["string", "..."],
    "entry_points": [
      {"file": "path:line", "description": "string"}
    ]
  },
  "modules": [
    {
      "id": "module-id",
      "name": "显示名",
      "path": "src/auth/",
      "purpose": "string — 1-3 句中文说明。这个模块负责什么？",
      "key_files": ["src/auth/jwt.py", "src/auth/middleware.py"],
      "public_api": [
        {"name": "verify_token", "kind": "function", "summary": "string"},
        {"name": "AuthMiddleware", "kind": "class", "summary": "string"}
      ],
      "notes": "string — 可选。需要提醒的 caveat、gotcha 或设计选择。"
    }
  ],
  "dependencies": [
    {
      "from": "module-id",
      "to": "module-id",
      "kind": "imports",
      "note": "string — 可选。为什么存在这个依赖？"
    }
  ]
}
```

### 注意

- `kind` 会影响 Mermaid 边样式。可用值：`imports`、`calls`、`inherits`、`uses_data_from`。
- `public_api[].kind` 可用：`function`、`class`、`constant`、`type`。renderer 用它显示类型标签。
- 不要给非逻辑模块建模块。只有三个工具函数的文件不是模块。应把相关文件归成逻辑模块。
- 多数项目目标是 **5–25 个模块**。少于 5 个通常过粗；多于 25 个通常噪声太多，除非项目确实很大。

---

## `endpoints.json`

驱动 **API 索引页**和每个 **API 详情页**。

### 形状

```json
{
  "endpoints": [
    {
      "id": "POST /api/users",
      "method": "POST",
      "path": "/api/users",
      "summary": "string — 中文一句话。这个端点用于什么？",
      "description": "string — 可选，较长中文说明，可用 Markdown。",
      "handler": "src/routes/users.py:42",
      "module_id": "user-service",
      "auth_required": true,
      "params": [
        {
          "name": "id",
          "in": "path",
          "type": "string | integer | object | ...",
          "required": true,
          "description": "string"
        }
      ],
      "request_body_shape": "string — JSON-ish 请求体描述，或 'none'",
      "response_shape": "string — JSON-ish 成功响应描述，或 'unknown'",
      "status_codes": [
        {"code": 200, "description": "成功"},
        {"code": 404, "description": "用户不存在"}
      ],
      "internal_calls": [
        {"function_id": "user-service.UserService.create", "purpose": "创建用户记录"},
        {"function_id": "auth.hash_password", "purpose": "哈希传入密码"}
      ],
      "side_effects": ["通过 SMTP 发送欢迎邮件", "写入审计日志"],
      "notes": "string — 可选"
    }
  ]
}
```

### 注意

- **按路由注册顺序列 endpoint**，不要按字母排序。注册顺序通常反映开发者意图。
- `request_body_shape` 和 `response_shape` 可以是非正式的 JSON-ish 字符串。例：`"{ id: string, email: string, created_at: ISO8601 }"`。不要把自己变成 JSON Schema 生成器。
- `internal_calls` 是理解行为最有价值的字段。这里值得花精力。每个 endpoint 即使只有 2–3 个调用，也能给读者线索。
- `side_effects` 写响应中看不到的行为：邮件、队列消息、审计日志、缓存失效。理解系统时这些常比响应形态更重要。

---

## `flows.json`

驱动带 Mermaid 时序图的**流程页**。

### 形状

```json
{
  "flows": [
    {
      "id": "user-signup",
      "name": "用户注册",
      "summary": "string — 1-2 句中文。这个流程完成什么？",
      "trigger": "POST /api/users",
      "actors": ["Client", "API", "AuthService", "UserRepository", "EmailService"],
      "steps": [
        {
          "from": "Client",
          "to": "API",
          "action": "POST /api/users { email, password }",
          "note": "string — 可选",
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
        {"condition": "成功", "description": "返回 201 和用户对象；欢迎邮件入队"},
        {"condition": "邮箱重复", "description": "返回 409 conflict"}
      ],
      "related_endpoints": ["POST /api/users"],
      "related_modules": ["auth", "user-service", "email"]
    }
  ]
}
```

### 注意

- **`actors` 必须列出 `steps` 中出现的每个 actor**，顺序按首次出现。renderer 用它布局泳道。
- **steps 的 `from` 和 `to` 必须来自 `actors` 列表。** 拼写错误会让图变错。
- 典型项目选 **3–8 个流程**。每个流程应是 stakeholder 关心的事（用户注册、订单履约、订阅续费等）。不要给每个 endpoint 都建 flow。
- 对纯 CRUD 项目，如果没有有趣流程，可以有 2–3 个“主实体创建/读取/更新”流程。项目摘要里诚实说明。

---

## `functions.json`

驱动带交互调用图的**函数索引**。

### 形状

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
      "summary": "string — 1-3 句中文",
      "is_public": true,
      "complexity_hint": "moderate"
    }
  ],
  "calls": [
    {
      "from_id": "auth.verify_token",
      "to_id": "auth.decode_jwt",
      "note": "string — 可选"
    }
  ]
}
```

### 注意

- **纳入门槛。** 中大型仓库中，函数至少满足以下之一才纳入：是模块 `public_api` 的一部分；被模块外调用；包含真实业务逻辑（不是 glue 或 trivial getter）；长于约 30 行。函数索引应有信息量，而不是穷举。
- `complexity_hint` 是粗略定性判断，不是圈复杂度。`trivial` 表示一行或近似一行；`simple` 表示短直线逻辑；`moderate` 表示典型业务函数；`complex` 表示值得额外关注。
- `calls` 只需要列**两个端点都存在于 `functions` 中**的边。对外部库或被省略 helper 的调用不要进图。
- 调用图会隐藏没有边且不够重要的节点。函数仍会出现在索引里，这没问题。

---

## 示例：小型 FastAPI 仓库

一个有 todos 和 JWT auth 的小型 FastAPI 项目，四份文件可这样写：

### `architecture.json`

```json
{
  "project": {
    "name": "Tiny Todo API",
    "summary": "一个小型 FastAPI 服务，提供带 JWT 认证的待办事项 CRUD。",
    "tech_stack": ["Python 3.11", "FastAPI", "SQLAlchemy", "PostgreSQL", "PyJWT"],
    "entry_points": [
      {"file": "app/main.py:1", "description": "创建 FastAPI app 并注册 routers"}
    ]
  },
  "modules": [
    {
      "id": "api",
      "name": "API 路由",
      "path": "app/routers/",
      "purpose": "定义所有 HTTP 路由。Routers 很薄，主要委托给 services。",
      "key_files": ["app/routers/todos.py", "app/routers/auth.py"],
      "public_api": [
        {"name": "todos_router", "kind": "constant", "summary": "处理 /todos endpoints 的 FastAPI router"},
        {"name": "auth_router", "kind": "constant", "summary": "处理 /auth endpoints 的 FastAPI router"}
      ]
    },
    {
      "id": "auth",
      "name": "认证",
      "path": "app/auth/",
      "purpose": "负责 JWT 签发和校验，提供受保护路由使用的 [[function:auth.get_current_user]] 依赖。",
      "key_files": ["app/auth/jwt.py", "app/auth/passwords.py", "app/auth/dependencies.py"],
      "public_api": [
        {"name": "get_current_user", "kind": "function", "summary": "从 Authorization header 解析当前用户的 FastAPI dependency"},
        {"name": "create_access_token", "kind": "function", "summary": "为用户签发 JWT"},
        {"name": "verify_password", "kind": "function", "summary": "bcrypt 密码校验"}
      ]
    }
  ],
  "dependencies": [
    {"from": "api", "to": "auth", "kind": "calls", "note": "受保护路由使用 auth.get_current_user"},
    {"from": "api", "to": "services", "kind": "calls"},
    {"from": "services", "to": "data", "kind": "uses_data_from"}
  ]
}
```

### `endpoints.json` 摘要

```json
{
  "endpoints": [
    {
      "id": "POST /auth/login",
      "method": "POST",
      "path": "/auth/login",
      "summary": "用邮箱和密码换取 JWT access token。",
      "handler": "app/routers/auth.py:18",
      "module_id": "api",
      "auth_required": false,
      "params": [
        {"name": "credentials", "in": "body", "type": "object", "required": true, "description": "{ email, password }"}
      ],
      "request_body_shape": "{ email: string, password: string }",
      "response_shape": "{ access_token: string, token_type: 'bearer' }",
      "status_codes": [
        {"code": 200, "description": "认证成功，返回 token"},
        {"code": 401, "description": "凭据错误"}
      ],
      "internal_calls": [
        {"function_id": "auth.verify_password", "purpose": "bcrypt 比较提交密码"},
        {"function_id": "auth.create_access_token", "purpose": "签发 JWT"}
      ],
      "side_effects": []
    }
  ]
}
```

### `flows.json` 摘要

```json
{
  "flows": [
    {
      "id": "login",
      "name": "用户登录",
      "summary": "客户端用凭据换取 JWT。",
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
        {"condition": "成功", "description": "返回 JWT"},
        {"condition": "密码错误或邮箱不存在", "description": "返回 401，避免用户枚举"}
      ],
      "related_endpoints": ["POST /auth/login"],
      "related_modules": ["auth", "api", "data"]
    }
  ]
}
```

### `functions.json` 摘要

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
      "summary": "构造包含 sub=user_id 和 exp 的 JWT payload，并用配置 secret 以 HS256 签名。",
      "is_public": true,
      "complexity_hint": "simple"
    }
  ],
  "calls": []
}
```

四份文件通过 ID 和 `[[type:id]]` 标记互相引用。renderer 会把这个底层结构变成可导航站点。

---
name: codebase-visualizer-zh
description: 为后端代码仓库生成中文交互式多页面 HTML 文档站点，帮助新人快速理解架构、模块、API 端点、数据流和核心业务逻辑。当用户想“理解/阅读/梳理/可视化/生成文档/快速上手”一个陌生后端项目时使用此 skill；即使用户没有明确说“可视化”，只要目标是读懂后端仓库也应触发。适用于 Flask、FastAPI、Django、Express、Nest、Spring、Gin 等项目；非典型后端、CLI、库项目也可降级生成模块、流程和函数索引。
---

# 代码库可视化器（中文）

把一个后端代码仓库转换成中文交互式多页面 HTML 文档站点。最终交付物是站点本身：新人打开 `index.html` 后，应能在 30 分钟内回答“这个项目做什么、有哪些模块、暴露什么 API、核心业务流程如何运转、想找 X 应该看哪里”。

## 这个 skill 产出什么

在 `<output-root>/<repo-name>-docs/` 下生成一个静态站点。宿主环境若有首选输出目录，就使用该目录，例如托管运行时里的 `/mnt/user-data/outputs/`。

- **总览**（`index.html`）—— 高层架构图、模块列表、技术栈、入口点
- **模块**（`modules/<name>.html`）—— 每个重要模块一页：用途、导出函数、依赖、被谁依赖
- **API**（`apis/index.html` + `apis/<endpoint>.html`）—— 每个 HTTP 端点的方法、路径、参数、响应形态、内部调用链
- **流程**（`flows/<name>.html`）—— 核心业务流程的时序图，例如注册、下单、检索、训练任务等
- **函数**（`functions/index.html`）—— 重要函数的可搜索索引和交互式调用图
- **搜索**—— 全站客户端搜索（Lunr.js）

所有页面共享侧边栏、面包屑和交叉链接。点击函数名应跳转到函数详情页；点击架构图里的模块应跳转到对应模块页。

## 工作流：四个阶段

整个任务按 **扫描 → 理解 → 渲染 → 交付** 组织。第 1 和第 3 阶段由脚本确定性执行；第 2 阶段由分析 agent 做真正的认知工作：阅读代码并产出结构化 JSON；第 4 阶段只负责呈现文件。

把四个阶段的输出当作契约。只要第 2 阶段的 JSON 符合 schema，renderer 就能生成可用站点。因此，把 agent 的精力放在**真正理解代码**和**忠实填写 JSON**上，不要手写 HTML。

为中间文件准备一个可写工作目录。把 `<repo-name>` 替换为目标仓库目录名。

```bash
WORKDIR="${TMPDIR:-/tmp}/codebase-visualizer-<repo-name>"
mkdir -p "$WORKDIR/extraction"
```

### 阶段 1：扫描仓库

先运行扫描脚本。它会在深入阅读前给出仓库地图。

```bash
python /path/to/codebase-visualizer-zh/scripts/scan_repo.py <repo-path> --out "$WORKDIR/repo-scan.json"
```

这会生成 `repo-scan.json`，包含：

- 文件树（遵守 `.gitignore`，跳过 `node_modules`、`venv`、`vendor`、`dist`、`build` 等）
- 语言分布和总 LOC
- 检测到的框架：FastAPI、Flask、Django、Express、Nest、Spring、Gin 等
- 候选入口文件：`main.py`、`app.py`、`server.js`、`cmd/server/main.go` 等
- 依赖清单：`requirements.txt`、`package.json`、`pom.xml`、`go.mod`
- 按类型统计的文件数量，用于判断项目规模

做任何深入分析前先读这个文件。它告诉你：（a）项目规模，（b）应该加载哪些语言提示，（c）从哪里开始读。

### 阶段 2：理解代码，产出四份 JSON

这是 skill 的核心。阅读扫描结果，根据仓库规模选择策略（见下方“规模自适应策略”），然后在 `$WORKDIR/extraction/` 里产出四份 JSON：

| 文件 | 驱动页面 | Schema |
|---|---|---|
| `architecture.json` | 总览页、模块列表、依赖图 | 见 `references/extraction-schema.md` |
| `endpoints.json` | API 页面 | 同上 |
| `flows.json` | 业务流程时序图 | 同上 |
| `functions.json` | 函数索引和调用图 | 同上 |

**抽取前**，根据 `scan_repo.py` 检测结果，从 `references/language-hints/` 加载相关语言提示文件。提示文件会告诉你在对应框架里应去哪里找路由、控制器、服务、模型等，避免盲读整个仓库。

完整 schema 和示例在 `references/extraction-schema.md`。开始第 2 阶段前必须阅读。

### 阶段 3：渲染站点

四份 JSON 写好后运行：

```bash
python /path/to/codebase-visualizer-zh/scripts/build_site.py \
  --extraction-dir "$WORKDIR/extraction" \
  --scan "$WORKDIR/repo-scan.json" \
  --out <output-root>/<repo-name>-docs
```

脚本会读取 JSON、套用 Jinja2 模板、生成所有 HTML 页面、复制静态资源（CSS/JS），并构建 Lunr 搜索索引。它是**确定性且自包含**的，不要手写 HTML。

**依赖：** `build_site.py` 需要 `jinja2`。若未安装：

```bash
pip install jinja2 --break-system-packages
```

如果脚本报告 schema 校验错误，修 JSON 后重跑。不要修改生成的 HTML 来掩盖坏输入。加 `--strict` 可让任何校验错误直接失败。

### 阶段 4：交付

用宿主环境的文件交付机制分享或链接 `<repo-name>-docs/index.html` 作为主文件，并用很短的说明告诉用户每类页面能看到什么。不要长篇收尾。

## 规模自适应策略

根据扫描结果里的文件数量和总 LOC 选策略。要诚实判断规模：如果试图读完一个 500 文件仓库，要么耗尽上下文，要么失去重点。

**小型（<50 个源码文件，<5k LOC）**：全部阅读。把所有重要函数放入 `functions.json`。调用图可以展示模块内边。

**中型（50–500 个源码文件，5k–50k LOC）**：按模块阅读。根据目录结构和框架约定识别模块（例如 FastAPI 的 `routers/*.py` 往往是模块；Spring 的主包下每个子包可能是模块）。每个模块要彻底阅读公共表面（导出、路由处理器、服务类）；内部 helper 只抽样。调用图只展示**跨模块边**，模块内调用折叠到模块节点里。

**大型（500+ 个源码文件或 50k+ LOC）**：严格取舍。用扫描结果里的依赖分析找**核心模块**：被大量导入、靠近入口、定义路由处理器。深入分析这些模块（通常 10–20 个）。其他模块只写一段摘要卡片，不做函数级细节。先告诉用户你会这样做以及原因，方便他们之后要求特定模块深挖。

任何规模下，`scan_repo.py` 都会给出 `suggested_strategy` 字段。把它当起点；如果有理由可以覆盖。

## 每份 JSON 大致写什么

这是执行摘要。**抽取前一定要读 `references/extraction-schema.md` 的完整 schema**，那里有字段定义和示例。

- **architecture.json** —— `modules[]`（每个含 `id`、`name`、`path`、`purpose`、`key_files[]`、`public_api[]`）和 `dependencies[]`（有向边 `{from, to, kind}`，`kind` 是 `imports` / `calls` / `inherits` / `uses_data_from`）。它驱动 Mermaid 架构图和模块索引。

- **endpoints.json** —— `endpoints[]`，包含 `method`、`path`、`handler`（file:line）、`summary`、`params[]`（path/query/body/header）、`response_shape`、`auth_required`、`internal_calls[]`。每条路由一项，顺序按路由注册顺序。

- **flows.json** —— `flows[]`，每个 flow 有 `name`、`trigger`（如 `POST /api/orders`）、`steps[]`（每步 `{actor, action, target, note}`，用于时序图）和 `code_refs[]`。选择 3–8 个代表项目核心价值的流程。**不要编造流程**；如果项目只是简单 CRUD，“创建/更新/删除某对象”可能就是实际流程。

- **functions.json** —— `functions[]`（每个含 `id`、`name`、`module_id`、`signature`、`file`、`line`、`summary`、`is_public`、`complexity_hint`）和 `calls[]`（有向边 `{from_id, to_id}`）。中大型仓库只纳入达到重要性门槛的函数：公开、跨模块调用、包含业务逻辑、或超过约 30 行。

## 质量标准：什么样的站点才真正有用

诱惑是把语法上能抽取的一切都塞进 JSON。要抵抗这个冲动：噪声站点比聚焦站点更糟。目标是：

- **模块描述要面向目的。** “通过 JWT 处理用户认证，包括登录、刷新和密码重置” 比 “包含 AuthService 类和 8 个方法” 有用。
- **函数摘要要诚实。** 如果从代码看不出函数意图，就直接说明不确定，不要复述函数名。
- **流程要真实，不要合成复杂度。** 流程应回答“X 如何端到端发生”，其中 X 是用户或运维真正关心的事。
- **到处都有交叉引用。** 摘要里提到函数、模块或端点时，用 JSON 里的 ID，让 renderer 能生成链接。schema 文档展示了写法。
- **默认产出中文内容。** 除代码标识符、路径、HTTP 方法、schema 字段名和库名外，模块用途、端点摘要、流程说明、函数摘要和交付说明都用中文。

## 扫描结果有意外时

- **没有检测到框架，但明显是后端** —— 读 `references/language-hints/generic.md`，从入口点开始顺导入。
- **一个仓库里有多个服务（monorepo）** —— 每个服务在 `outputs/<repo-name>-docs/<service>/` 下生成一套站点，再生成顶层索引链接它们。如果服务数超过约 3 个，先问用户。
- **它其实不是后端**（前端应用、CLI 工具、库）—— skill 仍可降级工作：`endpoints.json` 为空，其他照填，并告诉用户 “API” 区会为空或改成 “CLI 命令 / 导出 API”。

## 交付后

简短提示用户可以继续要求“深入 auth 模块”或“补一个 X 流程”；这些通常只需要更新 JSON 并重新渲染，不必重扫。

## 参考文件：何时加载

- `references/extraction-schema.md` —— **阶段 2 前必须加载。** 完整 JSON schema 和示例。
- `references/analysis-strategy.md` —— 扫描显示中型/大型，或仓库结构异常时加载。
- `references/visualization-patterns.md` —— 想理解每种可视化为什么这样设计时加载；单纯产出 JSON 时不是必须。
- `references/language-hints/<lang>.md` —— 加载扫描结果匹配的语言/框架提示。这些文件短而具体。

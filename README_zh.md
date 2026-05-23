# Codebase Visualizer

[English](README.md) | [简体中文](README_zh.md)

Codebase Visualizer 是一个 Codex skill，可以把后端代码仓库转换成一个交互式多页面 HTML 文档站点。它的目标是帮助新成员快速回答：

- 这个项目是做什么的？
- 主要模块有哪些？
- 暴露了哪些 API 或入口点？
- 核心流程是如何端到端运转的？
- 如果要找某个函数、模块或端点，应该从哪里开始？

这个 skill 不绑定某一个 LLM 提供商。它由通用 agent 工作流、确定性的 Python 脚本和 HTML 模板组成。

## 生成内容

针对一个目标仓库，skill 会生成类似 `<repo-name>-docs/` 的静态文档站点：

```text
<repo-name>-docs/
├── index.html
├── modules/
├── apis/
├── flows/
├── functions/
├── static/
└── search-index.json
```

生成站点包含：

- **总览页**：架构图、技术栈、入口点和模块卡片。
- **模块页**：模块用途、关键文件、公开 API、依赖和被依赖关系。
- **API 页**：HTTP 方法、路径、参数、响应形态、handler、内部调用、状态码和副作用。
- **流程页**：用 Mermaid 时序图展示关键业务流程或系统流程。
- **函数页**：重要函数的可搜索索引和调用图。
- **全站搜索**：在模块、API、流程和函数之间进行客户端搜索。
- **交叉链接**：JSON 中的 `[[module:auth]]` 这类引用会在渲染后变成站内链接。

## 语言模式

本仓库包含两种语言模式：

- 仓库根目录的 `codebase-visualizer`：默认英文工作流。
- `codebase-visualizer-zh/`：内置中文变体。

安装时只需要安装仓库根目录这个 skill。`codebase-visualizer-zh/` 不是独立安装的 skill，而是由根目录 `SKILL.md` 进行路由。

使用中文提示词即可触发中文模式，例如：

```text
中文可视化这个代码库
生成中文代码文档
帮我梳理这个项目，并输出中文 HTML 文档站点
```

使用中文模式时，生成站点中的标签和说明文字会使用中文；代码标识符、路径、HTTP 方法、schema 字段名和库名保持原样。

## 支持的仓库类型

扫描器面向后端项目设计，可以识别以下常见技术栈信号：

- Python：FastAPI、Flask、Django、Starlette、aiohttp、Sanic
- Node.js：Express、NestJS、Koa、Fastify、Hapi
- Go：Gin、Echo、Chi、Fiber
- Java/Kotlin/Scala：Spring Boot、Spring MVC、Jakarta EE
- Ruby：Rails、Sinatra
- Rust：Actix、Axum、Rocket
- PHP：Laravel、Symfony
- .NET：ASP.NET Core

对于 CLI 工具、库项目或非标准后端，它也可以降级工作：生成模块、流程和函数文档，API 区域为空或按项目形态调整。

## 工作原理

skill 使用四阶段工作流：

1. **扫描**：`scripts/scan_repo.py` 遍历目标仓库，遵守 `.gitignore`，跳过常见生成目录和 vendor 目录，检测框架，寻找入口候选文件，并写出 `repo-scan.json`。
2. **理解**：agent 读取扫描结果，结合语言和框架提示阅读代码，并写出四份结构化 JSON。
3. **渲染**：`scripts/build_site.py` 校验这些 JSON 文件，并用 Jinja2 模板渲染静态 HTML 站点。
4. **交付**：agent 给出生成后的 `index.html` 路径，并简要说明用户可以查看哪些页面。

分析阶段和渲染器之间的核心契约是：

```text
extraction/
├── architecture.json
├── endpoints.json
├── flows.json
└── functions.json
```

Schema 文档位于：

- `references/extraction-schema.md`
- `codebase-visualizer-zh/references/extraction-schema.md`

## 安装方法

### 前置要求

你需要：

- Codex 或兼容 skill 的 agent 运行时。
- Git。
- Python 3.9 或更新版本。
- `pip`。
- 用于渲染 HTML 的 `jinja2`。

安装 Python 依赖：

```bash
python -m pip install jinja2
```

如果你的 Python 环境由系统外部管理，可能需要：

```bash
python -m pip install jinja2 --break-system-packages
```

### 方式一：直接从 GitHub 安装

把这个仓库 clone 到 Codex skills 目录。

这个仓库托管在 `ranyuzhou654` 账号下。

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME/skills"

git clone https://github.com/ranyuzhou654/codebase-visualizer.git \
  "$CODEX_HOME/skills/codebase-visualizer"
```

然后重启 Codex，或开启一个新的 Codex 会话，让 skill 列表重新加载。

### 方式二：从本地已有仓库安装

如果你已经把仓库 clone 到其他位置，可以用软链接安装：

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME/skills"

ln -s /absolute/path/to/codebase-visualizer \
  "$CODEX_HOME/skills/codebase-visualizer"
```

开发 skill 时推荐这种方式，因为仓库里的修改会立刻反映到安装路径。

### 方式三：通过 Codex skill installer 安装

如果你的 Codex 环境支持从 GitHub 仓库安装 skill，可以直接要求 Codex 安装：

```text
Install the skill from ranyuzhou654/codebase-visualizer
```

安装后确认目录中包含：

```text
SKILL.md
scripts/
references/
assets/
codebase-visualizer-zh/
```

不要把 `codebase-visualizer-zh/` 单独安装成一个 skill，除非你已经有意改变了打包布局。

## 验证安装

检查 skill 入口文件是否存在：

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
test -f "$CODEX_HOME/skills/codebase-visualizer/SKILL.md" && echo "skill installed"
```

检查渲染依赖：

```bash
python - <<'PY'
import jinja2
print("jinja2", jinja2.__version__)
PY
```

对任意本地仓库运行扫描烟测：

```bash
python "$CODEX_HOME/skills/codebase-visualizer/scripts/scan_repo.py" \
  /path/to/target/repo \
  --out /tmp/repo-scan.json
```

中文模式烟测：

```bash
python "$CODEX_HOME/skills/codebase-visualizer/codebase-visualizer-zh/scripts/scan_repo.py" \
  /path/to/target/repo \
  --out /tmp/repo-scan-zh.json
```

中文扫描器应输出中文状态信息。

## 使用方法

安装后，直接让 Codex 阅读目标仓库并生成文档站点即可。

英文示例：

```text
Use codebase-visualizer to document this backend repo.
Help me understand /path/to/repo and generate an interactive HTML docs site.
Visualize this codebase so a new engineer can onboard quickly.
```

中文示例：

```text
中文可视化这个代码库。
请读懂 /path/to/repo，并生成中文 HTML 文档站点。
帮我梳理这个项目的架构、API、流程和关键函数，输出中文站点。
```

agent 通常会执行：

1. 运行 `scan_repo.py`。
2. 阅读相关源码和参考提示文件。
3. 产出四份 extraction JSON。
4. 运行 `build_site.py`。
5. 返回 `index.html` 的路径。

## 手动运行流程

脚本也可以手动运行，但“理解代码并填写四份 JSON”这一步仍然需要 agent 或人工完成。

```bash
SKILL_DIR="$HOME/.codex/skills/codebase-visualizer"
TARGET_REPO="/path/to/target/repo"
WORKDIR="${TMPDIR:-/tmp}/codebase-visualizer-$(basename "$TARGET_REPO")"

mkdir -p "$WORKDIR/extraction"

python "$SKILL_DIR/scripts/scan_repo.py" \
  "$TARGET_REPO" \
  --out "$WORKDIR/repo-scan.json"
```

根据 `references/extraction-schema.md` 创建以下文件：

```text
$WORKDIR/extraction/architecture.json
$WORKDIR/extraction/endpoints.json
$WORKDIR/extraction/flows.json
$WORKDIR/extraction/functions.json
```

然后渲染：

```bash
python "$SKILL_DIR/scripts/build_site.py" \
  --strict \
  --extraction-dir "$WORKDIR/extraction" \
  --scan "$WORKDIR/repo-scan.json" \
  --out "$WORKDIR/$(basename "$TARGET_REPO")-docs"
```

打开站点：

```bash
open "$WORKDIR/$(basename "$TARGET_REPO")-docs/index.html"
```

如果浏览器从 `file://` 打开时搜索功能不可用，可以用本地 HTTP 服务打开输出目录：

```bash
cd "$WORKDIR/$(basename "$TARGET_REPO")-docs"
python -m http.server 8080
```

然后访问：

```text
http://localhost:8080
```

## 仓库结构

```text
codebase-visualizer/
├── SKILL.md
├── scripts/
│   ├── scan_repo.py
│   └── build_site.py
├── references/
│   ├── extraction-schema.md
│   ├── analysis-strategy.md
│   ├── visualization-patterns.md
│   └── language-hints/
├── assets/
│   ├── templates/
│   └── static/
└── codebase-visualizer-zh/
    ├── SKILL.md
    ├── scripts/
    ├── references/
    └── assets/
```

### 关键文件

- `SKILL.md`：根 skill 入口和英文工作流。
- `codebase-visualizer-zh/SKILL.md`：中文工作流指南。
- `scripts/scan_repo.py`：确定性的仓库扫描器。
- `scripts/build_site.py`：确定性的静态站点渲染器。
- `references/extraction-schema.md`：渲染器消费的 JSON 契约。
- `references/language-hints/`：按语言和框架组织的阅读提示。
- `assets/templates/`：Jinja2 HTML 模板。
- `assets/static/`：生成站点使用的 CSS 和 JavaScript。

## 输出站点依赖

生成站点是静态 HTML/CSS/JS。默认会从公共 CDN 加载以下浏览器端库：

- Mermaid：用于架构图和时序图。
- Lunr：用于客户端搜索。
- Google Fonts：用于字体。

如果你需要完全离线的站点，可以把这些资源放进 `assets/static/`，并更新模板引用。

## 常见问题

### Codex 没有触发这个 skill

确认安装目录名是：

```text
$CODEX_HOME/skills/codebase-visualizer
```

根目录必须包含 `SKILL.md`。安装或更新 skill 后，开启新的 Codex 会话。

也可以显式指定：

```text
Use the codebase-visualizer skill to document this repository.
```

如果要中文输出：

```text
使用 codebase-visualizer，中文可视化这个代码库。
```

### 中文模式没有触发

确认根目录 `SKILL.md` 包含中文触发短语和 `Language variants` 部分。同时确认这个目录存在：

```text
codebase-visualizer-zh/
```

中文变体通过根 skill 路由。只安装 `codebase-visualizer-zh/` 可能导致发现行为不稳定。

### 报错 `jinja2 is required`

安装 Jinja2：

```bash
python -m pip install jinja2
```

必要时使用：

```bash
python -m pip install jinja2 --break-system-packages
```

### 渲染器报告校验错误

测试时建议使用 `--strict`。应修复 JSON 文件，而不是直接修改生成后的 HTML。

常见原因：

- 模块依赖引用了不存在的 module id。
- 函数引用的 `module_id` 不在 `architecture.json` 中。
- flow step 使用的 actor 没有列在 `actors` 中。
- 缺少 `id`、`name`、`summary` 或 `purpose` 等必需字段。

### API 页面为空

如果目标项目是库、CLI 工具、离线任务，或没有 HTTP 路由，这是正常情况。skill 仍然可以生成有用的架构页、流程页和函数页。

### 图表或搜索不可用

检查浏览器是否能访问 Mermaid 和 Lunr 的 CDN 脚本。也可以尝试用本地 HTTP 服务打开生成目录：

```bash
python -m http.server 8080
```

## 开发

这个 skill 包的所有改动都建议用 git 管理。

推荐本地检查：

```bash
python -m py_compile scripts/scan_repo.py scripts/build_site.py
python -m py_compile \
  codebase-visualizer-zh/scripts/scan_repo.py \
  codebase-visualizer-zh/scripts/build_site.py
```

扫描器烟测：

```bash
python scripts/scan_repo.py /path/to/repo --out /tmp/repo-scan.json
python codebase-visualizer-zh/scripts/scan_repo.py /path/to/repo --out /tmp/repo-scan-zh.json
```

渲染器烟测：

```bash
python scripts/build_site.py \
  --strict \
  --extraction-dir /path/to/extraction \
  --scan /tmp/repo-scan.json \
  --out /tmp/codebase-visualizer-docs
```

## 安全说明

- 生成文档可能暴露内部架构、端点行为、文件路径或业务逻辑。不要公开发布私有仓库生成的站点，除非你确实希望分享这些信息。
- 扫描器会读取目标仓库中的本地文件，并把 JSON 写入你指定的位置。
- 除非你把资源放到本地，否则生成页面会从公共 CDN 加载 Mermaid、Lunr 和字体。

## 许可证

当前仓库尚未声明许可证。在添加 `LICENSE` 文件之前，代码和内置资源应视为未授权复用。如果你希望其他人在明确条款下使用、复制、修改或再分发这个 skill，请添加许可证文件。

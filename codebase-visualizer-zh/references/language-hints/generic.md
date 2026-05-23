# 通用后端提示

当没有检测到具体框架，或语言不在其他提示文件覆盖范围内（Ruby、Rust、C#、PHP 等）时加载。

## 找入口点

优先看这些模式：

- 文件名为 `main`、`app`、`server`、`index`、`run`（带对应扩展名）
- 调用了 `listen`、`serve`、`start`、`run` 的文件
- 被包清单引用的文件：`package.json` 的 `main`、`pyproject.toml` script、`Cargo.toml` binary、`Gemfile` 入口等
- `Dockerfile` 或 `Procfile`，其中 `CMD` / `web:` 行会告诉你实际启动什么

完整阅读入口点。它通常暴露框架、端口、注册的 handler 和关键中间件。

## 未检测到框架时找路由

跨语言搜索这些模式：

- handler 注册里的 HTTP 方法字符串：`"GET"`、`"POST"`、`"PUT"`、`"DELETE"`
- 以 `/` 开头的 URL 路径字符串
- 常见框架函数名：`route`、`handle`、`endpoint`、`get`、`post`、`mount`、`register`

把每个匹配追溯到 handler 函数。那个 handler 就是 endpoint。

## 当项目不是典型 Web 服务

即使不是 Web 服务，skill 也能产出有用内容：

- **gRPC 服务：** `.proto` 文件定义 API surface。每个 RPC 方法按 endpoint 处理，`method: "RPC"`，`path: ServiceName.MethodName`。
- **消息驱动服务：** queue consumer 和 message handler 是 “endpoint”。用 `method: "CONSUMER"`，`path: queue_or_topic_name`。
- **CLI 工具：** 子命令是 endpoint。`method: "CLI"`，`path: command_name`。
- **库：** 没有 endpoint。写空 `endpoints: []`，把公开 API 放到 `architecture.json` 的模块条目里。

这些情况下，在项目摘要里说明实际形态，避免读者被 “API” 区误导。

## 领域通用信号

任何后端通常都值得优先读：

- `README.md` 和 `CONTRIBUTING.md` —— 如存在，先读，甚至早于入口点
- `config/` 或 `settings.*` —— 暴露环境、集成和 feature flag
- 数据库 migrations —— 列实体名即可，不读 DDL 细节
- `tests/` 目录结构 —— 常映射源码结构，也能确认模块边界
- `docs/` 目录 —— 可能已有架构文档，可作为输入

## 当你看不懂某段代码

如果遇到无法理解的代码：

- 有测试就读测试；测试常说明意图
- 看它从哪里被调用；调用点有时比函数体更清楚
- 可用时看提交历史；函数名会骗人，提交信息很少完全没信号
- **在摘要中诚实记录不确定性**，例如：“目的不明确：函数看起来在合并用户数据，但合并策略没有文档，也没有测试。”

诚实比编造信心更有用。

# Go 框架提示

扫描检测到 Gin、Echo、Chi、Fiber 或基于 `net/http` 的服务时加载。

## 入口点

常见 Go 服务布局：

- `cmd/<service>/main.go` —— 遵循 golang-standards/project-layout 的服务入口
- 根目录 `main.go` —— 简单项目常见
- `cmd/server/main.go` 加 `internal/` 或 `pkg/` 共享包

入口通常做：解析配置 → 组装依赖 → 注册 handler → 启动服务。完整阅读。

## Gin

**路由：** `r := gin.Default()` 后接 `r.GET("/path", handler)`；或通过 group：`v1 := r.Group("/v1"); v1.GET(...)`。Groups 给出自然模块边界。

**中间件：** `r.Use(...)` 全局；`group.Use(...)` 局部。Auth middleware 通常控制整个 group。

**Handler：** 签名是 `func(c *gin.Context)`。请求体通过 `c.ShouldBindJSON(&dto)` 解析，`dto` struct 带 `json:` 和 `binding:` tag，可作为 request shape。

## Echo

**路由：** `e := echo.New()` 后接 `e.POST("/path", handler, middleware...)`。handler 签名为 `func(c echo.Context) error`。Groups：`g := e.Group("/api")`。

**中间件和绑定：** 模式类似 Gin。`c.Bind(&dto)` 解析 body。

## Chi / 标准库

**路由：** 更显式，如 `r.Get("/path", handler)` 或 `http.HandleFunc(...)`。handler 是 `func(w http.ResponseWriter, r *http.Request)`。

**没有魔法绑定：** 通常手动 `json.NewDecoder(r.Body).Decode(&dto)`。读 handler 前约 20 行找 dto。

## Go 模块识别

Go 的 package 结构就是模块结构。常见布局：

- `internal/<feature>/` —— 每个 feature 一个模块，常含 `handler.go`、`service.go`、`repository.go`
- `pkg/<lib>/` —— 共享库
- `domain/<entity>/`、`usecase/<feature>/` —— clean architecture 项目

不要把每个文件当模块。`internal/auth/` 下的 `service.go` 属于 auth 模块。

## 并发模式

Go 项目常有 goroutine、channel、worker pool。模块 notes 中提示：

- **后台 worker：** 从 `main.go` 或服务启动中以 `go worker(...)` 调用的函数。每个长期 worker 都是 flow 候选。
- **跨模块 channel 通信：** 如果模块 A 写 channel，模块 B 读 channel，这是 `uses_data_from` 依赖。

## Interfaces

Go interface 通常定义在消费方，而不是实现方。追调用时搜索 interface 名以找到实现。模块的 `public_api` 中同时列 interface 和实现。

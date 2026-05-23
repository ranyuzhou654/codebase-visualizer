# Python 框架提示

扫描检测到 Flask、FastAPI、Django 或其他 Python Web 框架时加载。

## FastAPI

**入口点：** `app = FastAPI(...)` 通常在 `main.py`、`app.py` 或 `app/__init__.py`。同一文件常有 `app.include_router(...)`，这些通常是模块边界。

**路由：** `@router.get("/path")`、`@router.post(...)` 等，或直接 `@app.get(...)`。带参数路径使用花括号：`/users/{user_id}`。method、path 和函数签名（含 `Depends`、`Body`、`Query`）足够填写 `endpoints.json`。

**依赖：** 搜索 `Depends(get_current_user)` 等。这些暴露横切关注点，通常是 auth。把 dependency function 当作相关 `internal_calls`。

**数据形态：** Pydantic models 通常在 `schemas/` 或 `models/`。用字段声明填写 `request_body_shape` 和 `response_shape`。

**后台任务：** `BackgroundTasks` 参数或 Celery。把它们作为 side effects。

## Flask

**入口点：** `app = Flask(__name__)`。Blueprint（`Blueprint('name', __name__)`）通常是模块边界。

**路由：** `@app.route("/path", methods=["POST"])` 或 `@blueprint.route(...)`。被装饰的函数就是 handler。

**认证：** 找 `@login_required`、`before_request` hook 或自定义 route decorator。

**数据形态：** 常是非形式化的；读 handler 里对 `request.json` 的访问。Marshmallow 等库可能声明 schema。

## Django

**入口点：** 项目根和每个 app 里的 `urls.py`。URL patterns 暴露 endpoints。

**模块：** 每个 Django app 是一个模块。app 内的 `views.py`/`viewsets.py`、`serializers.py`、`models.py`、`urls.py` 是标准文件。

**路由：** `path("foo/", views.foo_view)` 在 `urls.py` 中定义。Django REST Framework 的 `ViewSet` 通过 routers 注册多个 endpoint，需要读 router setup。

**数据形态：** DRF serializers 或 Django Form/ModelForm。

**中间件和认证：** 在 `settings.py` 里声明。项目摘要或 auth 模块中应说明。

## 其他 Python Web 框架

Tornado、aiohttp、Starlette、Sanic 等：找到路由注册机制，把每个注册的 handler 当 endpoint。结构通常类似 Flask。

## 非 Web Python

Click、Typer、argparse CLI、Celery worker 或后台服务：把 CLI 命令或 task 定义当 “endpoints”。`method` 用 `"CLI"` 或 `"TASK"`，`path` 用命令名。

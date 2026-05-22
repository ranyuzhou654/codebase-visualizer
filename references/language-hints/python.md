# Python Framework Hints

Load this when the scan detects Flask, FastAPI, Django, or other Python web frameworks.

## FastAPI

**Entry point:** `app = FastAPI(...)` typically in `main.py`, `app.py`, or `app/__init__.py`. The same file usually has `app.include_router(...)` calls — these are your module boundaries.

**Routes:** `@router.get("/path")`, `@router.post(...)`, etc., or `@app.get(...)` directly. Path-with-params uses braces: `/users/{user_id}`. Method, path, and the function signature (with `Depends`, `Body`, `Query`) give you everything for `endpoints.json`.

**Dependencies:** look for `Depends(get_current_user)` and similar. These reveal cross-cutting concerns — usually auth. Treat the dependency function as a relevant `internal_calls` entry.

**Data shapes:** Pydantic models in `schemas/` or `models/`. Use their field declarations for `request_body_shape` and `response_shape`.

**Background tasks:** `BackgroundTasks` parameter, or Celery if present. Surface these as side effects.

## Flask

**Entry point:** `app = Flask(__name__)`. Blueprints (`Blueprint('name', __name__)`) are typical module boundaries.

**Routes:** `@app.route("/path", methods=["POST"])` or `@blueprint.route(...)`. The handler is the decorated function.

**Auth:** look for `@login_required`, `before_request` hooks, or custom decorators on routes.

**Data shapes:** often informal — read `request.json` access patterns in handlers. Marshmallow or similar may declare schemas.

## Django

**Entry point:** `urls.py` at the project root and in each app. URL patterns reveal endpoints.

**Modules:** each Django app is one module. Inside an app, `views.py`/`viewsets.py`, `serializers.py`, `models.py`, `urls.py` are the standard files.

**Routes:** `path("foo/", views.foo_view)` in `urls.py`. For Django REST Framework, `ViewSet` classes register multiple endpoints via routers — read the router setup to see what's exposed.

**Data shapes:** DRF serializers, or Django Form/ModelForm.

**Middleware and authentication:** declared in `settings.py`. Worth a note in the project summary or the auth module.

## Other Python web frameworks

For Tornado, aiohttp, Starlette, Sanic, etc.: find the route registration mechanism, treat each registered handler as an endpoint. The structure is usually similar to Flask.

## Non-web Python

For CLI tools (Click, Typer, argparse), Celery workers, or background services: the "endpoints" become CLI commands or task definitions. Adapt `endpoints.json` to list these — `method` becomes `"CLI"` or `"TASK"`, `path` becomes the command name.

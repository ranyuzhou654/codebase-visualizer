# Codebase Visualizer

[English](README.md) | [简体中文](README_zh.md)

Codebase Visualizer is a Codex skill that turns a backend repository into an
interactive multi-page HTML documentation site. It helps a newcomer quickly
answer:

- What does this project do?
- What are the main modules?
- Which APIs or entry points does it expose?
- How do the core flows work end to end?
- Where should I look for a specific function, module, or endpoint?

The skill is not tied to a single LLM provider. It is a generic agent workflow
plus deterministic Python scripts and templates.

## What It Generates

For a target repository, the skill generates a static documentation site such as
`<repo-name>-docs/`:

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

The generated site includes:

- **Overview**: architecture graph, tech stack, entry points, and module cards.
- **Module pages**: purpose, key files, public API, dependencies, and dependents.
- **API pages**: HTTP method, path, params, response shape, handler, internal
  calls, status codes, and side effects.
- **Flow pages**: Mermaid sequence diagrams for important business or system
  flows.
- **Function pages**: searchable significant functions and a call graph.
- **Full-site search**: client-side search over modules, APIs, flows, and
  functions.
- **Cross-links**: JSON cross references such as `[[module:auth]]` become links
  in the rendered site.

## Language Modes

This repository contains two language modes:

- `codebase-visualizer` at the repository root: the default English workflow.
- `codebase-visualizer-zh/`: a bundled Chinese variant.

Only the repository root should be installed as a skill. The Chinese variant is
not meant to be installed separately; it is routed through the root `SKILL.md`.

Use Chinese prompts to trigger the Chinese variant, for example:

```text
中文可视化这个代码库
生成中文代码文档
帮我梳理这个项目，并输出中文 HTML 文档站点
```

When Chinese mode is used, the generated site labels and prose are Chinese, while
code identifiers, paths, HTTP methods, schema field names, and library names
remain unchanged.

## Supported Repositories

The scanner is designed for backend-oriented repositories and can detect common
signals from:

- Python: FastAPI, Flask, Django, Starlette, aiohttp, Sanic
- Node.js: Express, NestJS, Koa, Fastify, Hapi
- Go: Gin, Echo, Chi, Fiber
- Java/Kotlin/Scala: Spring Boot, Spring MVC, Jakarta EE
- Ruby: Rails, Sinatra
- Rust: Actix, Axum, Rocket
- PHP: Laravel, Symfony
- .NET: ASP.NET Core

It can also degrade gracefully for CLI tools, libraries, or non-standard
backends by generating module, flow, and function documentation with an empty or
adapted API section.

## How It Works

The skill uses a four-phase workflow:

1. **Scan**: `scripts/scan_repo.py` walks the target repo, respects `.gitignore`,
   skips common generated/vendor directories, detects frameworks, finds entry
   candidates, and writes `repo-scan.json`.
2. **Understand**: the agent reads the scan, follows language/framework hints,
   studies the code, and writes four structured JSON files.
3. **Render**: `scripts/build_site.py` validates those JSON files and renders the
   static HTML site from Jinja2 templates.
4. **Deliver**: the agent links the generated `index.html` and summarizes what
   the user can inspect.

The key contract between the analysis phase and renderer is:

```text
extraction/
├── architecture.json
├── endpoints.json
├── flows.json
└── functions.json
```

The schema is documented in:

- `references/extraction-schema.md`
- `codebase-visualizer-zh/references/extraction-schema.md`

## Installation

### Prerequisites

You need:

- Codex or another skill-compatible agent runtime.
- Git.
- Python 3.9 or newer.
- `pip`.
- `jinja2` for rendering HTML.

Install the Python dependency:

```bash
python -m pip install jinja2
```

If your Python environment is externally managed, you may need:

```bash
python -m pip install jinja2 --break-system-packages
```

### Option 1: Install Directly From GitHub

Clone this repository into your Codex skills directory.

This repository is hosted under `ranyuzhou654`.

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME/skills"

git clone https://github.com/ranyuzhou654/codebase-visualizer.git \
  "$CODEX_HOME/skills/codebase-visualizer"
```

Then restart Codex or open a new Codex session so the skill list is refreshed.

### Option 2: Install From an Existing Local Clone

If you already cloned the repo somewhere else, use a symlink:

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME/skills"

ln -s /absolute/path/to/codebase-visualizer \
  "$CODEX_HOME/skills/codebase-visualizer"
```

This is convenient while developing the skill because edits in the repository are
immediately reflected in the installed skill path.

### Option 3: Install Through a Codex Skill Installer

If your Codex environment supports installing skills from GitHub repositories,
ask Codex to install:

```text
Install the skill from ranyuzhou654/codebase-visualizer
```

After installation, confirm that the installed folder contains:

```text
SKILL.md
scripts/
references/
assets/
codebase-visualizer-zh/
```

Do not install `codebase-visualizer-zh/` as a separate skill unless you have
intentionally changed the packaging layout.

## Verify Installation

Check that the skill entrypoint exists:

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
test -f "$CODEX_HOME/skills/codebase-visualizer/SKILL.md" && echo "skill installed"
```

Check the renderer dependency:

```bash
python - <<'PY'
import jinja2
print("jinja2", jinja2.__version__)
PY
```

Run a scanner smoke test against any local repository:

```bash
python "$CODEX_HOME/skills/codebase-visualizer/scripts/scan_repo.py" \
  /path/to/target/repo \
  --out /tmp/repo-scan.json
```

For Chinese mode, run:

```bash
python "$CODEX_HOME/skills/codebase-visualizer/codebase-visualizer-zh/scripts/scan_repo.py" \
  /path/to/target/repo \
  --out /tmp/repo-scan-zh.json
```

The Chinese scanner should print Chinese status messages.

## Usage

Once installed, ask Codex to read a repository and generate a documentation site.

English examples:

```text
Use codebase-visualizer to document this backend repo.
Help me understand /path/to/repo and generate an interactive HTML docs site.
Visualize this codebase so a new engineer can onboard quickly.
```

Chinese examples:

```text
中文可视化这个代码库。
请读懂 /path/to/repo，并生成中文 HTML 文档站点。
帮我梳理这个项目的架构、API、流程和关键函数，输出中文站点。
```

The agent will usually:

1. Run `scan_repo.py`.
2. Read the relevant source files and reference hints.
3. Produce the four extraction JSON files.
4. Run `build_site.py`.
5. Give you the path to `index.html`.

## Manual Workflow

The scripts can also be run manually, but the understanding phase still needs an
agent or a human to fill the four JSON files.

```bash
SKILL_DIR="$HOME/.codex/skills/codebase-visualizer"
TARGET_REPO="/path/to/target/repo"
WORKDIR="${TMPDIR:-/tmp}/codebase-visualizer-$(basename "$TARGET_REPO")"

mkdir -p "$WORKDIR/extraction"

python "$SKILL_DIR/scripts/scan_repo.py" \
  "$TARGET_REPO" \
  --out "$WORKDIR/repo-scan.json"
```

Create these files according to `references/extraction-schema.md`:

```text
$WORKDIR/extraction/architecture.json
$WORKDIR/extraction/endpoints.json
$WORKDIR/extraction/flows.json
$WORKDIR/extraction/functions.json
```

Then render:

```bash
python "$SKILL_DIR/scripts/build_site.py" \
  --strict \
  --extraction-dir "$WORKDIR/extraction" \
  --scan "$WORKDIR/repo-scan.json" \
  --out "$WORKDIR/$(basename "$TARGET_REPO")-docs"
```

Open:

```bash
open "$WORKDIR/$(basename "$TARGET_REPO")-docs/index.html"
```

If search does not work from a `file://` URL in your browser, serve the output
directory over local HTTP:

```bash
cd "$WORKDIR/$(basename "$TARGET_REPO")-docs"
python -m http.server 8080
```

Then open:

```text
http://localhost:8080
```

## Repository Layout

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

### Important Files

- `SKILL.md`: root skill entrypoint and English workflow.
- `codebase-visualizer-zh/SKILL.md`: Chinese workflow guide.
- `scripts/scan_repo.py`: deterministic repository scanner.
- `scripts/build_site.py`: deterministic static-site renderer.
- `references/extraction-schema.md`: JSON contract consumed by the renderer.
- `references/language-hints/`: framework-specific reading guides.
- `assets/templates/`: Jinja2 HTML templates.
- `assets/static/`: CSS and JavaScript for the generated site.

## Output Dependencies

The generated site is static HTML/CSS/JS. It loads these browser-side libraries
from public CDNs:

- Mermaid, for architecture and sequence diagrams.
- Lunr, for client-side search.
- Google Fonts, for typography.

If you need a fully offline site, vendor those assets into `assets/static/` and
update the templates accordingly.

## Troubleshooting

### Codex Does Not Trigger the Skill

Make sure the installed directory is named exactly:

```text
$CODEX_HOME/skills/codebase-visualizer
```

The root must contain `SKILL.md`. Start a new Codex session after installing or
updating the skill.

You can make the trigger explicit:

```text
Use the codebase-visualizer skill to document this repository.
```

For Chinese output:

```text
使用 codebase-visualizer，中文可视化这个代码库。
```

### Chinese Mode Does Not Trigger

Confirm that the root `SKILL.md` contains the Chinese trigger phrases and the
`Language variants` section. Also confirm that this folder exists:

```text
codebase-visualizer-zh/
```

The Chinese variant is routed through the root skill. Installing only
`codebase-visualizer-zh/` can make discovery inconsistent.

### `jinja2 is required`

Install Jinja2:

```bash
python -m pip install jinja2
```

or, if needed:

```bash
python -m pip install jinja2 --break-system-packages
```

### Renderer Reports Validation Errors

Run with `--strict` during testing. Fix the JSON files rather than editing
generated HTML.

Common causes:

- A module dependency references a missing module id.
- A function references a `module_id` not present in `architecture.json`.
- A flow step uses an actor not listed in `actors`.
- A required field such as `id`, `name`, `summary`, or `purpose` is missing.

### API Pages Are Empty

This is expected for libraries, CLI tools, offline jobs, or repositories without
HTTP routes. The skill should still generate useful architecture, flow, and
function pages.

### Diagrams or Search Do Not Work

Check whether the browser can access the CDN scripts for Mermaid and Lunr. Also
try serving the generated folder with:

```bash
python -m http.server 8080
```

## Development

Use git for all changes to this skill package.

Recommended local checks:

```bash
python -m py_compile scripts/scan_repo.py scripts/build_site.py
python -m py_compile \
  codebase-visualizer-zh/scripts/scan_repo.py \
  codebase-visualizer-zh/scripts/build_site.py
```

Scanner smoke test:

```bash
python scripts/scan_repo.py /path/to/repo --out /tmp/repo-scan.json
python codebase-visualizer-zh/scripts/scan_repo.py /path/to/repo --out /tmp/repo-scan-zh.json
```

Renderer smoke test:

```bash
python scripts/build_site.py \
  --strict \
  --extraction-dir /path/to/extraction \
  --scan /tmp/repo-scan.json \
  --out /tmp/codebase-visualizer-docs
```

## Security Notes

- Generated documentation may expose internal architecture, endpoint behavior,
  file paths, or business logic. Do not publish generated sites from private
  repositories unless you intend to share that information.
- The scanner reads local files in the target repository and writes JSON to the
  path you provide.
- Generated pages load Mermaid, Lunr, and fonts from public CDNs unless you
  vendor those assets locally.

## License

No license is currently declared for this repository. Until a `LICENSE` file is
added, the code and bundled assets should be treated as not licensed for reuse.
Add a license file if you want others to use, copy, modify, or redistribute this
skill under explicit terms.

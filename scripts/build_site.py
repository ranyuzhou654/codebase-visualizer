#!/usr/bin/env python3
"""
build_site.py — Phase 3 of codebase-visualizer.

Reads the four extraction JSON files (architecture, endpoints, flows, functions)
plus the repo-scan, validates them against a schema, and renders a multi-page
HTML documentation site using Jinja2 templates.

Usage:
    python build_site.py --extraction-dir DIR --scan PATH --out DIR
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
except ImportError:
    print("ERROR: jinja2 is required. Install with: pip install jinja2 --break-system-packages", file=sys.stderr)
    sys.exit(1)


# -------- paths --------

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
TEMPLATES_DIR = SKILL_ROOT / "assets" / "templates"
STATIC_DIR = SKILL_ROOT / "assets" / "static"


# -------- validation --------

class ValidationError(Exception):
    pass


def _require(obj, key, type_, where):
    if key not in obj:
        raise ValidationError(f"{where}: missing required key '{key}'")
    if not isinstance(obj[key], type_):
        raise ValidationError(f"{where}: '{key}' must be {type_.__name__}, got {type(obj[key]).__name__}")


def validate_extraction(arch, endpoints, flows, functions):
    """Validate the four JSON files for required structure. Returns errors as a list."""
    errors: list[str] = []

    def check(cond, msg):
        if not cond:
            errors.append(msg)

    # architecture.json
    if "project" not in arch:
        errors.append("architecture.json: missing 'project'")
    else:
        for k in ("name", "summary"):
            check(k in arch["project"], f"architecture.project: missing '{k}'")
    check("modules" in arch and isinstance(arch["modules"], list), "architecture.json: 'modules' must be a list")
    check("dependencies" in arch and isinstance(arch["dependencies"], list), "architecture.json: 'dependencies' must be a list")

    module_ids = set()
    for i, m in enumerate(arch.get("modules", [])):
        loc = f"architecture.modules[{i}]"
        for k in ("id", "name", "purpose"):
            check(k in m, f"{loc}: missing '{k}'")
        if "id" in m:
            if m["id"] in module_ids:
                errors.append(f"{loc}: duplicate module id '{m['id']}'")
            module_ids.add(m["id"])

    for i, d in enumerate(arch.get("dependencies", [])):
        loc = f"architecture.dependencies[{i}]"
        for k in ("from", "to", "kind"):
            check(k in d, f"{loc}: missing '{k}'")
        if "from" in d and d["from"] not in module_ids:
            errors.append(f"{loc}: 'from' references unknown module '{d['from']}'")
        if "to" in d and d["to"] not in module_ids:
            errors.append(f"{loc}: 'to' references unknown module '{d['to']}'")

    # endpoints.json
    endpoint_ids = set()
    for i, e in enumerate(endpoints.get("endpoints", [])):
        loc = f"endpoints[{i}]"
        for k in ("id", "method", "path", "summary"):
            check(k in e, f"{loc}: missing '{k}'")
        if "id" in e:
            if e["id"] in endpoint_ids:
                errors.append(f"{loc}: duplicate endpoint id '{e['id']}'")
            endpoint_ids.add(e["id"])

    # flows.json
    flow_ids = set()
    for i, f in enumerate(flows.get("flows", [])):
        loc = f"flows[{i}]"
        for k in ("id", "name", "summary", "actors", "steps"):
            check(k in f, f"{loc}: missing '{k}'")
        if "id" in f:
            if f["id"] in flow_ids:
                errors.append(f"{loc}: duplicate flow id '{f['id']}'")
            flow_ids.add(f["id"])
        # Validate every step's from/to is in actors
        actors = set(f.get("actors", []))
        for j, step in enumerate(f.get("steps", [])):
            if "from" in step and step["from"] not in actors:
                errors.append(f"{loc}.steps[{j}]: 'from'={step['from']!r} not in actors {sorted(actors)}")
            if "to" in step and step["to"] not in actors:
                errors.append(f"{loc}.steps[{j}]: 'to'={step['to']!r} not in actors {sorted(actors)}")

    # functions.json
    function_ids = set()
    for i, fn in enumerate(functions.get("functions", [])):
        loc = f"functions[{i}]"
        for k in ("id", "name", "module_id"):
            check(k in fn, f"{loc}: missing '{k}'")
        if "id" in fn:
            if fn["id"] in function_ids:
                errors.append(f"{loc}: duplicate function id '{fn['id']}'")
            function_ids.add(fn["id"])
        if "module_id" in fn and fn["module_id"] not in module_ids:
            errors.append(f"{loc}: module_id '{fn['module_id']}' not in architecture.modules")
    for i, c in enumerate(functions.get("calls", [])):
        loc = f"functions.calls[{i}]"
        for k in ("from_id", "to_id"):
            check(k in c, f"{loc}: missing '{k}'")

    return errors


# -------- cross-reference rewriting --------

CROSSREF_PATTERN = re.compile(r"\[\[(module|endpoint|function|flow):([^\]]+)\]\]")


def make_crossref_rewriter(module_ids, endpoint_ids, function_ids, flow_ids, link_prefix: str = "../"):
    """Return a Jinja2 filter that rewrites [[type:id]] markup to anchor tags.

    link_prefix is prepended to URLs. Pass "" when rendering pages at the site
    root (index.html); pass "../" for pages one level deep (modules/, apis/, ...).
    """

    def slugify(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

    def rewriter(text: str) -> str:
        if not isinstance(text, str):
            return text

        def repl(m):
            kind, ident = m.group(1), m.group(2)
            ident = ident.strip()
            if kind == "module" and ident in module_ids:
                return f'<a class="xref xref-module" href="{link_prefix}modules/{ident}.html">{ident}</a>'
            if kind == "endpoint" and ident in endpoint_ids:
                return f'<a class="xref xref-endpoint" href="{link_prefix}apis/{slugify(ident)}.html"><code>{ident}</code></a>'
            if kind == "function" and ident in function_ids:
                return f'<a class="xref xref-function" href="{link_prefix}functions/{slugify(ident)}.html"><code>{ident}</code></a>'
            if kind == "flow" and ident in flow_ids:
                return f'<a class="xref xref-flow" href="{link_prefix}flows/{ident}.html">{ident}</a>'
            # Unknown reference — render as plain code
            return f'<code class="xref xref-broken" title="Unresolved {kind}: {ident}">{ident}</code>'

        return CROSSREF_PATTERN.sub(repl, text)

    return rewriter


# -------- Mermaid generation --------

def architecture_to_mermaid(arch: dict, link_prefix: str = "") -> str:
    """Generate Mermaid graph syntax for the architecture diagram.

    link_prefix is prepended to module page URLs in click handlers; pass "" for
    pages at the site root and "../" for pages one level deep.
    """
    lines = ["graph TD"]
    kind_styles = {
        "imports": "-->",
        "calls": "==>",
        "inherits": "-.->",
        "uses_data_from": "-..->",
    }
    for m in arch.get("modules", []):
        # Escape quotes in module names for Mermaid
        name = m["name"].replace('"', "'")
        lines.append(f'  {m["id"]}["{name}"]')
        lines.append(f'  click {m["id"]} "{link_prefix}modules/{m["id"]}.html"')
    for d in arch.get("dependencies", []):
        arrow = kind_styles.get(d.get("kind", "imports"), "-->")
        note = d.get("note", "")
        if note:
            # Use --"text"--> form when there's a note
            label = note.replace('"', "'")[:40]
            if d.get("kind") == "inherits":
                lines.append(f'  {d["from"]} -.->|"{label}"| {d["to"]}')
            else:
                lines.append(f'  {d["from"]} --"{label}"--> {d["to"]}')
        else:
            lines.append(f'  {d["from"]} {arrow} {d["to"]}')
    return "\n".join(lines)


def flow_to_mermaid(flow: dict) -> str:
    """Generate Mermaid sequenceDiagram for a flow."""
    lines = ["sequenceDiagram"]
    # Declare participants in order
    for actor in flow.get("actors", []):
        safe = actor.replace(" ", "_")
        lines.append(f'  participant {safe} as {actor}')
    for step in flow.get("steps", []):
        src = step["from"].replace(" ", "_")
        dst = step["to"].replace(" ", "_")
        action = step.get("action", "").replace("\n", " ")
        # Mermaid doesn't like certain characters in action text
        action = action.replace(";", ",")
        lines.append(f'  {src}->>{dst}: {action}')
        if step.get("note"):
            note = step["note"].replace("\n", " ")
            lines.append(f'  Note over {dst}: {note}')
    return "\n".join(lines)


# -------- search index --------

def build_search_index(arch, endpoints, flows, functions):
    """Build a flat search index. The client uses Lunr to index it."""
    docs = []
    for m in arch.get("modules", []):
        docs.append({
            "id": f"module:{m['id']}",
            "kind": "module",
            "title": m["name"],
            "url": f"modules/{m['id']}.html",
            "body": f"{m.get('purpose', '')} {m.get('notes', '')}",
        })
    for e in endpoints.get("endpoints", []):
        slug = re.sub(r"[^a-z0-9]+", "-", e["id"].lower()).strip("-")
        docs.append({
            "id": f"endpoint:{e['id']}",
            "kind": "endpoint",
            "title": f"{e['method']} {e['path']}",
            "url": f"apis/{slug}.html",
            "body": f"{e.get('summary', '')} {e.get('description', '')}",
        })
    for f in flows.get("flows", []):
        docs.append({
            "id": f"flow:{f['id']}",
            "kind": "flow",
            "title": f["name"],
            "url": f"flows/{f['id']}.html",
            "body": f.get("summary", ""),
        })
    for fn in functions.get("functions", []):
        slug = re.sub(r"[^a-z0-9]+", "-", fn["id"].lower()).strip("-")
        docs.append({
            "id": f"function:{fn['id']}",
            "kind": "function",
            "title": fn["name"],
            "url": f"functions/{slug}.html",
            "body": f"{fn.get('signature', '')} {fn.get('summary', '')}",
        })
    return docs


# -------- main rendering --------

def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def render_site(arch, endpoints, flows, functions, scan, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("modules", "apis", "flows", "functions"):
        (out_dir / sub).mkdir(exist_ok=True)

    # Copy static assets
    static_out = out_dir / "static"
    if static_out.exists():
        shutil.rmtree(static_out)
    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, static_out)

    # Set up Jinja env
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    module_ids = {m["id"] for m in arch.get("modules", [])}
    endpoint_ids = {e["id"] for e in endpoints.get("endpoints", [])}
    function_ids = {fn["id"] for fn in functions.get("functions", [])}
    flow_ids = {f["id"] for f in flows.get("flows", [])}

    crossref_root = make_crossref_rewriter(module_ids, endpoint_ids, function_ids, flow_ids, link_prefix="")
    crossref_sub = make_crossref_rewriter(module_ids, endpoint_ids, function_ids, flow_ids, link_prefix="../")
    # Default filter is the subpage one — overrides happen per-render below
    env.filters["crossref"] = crossref_sub
    env.filters["slugify"] = slugify

    # Pre-compute Mermaid diagrams — overview uses no prefix; other pages use ../
    arch_mermaid = architecture_to_mermaid(arch, link_prefix="")

    # Pre-compute indexes by module
    funcs_by_module: dict[str, list] = {}
    for fn in functions.get("functions", []):
        funcs_by_module.setdefault(fn["module_id"], []).append(fn)

    endpoints_by_module: dict[str, list] = {}
    for e in endpoints.get("endpoints", []):
        mid = e.get("module_id")
        if mid:
            endpoints_by_module.setdefault(mid, []).append(e)

    # Common context
    base = {
        "project": arch.get("project", {}),
        "scan": scan,
        "module_count": len(arch.get("modules", [])),
        "endpoint_count": len(endpoints.get("endpoints", [])),
        "flow_count": len(flows.get("flows", [])),
        "function_count": len(functions.get("functions", [])),
    }

    # ----- Overview / index.html
    env.filters["crossref"] = crossref_root  # root pages use no prefix
    tmpl = env.get_template("overview.html")
    (out_dir / "index.html").write_text(tmpl.render(
        **base,
        modules=arch.get("modules", []),
        dependencies=arch.get("dependencies", []),
        arch_mermaid=arch_mermaid,
        tech_stack=arch.get("project", {}).get("tech_stack", []),
        entry_points=arch.get("project", {}).get("entry_points", []),
        path_prefix="",
    ))
    env.filters["crossref"] = crossref_sub  # back to subpage default

    # ----- Module pages
    mod_tmpl = env.get_template("module.html")
    for m in arch.get("modules", []):
        # incoming + outgoing edges
        outgoing = [d for d in arch.get("dependencies", []) if d["from"] == m["id"]]
        incoming = [d for d in arch.get("dependencies", []) if d["to"] == m["id"]]
        (out_dir / "modules" / f"{m['id']}.html").write_text(mod_tmpl.render(
            **base,
            module=m,
            outgoing=outgoing,
            incoming=incoming,
            module_functions=funcs_by_module.get(m["id"], []),
            module_endpoints=endpoints_by_module.get(m["id"], []),
            path_prefix="../",
        ))

    # ----- API index + detail pages
    api_idx_tmpl = env.get_template("api_index.html")
    (out_dir / "apis" / "index.html").write_text(api_idx_tmpl.render(
        **base,
        endpoints=endpoints.get("endpoints", []),
        path_prefix="../",
    ))

    api_tmpl = env.get_template("api.html")
    for e in endpoints.get("endpoints", []):
        (out_dir / "apis" / f"{slugify(e['id'])}.html").write_text(api_tmpl.render(
            **base,
            endpoint=e,
            path_prefix="../",
        ))

    # ----- Flow pages + index
    flow_idx_tmpl = env.get_template("flow_index.html")
    (out_dir / "flows" / "index.html").write_text(flow_idx_tmpl.render(
        **base,
        flows=flows.get("flows", []),
        path_prefix="../",
    ))

    flow_tmpl = env.get_template("flow.html")
    for f in flows.get("flows", []):
        (out_dir / "flows" / f"{f['id']}.html").write_text(flow_tmpl.render(
            **base,
            flow=f,
            flow_mermaid=flow_to_mermaid(f),
            path_prefix="../",
        ))

    # ----- Function index + detail pages
    fn_idx_tmpl = env.get_template("function_index.html")
    (out_dir / "functions" / "index.html").write_text(fn_idx_tmpl.render(
        **base,
        functions=functions.get("functions", []),
        calls=functions.get("calls", []),
        modules=arch.get("modules", []),
        path_prefix="../",
    ))

    fn_tmpl = env.get_template("function.html")
    # Build call lookup tables
    calls_out_by_fn: dict[str, list] = {}
    calls_in_by_fn: dict[str, list] = {}
    for c in functions.get("calls", []):
        calls_out_by_fn.setdefault(c["from_id"], []).append(c)
        calls_in_by_fn.setdefault(c["to_id"], []).append(c)
    for fn in functions.get("functions", []):
        (out_dir / "functions" / f"{slugify(fn['id'])}.html").write_text(fn_tmpl.render(
            **base,
            fn=fn,
            outgoing_calls=calls_out_by_fn.get(fn["id"], []),
            incoming_calls=calls_in_by_fn.get(fn["id"], []),
            path_prefix="../",
        ))

    # ----- Search index
    search_docs = build_search_index(arch, endpoints, flows, functions)
    (out_dir / "search-index.json").write_text(json.dumps(search_docs, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="Build the codebase-visualizer site.")
    ap.add_argument("--extraction-dir", required=True, help="Directory with the four extraction JSONs")
    ap.add_argument("--scan", required=True, help="Path to repo-scan.json")
    ap.add_argument("--out", required=True, help="Output directory for the site")
    ap.add_argument("--strict", action="store_true", help="Fail on validation errors instead of warning")
    args = ap.parse_args()

    ext_dir = Path(args.extraction_dir)
    arch = json.loads((ext_dir / "architecture.json").read_text())
    endpoints = json.loads((ext_dir / "endpoints.json").read_text())
    flows = json.loads((ext_dir / "flows.json").read_text())
    functions = json.loads((ext_dir / "functions.json").read_text())
    scan = json.loads(Path(args.scan).read_text())

    errors = validate_extraction(arch, endpoints, flows, functions)
    if errors:
        print("Validation errors:")
        for e in errors:
            print(f"  - {e}")
        if args.strict:
            sys.exit(1)
        print(f"(Continuing with {len(errors)} warnings)")

    out_dir = Path(args.out)
    render_site(arch, endpoints, flows, functions, scan, out_dir)
    print(f"Site rendered to {out_dir}")
    print(f"  Open: {out_dir}/index.html")


if __name__ == "__main__":
    main()

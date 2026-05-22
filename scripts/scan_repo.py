#!/usr/bin/env python3
"""
scan_repo.py — Phase 1 of codebase-visualizer.

Walks a repository, classifies files, detects backend frameworks, identifies
entry-point candidates, and produces a repo-scan.json. The output gives the
analyzing agent a map of the territory before Phase 2 (understanding) begins.

Usage:
    python scan_repo.py <repo-path> [--out PATH]

Output: a JSON object with keys:
    project_name, root_path, total_files, total_loc_by_language,
    framework_candidates, entry_point_candidates, dependency_files,
    important_directories, ignored_patterns, suggested_strategy, file_tree
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

# -------- configuration --------

# Directories we always skip, regardless of .gitignore
ALWAYS_SKIP_DIRS = {
    "node_modules", "vendor", "venv", ".venv", "env", ".env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "dist", "build", "out", "target", "bin", "obj",
    ".git", ".hg", ".svn", ".idea", ".vscode", ".gradle",
    "coverage", ".nyc_output", ".next", ".nuxt", ".cache",
    "site-packages", "egg-info",
}

# File extensions we consider "source code"
SOURCE_EXTENSIONS = {
    ".py": "Python",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".go": "Go",
    ".java": "Java", ".kt": "Kotlin", ".scala": "Scala",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".cs": "C#", ".fs": "F#",
    ".php": "PHP",
    ".ex": "Elixir", ".exs": "Elixir",
    ".clj": "Clojure",
    ".swift": "Swift",
    ".c": "C", ".h": "C",
    ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".hpp": "C++",
}

# Dependency manifest files — finding these gives us framework signals
DEPENDENCY_FILES = {
    "requirements.txt": "Python", "pyproject.toml": "Python", "setup.py": "Python",
    "Pipfile": "Python", "poetry.lock": "Python",
    "package.json": "Node.js", "package-lock.json": "Node.js",
    "yarn.lock": "Node.js", "pnpm-lock.yaml": "Node.js",
    "go.mod": "Go", "go.sum": "Go",
    "pom.xml": "Java", "build.gradle": "Java", "build.gradle.kts": "Java",
    "Gemfile": "Ruby", "Gemfile.lock": "Ruby",
    "Cargo.toml": "Rust", "Cargo.lock": "Rust",
    "composer.json": "PHP",
    "mix.exs": "Elixir",
    "*.csproj": "C#", "*.fsproj": "F#",
}

# Framework detection patterns — searched in dependency files and source code
# Each entry: (framework_name, language, list of (where, pattern) tuples)
FRAMEWORK_PATTERNS = [
    # Python
    ("FastAPI", "Python", [
        ("dep", r"\bfastapi\b"),
        ("src", r"from fastapi import|FastAPI\("),
    ]),
    ("Flask", "Python", [
        ("dep", r"\bflask\b"),
        ("src", r"from flask import|Flask\(__name__"),
    ]),
    ("Django", "Python", [
        ("dep", r"\bdjango\b"),
        ("src", r"from django|DJANGO_SETTINGS"),
    ]),
    ("Starlette", "Python", [("dep", r"\bstarlette\b")]),
    ("Tornado", "Python", [("dep", r"\btornado\b")]),
    ("aiohttp", "Python", [("dep", r"\baiohttp\b")]),
    ("Sanic", "Python", [("dep", r"\bsanic\b")]),
    # Node.js
    ("Express", "Node.js", [
        ("dep", r'"express"'),
        ("src", r"require\(['\"]express['\"]\)|from ['\"]express['\"]"),
    ]),
    ("NestJS", "Node.js", [
        ("dep", r'"@nestjs/core"'),
        ("src", r"from ['\"]@nestjs"),
    ]),
    ("Koa", "Node.js", [("dep", r'"koa"')]),
    ("Fastify", "Node.js", [("dep", r'"fastify"')]),
    ("Hapi", "Node.js", [("dep", r'"@hapi/hapi"')]),
    # Go
    ("Gin", "Go", [("dep", r"github\.com/gin-gonic/gin")]),
    ("Echo", "Go", [("dep", r"github\.com/labstack/echo")]),
    ("Chi", "Go", [("dep", r"github\.com/go-chi/chi")]),
    ("Fiber", "Go", [("dep", r"github\.com/gofiber/fiber")]),
    # Java
    ("Spring Boot", "Java", [
        ("dep", r"spring-boot"),
        ("src", r"@SpringBootApplication"),
    ]),
    ("Spring MVC", "Java", [("dep", r"spring-webmvc")]),
    ("Jakarta EE", "Java", [("dep", r"jakarta\.")]),
    # Ruby
    ("Rails", "Ruby", [("dep", r"\brails\b")]),
    ("Sinatra", "Ruby", [("dep", r"\bsinatra\b")]),
    # Rust
    ("Actix", "Rust", [("dep", r"actix-web")]),
    ("Axum", "Rust", [("dep", r'"axum"')]),
    ("Rocket", "Rust", [("dep", r'"rocket"')]),
    # PHP
    ("Laravel", "PHP", [("dep", r"laravel/framework")]),
    ("Symfony", "PHP", [("dep", r"symfony/")]),
    # .NET
    ("ASP.NET Core", "C#", [("src", r"Microsoft\.AspNetCore")]),
]

# Filenames that often mark entry points
ENTRY_POINT_FILENAMES = {
    "main.py", "app.py", "server.py", "wsgi.py", "asgi.py", "run.py", "manage.py",
    "main.js", "main.ts", "app.js", "app.ts", "server.js", "server.ts",
    "index.js", "index.ts",
    "main.go", "server.go",
    "Application.java", "Main.java",
    "main.rb", "config.ru",
    "main.rs",
    "Program.cs", "Startup.cs",
}

# .gitignore-style patterns we'll honor if a .gitignore is present
def load_gitignore_patterns(repo_root: Path) -> list[str]:
    patterns: list[str] = []
    gi = repo_root / ".gitignore"
    if gi.exists():
        for line in gi.read_text(errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    return patterns


def matches_gitignore(rel_path: str, patterns: list[str]) -> bool:
    """Best-effort .gitignore matcher. Not a full implementation, but covers common cases."""
    name = os.path.basename(rel_path)
    for pat in patterns:
        if pat.endswith("/"):
            pat_no_slash = pat[:-1]
            parts = rel_path.split(os.sep)
            if pat_no_slash in parts:
                return True
        elif fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat):
            return True
    return False


# -------- scanning --------

def count_lines(path: Path) -> int:
    try:
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def walk_repo(repo_root: Path, gitignore_patterns: list[str]):
    """Yield (relative_path, absolute_path, is_dir) for every interesting file/dir."""
    for dirpath, dirnames, filenames in os.walk(repo_root):
        # mutate dirnames in-place to prune walk
        dirnames[:] = [d for d in dirnames if d not in ALWAYS_SKIP_DIRS and not d.startswith(".")]
        rel_dir = os.path.relpath(dirpath, repo_root)
        if rel_dir == ".":
            rel_dir = ""
        for fn in filenames:
            rel = os.path.join(rel_dir, fn) if rel_dir else fn
            if matches_gitignore(rel, gitignore_patterns):
                continue
            yield rel, Path(dirpath) / fn, False


def detect_frameworks(dep_file_contents: dict[str, str], source_samples: dict[str, str]) -> list[dict]:
    """Run framework patterns against dependency manifests and a sample of source files."""
    hits: dict[str, dict] = {}
    all_dep_text = "\n".join(dep_file_contents.values())
    all_src_text = "\n".join(source_samples.values())

    for name, language, patterns in FRAMEWORK_PATTERNS:
        score = 0
        evidence = []
        for where, pat in patterns:
            text = all_dep_text if where == "dep" else all_src_text
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                score += 2 if where == "dep" else 1
                evidence.append({"where": where, "matched": m.group(0)[:60]})
        if score > 0:
            hits[name] = {
                "name": name,
                "language": language,
                "confidence": "high" if score >= 3 else ("medium" if score == 2 else "low"),
                "evidence": evidence,
            }
    return sorted(hits.values(), key=lambda h: (h["confidence"] != "high", h["confidence"] != "medium", h["name"]))


def find_entry_points(files: list[dict], frameworks: list[dict]) -> list[dict]:
    """Return likely entry-point files, scored."""
    candidates = []
    for f in files:
        name = os.path.basename(f["path"])
        score = 0
        reasons = []
        if name in ENTRY_POINT_FILENAMES:
            score += 3
            reasons.append(f"filename {name}")
        # Files at shallow depth are more likely entry points
        depth = f["path"].count(os.sep)
        if depth == 0:
            score += 2
            reasons.append("at repo root")
        elif depth == 1:
            score += 1
            reasons.append("one level deep")
        # cmd/<name>/main.go pattern in Go
        if f["path"].startswith("cmd/") and name == "main.go":
            score += 3
            reasons.append("Go cmd/ layout")
        if score > 0:
            candidates.append({
                "path": f["path"],
                "score": score,
                "reasons": reasons,
            })
    candidates.sort(key=lambda c: -c["score"])
    return candidates[:10]


def find_important_directories(files: list[dict]) -> list[dict]:
    """Identify directories that look like logical modules based on naming and file counts."""
    # Aggregate files by their immediate parent directory (max 2 levels deep)
    dir_files: dict[str, list[str]] = defaultdict(list)
    for f in files:
        parts = f["path"].split(os.sep)
        if len(parts) >= 2:
            d = os.sep.join(parts[:-1])  # parent directory
            dir_files[d].append(f["path"])
    # Score by file count and by name conventions
    interesting_names = {
        "routes", "routers", "controllers", "handlers", "endpoints",
        "services", "domain", "usecase", "usecases", "business",
        "models", "entities", "schema", "schemas",
        "repositories", "repository", "dao", "data",
        "auth", "middleware", "middlewares",
        "api", "apis", "v1", "v2",
        "internal", "pkg", "core", "lib",
        "blueprints", "apps",
    }
    scored = []
    for d, fs in dir_files.items():
        last = os.path.basename(d).lower()
        score = 0
        if last in interesting_names:
            score += 5
        if len(fs) >= 5:
            score += 2
        if len(fs) >= 15:
            score += 1
        if score > 0:
            scored.append({
                "path": d,
                "file_count": len(fs),
                "score": score,
                "is_conventional_name": last in interesting_names,
            })
    scored.sort(key=lambda x: (-x["score"], -x["file_count"]))
    return scored[:25]


def suggest_strategy(total_source_files: int, total_loc: int) -> dict:
    if total_source_files < 50 and total_loc < 5000:
        scale = "small"
        guidance = "Read everything. Include all significant functions in the call graph."
    elif total_source_files < 500 and total_loc < 50000:
        scale = "medium"
        guidance = (
            "Read by module. For each module, read the public surface thoroughly; "
            "sample internal helpers. Call graph: cross-module edges only."
        )
    else:
        scale = "large"
        guidance = (
            "Prioritize ruthlessly. Identify core modules (highly-imported, near entry points, "
            "contain route handlers). Deep-analyze 10-20 of those. Others get a summary card only. "
            "Tell the user up front so they can request deep dives later."
        )
    return {"scale": scale, "guidance": guidance,
            "total_source_files": total_source_files, "total_loc": total_loc}


def collect_source_samples(files: list[dict], repo_root: Path, max_files: int = 20, max_bytes: int = 8000) -> dict[str, str]:
    """Read a small sample of source files to feed framework detection."""
    samples: dict[str, str] = {}
    # Prefer entry-point-named files and dependency manifests adjacent
    prioritized = sorted(files, key=lambda f: (
        os.path.basename(f["path"]) not in ENTRY_POINT_FILENAMES,
        f["path"].count(os.sep),
    ))
    for f in prioritized:
        if len(samples) >= max_files:
            break
        if f.get("language") in {"Python", "JavaScript", "TypeScript", "Go", "Java"}:
            try:
                content = (repo_root / f["path"]).read_text(errors="ignore")[:max_bytes]
                samples[f["path"]] = content
            except OSError:
                continue
    return samples


def build_file_tree(files: list[dict], max_entries: int = 500) -> dict:
    """Build a nested dict file tree for display. Truncate if too large."""
    tree: dict = {}
    for f in files[:max_entries]:
        parts = f["path"].split(os.sep)
        node = tree
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = None
    return tree


# -------- main --------

def main():
    ap = argparse.ArgumentParser(description="Scan a code repository for codebase-visualizer.")
    ap.add_argument("repo_path", help="Path to the repo root")
    ap.add_argument("--out", default="repo-scan.json", help="Output JSON path (default: repo-scan.json)")
    args = ap.parse_args()

    repo_root = Path(args.repo_path).resolve()
    if not repo_root.is_dir():
        print(f"Error: {repo_root} is not a directory", file=sys.stderr)
        sys.exit(1)

    gitignore_patterns = load_gitignore_patterns(repo_root)

    files: list[dict] = []
    dep_file_contents: dict[str, str] = {}
    loc_by_lang: dict[str, int] = defaultdict(int)
    total_files = 0

    for rel, abs_path, _ in walk_repo(repo_root, gitignore_patterns):
        total_files += 1
        ext = os.path.splitext(rel)[1].lower()
        fname = os.path.basename(rel)
        lang = SOURCE_EXTENSIONS.get(ext)

        entry: dict = {"path": rel, "size_bytes": 0}
        try:
            entry["size_bytes"] = abs_path.stat().st_size
        except OSError:
            pass

        if lang:
            entry["language"] = lang
            loc = count_lines(abs_path)
            entry["loc"] = loc
            loc_by_lang[lang] += loc
            files.append(entry)

        # Capture dependency file contents (limit size)
        for pattern, dep_lang in DEPENDENCY_FILES.items():
            if "*" in pattern:
                if fnmatch.fnmatch(fname, pattern):
                    try:
                        dep_file_contents[rel] = abs_path.read_text(errors="ignore")[:20000]
                    except OSError:
                        pass
                    break
            elif fname == pattern:
                try:
                    dep_file_contents[rel] = abs_path.read_text(errors="ignore")[:20000]
                except OSError:
                    pass
                break

    source_samples = collect_source_samples(files, repo_root)
    frameworks = detect_frameworks(dep_file_contents, source_samples)
    entry_points = find_entry_points(files, frameworks)
    important_dirs = find_important_directories(files)
    total_loc = sum(loc_by_lang.values())
    strategy = suggest_strategy(len(files), total_loc)

    result = {
        "project_name": repo_root.name,
        "root_path": str(repo_root),
        "total_files": total_files,
        "total_source_files": len(files),
        "total_loc_by_language": dict(sorted(loc_by_lang.items(), key=lambda x: -x[1])),
        "framework_candidates": frameworks,
        "entry_point_candidates": entry_points,
        "dependency_files": list(dep_file_contents.keys()),
        "important_directories": important_dirs,
        "suggested_strategy": strategy,
        "file_tree": build_file_tree(files),
        "ignored_dirs": sorted(ALWAYS_SKIP_DIRS),
        "honored_gitignore_pattern_count": len(gitignore_patterns),
    }

    out_path = Path(args.out)
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Wrote {out_path}")
    print(f"  {total_files} total files, {len(files)} source files, {total_loc:,} LOC")
    print(f"  Detected frameworks: {', '.join(f['name'] for f in frameworks) or '(none)'}")
    print(f"  Suggested strategy: {strategy['scale']}")


if __name__ == "__main__":
    main()

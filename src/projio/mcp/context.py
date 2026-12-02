"""MCP tools: project_context, runtime_conventions, agent_instructions."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from projio.config import Layout, load_layout
from .common import JsonDict, get_project_root, json_dict, resolve_makefile_vars

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?\n)---\s*\n", re.DOTALL)

# Bundled skills shipped with the projio package
_BUNDLED_SKILLS_DIR = Path(__file__).resolve().parent.parent / "data" / "skills"
# Ecosystem packages whose bundled ``<pkg>/skills/`` folder is found without an entry point
_ECOSYSTEM_PACKAGES = ("biblio", "codio", "figio", "indexio", "notio", "pipeio")
SKILLS_ENTRY_POINT_GROUP = "projio.skills"


def package_skill_dirs() -> list[tuple[str, Path]]:
    """``(package, skills dir)`` for installed packages that ship agent skills.

    A package declares its folder of ``<name>/SKILL.md`` skills with an entry
    point, e.g. in pyproject.toml::

        [project.entry-points."projio.skills"]
        biblio = "biblio.skills_bundle:skills_dir"

    where the target is a path or a function returning one. Ecosystem packages
    with a ``<pkg>/skills/`` folder are found without one (editable installs
    made before the entry point existed).
    """
    found: list[tuple[str, Path]] = []
    seen: set[Path] = set()

    def add(pkg: str, path: Path | str | None) -> None:
        if not path:
            return
        path = Path(path).resolve()
        if path.is_dir() and path not in seen and any(path.glob("*/SKILL.md")):
            seen.add(path)
            found.append((pkg, path))

    try:
        from importlib.metadata import entry_points
        for ep in entry_points(group=SKILLS_ENTRY_POINT_GROUP):
            try:
                target = ep.load()
                add(ep.name, target() if callable(target) else target)
            except Exception:  # a broken plugin must not break discovery
                continue
    except Exception:
        pass
    import importlib.util
    for pkg in _ECOSYSTEM_PACKAGES:
        try:
            spec = importlib.util.find_spec(pkg)
        except (ImportError, ValueError):
            spec = None
        if spec is not None and spec.origin:
            add(pkg, Path(spec.origin).parent / "skills")
    return found

_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(\?=|:=|=)\s*(.*?)\s*$")
_VAR_REF_RE = re.compile(r"\$\(([A-Za-z_][A-Za-z0-9_]*)\)")
_INCLUDE_RE = re.compile(r"^-?include\s+(.+)$")


def _parse_makefile_vars(text: str, base_dir: Path | None = None) -> dict[str, str]:
    """Parse Makefile variable assignments, following ``include`` directives.

    When *base_dir* is given, ``include`` and ``-include`` lines are resolved
    relative to it and their variables merged (included files are parsed first,
    so the including file can override them — matching Make semantics for simple
    ``?=`` / ``=`` assignments).
    """
    vars_: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        # Handle include / -include directives
        if base_dir is not None:
            inc_match = _INCLUDE_RE.match(line.strip())
            if inc_match:
                for inc_path_str in inc_match.group(1).split():
                    inc_path = base_dir / inc_path_str
                    if inc_path.is_file():
                        try:
                            inc_text = inc_path.read_text(encoding="utf-8")
                            vars_.update(_parse_makefile_vars(inc_text, base_dir=inc_path.parent))
                        except OSError:
                            pass
                continue
        match = _ASSIGN_RE.match(line)
        if not match:
            continue
        name, _, value = match.groups()
        vars_[name] = value.strip()
    return vars_


def _expand(value: str, vars_: dict[str, str], max_rounds: int = 5) -> str:
    expanded = value
    for _ in range(max_rounds):
        new = _VAR_REF_RE.sub(lambda m: vars_.get(m.group(1), m.group(0)), expanded)
        if new == expanded:
            break
        expanded = new
    return expanded


def _parse_yaml_frontmatter(text: str) -> dict[str, Any]:
    """Extract YAML frontmatter from a markdown file."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}
    try:
        import yaml
        return yaml.safe_load(match.group(1)) or {}
    except Exception:
        return {}


_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")

_MODULE_CONTEXT_KEYWORDS: dict[str, list[str]] = {
    "goal": ["goal", "objective", "overview", "purpose"],
    "assumptions": ["assumption", "assumptions"],
    "parameters": ["parameter", "parameters", "config", "settings"],
    "io": ["inputs", "input", "outputs", "output", "i/o", "io contract", "contract"],
    "limitations": ["limitation", "limitations", "caveat", "caveats"],
}


def module_context(doc_path: str) -> JsonDict:
    """Extract structured sections from a markdown document.

    Looks for standard sections (goal, assumptions, parameters, IO contract,
    limitations) by heading keyword matching. Useful for understanding the
    intent and constraints of any documented module, pipeline mod, or
    component.

    Args:
        doc_path: Path to the markdown file (relative to project root or absolute).
    """
    root = get_project_root()
    p = Path(doc_path).expanduser()
    if not p.is_absolute():
        p = root / p
    p = p.resolve()

    if not p.exists():
        return json_dict({"error": f"File not found: {doc_path}"})
    if p.suffix.lower() not in {".md", ".markdown"}:
        return json_dict({"error": "doc_path must be a markdown file"})

    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()

    # Parse into sections
    sections: list[dict[str, Any]] = []
    current_heading: str | None = None
    current_level: int = 0
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_heading, current_lines
        if current_heading is not None:
            content = "\n".join(current_lines).strip()
            sections.append({
                "heading": current_heading,
                "level": current_level,
                "content": content,
            })
        current_lines = []

    for line in lines:
        m = _HEADING_RE.match(line)
        if m:
            flush()
            current_level = len(m.group(1))
            current_heading = m.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    # Extract by keyword
    extracted: dict[str, Any] = {}
    for key, keywords in _MODULE_CONTEXT_KEYWORDS.items():
        for sec in sections:
            title_lower = sec["heading"].lower()
            if any(kw in title_lower for kw in keywords):
                extracted[key] = {
                    "heading": sec["heading"],
                    "content": sec["content"],
                }
                break
        if key not in extracted:
            extracted[key] = None

    try:
        rel = str(p.relative_to(root))
    except ValueError:
        rel = str(p)

    return json_dict({
        "doc_path": rel,
        "sections_found": len(sections),
        "extracted": extracted,
    })


def skill_read(name: str) -> JsonDict:
    """Read a skill's full SKILL.md content by name.

    Searches project skills (.projio/skills/) first, then skills shipped by
    installed packages (see ``package_skill_dirs``), then ecosystem skills
    bundled with projio. Returns the skill's metadata and full markdown body.
    """
    root = get_project_root()
    layout = load_layout(root)

    # Search project skills first, then bundled package skills
    project_path = layout.resolve(root, "skills") / name / "SKILL.md"
    bundled_path = _BUNDLED_SKILLS_DIR / name / "SKILL.md"

    package_paths = [d / name / "SKILL.md" for _, d in package_skill_dirs()]
    candidates = [project_path, *package_paths, bundled_path]
    skill_path = next((p for p in candidates if p.exists()), None)
    if skill_path is None:
        return json_dict({"error": f"Skill not found: {name!r}"})

    text = skill_path.read_text(encoding="utf-8", errors="ignore")
    fm = _parse_yaml_frontmatter(text)

    try:
        rel = str(skill_path.relative_to(root))
    except ValueError:
        rel = str(skill_path)

    return json_dict({
        "name": fm.get("name", name),
        "description": fm.get("description", ""),
        "path": rel,
        "content": text,
    })


def _parse_skill_md(skill_md: Path, root: Path | None) -> dict[str, Any] | None:
    """Parse a single SKILL.md and return its metadata, or None on failure."""
    try:
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    fm = _parse_yaml_frontmatter(text)
    name = fm.get("name", skill_md.parent.name)
    desc = fm.get("description", "")
    if isinstance(desc, str):
        desc = " ".join(desc.split())
    short = ""
    meta = fm.get("metadata", {})
    if isinstance(meta, dict):
        short = meta.get("short-description", "")
    path = str(skill_md.relative_to(root)) if root and skill_md.is_relative_to(root) else str(skill_md)
    return {"name": name, "description": short or desc, "full_description": desc, "path": path}


def _one_line(text: str, limit: int = 160) -> str:
    """The first sentence of *text*, at most *limit* characters."""
    text = " ".join(str(text or "").split())
    m = re.match(r"(.+?[.!?])(?:\s+[A-Z(]|$)", text)
    first = m.group(1) if m else text
    return first if len(first) <= limit else first[: limit - 1].rstrip() + "…"


def _discover_skills(root: Path, layout: Layout | None = None) -> list[dict[str, Any]]:
    """Scan project skills directory and projio ecosystem skills for SKILL.md files."""
    if layout is None:
        layout = load_layout(root)
    seen_names: set[str] = set()
    skills: list[dict[str, Any]] = []

    # 1. Project-level skills (take precedence)
    project_dir = layout.resolve(root, "skills")
    if project_dir.is_dir():
        for skill_md in sorted(project_dir.glob("*/SKILL.md")):
            entry = _parse_skill_md(skill_md, root)
            if entry:
                seen_names.add(entry["name"])
                skills.append(entry)

    # 2. Skills shipped by installed packages (e.g. biblio's wiki skills)
    for pkg, skills_dir in package_skill_dirs():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            entry = _parse_skill_md(skill_md, None)
            if entry and entry["name"] not in seen_names:
                entry["source"] = f"package:{pkg}"
                seen_names.add(entry["name"])
                skills.append(entry)

    # 3. Bundled skills shipped with the projio package (skip if project overrides)
    if _BUNDLED_SKILLS_DIR.is_dir():
        for skill_md in sorted(_BUNDLED_SKILLS_DIR.glob("*/SKILL.md")):
            entry = _parse_skill_md(skill_md, None)
            if entry and entry["name"] not in seen_names:
                entry["source"] = "bundled"
                skills.append(entry)

    return skills


def _discover_workflow_prompts(root: Path, layout: Layout | None = None) -> list[dict[str, Any]]:
    """Scan for projio workflow prompts shipped with the package."""
    if layout is None:
        layout = load_layout(root)
    prompts: list[dict[str, Any]] = []
    # Check for workflow prompts in project docs (projio itself or a project
    # that copied them in)
    workflows_dir = layout.resolve(root, "docs") / "prompts" / "workflows"
    if not workflows_dir.is_dir():
        # Try the installed projio package location
        try:
            import projio
            pkg_root = Path(projio.__file__).resolve().parent.parent.parent
            workflows_dir = pkg_root / "docs" / "prompts" / "workflows"
        except Exception:
            pass
    if not workflows_dir.is_dir():
        return prompts
    _WHEN_TO_USE: dict[str, str] = {
        "session-bootstrap": "Start of every session — gather context, determine phase",
        "explore-idea": "New analysis idea — capture, discover code, search literature, decide",
        "implement-feature": "Decision exists — implement, test, notebook demo",
        "integrate-pipeline": "Code validated — operationalize as pipeline",
        "validate-and-deploy": "Pipeline integrated — pre-flight, execute, deploy",
    }
    for md in sorted(workflows_dir.glob("*.md")):
        if md.name.lower() == "readme.md":
            continue
        slug = md.stem
        prompts.append({
            "name": slug,
            "when": _WHEN_TO_USE.get(slug, ""),
            "path": str(md.relative_to(root)) if md.is_relative_to(root) else str(md),
        })
    return prompts


def projio_init(
    root: str = "",
    kind: str = "generic",
    profile: str = "",
) -> JsonDict:
    """Scaffold a .projio workspace inside a project directory.

    Creates .projio/config.yml, projio.mk, directory structure, and
    optional subsystem scaffolding (biblio, codio, pipeio, etc.).

    Idempotent: only writes missing files.

    Args:
        root: Project directory. Empty = current project root.
        kind: Project kind — one of 'generic', 'tool', 'study'.
        profile: Optional subsystem profile — 'research' (notio+biblio+indexio)
            or 'full' (all subsystems). Empty = no profile.
    """
    from pathlib import Path as _Path
    try:
        from projio.init import scaffold, KIND_CHOICES, PROFILES

        if kind not in KIND_CHOICES:
            return json_dict({"error": f"Unknown kind: {kind!r}. Choose from: {KIND_CHOICES}"})
        if profile and profile not in PROFILES:
            return json_dict({"error": f"Unknown profile: {profile!r}. Choose from: {list(PROFILES)}"})

        target = _Path(root).expanduser().resolve() if root else get_project_root()
        scaffold(target, kind=kind, profile=profile or None)

        return json_dict({
            "root": str(target),
            "kind": kind,
            "profile": profile or None,
            "config_path": str(target / ".projio" / "config.yml"),
        })
    except Exception as exc:
        return json_dict({"error": str(exc)})


def ecosystem_status() -> JsonDict:
    """One-shot health check across all projio subsystems.

    Checks: biblio (main.bib exists, citekey count), codio (catalog entry count,
    validation), notio (note count), pipeio (registry validity, contracts validity,
    flow/mod counts), figio (figure count), and indexio (corpus count). Returns
    structured results per subsystem with an overall healthy flag, and
    ``opt_in_tools``: whether each opt-in MCP tool group (present, figio, codio)
    is on, limited to the tools ``PROJIO_MCP_TOOLS`` names, or off.
    """
    import yaml as _yaml
    root = get_project_root()

    try:
        from projio.init import load_projio_config
        cfg = load_projio_config(root)
    except FileNotFoundError:
        return json_dict({"error": "No .projio/config.yml found"})

    layout = Layout.from_config(cfg)

    subsystems: dict[str, Any] = {}
    overall_healthy = True

    # --- biblio ---
    biblio_cfg = cfg.get("biblio", {}) or {}
    if biblio_cfg.get("enabled", False):
        bib_status: dict[str, Any] = {"enabled": True}
        merged_bib = root / ".projio" / "biblio" / "merged.bib"
        compiled_bib = root / ".projio" / "render" / "compiled.bib"
        # Fall back to legacy path
        if not merged_bib.exists():
            legacy_bib = root / "bib" / "main.bib"
            if legacy_bib.exists():
                merged_bib = legacy_bib
        bib_status["merged_bib_exists"] = merged_bib.exists()
        bib_status["compiled_bib_exists"] = compiled_bib.exists()
        if merged_bib.exists():
            try:
                import re as _re
                text = merged_bib.read_text(encoding="utf-8")
                entries = _re.findall(r"@\w+\{(\w+)", text)
                bib_status["citekey_count"] = len(entries)
            except Exception:
                bib_status["citekey_count"] = "unknown"
        # Check bib_sources staleness
        if compiled_bib.exists():
            compiled_mtime = compiled_bib.stat().st_mtime
            stale_sources = []
            for src_rel in [".projio/biblio/merged.bib", ".projio/pipeio/modkey.bib"]:
                src = root / src_rel
                if src.exists() and src.stat().st_mtime > compiled_mtime:
                    stale_sources.append(src_rel)
            if stale_sources:
                bib_status["compiled_stale"] = True
                bib_status["stale_sources"] = stale_sources
            else:
                bib_status["compiled_stale"] = False
        subsystems["biblio"] = bib_status
    else:
        subsystems["biblio"] = {"enabled": False}

    # --- codio ---
    codio_cfg = cfg.get("codio", {}) or {}
    if codio_cfg.get("enabled", False):
        codio_status: dict[str, Any] = {"enabled": True}
        try:
            from codio import load_config as codio_load_config, Registry as CodioRegistry  # type: ignore[import]
            c_cfg = codio_load_config(root)
            c_reg = CodioRegistry(config=c_cfg)
            libs = c_reg.list()
            codio_status["library_count"] = len(libs)
            validation = c_reg.validate()
            codio_status["valid"] = validation.valid
            if validation.errors:
                codio_status["errors"] = validation.errors
                overall_healthy = False
            if validation.warnings:
                codio_status["warnings"] = validation.warnings
        except ImportError:
            codio_status["available"] = False
        except Exception as exc:
            codio_status["error"] = str(exc)
        subsystems["codio"] = codio_status
    else:
        subsystems["codio"] = {"enabled": False}

    # --- notio ---
    notio_cfg = cfg.get("notio", {}) or {}
    if notio_cfg.get("enabled", False):
        notio_status: dict[str, Any] = {"enabled": True}
        notes_dir = root / (notio_cfg.get("notes_dir", "notes") or "notes")
        note_count = 0
        if notes_dir.exists():
            note_count = sum(1 for _ in notes_dir.rglob("*.md"))
        # Also count notes from layout.notes (if different from notes_dir)
        layout_notes = layout.resolve(root, "notes")
        if layout_notes != notes_dir and layout_notes.exists():
            note_count += sum(1 for _ in layout_notes.rglob("*.md") if _.name != "index.md")
        notio_status["note_count"] = note_count
        subsystems["notio"] = notio_status
    else:
        subsystems["notio"] = {"enabled": False}

    # --- pipeio ---
    pipeio_cfg = cfg.get("pipeio", {}) or {}
    if pipeio_cfg.get("enabled", False):
        pipeio_status: dict[str, Any] = {"enabled": True}
        registry_path = pipeio_cfg.get("registry_path", "")
        if registry_path:
            reg_file = root / registry_path
            if reg_file.exists():
                try:
                    reg_data = _yaml.safe_load(reg_file.read_text(encoding="utf-8")) or {}
                    flows = reg_data.get("flows", {})
                    pipeio_status["flow_count"] = len(flows)
                    total_mods = sum(
                        len(f.get("mods", {})) for f in flows.values() if isinstance(f, dict)
                    )
                    pipeio_status["mod_count"] = total_mods
                except Exception as exc:
                    pipeio_status["registry_error"] = str(exc)

        try:
            from pipeio.mcp import mcp_registry_validate, mcp_contracts_validate  # type: ignore[import]
            rv = mcp_registry_validate(root)
            pipeio_status["registry_valid"] = rv.get("valid", False)
            if not rv.get("valid", True):
                overall_healthy = False
                pipeio_status["registry_errors"] = rv.get("errors", [])
            cv = mcp_contracts_validate(root)
            pipeio_status["contracts_valid"] = cv.get("valid", False)
            if not cv.get("valid", True):
                overall_healthy = False
        except ImportError:
            pipeio_status["available"] = False
        except Exception as exc:
            pipeio_status["validation_error"] = str(exc)

        subsystems["pipeio"] = pipeio_status
    else:
        subsystems["pipeio"] = {"enabled": False}

    # --- figio ---
    figio_cfg = cfg.get("figio", {}) or {}
    if figio_cfg.get("enabled", False):
        figio_status: dict[str, Any] = {"enabled": True}
        try:
            from projio.mcp.figio import figio_figure_list
            fl = figio_figure_list()
            if isinstance(fl, dict) and "figures" in fl:
                figio_status["figure_count"] = len(fl["figures"])
            elif isinstance(fl, dict) and "error" not in fl:
                figio_status["figure_count"] = 0
        except Exception:
            figio_status["available"] = False
        subsystems["figio"] = figio_status
    else:
        subsystems["figio"] = {"enabled": False}

    # --- indexio ---
    indexio_cfg = cfg.get("indexio", {}) or {}
    indexio_status: dict[str, Any] = {}
    persist_dir = indexio_cfg.get("persist_dir", "")
    if persist_dir:
        persist_path = root / persist_dir
        indexio_status["index_exists"] = persist_path.exists()
    try:
        from projio.mcp.rag import corpus_list
        cl = corpus_list()
        if isinstance(cl, dict) and "corpora" in cl:
            indexio_status["corpus_count"] = len(cl["corpora"])
    except Exception:
        pass
    # Staleness detection via status manifest + source snapshots
    try:
        from projio.mcp.rag import _resolve_update_sources
        from indexio.build import load_status_manifest
        if persist_dir:
            manifest = load_status_manifest(root / persist_dir)
            if manifest is not None:
                indexio_status["built_at"] = manifest.get("built_at", "")
            stale_sources = _resolve_update_sources()
            indexio_status["stale"] = len(stale_sources) > 0
            if stale_sources:
                indexio_status["stale_sources"] = stale_sources
                overall_healthy = False
            else:
                indexio_status["stale"] = False
    except Exception:
        pass
    subsystems["indexio"] = indexio_status

    # --- opt-in MCP tool groups (toolset.OPT_IN): on, named tools only, or off for this server ---
    try:
        import os as _os
        from projio.mcp import toolset
        opt_in: dict[str, Any] = toolset.opt_in_state(_os.environ.get(toolset.ENV_VAR, ""),
                                                      toolset.enabled_packages(root))
        opt_in["how_to_enable"] = (f"<group>: {{enabled: true}} in .projio/packages.yml, "
                                   f"or name the group or its tools in {toolset.ENV_VAR}")
    except Exception as exc:  # never fail the health check over this
        opt_in = {"error": str(exc)}

    return json_dict({
        "project_name": cfg.get("project_name", root.name),
        "root": str(root),
        "healthy": overall_healthy,
        "subsystems": subsystems,
        "opt_in_tools": opt_in,
    })


def project_context() -> JsonDict:
    """Structured snapshot of the project: config, README excerpt, key paths.

    Reads .projio/config.yml and the project README.
    """
    root = get_project_root()
    try:
        from projio.init import load_projio_config
        cfg = load_projio_config(root)
    except FileNotFoundError:
        cfg = {}

    readme_excerpt = ""
    for name in ("README.md", "README.rst", "README.txt", "README"):
        readme_path = root / name
        if readme_path.exists():
            text = readme_path.read_text(encoding="utf-8", errors="ignore")
            readme_excerpt = text[:2000]
            break

    # Code tier info
    code_tiers: dict[str, Any] = {}
    code_cfg = cfg.get("code", {}) or {}
    project_utils = code_cfg.get("project_utils", "")
    if project_utils:
        code_tiers["project_utils"] = project_utils

    # Discover core libraries from codio if available
    try:
        from codio import load_config as codio_load_config
        from codio import Registry as CodioRegistry
        codio_cfg = codio_load_config(root)
        codio_reg = CodioRegistry(config=codio_cfg)
        core_libs = []
        for lib in codio_reg.list():
            role = getattr(lib, "role", "") or ""
            if role == "core" or (not role and lib.kind == "internal"):
                core_libs.append({
                    "name": lib.name,
                    "import": getattr(lib, "runtime_import", lib.name) or lib.name,
                    "path": lib.path,
                    "role": role or "core",
                })
        if core_libs:
            code_tiers["core_libraries"] = core_libs
    except Exception:
        pass

    # Flow count from pipeio registry
    pipeio_cfg = cfg.get("pipeio", {}) or {}
    registry_path = pipeio_cfg.get("registry_path", "")
    if registry_path:
        reg_file = root / registry_path
        if reg_file.exists():
            try:
                import yaml
                reg_data = yaml.safe_load(reg_file.read_text(encoding="utf-8")) or {}
                flows = reg_data.get("flows", {})
                code_tiers["flow_count"] = len(flows)
            except Exception:
                pass

    payload: dict[str, Any] = {
        "project_name": cfg.get("project_name", root.name),
        "description": cfg.get("description", ""),
        "root": str(root),
        "config": cfg,
        "readme_excerpt": readme_excerpt,
    }
    if code_tiers:
        payload["code_tiers"] = code_tiers
    return json_dict(payload)


def runtime_conventions() -> JsonDict:
    """The project's commands: projio/notio routine commands, pixi tasks and envs, and (legacy) Makefile vars."""
    root = get_project_root()
    makefile = root / "Makefile"
    exists = makefile.exists()
    vars_ = resolve_makefile_vars()
    command_keys = {
        "python": "PYTHON",
        "datalad": "DATALAD",
        "mkdocs": "MKDOCS",
        "projio": "PROJIO",
    }
    commands = {
        name: _expand(vars_[key], vars_)
        for name, key in command_keys.items()
        if key in vars_
    }
    payload: dict[str, Any] = {
        "makefile": {
            "path": str(makefile.relative_to(root)) if exists else "Makefile",
            "exists": exists,
        },
        "vars": vars_,
        "commands": commands,
    }
    # CLI-first projects (docs/how-to/task-running.md): the routine projio/notio
    # commands, the runner, and the pixi tasks and environments.
    try:
        from projio.init import _resolve_task_runner, project_commands
        from projio.runners import resolve_runner
        payload["task_runner"] = _resolve_task_runner(root)
        payload["runner"] = resolve_runner(root)
        payload["project_commands"] = [{"command": c, "does": d} for c, d in project_commands(root)]
    except Exception:
        pass
    manifest = root / "pixi.toml"
    if manifest.is_file():
        try:
            import tomllib
            data = tomllib.loads(manifest.read_text(encoding="utf-8"))
            tasks = dict(data.get("tasks", {}) or {})
            for feat, body in (data.get("feature", {}) or {}).items():
                for name, task in ((body or {}).get("tasks", {}) or {}).items():
                    tasks.setdefault(name, task)
            payload["pixi"] = {
                "tasks": {k: (v if isinstance(v, str) else (v or {}).get("cmd", "")) for k, v in tasks.items()},
                "environments": ["default", *((data.get("environments", {}) or {}).keys() - {"default"})],
                "run": "pixi run [-e <env>] <task or command>",
            }
        except Exception:
            pass
    return json_dict(payload)


def agent_instructions() -> JsonDict:
    """Return agent execution context: tool routing table and workflow conventions.

    This is the dynamic equivalent of the CLAUDE.md tool routing section.
    Worklog and other orchestrators should call this before dispatching
    prompts to get project-aware agent instructions.

    Includes:
    - Generated CLAUDE.md instructions (tool routing, conventions)
    - Available project skills from .projio/skills/
    - Workflow prompts for the research grand routine
    """
    root = get_project_root()
    # Check if projio is actually configured for this project
    projio_dir = root / ".projio"
    if not projio_dir.is_dir():
        return json_dict({"error": "projio not configured (no .projio directory)"})

    try:
        from projio.init import _generate_claude_md, _load_packages

        packages = _load_packages(root).get("packages", {})
        enabled = [
            name for name, entry in packages.items()
            if entry.get("enabled", False)
        ]
        instructions = _generate_claude_md(root)
    except Exception as exc:
        return json_dict({"error": str(exc)})

    payload: dict[str, Any] = {
        "project_root": str(root),
        "enabled_packages": enabled,
        "instructions": instructions,
    }

    # Discover project skills
    layout = load_layout(root)
    skills = _discover_skills(root, layout)
    from projio.skills import disabled_skills, is_disabled
    disabled = disabled_skills(root)
    skills = [s for s in skills if not is_disabled(s["name"], disabled)]
    if skills:
        # name plus one line; skill_read(name) has the rest (docs/specs/skills-over-mcp.md §3)
        payload["skills"] = [{"name": s["name"], "description": _one_line(s.get("description", ""))}
                             for s in skills]
        from .skills_provider import SERVE_MCP, serve_mode
        note = ("Read a skill with skill_read(name). Clients with the MCP skills extension "
                "(Claude Code 2.1.331+) also list projio's skills natively")
        if serve_mode(root) == SERVE_MCP:
            note += " as projio:<name>; this project serves them over MCP (skills.serve: mcp)."
        else:
            note += " when the project sets skills.serve: mcp; here they are copied to .claude/skills/."
        payload["skills_note"] = note

    # Discover workflow prompts
    workflow_prompts = _discover_workflow_prompts(root, layout)
    if workflow_prompts:
        payload["workflow_prompts"] = workflow_prompts

    return json_dict(payload)

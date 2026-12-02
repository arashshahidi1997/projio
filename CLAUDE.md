# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What is Projio

Projio is a project-centric research assistance ecosystem that turns a repository into a queryable knowledge environment for humans and AI agents. It provides structured, machine-accessible knowledge layers over a repository by integrating code, papers, notes, design decisions, external libraries, and documentation through a unified MCP server interface.

Core design principle: **the repository is the primary unit of knowledge** — all project knowledge lives in or alongside the repo.

## Build & Development Commands

```bash
make dev          # Install projio + indexio editable with dev extras
make test         # Run pytest
make docs         # Build MkDocs site (strict)
make docs-serve   # Serve MkDocs locally
make build        # Build wheel and sdist
make check        # twine check on dist artifacts
make clean        # Remove build artifacts
make publish      # Publish to PyPI
make publish-test # Publish to TestPyPI
```

Without `make` (Windows or any platform):
```bash
pip install -e "packages/indexio[dev]" && pip install -e ".[dev,indexio,biblio,notio]"  # dev
python -m pytest tests -q                # test
python -m mkdocs build --strict          # docs
python -m mkdocs serve                   # docs-serve
python -m build                          # build
```

Run a single test:
```bash
PYTHONPATH=src python -m pytest tests/test_cli.py -q
```

## Architecture

### Ecosystem Components

Projio orchestrates six specialized subsystems, each managing a knowledge domain:

| Component | Domain | Description |
|-----------|--------|-------------|
| **indexio** (née texio) | retrieval | Domain-agnostic corpus indexing, chunking, embedding, semantic search |
| **biblio** | literature | Bibliography management, citekey resolution, paper context extraction |
| **notio** | notes + manuscripts | Structured project notes, idea capture; manuscript assembly & rendering via `notio.manuscript` subpackage |
| **codio** | code intelligence | Library registry, code reuse discovery, implementation strategy |
| **pipeio** | pipelines | Agent-facing pipeline authoring & discovery, contracts, notebook lifecycle |
| **figio** | figures | Declarative figure orchestration — FigureSpec YAML → panel rendering → SVG composition → PDF/PNG export |

These live as git submodules under `packages/` and are optional dependencies — the system degrades gracefully when any are absent.

The full paper production pipeline: **figio** (figures) + **biblio** (citations) + **notio/manuscript** (section assembly + pandoc render) = PDF/LaTeX.

### Source Layout

- `src/projio/cli.py` — CLI entry point (`projio` command), subcommand dispatch
- `src/projio/init.py` — Workspace scaffolding (three kinds: `generic`, `tool`, `study`)
- `src/projio/config.py` — Two-tier config: user (`~/.config/projio/config.yml`) merged with project (`.projio/config.yml`), project wins
- `src/projio/sync.py` — `projio sync`: auto-discover code/lib libraries → codio, detect code/utils → config, sync Lua filter + CSL files, generate pandoc-defaults.yaml, incrementally rebuild stale index sources (`--index` or `automation.index.on_sync`), install git hooks (`--install-hooks`)
- `src/projio/render.py` — `.projio/render.yml` loader: single source of truth for PDF engine, CSL, bibliography, bib_sources, Lua filter, conda env. Generates `.projio/render/pandoc-defaults.yaml`
- `src/projio/data/filters/include.lua` — Bundled Lua transclusion filter for Pandoc (handles `{% include-markdown %}` and `--8<--` markers). Copied to `.projio/filters/` during `projio sync`
- `src/projio/data/csl/` — Bundled CSL citation styles (apa, ieee, chicago-author-date, vancouver). Copied to `.projio/render/csl/` during `projio sync`
- `src/projio/site.py` — MkDocs build/serve/publish wrappers
- `src/projio/helpers/` — DataLad sibling management (GitHub/GitLab/RIA), auth diagnostics, credential inspection. All sibling commands are **preview-first** (show command, require `--yes` to execute)
- `src/projio/mcp/` — FastMCP server exposing unified tools across all subsystems

### MCP Server

The MCP server (`src/projio/mcp/server.py`) is the primary agent interface. It registers tools from each subsystem module:

- `mcp/rag.py` — `rag_query`, `rag_query_multi`, `corpus_list`, `indexio_build`, `indexio_sources_list`, `indexio_sources_sync` (via indexio)
- `mcp/biblio.py` — `paper_lookup` (citekey, DOI or author-year; project and pools), `biblio_job` (background docling, grobid, oa_fetch, digest jobs over the CLI, limited to keys), `biblio_status`, `biblio_ingest`, `biblio_compile`. The other 34 biblio tools are deprecated for one release (descriptions name the replacement). biblio is CLI-first: wiki, digests, quotes, fulltext, Zotero, locate and refs triage are `biblio` commands used through its skills. See [agent interface layers](docs/specs/agent-interface-layers.md)
- `mcp/notio.py` — `note_list`, `note_latest`, `note_search`, `notio_reindex`
- `mcp/manuscripto.py` — `manuscript_init`, `manuscript_list`, `manuscript_status`, `manuscript_build`, `manuscript_validate`, `manuscript_assemble`, `manuscript_figure_insert`, `manuscript_section_context`, `manuscript_overview`, `manuscript_cite_check`, `manuscript_figure_build_all`, `manuscript_diff`, `manuscript_cite_suggest`, `manuscript_journal_check`, `master_list`, `master_build`, `master_generate`
- `mcp/codio.py` (opt-in except `codio_func_doc`, see `OPT_IN` in `mcp/toolset.py`) — `codio_list`, `codio_get`, `codio_registry`, `codio_vocab`, `codio_validate`, `codio_discover`, `codio_rag_sync`, `codio_add` (with `role` param: core/shared/external), `codio_func_doc` (on by default: signature + docstring of an installed function, `env=` for a pixi/conda env)
- `mcp/figio.py` (opt-in: `.projio/packages.yml` `figio` or `PROJIO_MCP_TOOLS`) — `figio_figure_list`, `figio_inspect`, `figio_build`, `figio_validate`, `figio_edit_spec`, `figio_query_output`
- `mcp/pipeio.py` — ~60 tools across flow/mod/rule/config/notebook/docs/execution/paths. Notebook tools support multiple backends (jupytext percent-format and marimo) via a `NotebookBackend` protocol — format is per-notebook in `notebook.yml`. Key additions: `pipeio_target_paths`, `pipeio_dag_export` (SVG auto-writes to docs/), `pipeio_flow_audit` (read-only spec compliance check against [pipeline-docs.md](packages/pipeio/docs/specs/pipeio/pipeline-docs.md)), `pipeio_mod_audit`, `pipeio_mod_doc_refresh`, `pipeio_script_create`, `pipeio_nb_promote`, `pipeio_nb_move`, `pipeio_nb_extract` (extract figures from executed notebook — renamed from `pipeio_nb_report`), `pipeio_nb_validate` (structural validation for both formats), `pipeio_nb_open` (launch or attach to a headless marimo server, with dedupe), `pipeio_nb_watch` (marimo live editing), `pipeio_nb_snapshot` (execute marimo notebook and read cell outputs — agent's "eyes"), `pipeio_flow_report` (snakemake HTML report with size pre-flight — renamed from `pipeio_report`). No `pipe` parameter — flows addressed by name only. See `skill_read("pipeio-guide")` for full reference.
- `mcp/datalad.py` — `datalad_save`, `datalad_status`, `datalad_push`, `datalad_pull`, `datalad_siblings`
- `mcp/site.py` — `site_detect`, `site_build`, `site_deploy`, `site_serve`, `site_stop`, `site_list`
- `mcp/context.py` — `project_context`, `runtime_conventions`, `agent_instructions`, `module_context`, `skill_read`, `projio_init`, `ecosystem_status`, `permissions_sync`

Server is run via `python -m projio.mcp.server` with `PROJIO_ROOT` env var pointing to the target project.

### Agent Workflow Philosophy

Projio promotes **search before creation**: discover existing implementations, consult notes and literature, then make an explicit engineering decision (reuse, wrap, depend, or implement new). The MCP tools support this workflow by providing structured queries rather than raw file inspection.

### Skills

Skills are prompt-based workflow templates discoverable via `agent_instructions()` and readable via `skill_read(name)`. Three locations, in order of precedence:

- **Project skills** (per-project): `.projio/skills/{name}/SKILL.md` (or via `docs/prompts/skills/`)
- **Package skills**: shipped by an installed package and declared with the `projio.skills` entry point (`[project.entry-points."projio.skills"] biblio = "biblio.skills_bundle:skills_dir"`); ecosystem packages with a `<pkg>/skills/` folder are found without one. biblio ships `paper-text`, `literature-sourcing`, `zotero-add` (stable) and `wiki-ingest`, `wiki-synthesize`, `wiki-maintain`, `wiki-review`, `paper-scrutiny`, `biblio-batch-curate` (beta); since 0.4.0 `literature-sourcing` needs only the biblio CLI. See `projio.mcp.context.package_skill_dirs`.
- **Ecosystem skills** (bundled with projio): `src/projio/data/skills/{name}/SKILL.md`

`projio sync` writes every discovered skill into `.claude/skills/<name>/` as a native Claude Code skill (a stamped, gitignored copy; the project's own skill folders are never touched). The frontmatter `description` is what the agent sees to choose a skill, so it must say when to use it.

**To create a new ecosystem skill:** create `src/projio/data/skills/{name}/SKILL.md` with YAML frontmatter (`name`, `description`, `metadata.short-description`, `metadata.tags`, `metadata.tooling.mcp[].server`, `metadata.tooling.mcp[].tools`) followed by markdown body with sections: When to use, Workflow (numbered steps with MCP tool examples), Hard rules. Copy to `docs/prompts/skills/{name}/SKILL.md` for documentation site. Run `projio sync` to regenerate skill index. See `pipeio-nb-extract` or `marimo-session` skills as templates.

### Runtime Environment Convention

Projio-managed projects use two distinct environments, configured in `~/.config/projio/config.yml` under `runtime:`:

| Key | Env | Purpose |
|-----|-----|---------|
| `projio_python` | `projio` | Python used to run `projio` itself and project Python |
| `datalad_bin` | unset (bare `datalad` on PATH, e.g. a `pixi global` install) | DataLad + git-annex binary; set only to override |

The generated `.projio/projio.mk` substitutes these into `PROJIO ?=` and `DATALAD ?=`. `projio_python` takes precedence over `python_bin` for the `PROJIO` variable; `python_bin` still controls `PYTHON` for project code. Projects can override either key in their own `.projio/config.yml`.

**Runner selection (pixi / conda / none):** tools that shell out to compute binaries (snakemake for `pipeio_run`, `pipeio_dag_export`, `pipeio_flow_report`; pandoc; quarto) resolve the package manager via `projio.runners.resolve_runner`: (1) explicit `code.runner` (`"pixi"`, `"conda"`, `"none"`) → (2) `pixi.toml` in the project root → pixi → (3) legacy `code.conda_prefix` → conda → (4) `"none"`: bare commands from PATH (`uv tool` / `pixi global` installs). Conda is legacy compatibility only, never a default. The snakemake chain is: (1) explicit env override → (2) `SNAKEMAKE` Makefile variable → (3) `code.envs.default` → (4) pixi: `pixi run snakemake` → (5) `snakemake` on PATH → (6) bare `["snakemake"]`; no lab env names are hardcoded. With pixi the env is addressed as `pixi run [-e <env>] snakemake`; with conda as `conda run -n <env> snakemake`; a named env under `none` routes through pixi.

```yaml
# .projio/config.yml — runner selection
code:
  runner: pixi           # "pixi" | "conda" (legacy) | "none"; auto-detected if omitted
  envs:
    default: ""          # pixi environment name (omit for pixi default env), or conda env name
```

**Notebook execution:** pipeio supports two notebook backends, selected per-notebook via `format:` in `notebook.yml` (auto-detected when empty). Percent-format (jupytext): `pipeio_nb_exec` runs papermill from the MCP server's own Python (`projio` env), not from the project's `PYTHON`. The `-k` kernel flag controls which Jupyter kernel executes the cells. Marimo-format: `pipeio_nb_exec` runs `marimo run` directly on the `.py` file (no `.ipynb`, no kernel). `pipeio_nb_validate` runs `marimo check` for structural validation. `pipeio_nb_watch` launches `marimo edit --watch` for live human oversight of agent edits. `pipeio_nb_open` (CLI: `pipeio nb open <flow> <notebook>`) launches a detached `marimo edit --headless --no-token --host 0.0.0.0` on an auto-picked free port and returns `{url, host, port, pid, server_id, session_id, reused}`; `--no-token` is what puts the server in marimo's local registry so agents can discover it, and the dedupe check returns an already-running server rather than orphaning it. Marimo should be installed in the project's compute env — run `pixi run marimo edit notebook.py --watch` (pixi) or `conda run -n cogpy marimo edit notebook.py --watch` (conda) for interactive use.

### Sessions and the manager

Session titles start with `projio-`: work sessions are `projio-<unit> · <CODE> · <item>` with the kickoff's board code (units in `.projio/manager.yml`, e.g. `projio-core · PLUG · light marketplace`), opened with `projio-orient` plus the issue notes by id and closed with `session-wrap`. A standing `projio-manager` session may run alongside them: it reads incoming notes from other projects, handoffs and commits, and dispatches; it owns no code and pushes only when the user asks. Its procedure is the ecosystem skill `project-manager` (core, with helpers `incoming.py`, `round.py`, `procs.py`) plus the project skill `projio-manager` (adapter). Any project, projio or not, gets its manager from the ecosystem skill `manager-setup` (config `.projio/manager.yml` or `.claude/manager.yml`; the two skill folders are stdlib-only and copyable). Handoffs live in `docs/log/handoff/` (template `.projio/notio/templates/handoff.md`); the manager's own use `series: manager`. `session-wrap` sends the manager a three-line report when it runs.

### Claude Code Integration

Projio scaffolds `.claude/settings.json` with pre-approved tool permissions (including `mcp__projio__*`) and `.mcp.json` for the MCP server. Both files are gitignored via the `# >>> projio >>>` block. Use `projio git untrack` to stop tracking them if they were committed before being gitignored.

### Code Tiers and Codio

Projects organize code in three tiers with a promotion model (notebooks → scripts → utils → core library). Codio manages the library catalog with a `role` field that governs agent write access:

| Tier | Location | codio `role` | Description |
|------|----------|-------------|-------------|
| Core library | `code/lib/{name}/` | `core` | Dataset-agnostic, reusable. Agents may add code. |
| Project utils | `code/utils/` | — | Project-specific, cross-flow reusable (atlas overlays, brainstate I/O). Configured via `code.project_utils` in `.projio/config.yml`. |
| Flow scripts | `code/pipelines/{flow}/scripts/` | — | Snakemake wiring, one per rule. |

`projio sync` auto-discovers `code/lib/*/` and registers in codio with `role=core`, `kind=internal`. It also detects `code/utils/` and sets `code.project_utils` in config. The `project_context()` MCP tool returns the active code tier configuration.

Managed mirrors (third-party clones codio keeps for code reference) live in `.projio/codio/mirrors/`, gitignored and never committed; `repos.yml` keeps `url` + pinned `ref`, and `codio mirror sync` restores them on a fresh clone (`--update` pulls and re-pins).

Codio's five-layer architecture: physical code → catalog (with `role: core|shared|external`) → project profile → curated notes → MCP query tools. See `docs/specs/pipeio/code-tiers.md` for the full spec.

### Bibliography Architecture

Projects separate human-managed bibliography sources from generated artifacts. See `docs/specs/biblio/bib-architecture.md` for the full spec.

```
bib/
  srcbib/         # Zotero exports (human-managed .bib files)
  articles/       # PDFs
  derivatives/    # docling, grobid, openalex outputs

.projio/
  render.yml                        # render config (human-edited)
  render/
    compiled.bib                    # biblio_compile output — single bib for pandoc + mkdocs
    pandoc-defaults.yaml            # generated from render.yml
    csl/                            # CSL styles shipped by projio
  biblio/
    merged.bib                      # biblio_merge intermediate
    biblio.yml, library.yml         # biblio config (moved from bib/config/)
    logs/                           # merge/quality/duplicate logs
  pipeio/
    modkey.bib                      # pipeio_modkey_bib intermediate
```

Compilation pipeline: `srcbib/*.bib → biblio_merge → merged.bib` + `pipeio_modkey_bib → modkey.bib` → `biblio_compile → compiled.bib`.

`render.yml` declares `bib_sources` (list of intermediate .bib files) and `bibliography` (final compiled output). Missing sources are skipped gracefully.

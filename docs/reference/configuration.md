# Configuration

## Config files

| File | Purpose |
|------|---------|
| `.projio/config.yml` | Project-level configuration (required) |
| `~/.config/projio/config.yml` | User-level defaults (optional) |

User config is merged with project config using deep merge. Project values take precedence.

The user config path respects `XDG_CONFIG_HOME`.

## Config schema

```yaml
project_name: my-project
project_kind: generic     # generic | tool | study
description: ""

indexio:
  config: .indexio/config.yaml
  persist_dir: .projio/index

biblio:
  enabled: true
  config: bib/config/biblio.yml

notio:
  enabled: true
  notes_dir: notes/

codio:
  enabled: true
  catalog_path: .codio/catalog.yml
  profiles_path: .codio/profiles.yml
  notes_dir: docs/reference/codelib/libraries/

pipeio:
  enabled: false                 # enable when project has pipelines
  registry_path: .pipeio/registry.yml
  pipelines_dir: code/pipelines  # where to scan for flows

runtime:
  python_bin: null              # absolute path to Python binary (for MCP config generation)

site:
  framework: mkdocs
  output_dir: site
  base_port: 8000
  host: "127.0.0.1"
  mkdocs:
    config_file: mkdocs.yml
    site_dir: site
  sphinx:
    source_dir: docs
    build_dir: docs/_build/html
  vite:
    app_dir: .
    build_dir: site
  chatbot:
    enabled: false
    backend_url: null
    host: "127.0.0.1"
    port: 9100
    title: "Docs Assistant"
    storage_key: "my-project_chat_v1"

automation:
  index:
    on_sync: false           # rebuild stale index sources during projio sync
    background: true         # run index rebuild in background (default: true)

helpers:
  sibling:
    github:
      sibling: github
      credential: github
      project_template: "{project_name}"
    gitlab:
      sibling: gitlab
      credential: gitlab
      project_template: "{project_name}"
    ria:
      sibling: origin
      alias_strategy: basename
      storage_url: ria+file:///path/to/ria-store
      shared: group
  docs:
    mkdocs:
      enabled: false
```

## Runtime config

The `runtime` section configures how projio tools are invoked externally.

| Key | Purpose |
|-----|---------|
| `runtime.python_bin` | Absolute path to the Python binary used by `projio mcp-config` to generate `.mcp.json`. Usually unnecessary: it falls back to `sys.executable`, i.e. the env the `projio` CLI runs in (e.g. a `uv tool install`). Set it only when the MCP server must run from a different env. |

## Code & runner config

The `code` section configures how pipeio invokes snakemake and resolves project environments.

```yaml
code:
  runner: pixi           # "pixi" | "conda" (legacy) | "none"; auto-detected if omitted
  envs:
    default: compute     # environment name for snakemake / notebook execution
    docs: docs-env       # optional: environment for mkdocs
    datalad: ""          # optional, legacy: environment for datalad; leave empty to use `datalad` on PATH
  conda_prefix: /opt/conda  # optional: absolute path to conda installation (for conda runner)
```

| Key | Purpose |
|-----|---------|
| `code.runner` | Package manager used to wrap snakemake / pandoc / quarto invocations: `"pixi"`, `"conda"` (legacy) or `"none"` (bare commands from PATH). When omitted: `pixi.toml` in the project root → pixi; `code.conda_prefix` set → conda; otherwise none. |
| `code.envs.default` | Environment name passed to the runner. For conda: `conda run -n <name> snakemake`. For pixi: `pixi run -e <name> snakemake` (omit or leave empty for pixi's default environment). |
| `code.envs.docs` | Optional environment for documentation builds. |
| `code.envs.datalad` | Optional, legacy. Environment for DataLad operations. Leave unset to use `datalad` and `git-annex` from PATH (for example `pixi global install datalad`, which also brings git-annex and the RIA special remotes). |
| `code.conda_prefix` | Absolute path to the conda envs directory. Used with `code.envs.*` to resolve binary paths. Not needed for pixi projects. |

## Ecosystem sections

Each ecosystem package has a top-level section (`indexio`, `biblio`, `notio`, `codio`) with an `enabled` flag. Setting `enabled: false` prevents that subsystem's MCP tools from being registered.

### `questio`

questio has no package of its own and is on by default. A project that plans
another way (say a hypothesis registry and per-thread state docs) turns it off:

```yaml
questio:
  enabled: false
```

Then `projio sync` prints `[-] questio: disabled (config)` and writes nothing
under `docs/plan/`, `questio_docs_collect` (MCP tool and `projio questio docs`)
returns `{"questio": "disabled (config)"}` without touching `docs/plan/`, and
sync stops adding the `Plan` include to `mkdocs.yml`. An existing `docs/plan/`
is left as it is; delete it when you no longer want it (sync then removes the
include it wrote). The deliverables indexes below keep being generated.

### Deliverables indexes

`docs/deliverables/{index,reports/index,presentations/index,posters/index}.md`
and `docs/deliverables/mkdocs.yml` are generated by their own `projio sync`
step, independent of questio. The step runs when `docs/deliverables/index.md`
is a generated page (it carries `auto-generated by questio_docs_collect`), or
when questio is on and `plan/questions.yml` exists. A page without that marker
is treated as hand-written and never overwritten.

### `skills`

```yaml
skills:
  disabled: [questio-*, rag-query]   # names or globs: not synced to .claude/skills/, not listed
  lint:
    retired: [old_helper]            # names `projio sync --check` flags in skill text
```

Turning the questio skills off does not stop sync from generating questio's
pages; use `questio.enabled: false` for that.

#### Serving skills over MCP (`skills.serve`, beta)

```yaml
skills:
  serve: mcp        # files (default) | mcp
```

`files` (the default) delivers skills as before: `projio sync` copies each one
into `.claude/skills/<name>/`.

`mcp` makes projio's MCP server serve the skills through the MCP skills
extension (SEP-2640). Claude Code 2.1.331 or later lists them as
`projio:<name>` (for example `/projio:session-wrap`), and `projio sync` stops
copying them, so each skill has one delivery. The server is restarted to pick
up the change (restart Claude Code or reconnect the server with `/mcp`). The
FastMCP behind the server must be 4.2 or later (projio pins it).

- Served: the same skills `skill_read` finds (project `.projio/skills/` first,
  then skills of installed packages such as biblio, then projio's own), minus
  `skills.disabled`. Deprecated skills and the questio skills are never served;
  sync keeps copying them unless they are disabled.
- A second projio server entry in `.mcp.json` with `PROJIO_MCP_TOOLS` set
  (the shared-lab entry) serves no skills unless its list names `skills`.
  `PROJIO_MCP_TOOLS=-skills` turns serving off for any entry.
- Claude Code shows MCP skills only in interactive sessions (not `claude -p`),
  and on a Team or Enterprise plan only after the organization turns them on
  (`disableDirectMcpSkills: false` in managed settings). Where they are off,
  `mcp` leaves the agent with no copy of the served skills: keep `files`.
- Clients without the skills extension (Codex, older Claude Code) do not see
  served skills; `skill_read(name)` still reads any of them.
- `projio skills usage` counts `projio:<name>` under `<name>` and marks it `served`.

**The portable skills twice.** The server also serves the ten portable skills
(`always-complete`, `analysis-log`, `analysis-orientation`, `board-meeting`,
`desk-housekeeping`, `good-morning`, `good-night`, `manager-setup`,
`project-manager`, `session-wrap`). A project that also has the
`projio-workflow` plugin enabled then sees each of them twice, as
`projio-workflow:<name>` and as `projio:<name>`. To keep only the plugin's
copy, disable them for projio:

```yaml
skills:
  serve: mcp
  disabled: [always-complete, analysis-log, analysis-orientation,
             board-meeting, desk-housekeeping, good-morning, good-night,
             manager-setup, project-manager, session-wrap]
```

To keep only the served copy instead, disable the plugin for the project
(`"projio-workflow@projio": false` under `enabledPlugins` in
`.claude/settings.json`).

## Helper config

The `helpers.sibling` section provides defaults for `projio sibling` commands. Values here are used when CLI flags are not provided.

Credential names (e.g., `github`, `gitlab-lrz`) can safely live in `.projio/config.yml`. Actual secrets should remain in DataLad's credential store or environment variables.

## Site chatbot config

`site.chatbot` controls whether `projio site build` / `projio site serve` inject the `indexio` chatbot widget into supported site frameworks.

- `site.framework` lets `projio` treat `mkdocs`, `sphinx`, and `vite` as explicit first-class site modes
- `site.output_dir` is the shared output location concept; by default this is `site/` for MkDocs and Vite
- `site.mkdocs`, `site.sphinx`, and `site.vite` hold framework-specific paths
- `enabled: true` turns the integration on
- for `projio site serve`, MkDocs sites can auto-start an `indexio` backend locally if `backend_url` is unset
- for `projio site build`, set `backend_url` to the deployed chatbot server URL if you want the static site to include the widget
- MkDocs chatbot injection is supported today; Sphinx and Vite do not currently get chatbot injection

## Automation config

The `automation` section controls automatic maintenance tasks during `projio sync`.

### `automation.index`

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `on_sync` | bool | `false` | Run `indexio_build(update=True)` during `projio sync` to rebuild stale sources |
| `background` | bool | `true` | Run the index rebuild in a background process (non-blocking) |

When `on_sync` is `true`, each `projio sync` invocation checks which indexio sources have changed files (by comparing mtime and size against the last build manifest) and only re-indexes those sources. Sources that are up to date are skipped.

The CLI flags `--index` and `--no-index` override this config for a single invocation.

To automatically rebuild the index after every git commit, run:

```bash
projio sync --install-hooks
```

This installs a lightweight `.git/hooks/post-commit` that runs `projio sync --index` in the background.

## Managed ignores

`projio init` also maintains a dedicated `projio` block in `.gitignore` for generated site artifacts and runtime files, including `site/`, `.projio/site/`, `.projio.mkdocs.yml`, and framework-specific build directories where relevant.

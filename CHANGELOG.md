# Changelog

## Unreleased

### Added
- **projio-workflow 0.8.0**: the manager routines join the plugin (MGSK, board meeting 2026-12-03): `good-night` (collect each manager's Recommended now, keep what can run unattended, B-after-A on shared files, ask, start within the app's caps with cards for the rest, kickoff files via `round.py kickoff check|start`, tell the managers), `good-morning` (verify the night against commits, stalled vs stuck with resume, batched decisions relayed as `decision · <project> · …`, starts that could not happen remotely, push choices, a digest of finished sessions before archiving, the day's steer), `board-meeting` (agenda from each manager's For the board, written opinions from invited managers, one batch for the user, each answer recorded by its owner) and `desk-housekeeping` (duplicate, retired and finished sessions, side sessions archived with their parent, misfiled ones; one question per category). Scope comes from a new `scope` key in the manager config (`role: project` by default, "inside one project"; `role: top` over the managers in `below` with name, root and ssh host; `above`, `peers`, `chair`, `sections`), in manager-setup's template and asked in its step 1. The core gains `boards.py`, reached as `round.py scope` and `round.py boards recommended|kickoff|forboard|decisions` (read-only, local roots or `host:path` over ssh, fence-aware so a prompt's own code block cannot split a kickoff), and a short Routines section. The shipped core, `session-wrap` and `kickoffs.py` no longer name a particular hub or machine. Test: `tests/test_manager_boards.py`.

### Changed
- **projio-workflow 0.7.1**: succession hands over nested sessions (SUCN, spec docs/specs/session-succession.md §4.1, approved 2026-12-03). Archiving a retired manager archived every session nested under it, and the app cannot reparent a session. Now, on `ready` and before the rename, the predecessor (`project-manager` Succession step 3, `session-wrap` Succeed step 5b) lists its own side sessions (`list_sessions(linked=true)`, `startedBy` itself, not the successor), detaches each live one (running or waiting; unsure counts as live) and sends their titles and states with `take the name` / `take the title`; done ones stay nested and go with the archive. A side session sharing a worktree cannot be detached: it is named to the user, who archives the predecessor only after it finishes. The successor puts them on its board's Sessions table (managers) or tracks them with `get_session` (work sessions); `manager-setup`'s successor kickoff says so. Hard rules and Guardrails gain the line.
- **projio-workflow 0.7.0**: session succession (SUCI, spec docs/specs/session-succession.md, approved 2026-12-02). A session whose context runs long starts its own successor, hands over its name and retires; the user pastes no kickoff. `session-wrap` gains step 8, Succeed (trigger "succeed" / "start your successor" in its description): wrap as usual, build the successor's kickoff from the handoff (temporary title `<title> · next`, `ready` / `take the title` handshake, the original `Verify:` and report lines), `start_session` (card by default, `user_asked` on the user's "succeed", card only in peer-opened turns), report `succeeded by <id>, same title` to the manager, then the title transfer: detach after `ready` on a plain checkout, never inside a worktree, rename to `<title> · retired YYYY-MM-DD`, send `take the title`. A context check at each commit (`get_usage`, at 60% or the adapter's `propose_at`, after a compaction, or on re-reading) proposes it once per signal. The `project-manager` core's "Stay lean, restart" becomes Succession (trigger, consent, the manager handoff, five steps with `· next` / `· retired` naming, `take the name` / `named`, Remote Control off only at the end, the handshake via an idle subscription, the old rename-and-`moved` flow as the fallback without `start_session`) with two Hard rules lines. `manager-setup`'s handoff template carries the successor and pasted kickoff variants; the adapter template an optional dated `Succession: propose_at <percent>` line. `round.py kickoff succeed <CODE> --session <id>` records the successor on a started kickoff (old id to `previous_sessions`, `succeeded_at`, status stays started). Test: `tests/test_kickoffs.py`.

### Added
- **Skills over MCP (beta, SKSRV)**: with `skills.serve: mcp` in `.projio/config.yml` (default `files`), projio's MCP server serves the project's skills through the MCP skills extension (SEP-2640; docs/specs/skills-over-mcp.md). Claude Code 2.1.331+ lists them as `projio:<name>`. New module `projio.mcp.skills_provider`: the same three roots and precedence as `skill_read` (project, package skills, bundled), `skills.disabled` applied, `__pycache__`, `*.pyc` and hidden files left out, a folder whose frontmatter `name` differs from its folder skipped with a warning. Deprecated and questio skills are never served; the six portable skills are. Served only when `PROJIO_MCP_TOOLS` is unset, removal-only or names `skills` (`-skills` turns it off), so the shared-lab entry stays tool-only. `projio sync` stops copying served skills into `.claude/skills/`. `agent_instructions` lists skills as name plus one line with a `skills_note`; `projio skills usage` counts `projio:<name>` under `<name>` (status `served`). The duplicate case (the projio-workflow plugin plus serving on) and how to avoid it are in docs/reference/configuration.md and the plugin description. Tests: `tests/test_mcp_skills_provider.py`, including a server smoke test (tool list, `skill_read`) and a name-equals-folder check over every shipped skill.

### Changed
- **FastMCP 4.2**: `fastmcp>=4.2,<5` (was `>=2.0,<4`; mcp 2.x underneath, Python 3.11+). No tool changes: the 195 tools keep their schemas (measured in SMCP). The `biblio` and `all` extras need `biblio-tools>=0.5` (biblio's `biblio mcp` server ported to mcp 2), so biblio 0.5.0 must reach PyPI first. The projio uv tool env needs a reinstall.

### Changed
- **projio-workflow 0.6.1**: the skills say what they need (Agent Skills spec `compatibility:` field, CMPT, 2026-11-27). `project-manager` and `manager-setup` name the Claude desktop app for starting, naming and messaging sessions, Remote Control and the sidebar, and git plus Python 3.9+ for the board, handoffs and helpers; `session-wrap`, `analysis-log` and `analysis-orientation` name git (and Python for `threads.py`); `always-complete` needs none. The core gains a short Check your tools section, and each desktop-app step a one-line fallback: no `start_session`, the user pastes the kickoff and the manager records the session id they report; no `set_session_title`, ask the user to rename; no `SendMessage`, a note in the target's handoff or inbox folder; no Remote Control, tell the user the phone cannot reach the manager; no `AskUserQuestion`, a numbered list in chat. projio MCP tools are named fully qualified (`projio:note_resolve`) and listed in each skill's `metadata.tooling`; the app's own session tools keep the app's names. No per-host versions and no `engines` key in the plugin manifest yet. Test: `tests/test_marketplace.py` checks the field's bounds and that `projio sync` and `projio skills export` keep it.
- **projio-workflow 0.6.0**: four manager changes in the `project-manager` core. Lean verify (decided 2026-11-27): every kickoff carries a `Verify:` line (files expected to change, tests); when a session reports done the manager runs `git show --stat` on its commits against that line and flags unexpected or missing files and a missing test run to the user; a read-only verify subagent in fresh context only when that check flags something, the kickoff touches files other sessions edit, or the user asks. Manager handoff by name (2026-11-24): managers are addressed by exact name only, no session ids in a board, kickoff or memory, Sync lists names; a retiring manager renames itself `<prefix>manager · retired <date>` and turns its Remote Control off, the new one sends `moved · <prefix>manager · <machine>` to the cross-project manager, a retired session forwards stray messages once. Session home (2026-11-26): at a laptop the standing manager runs in the desktop app with Remote Control on, Remote Control listeners only start sessions from the phone, one standing manager per project; phone-side and extra-machine sessions are the one case the board records an id. `session-wrap` reports to the manager by name with the commit shas and test run; the `round.py board` skeleton, `manager-setup` and its adapter template follow. Kickoffs as data (KDAT, trial by inf-manager, decided 2026-11-26): optional `kickoffs.py` keeps one file per kickoff in `.scratch/kickoffs/<CODE>.md` (gitignored; frontmatter `code, title, unit, depends_on, status, session_id, started_at, rank, use_worktree, background`, the prompt as the body) with `round.py kickoff list|show [--json]|new|check|start --session|done|retire`; `kickoff check` and `start` run the collision guard (not proposed, unit dirty, another started kickoff in the unit; `--force` on the user's word), so starting is check → `start_session` → `kickoff start --session <id>`. When the folder has files, `round.py board` renders Delegate from them between auto markers (Recommended now with Running and Hold from `rank` and `depends_on`, then the kickoffs in the `### CODE · title` + tag line + ```text shape the worklog hub parses); closed kickoffs show as one `Closed:` line until the next manager handoff records them; `user:` dependencies are cleared by hand; the board never shows session ids. A board without kickoff files works as before. `parse_board` now matches a fence by its length, so a prompt with its own ``` block cannot split the board. `session-wrap` step 6 and the core's report-back: when the manager's name is not listed and the manager started the session (nested `start_session`), reply to the starter's session id before falling back to a note. Tests: `tests/test_kickoffs.py`.
- **projio-workflow 0.5.0**: a manager board's `## Decisions waiting for you` uses one line per open question, the format worklog's cross-project hub parses (adopted 2026-11-24): `- **<question>?** · <option A> / <option B> (rec. A) · YYYY-MM-DD`, with the date first asked, the project first on cross-project boards, context in indented sub-bullets, settled items after a plain `Recent answers:` paragraph or struck through, waits under Waiting on others, deferred items kept with `parked` as an option. In the `project-manager` core (Board, Decisions, Decision drill, Hard rules), the `round.py board` skeleton and the `manager-setup` adapter template.

### Added
- **projio-workflow 0.4.0**: two analysis-thread skills (docs/specs/study-template-defaults.md §5.2, §5.3), ported from pixecog and portable (git and the docs folder only). `analysis-orientation` (read-only): THREAD (where a thread stands, from its state doc `docs/analysis/<thread>/index.md`, with the notes and commits since its `state_as_of` watermark), NEXT (open O items across threads, ranked) and OVERVIEW, with the stdlib helper `threads.py`. `analysis-log`: RECORD (result note plus finding ID), SEED (new state doc; `docs/analysis/index.md` and `hypotheses.md` when missing) and UPDATE, with templates for the state doc, the thread index, the hypothesis registry and a result note.

### Deprecated
- **notio.present (decks)**: deprecated (docs/specs/notio/slim.md §7, 2026-11-24) and removed after the next notio release. The 15 `present_*` MCP tools are opt-in: they load only when `.projio/packages.yml` has `present: {enabled: true}` or `PROJIO_MCP_TOOLS` names `present` (or a `present_*` tool). Their descriptions, the generated agent instructions, the `literature-presentation` and `progress-report-deck` skills and the presentio docs point to Quarto reveal.js and the `quarto-talks` skill. `toolset.OPT_IN` is the general switch for opt-in groups.

### Fixed
- **projio-workflow 0.3.1**: the file inbox is off (one warning line) when `files_inbox` equals, sits inside or contains an `incoming.dirs` folder, so committed incoming notes in a folder named `inbox/` are neither gitignored nor listed as downloads.

### Changed
- **projio-workflow 0.3.0**: the plugin is versioned on its own (a release is a version bump, `projio skills export`, a push), so a manager-core update ships without a projio release. The `project-manager` core gains a Core updates section: each project's manager applies an update in its own project, reloads and confirms in one line; the owning project ships and announces it. It also adds the file inbox: `files_inbox` in the manager config (default `inbox`), listed first by `round.py` with a proposed move per file (nothing moves without the user's word, never into another project); `projio init` and `projio sync` create the folder and add it to the managed .gitignore block. 0.3.0 also carries the manager starting kickoffs with `start_session`, the `managers` sidebar section and `.scratch/` as the board's home.

## 0.2.0 — 2026-11-19

### Added
- **Skills as Claude Code skills**: `projio sync` writes every discovered skill into `.claude/skills/<name>/` with its description (a generated, read-only copy); `projio sync --check` reports drift and lints skill text; skills read env and run commands from the project; per-project `skills.disabled`; `projio skills usage` reports skill use from transcripts.
- **Package skills**: skills shipped by installed packages are discovered (the `projio.skills` entry point, e.g. biblio's).
- **Plugin marketplace**: the portable skills are shared as the `projio-workflow` plugin, versioned with projio, and exported as the light `projio-plugins` marketplace.
- **New ecosystem skills**: `project-manager` (core, with `incoming`, `round` and `procs` helpers and the manager board), `manager-setup` (any git project), `always-complete`, `literature-audit`, `projio-remotes`; `session-wrap` commits by path and reports to a running manager.
- **pixi as the environment runner** (`code.runner: pixi | conda | none`, auto-detected); conda kept as legacy compatibility.
- **CLI-first tasks**: `projio tasks`; no generated Makefile or Taskfile.
- **MCP**: `PROJIO_MCP_TOOLS` selects a reduced tool set per server entry; `pipeio_nb_open` (headless marimo server); existing projio/worklog server entries are pointed at the current runtime.
- **biblio group per the agent-interface spec**: `paper_lookup` and `biblio_job`; 34 biblio tools deprecated for one release (their descriptions name the replacement).
- `questio: {enabled: false}` turns off questio's plan pages; deliverables indexes are their own sync step.

### Changed
- Extras floors raised to the current releases: `indexio>=0.1.2`, `biblio-tools>=0.4.1`, `notio>=0.2.0`, `codio-tools>=0.2.0`, `pipeio>=0.2.0` (`projio[all]` installed packages months old).
- `fastmcp>=2.0,<4` (tested on fastmcp 3; fastmcp 4 is untested).

### Fixed
- `projio sync` refreshes the managed `.gitignore` block, and root-only entries are anchored.
- `projio sync`: multi-file pandoc defaults handled and render errors no longer abort sync; mkdocs `!include` only for sub-sites that exist.
- `corpus_list` counts without fetching all metadata.
- `note_create` / `note_update` accept YAML or dict fields (dates kept as strings) and return the note id.
- `pipeio_nb_publish` runs marimo in the project env.

## 0.1.3 — 2026-08-16

<!-- Detailed change descriptions live in docs/log/commit/ notes.
     CHANGELOG stays condensed — one line per feature, grouped by subsystem. -->

### Added

**pipeio** (notebooks + pipelines)
- Multi-backend notebook system — `NotebookBackend` protocol supporting jupytext percent-format and marimo reactive notebooks side by side, per-notebook `format:` field in `notebook.yml`
- `pipeio_nb_validate` tool — structural validation (percent: AST + import isolation; marimo: `marimo check`)
- `pipeio_nb_watch` tool — launch `marimo edit --watch` for live human oversight of agent edits
- `pipeio_nb_snapshot` tool — execute marimo notebook and return cell outputs (prints, errors, data) — agent's "eyes" for the `--watch` workflow
- `kind: interactive` notebook kind — marimo-only, persists by design, not promoted to scripts
- Marimo notebooks placed in workspace dir (not `.src/`) — the `.py` IS the human interface
- `pipeio_nb_create` accepts `format` param; `kind="interactive"` auto-selects marimo
- `pipeio_nb_extract` tool + `pipeio-nb-extract` skill — extract notebook results into flow-local reports with figures (renamed from `pipeio_nb_report` / `pipeio-report`; see [commit note](docs/log/commit/commit-arash-20260413-153016-000000.md))
- Size pre-flight in `pipeio_flow_report` — sums resolved target bytes before invoking `snakemake --report`, refuses above `max_embed_mb=200` with top-offenders list, warns above `warn_embed_mb=50`; motivated by pixecog `preprocess_motion` producing an 856 MB HTML from 640 MB of dense trajectory SVGs
- `pipeio_nb_move` tool — move a notebook between flows (files + registry update)
- `commit` note type in notio — structured change records with subsystem, commit_hash, files_created/modified fields
- `pipeio_flow_audit` tool + `pipeline-docs.md` spec — canonical flow documentation convention (`docs/index.md` section template, per-mod facet dirs, flow-root `CHANGELOG.md`), read-only compliance check, `ChangelogCollector` in `docs_collect`, richer `flow_new` scaffold. Pixecog migrated 0/8 → 7/8 compliant. See [commit note](docs/log/commit/commit-arash-20260413-175852-000000.md)
- **Delegation model** ([docs/explanation/delegation-model.md](docs/explanation/delegation-model.md)) — explicit engineering-vs-science boundary: pipeio flows own engineering (flows, DAGs, CHANGELOG), notio `result` notes own individual findings, `docs/deliverables/` owns narrative artifacts, questio binds them to research questions. Flow pages link to (not embed) results/deliverables. New frontmatter fields: `source_flow` (on results), `source_flows` (on deliverables). Updates to ecosystem.md, pipeio/overview.md, pipeline-docs.md, deliverables.md, notio result template.

**biblio** (literature)
- 5 new MCP tools: `biblio_openalex_resolve`, `biblio_status`, `biblio_crossref_resolve`, `biblio_graph_promote`, `biblio_extract`
- `questio_prior_art` tool — aggregates paper relevance per research question
- `questio_gap` now includes literature expectations from `biblio_extract`
- Reports index gains a GDoc column linking to a report's Google Doc when its front matter carries a `gdoc` field

**notio** (notes + platform)
- Remote platform integration — bidirectional bridge with GitHub/GitLab issues (`promote`, `capture`, `pull`, `remote-status`)
- Card feed styling for note indexes with collapsible closed groups
- `note_search` corpus fallback — searches `docs` (or all corpora) when the `notes` corpus is absent from the indexio config, reporting the substitution

**projio** (core)
- Multi-agent MCP config — `projio add codex` / `projio add copilot` alongside `projio add claude`
- `projio config help` — configuration reference
- `projio-setup` skill — guided ecosystem setup
- `projio sync --index` + `--install-hooks` — incremental index rebuild, post-commit hook
- Deliverables convention — `docs/deliverables/` with questio indexing
- ezlinks + bibtex mkdocs plugins auto-configured by sync
- Index staleness reported in `ecosystem_status()`
- `session-wrap` skill — end-of-session boundary: classify the tree, verify, commit coherent units, write a handoff note + kickoff prompt, update memory. `projio skill new --from-ecosystem <skill>` forks a bundled skill into `.projio/skills/` for per-project tailoring
- `projio-orient` skill — read-only workspace tour that surveys active subsystems and existing work, then suggests next actions (onboarding companion to `projio-setup`)
- Named render profiles — `.projio/render.yml` profiles (note/report/manuscript) each emit `pandoc-defaults-<name>.yaml`; `projio render run <file>` renders a doc with its front-matter-selected profile (`render: <profile>`)

### Changed
- **pipeio BREAKING rename** — `pipeio_report` → `pipeio_flow_report`, `pipeio_nb_report` → `pipeio_nb_extract`, skill `pipeio-report` → `pipeio-nb-extract`, slash-command `/pipeio-report` → `/pipeio-nb-extract`. Motivation: two tools that both sounded like "make a report" did completely different things (snakemake HTML report vs. notebook figure extraction). No backward-compat aliases — callers must update. See [commit note](docs/log/commit/commit-arash-20260413-153016-000000.md) for full change table.
- `agent_instructions()` routing table (`src/projio/init.py`) — added 8 previously missing pipeio tool rows (`pipeio_flow_new`, `_flow_fork`, `_flow_deregister`, `_mod_resolve`, `_nb_validate`, `_nb_watch`, `_nb_snapshot`, `_nb_extract`)
- Questio YAML sources moved from `docs/plan/` to `plan/` at project root
- Conda env rename: `rag` → `projio`
- Cross-platform compatibility — removed hardcoded lab paths, Windows support
- README and docs/index.md rewritten for PyPI publication
- Datalad-per-derivative relaxed to opt-in — a flow's `derivatives/<flow>/` is a plain directory by default; make it a subdataset only when the project versions derivatives and the outputs are stable (was framed as mandatory in the flow-create skill/guide, ontology spec, and handbook)
- `projio.mk` uses bare uv-tool commands — `PROJIO ?= projio`, `NOTIO ?= notio` (was `$(PYTHON) -m projio`); only MKDOCS still needs a configured Python

### Fixed
- `pipeio_nb_exec` output placed in `.src/` instead of workspace `.ipynb`
- Citekey diacritic mangling (Molle → molle, not mlle)
- Silent zero returns in biblio pipeline when `resolved.jsonl` missing
- 7 questio link/index/cycle/load fixes (docs_collect, result filenames, dangling refs, _find_roots)
- `projio.mk` env resolution fallback chain (`projio` ↔ `docs`)
- Render custom output paths — `_dump_yaml` creates parent dirs, so writing pandoc defaults to a path outside `.projio/render/` no longer errors

## 0.1.1 — 2026-04-08

### Added
- **Questio research orchestration layer** — hypothesis-to-evidence-to-manuscript reasoning for agentic research workflows
  - `questio_status` MCP tool — research state overview (questions, milestone completion %, evidence counts, blockers)
  - `questio_gap` MCP tool — per-question evidence gap analysis with dependency resolution and actionable recommendations
  - `questio_docs_collect` MCP tool — auto-generates `docs/plan/` pages (questions table, milestones tracker, mermaid roadmap, evidence index)
  - Data model convention: `docs/plan/questions.yml` (research question registry) and `docs/plan/milestones.yml` (dependency-aware milestone tracker)
  - 5 skills: `questio-session` (full research session), `questio-next` (prioritization), `questio-ground` (literature/code grounding), `questio-record` (structured evidence capture), `questio-report` (supervisor summary)
  - Design spec: `docs/specs/research-orchestration/design.md`
- **`result` note type in notio** — dedicated note type for structured evidence records with `question`, `milestone`, `metric`, `value`, `confidence` frontmatter fields; own directory (`docs/log/result/`), template, and index
- **Questio documentation** — explanation doc (`docs/explanation/questio.md`) and setup tutorial (`docs/tutorials/questio-setup.md`)
- **`biblio_compile` MCP tool** — merges intermediate `.bib` files (merged.bib + modkey.bib) into `.projio/render/compiled.bib`, the single bibliography consumed by pandoc and mkdocs-bibtex
- **`bib_sources` field in render.yml** — declares inputs to `biblio_compile` (default: `.projio/biblio/merged.bib`, `.projio/pipeio/modkey.bib`)
- **CSL files shipped as package data** — apa, chicago-author-date, elsevier-harvard, ieee, nature, vancouver; copied to `.projio/render/csl/` during `projio sync`
- **`bib/README.md` scaffold template** — auto-generated overview of bib layout, pipeline flow, and CLI/MCP commands
- **`projio sync` step 9: PandocCiter** — auto-syncs `.vscode/settings.json` PandocCiter.DefaultBibs and pandocCiter.csl from render.yml; only touches PandocCiter keys, leaves other settings untouched
- **`load_active_citekeys(cfg)`** — new canonical API for listing active citekeys, reads from merged bib instead of a separate citekeys.md file
- **mkdocs-monorepo-plugin** integration — pipeio owns `docs/pipelines/mkdocs.yml`, root mkdocs.yml includes via `!include`
- `projio sync` step 8: auto-configures monorepo plugin + `!include` in project mkdocs.yml when pipeio is present
- `mkdocs-monorepo-plugin>=1.1` added to `docs` and `dev` extras in pyproject.toml
- snakemake added to codio registry as external reference mirror

### Changed
- **Bib architecture: sources vs artifacts separation** — `bib/` now holds only human-managed source data (srcbib/, articles/, derivatives/); all generated artifacts moved under `.projio/`
  - `biblio_merge` output: `bib/main.bib` → `.projio/biblio/merged.bib`
  - Merge/quality/fetch logs: `bib/logs/` → `.projio/biblio/logs/`
  - Biblio config: `bib/config/biblio.yml` → `.projio/biblio/biblio.yml`
  - Compiled bibliography: `.projio/render/compiled.bib` (new)
  - Pandoc defaults: `bib/pandoc-defaults.yaml` → `.projio/render/pandoc-defaults.yaml`
  - CSL styles: `bib/csl/` → `.projio/render/csl/` (shipped by projio)
- **Citekeys derived from bib** — `citekeys.md` eliminated; active citekeys are now derived from the merged bibliography. `--all` flags on docling/grobid/batch commands read from the bib directly. `biblio citekeys` simplified to a flat list command.
- **Biblio scaffold restructured** — config files (biblio.yml, tag_vocab.yml) now scaffold to `.projio/biblio/`; `bib/.gitignore` only created when `bib/` is a git subdataset
- **Render defaults updated** — `bibliography` defaults to `.projio/render/compiled.bib`, `csl` to `.projio/render/csl/apa.csl`
- **Root .gitignore** — replaced stale `bib/logs/` entry with `.projio/biblio/logs/`
- `pipeio_mkdocs_nav_patch` simplified — writes sub-mkdocs.yml instead of fragile YAML patching of root mkdocs.yml
- CLAUDE.md updated with `pipeio_target_paths`, `pipeio_dag_export` SVG auto-write, tool count corrected to 51
- **projio gitignore block** expanded — covers all generated artefacts across subsystems: indexio jobs, codio mirrors, render outputs, pipeio state (`.snakemake/`, `*.ipynb`, `runs.json`), docs/pipelines nav, biblio logs, filters

### Removed
- **`citekeys.md`** — scaffold template, config key, and all `load_citekeys_md` / `add_citekeys_md` / `remove_citekeys_md` usage in batch/site/grobid/ingest/graph/pool modules replaced by `load_active_citekeys(cfg)`
- `bib/Makefile` scaffold template (superseded by biblio MCP tools)
- `bib/config/rag.yaml` scaffold template (belongs to indexio)

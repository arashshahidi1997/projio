# Skills over MCP: serve projio's skills through the MCP skills extension

**Status:** Approved 2026-11-27; steps 2 to 4 implemented 2026-12-02 (SKSRV), step 5 blocked on the org gate (see Implementation and step 5). The user decided: D1 yes; D2 (b) serve the six portable skills as well; D3 (a) opt-in per project (`skills.serve: mcp`, default `files`); D4 (a) deprecated and questio never served; D5 lab entry stays tool-only; D6 bump and serve in one release.
**Date:** 2026-11-27
**Session:** `projio-core · SMCP · spec skills over MCP` (spec only, nothing implemented)

## Summary

The MCP skills extension (SEP-2640, extension id `io.modelcontextprotocol/skills`) is final, and Claude and
Claude Code support it in public beta since 2026-11-24. FastMCP 4.2 implements it. projio's server can serve
its skills with one provider call once it runs on FastMCP 4.

The upgrade was measured in a throwaway env (below). It is small: the full suite passes unchanged, the server
starts and registers the same 195 tools with byte-identical schemas, and only one code path breaks (biblio's
standalone `biblio mcp` server, which uses the mcp v1 SDK API). A first trial of serving the skills worked
with the code projio already has.

**Recommendation: implement now**, in two steps (the FastMCP 4 bump, then skills over MCP behind a project
switch), with the duplicate-loading rule in D3 decided first.

## Sources

- SEP-2640, final, merged 2026-09-13:
  [working group](https://modelcontextprotocol.io/community/working-groups/skills-over-mcp),
  [overview](https://modelcontextprotocol.io/extensions/skills/overview),
  [spec](https://github.com/modelcontextprotocol/ext-skills/blob/main/specification/beta/skills.mdx)
  (read in part).
- FastMCP 4.2 skills: [gofastmcp.com/docs/servers/skills](https://gofastmcp.com/docs/servers/skills);
  FastMCP 3 to 4 [upgrade notes](https://gofastmcp.com/docs/getting-started/upgrading/from-fastmcp-3).
- Anthropic, 2026-11-24, [MCP servers can now ship skills, run tasks, and more with
  Claude](https://claude.com/blog/skills-over-mcp-tasks-and-more): public beta in Claude and Claude Code.
- Claude Code docs, [skills from MCP servers](https://code.claude.com/docs/en/mcp#use-skills-from-mcp-servers)
  and [skills](https://code.claude.com/docs/en/skills). Only partly read; items marked *(unverified)* below
  come from a summary of these pages and need a check before implementation.

What the extension says, in short:

- The server declares `resources` and `extensions: {"io.modelcontextprotocol/skills": {}}` and implements
  `skills/list` and `skills/get`. Files are read with `resources/read`.
- A skill is a folder with `SKILL.md` at its root. Its URI is `skill://<skill-path>/SKILL.md`; the last segment
  of `<skill-path>` must equal the frontmatter `name`. Each list entry carries the frontmatter and a manifest of
  every file with a `sha256` digest and size.
- Identity is (server, URI). Hosts must namespace skills per server and must not let one skill shadow another,
  including the host's own file skills. So a served skill and a local copy of the same name both load.
- Hosts load a skill only when needed; listing does not read the files.
- In Claude Code (v2.1.331 or later), MCP skills ignore `allowed-tools`, `hooks`, `model`, `context`, `agent`,
  `shell`, `paths` and `metadata`; `!` commands do not run and `${CLAUDE_PROJECT_DIR}` is not substituted.
  Served skills are named `<server>:<skill>`, e.g. `/projio:session-wrap` *(unverified)*. A deny rule
  `Skill(mcp__projio__*)` blocks a server's skills *(unverified)*.
- On claude.ai a served skill is instructions only: there is no local shell, so a skill whose steps run local
  commands (the biblio CLI, `round.py`, git, pixi, snakemake) gains little there. It still helps where the
  steps are calls to projio's MCP tools, if the server is reachable from claude.ai (a remote connector, which
  projio does not run today).

## Measured trial

Throwaway env: `uv venv` (Python 3.12) in the session scratchpad; editable installs of projio
(`.[dev,indexio,biblio,notio]`) and `packages/{indexio[dev],biblio,notio,codio,pipeio,figio}`. No tracked file
changed and the projio uv tool env was not touched (it stays on fastmcp 3.2.4, mcp 1.27.0).

| Check | fastmcp 3.2.4 (mcp 1.30.0) | fastmcp 4.2.6 (mcp 2.3.0) |
|-------|----------------------------|---------------------------|
| `pytest tests` | 656 passed | 656 passed, no new warnings |
| Tools registered (`server.list_tools()`) | 195 | 195 |
| Tool names, descriptions, input/output schemas | baseline | identical (0 diffs of 195) |
| `apply_tool_filter` (uses `server.disable(names=, components=)`) | works | works |
| Default tool set after the filter (`present` opt-in left out) | 180 | 180 |
| `PROJIO_ROOT=. python -m projio.mcp.server` over stdio, `list_tools` | 180 | 180 |
| `skill_read`, `agent_instructions` called over stdio | work | work |
| `notio.mcp.server` import | works | works |
| `biblio.mcp_server` (`from mcp.server.fastmcp import FastMCP`) | works | **breaks**: mcp 2.x renamed FastMCP to `MCPServer` |

The tool count is 195 registered, not about 250 (`present_*` is opt-in and left out by default).

What breaks, classified:

1. **Code break, one place:** `packages/biblio/src/biblio/mcp_server.py:37` imports the mcp v1 SDK's FastMCP.
   FastMCP 4 needs mcp 2.x, and biblio's extras pin `mcp>=1.2,<2` (`mcp` and `test`). In one env with
   fastmcp 4, `biblio mcp` cannot start and `biblio[mcp]` cannot be resolved together with projio. No test
   covers it. Fix in biblio: port to `fastmcp` (as notio does) or to `mcp.server.mcpserver.MCPServer`, and
   move the pin to `mcp>=2`.
2. **Pin changes, no code change:** projio `fastmcp>=2.0,<4` and notio `fastmcp>=2,<4` (extra `mcp`) become
   `>=4.2,<5`. FastMCP 4 needs Python 3.11+; every package already requires it.
3. **Not used, so not affected:** none of the removed or changed 4.x APIs appear in `src/projio/mcp/` or the
   subsystem servers (`task=True`, `ctx.sample`, `ctx.elicit`, `import_server`, `as_proxy`, `remove_tool`,
   `exclude_args`, `mount(prefix=)`, the decorator mode).
4. **Env gotcha:** in the same venv, going from 4.2.6 down to 3.2.4 and back left `fastmcp/resources/base.py`
   missing (fastmcp and fastmcp-slim share the package folder). `uv pip install --reinstall fastmcp-slim`
   fixed it. For the uv tool env, reinstall rather than upgrade in place.
5. **Deploy step:** the projio uv tool env (`/storage2/arash/infra/uv-tools/projio`) must be reinstalled after
   the pin change, per `reference_uv_tools_projio` in memory. Claude Code needs v2.1.331 or later for served
   skills.

Skills trial (projio server plus `SkillsDirectoryProvider`, in-process client with `SkillsClientExtension`):

```python
roots = [root / ".projio/skills", *[d for _, d in package_skill_dirs()], _BUNDLED_SKILLS_DIR]
server.add_provider(SkillsDirectoryProvider([r for r in roots if r.is_dir()]))
```

| Result | Value |
|--------|-------|
| Skills served | 39 (3 project, 9 biblio, 27 bundled); all frontmatter names match their folders |
| URIs | flat, `skill://<name>/SKILL.md`; the first root wins on a name clash, the same order as `skill_read` |
| Provider build time | 0.1 to 0.2 s |
| `skills/list` payload | 40.3 kB (frontmatter of 39 skills); `agent_instructions` output is 41.8 kB |
| Tools after adding skills | 195 (unchanged); `resources/list` grows to 96 entries (every skill file) |
| With `ResourcesAsTools` | 197 tools (`list_resources`, `read_resource` added) |
| `read_skill("skill://session-wrap/SKILL.md")` | works, digests verified by the client |
| Found | `project-manager/__pycache__/*.pyc` (3 files) are served: the provider skips only dot folders |
| Found | every bundled skill logs "non-string metadata values" (`metadata.tags`, `metadata.tooling` are lists); served as written, not an error |
| Found | `add_provider(provider, namespace=...)` served 0 skills; a namespace needs `mount` of a child server |

## 1. The FastMCP 4 bump

Scope, in order:

1. biblio: port `mcp_server.py` off `mcp.server.fastmcp`; pin `mcp>=2` (or depend on `fastmcp>=4.2`). Release
   biblio first, since projio's `biblio` extra pins `biblio-tools>=0.4.1`.
2. projio and notio: `fastmcp>=4.2,<5`.
3. Add a server smoke test that the suite lacks today: start `projio.mcp.server` in-process, check the tool
   count and that `skill_read` returns. It would have caught nothing in this bump, but it is the only guard
   for the next one.
4. Reinstall the projio uv tool env; restart MCP servers.

## 2. Which skills the server serves

### URIs and precedence

Use one `SkillsDirectoryProvider` over the three roots in the order `skill_read` and `_discover_skills` already
use: project `.projio/skills/` (via the layout), then package skills (`projio.skills` entry point and ecosystem
packages with a `skills/` folder, `package_skill_dirs()`), then projio's bundled skills. URIs stay flat,
`skill://<name>/SKILL.md`, and the first root wins, so a project skill overrides a package or bundled one of the
same name, as today. The server is per project (`PROJIO_ROOT`), so serving project skills fits. Claude Code
already prefixes the server name, so tier prefixes in the URI (`skill://projio/...`, `skill://biblio/...`) add
nothing for the agent and would break the override.

Requirements on the skill folders:

- Frontmatter `name` equals the folder name (holds for all 39 today; add a test so it stays true).
- No build debris: ignore `__pycache__`, `*.pyc` (a small `SkillManifestProvider` subclass or a filter, also
  needed for `skills.disabled` below).
- `skills.disabled` in `.projio/config.yml` (used by `projio sync`) applies to served skills too.

### Which skills, by need

| Group | Skills | Serve over MCP? |
|-------|--------|-----------------|
| Need projio's MCP tools or a projio workspace | projio-orient, projio-setup, projio-remotes, projio-manager (project), codelib-discovery, idea-capture, literature-audit, literature-discovery, rag-query, marimo-session, pipeio-guide, pipeio-flow-create, pipeio-nb-extract, figio-guide (project), mcp-tool-scaffold | yes |
| Package skills (biblio CLI) | paper-text, literature-sourcing, zotero-add, biblio-batch-curate, paper-scrutiny, wiki-ingest, wiki-synthesize, wiki-maintain, wiki-review | yes, they travel with the biblio install |
| Portable, git only (projio-workflow plugin) | always-complete, analysis-log, analysis-orientation, manager-setup, project-manager, session-wrap | no, see D2 |
| Deprecated or parked | literature-presentation, progress-report-deck (deprecated for quarto-talks), questio-* (7; questio to be replaced by analysis threads) | no, see D4 |

That is 24 served by default (15 + 9), 6 left to the plugin, 9 held back.

Most served skills run local commands (biblio CLI, pixi, snakemake, git). In Claude Code they work as today.
On claude.ai they are instructions only, so the gain there is the description list and the MCP-tool steps.

> **D1 (user): serve skills from projio's server at all.** Recommendation: yes, with the switch in D3.
>
> **D2 (user): the six portable skills.** (a) plugin only (recommended: they are git-only and must work
> without projio; serving them too duplicates every plugin user's skills), (b) serve them as well, for
> projio users without the plugin.
>
> **D4 (user): deprecated and questio skills.** (a) never served (recommended), (b) served unless
> `skills.disabled` lists them.

## 3. What happens to the existing channels

| Channel | Today | With skills over MCP |
|---------|-------|----------------------|
| `skill_read(name)` tool | reads any skill | **keep.** It is the fallback for hosts without the extension (Codex, older Claude Code, other agents). Prefer it over `ResourcesAsTools`, which adds two generic tools and exposes every resource. |
| `agent_instructions()` skill list | lists every skill with description | **keep, shorten**: name plus one line, and a note that clients with the skills extension see them natively. Drop the list later if usage shows it unused (`projio skills usage`). |
| `projio sync` writing `.claude/skills/<name>/` | copies every discovered skill, stamped | **keep, but skip served skills when serving is on** (D3). It stays the delivery for clients without the extension and for portable skills in projects that do not install the plugin. |
| projio-workflow plugin (0.6.1) | the six portable skills | **keep unchanged.** It serves non-MCP users and non-projio projects; it carries no hooks today (the manifest has none), so nothing else moves. |
| `projio skills usage` | counts `Skill` tool calls and slash commands in Claude Code transcripts | check that served skills show up under their `projio:<name>` form and count them with the local name. |

## 4. Duplicate loading

This session's own skill list shows the problem already exists without MCP: `session-wrap` appears as the
synced copy, as `projio-workflow:session-wrap` from the plugin, and once more under a hashed plugin prefix (`9fc835fe165a166f:session-wrap`). Skills
over MCP would add `projio:session-wrap`. Claude Code does not merge them (plugin skills are namespaced; MCP
skills must not shadow local ones), so each copy costs a description slot and invites the agent to pick
different copies in different sessions.

Rule: every skill has one delivery per client.

| Skill | Delivery |
|-------|----------|
| Portable six | plugin; `projio sync` writes them only if the plugin is not enabled in the project's `.claude/settings.json` (`enabledPlugins`; sync does not read that key yet) |
| Served skills, serving on | MCP only; `projio sync` removes its stamped copies |
| Served skills, serving off or a client without the extension | `projio sync` copies, as today |

> **D3 (user): how serving is switched.** (a) opt-in per project during the beta,
> `skills.serve: mcp` in `.projio/config.yml`, default `files` (recommended; flip the default after one release
> when Claude Code support is out of beta); (b) on by default now; (c) both channels at once (duplicates, not
> recommended).
>
> **D5 (user): a second projio server in one `.mcp.json`** (the shared-lab entry `toolset.py` describes). It
> would serve the same bundled skills again under its own server name. Recommendation: serve skills only when
> `PROJIO_MCP_TOOLS` is unset or names `skills`, so the lab entry stays tool-only.

## 5. MCP tasks for `biblio_job` and `pipeio_run` (note only)

FastMCP 4 moves background tasks to the `io.modelcontextprotocol/tasks` extension (`fastmcp[tasks]`,
`TasksExtension`); Claude and Claude Code support tasks (GA 2026-11-24). Both tools fit the pattern (start,
poll, cancel) and already implement it by hand: `biblio_job` (`action=start|status|cancel`) and `pipeio_run`
with `pipeio_run_status` and `pipeio_run_kill`. Their jobs are detached processes with state on disk that
outlive the MCP session, while FastMCP tasks run in the server's worker. A task wrapper could start the job and
poll the existing status, keeping the on-disk state as the truth. Worth a separate spec after the bump; nothing
here depends on it.

## Plan, if approved

1. biblio release with the ported `biblio mcp` server and `mcp>=2`.
2. projio and notio pins to `fastmcp>=4.2,<5`, server smoke test, uv tool env reinstall.
3. Skills provider with the three roots, `__pycache__` and `skills.disabled` filtering, name-equals-folder test,
   behind `skills.serve` (D3); `projio sync` skips served skills when on.
4. Shorten the `agent_instructions` skill list; make `projio skills usage` count `projio:<name>`.
5. Verify the *(unverified)* Claude Code behaviors (naming, deny rule, collisions) against a live session
   before flipping any default.

> **D6 (user): order.** Bump now and serve skills in the same release (recommended, both are small), or bump
> now and wait with serving until the beta settles.

## Implementation and step 5 (SKSRV, 2026-12-02)

Steps 2 to 4 are implemented: `fastmcp>=4.2,<5` in projio and notio, `projio.mcp.skills_provider` (a
`fastmcp.skills.provider.SkillCatalogProvider` over the three roots; the 4.2 `server.providers.skills`
provider used in the trial is deprecated and removed in 4.3), behind `skills.serve: mcp` and
`PROJIO_MCP_TOOLS`, `projio sync` skipping served skills, the shorter `agent_instructions` list and
`projio skills usage` counting `projio:<name>`. Config: docs/reference/configuration.md (`skills.serve`).

Step 5, checked 2026-12-02 on a scratch project (`skills.serve: mcp`, the server from a fastmcp 4.2.6
venv via `--mcp-config`, a local `.claude/skills/session-wrap` beside the served one, the projio-workflow
plugin enabled), Claude Code 2.1.332, Haiku 5.5:

| Check | Seen |
|-------|------|
| Server side, stdio with a FastMCP client | capabilities declare `extensions: {"io.modelcontextprotocol/skills": {}}`; `skills/list` returns 27 skills (no project skills in the scratch project); `skill://<name>/SKILL.md` reads |
| `claude -p` (stream-json init) | no `projio:*` in `skills` or `slash_commands`; a `Skill` call with `projio:always-complete` returns `Unknown skill`. Expected: the Claude Code docs say MCP skills are not supported in `claude -p`, cloud sessions, remote-control server mode, GitHub Actions or the Agent SDK |
| Interactive terminal session | `/mcp` shows the server connected, "180 tools · 69 resources" and no skills; typing `/projio:` completes only `projio-workflow:*` (prefix match), `/session-wr` shows the local copy and `projio-workflow:session-wrap`, no `projio:session-wrap` |
| Why | the account is on a Team plan. The docs: on Team or Enterprise, MCP skills are off "until your organization turns them on"; for servers other than connectors an admin sets `disableDirectMcpSkills: false` in managed settings. A session-only `--settings '{"disableDirectMcpSkills": false}'` did not turn them on (managed settings only, as documented) |

So the three Claude Code behaviors stay **unverified** on this account: naming (`projio:<name>`), the deny
rule (`Skill(mcp__projio__*)`) and collisions with a local or plugin skill of the same name. What the docs
say (read 2026-12-02, partly as a summary): names are `<server>:<skill>` (`/docs:pdf`); permission rules
use `Skill(mcp__<server>__*)` to block a server's skills, `Skill(<server>:<skill>)` for one, and an
allow rule only in user or managed settings and not for `.mcp.json` servers; deny rules do not block
resource reads (deny `ReadMcpResourceTool` for that); each server shows up to 100 skills; ignored
frontmatter is `allowed-tools`, `disallowed-tools`, `hooks`, `model`, `effort`, `context`, `agent`,
`background`, `shell`, `paths` and `metadata`, and `!` commands, `@` references and `${CLAUDE_PROJECT_DIR}`
do not work. Collisions are not documented for MCP skills.

To finish step 5: the org admin turns on MCP skills (`disableDirectMcpSkills: false` in managed
settings), or the check runs under a Pro or Max login; then repeat the interactive check above and add
`"deny": ["Skill(mcp__projio__*)"]` in the scratch project's `.claude/settings.local.json` for the deny
rule. Until then, `skills.serve: mcp` on this account makes `projio sync` drop the `.claude/skills/`
copies while Claude Code shows no served skills: keep projects on `files`. No default flips.

## Open

- The spec's versioning and cache fields (`ttlMs`, `cacheScope`) were not read verbatim; check before choosing
  values (`reload=True` only in development).
- Whether the projio server should ever run as a remote connector for claude.ai; without one, served skills
  only reach local clients.

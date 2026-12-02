# codio: trial first, unused tools opt-in (decision, 2026-12-02)

Session `projio-codio · CODQ · contemplation`. Decided by the user from the options below (option 1). Shape follows
[figio-decision.md](figio-decision.md).

## Decision

1. **Run pixecog's method-validation trial first; decide narrow, fold or archive after its report.** Keep the
   codio package as it is meanwhile: tests green, no features.
2. **Make the 9 unused `codio_*` MCP tools opt-in now.** They load only where `.projio/packages.yml` enables codio
   or `PROJIO_MCP_TOOLS` names them. **`codio_func_doc` stays on by default everywhere**, under its current name.
3. **pixecog changes nothing it depends on.** Its `func_doc` rules and `.mcp.json` keep working. It adds the trial
   (below).

## The problem codio was meant to solve

Before writing new code, find out what already exists: in the lab's own libraries, in the project's utils and in
published reference implementations. codio keeps a registry of libraries (catalog: what a library is; profile: how
this project uses it), clones reference libraries as mirrors, feeds their source and notes into an indexio `codelib`
corpus, and gives agents tools to list, discover and register them. The `codelib-discovery` skill was step 2 of the
"grand routine" (idea → code search → literature → implement).

## What codio is today

- `packages/codio` (codio-tools 0.2.0, "3 - Alpha"):
  - About 1,985 lines of source; 138 tests in 10 files.
  - Catalog, profiles and repos YAML; controlled vocabulary; `discover`, `study`, `compare`; `add`, `add-urls`,
    `attach`, `clone`; `codio mirror sync` (0.2.0, 2026-11-19) restores gitignored mirrors at a pinned ref;
    `codio rag sync` registers notes, catalog and mirror sources with indexio.
  - 11 spec files in `docs/specs/codio/`; no open issues or ideas in its own log.
  - The README still says `.codio/` (the layout moved to `.projio/codio/`).
- In projio:
  - `src/projio/mcp/codio.py` (433 lines): 10 `codio_*` MCP tools (list, get, registry, vocab, validate, add,
    add_urls, discover, rag_sync, func_doc); 22 tests in `tests/test_mcp_codio.py`.
  - **`codio_func_doc` does not use the codio package.** It is about 120 lines of `importlib` + `inspect.signature`
    in projio itself, run either in the server's env or in a project env through the runner
    (`pixi run -e <env> python`, legacy `conda run`). Only its name ties it to codio.
  - `projio sync` registers `code/lib/*` in the catalog as `role=core`; `project_context` reads them back as
    `code_tiers.core_libraries`; `ecosystem_status` reports the catalog count.
  - The `codelib-discovery` skill, and codio mentions in 8 other bundled skills.
  - The `codio` extra, also in `all`. About 220 tracked files mention codio.
- In pipeio: `nb_create` and `script_create` try to find the project's compute library through codio. That code
  calls `Registry.load(...)`, which does not exist, inside `except Exception: pass`, so it has **never worked**: the
  lookup always returns empty. (It would also have used `runtime_import`, a vocabulary value, as a module name.)
  This is the only other package that reads the catalog.

## Where it is used

### Tool calls, all projects (Claude Code transcripts, 2026-06-22 to today)

| Project | codio calls | What |
|---|---|---|
| pixecog | 81 in 25 sessions | 73 `codio_func_doc`; 8 one-off calls of the other 7 tools |
| every other project | 0 | — |

pix-manager's survey of pixecog (205 transcripts, 2026-11-19) agrees: 74 of 77 calls are `func_doc`, each a
signature check of a cogpy or timefrequency function before calling it. The other tools were tried once or twice.
The `codelib` corpus was queried 0 times in 84 `rag_query` calls. `codelib-discovery` was never invoked.

### Registries on disk

| Project | Catalog | Mirrors | State |
|---|---|---|---|
| sirocampus (shared, `/storage/share`) | 68 entries | 21 in `/storage/share/codelib` (1.2 GB: YASA, neurodsp, fooof, elephant, emd, tensorpac, ghostipy, MNE, …) | Built 2026-03-28; last catalog commit 2026-04-07. 41 `codelib` sources in the indexio config, last built 2026-04-04. No curated library notes (`docs/reference/codelib/libraries/` is empty). |
| sirocampus (personal clone) | 55 | — | Last touched March. |
| pixecog | 8 (cogpy, labbox, labpy, 5 mirrors) | 2 LRZ forks as submodules | 4 commits ever, last 2026-10-22. Its `.mcp.json` exposes 6 read-only codio tools from sirocampus. |
| gecog | 2 | — | — |
| lit-studio | 0 (enabled, empty) | — | — |
| largescale-infraslow | not enabled | — | Its CLAUDE.md still has a routing table for 8 codio tools. |
| projio | — | — | — |

### Rules that depend on it

pixecog only, all on `func_doc`: `CLAUDE.md` (code tiers), `.claude/rules/code-tiers.md`, `.claude/rules/loading-lfp.md`,
the `px-promote` and `px-analysis-checkpoints` skills, `pixecog-flow-setup`, and the memory
`feedback_code_hierarchy.md` ("codio_func_doc via sirocampus before calling cogpy").

## The honest picture

1. **One thing is used: `func_doc`, and it is used steadily** (73 calls over five months, in a third of pixecog's
   sessions). It earns its place because it answers "what does this cogpy function take?" in one call, in the
   right env, without the agent reading source.
2. **The rest has not been used.** Registry, discovery, vocabulary, profiles, the `codelib` corpus and the skill
   cost something every day and returned nothing in the transcript window:
   - 9 unused tools in every projio project's tool list (agent context).
   - About 2,000 lines plus 433 in projio, 160 tests, `projio sync` registration, the 1.2 GB shared mirror store
     and its share of the shared Chroma index.
   - Stale surfaces: the README path, largescale-infraslow's routing table, 8 skills that point agents at tools
     they then don't need, and pipeio's lookup that never worked.
3. **What would replace each part**:
   - `func_doc`: `pixi run python -c "import inspect, cogpy...; help(...)"` through Bash works, but takes more
     tokens and the agent has to get the env right. Claude Code's LSP (pyright) hover can give signatures if
     pyright points at the pixi env; nothing is set up for that today. Reading the source with Grep/Read is what
     agents fall back to. None is as cheap as `func_doc`.
   - Registry and discovery: the user and the agents already know the libraries (cogpy, labbox, the mirrors);
     `project_context` could list `code/lib/*` by scanning the folder.
   - Mirrors: a plain `git clone` into a known folder plus `Grep`. `codio mirror sync` adds only the pinned ref and
     the restore on a fresh clone.
   - `codelib` RAG: Grep over the mirrors. The RAG store is not trusted yet (MiniLM embeddings over code).
4. **The strongest case has not been tried.** pix-manager's follow-up: pixecog's blob detector labelled the h-dome
   support `> 0` where skimage's `h_maxima` uses `>= h`, and it took two sessions to find. A "compare with the
   reference implementation" step at the right moment would likely have caught it when the detector was written.
   That use (method validation against published code) never happened because nothing sends a session there: no
   rule, no checkpoint. Part of the trial's setup already exists: YASA is mirrored and indexed in the shared
   store. skimage and a ripple detector are not.
5. **What the trial actually needs from codio** is small: a mirror at a pinned ref (`codio mirror sync`) and a way
   to search it. Grep over a mirror folder does the search today without the RAG. So the trial tests the
   *practice* (look at the reference before trusting our detector) more than codio's registry.

## Options

1. **Run pixecog's validation trial first, decide after its report.** Keep codio as it is for now. pixecog mirrors
   skimage morphology and one ripple detector (YASA is there), adds one checkpoint line to `px-analysis-checkpoints`
   ("before validating a detector, compare with the reference implementation"), and reports to projio-manager what
   the next spindle and topography sessions found. Meanwhile make the 9 unused tools opt-in (as with figio) so the
   cost drops while waiting. Decide narrow / fold / archive from the report.
2. **Narrow codio to `func_doc` + mirrors; park the rest.** Keep `func_doc` and `codio mirror sync`; park registry,
   profiles, discover, vocab, rag sync and the skill (tests stay green, no features). Opt-in for the parked tools.
3. **Move `func_doc` into projio core and park codio.** Rename it (e.g. `py_signature`, keeping `codio_func_doc` as
   a deprecated alias for one release); it already lives in projio and needs nothing from codio. All other
   `codio_*` tools go opt-in; the package is parked like figio.
4. **Make codio tools opt-in except `func_doc`.** The smallest change: `func_doc` stays on by default, the other 9
   load only where `.projio/packages.yml` enables codio or `PROJIO_MCP_TOOLS` names them. No package change.
5. **Keep as is.**
6. **Archive codio.** Move `func_doc` to core first (as in 3), drop the extra, stop `projio sync` registration,
   archive the package and the shared mirror store.

These combine: 1 can run on top of 3 or 4.

**pixecog's dependency on `func_doc` holds under every option.** Options 1, 2, 4 and 5 change nothing for pixecog.
Option 3 and 6 rename the tool: pixecog's six references and its `.mcp.json` `PROJIO_MCP_TOOLS` list must switch to
the new name before the alias is removed.

## Why trial first rather than a verdict now

- **Usage measures what sessions did, not what codio can do.** The one use that would justify a reference-code
  tool (checking a detector against the published implementation) was never offered to a session at the moment it
  mattered, and this week's h-maxima bug is a real case where it would have helped.
- **The trial is cheap and mostly set up.** YASA is already mirrored and indexed in the shared store; skimage and
  one ripple detector are a `codio clone` each, and one checkpoint line sends sessions there.
- **Opt-in removes the daily cost while waiting.** The cost today is mostly 9 unused tools in every project's
  agent context; `toolset.py` already has the `OPT_IN` mechanism (used for `present`).
- **Moving `func_doc` now would be churn before evidence.** It works under its current name, pixecog depends on it,
  and where it should live depends on what happens to codio after the trial.

## Follow-up kickoffs for the manager (not started)

1. **projio-core · codio tools opt-in except func_doc.**
   - Add `codio` to `OPT_IN` in `src/projio/mcp/toolset.py` with `codio_func_doc` exempt (on by default). Check how
     an explicit `PROJIO_MCP_TOOLS` list (pixecog's sirocampus entry names six codio tools) interacts with opt-in.
   - If the figio opt-in kickoff from [figio-decision.md](figio-decision.md) has not landed, do both together.
   - Update the instructions in the places the MCP tool-instructions rule names, `codelib-discovery` and the 8
     bundled skills that mention codio (say the tools are opt-in), and `ecosystem_status` if it should say so.
   - Keep `tests/test_mcp_codio.py` green; add a toolset test for the exemption.
   - Note: `toolset.py` has uncommitted changes from another session (SKSRV) as of 2026-12-02; start after they land.
2. **projio-pipeio · fix the dead codio lookup.** `nb_create` and `script_create` call a non-existent
   `Registry.load` (two places in `packages/pipeio/src/pipeio/mcp.py`). Replace with a scan of `code/lib/*` (or
   `project_context`'s `core_libraries`) that does not need codio, and add a test that a project with one
   `code/lib/<name>/` gets `import <name>` in the scaffold.
3. **projio-codio · small completion.** README layout `.codio/` → `.projio/codio/`; classifier and README say
   pre-alpha, waiting on a trial. No code changes.
4. **pixecog (for the manager to pass on; another project) · method-validation trial.**
   - Mirror skimage (morphology) and one ripple detector into the shared store (`/storage/share/codelib`, with
     `codio clone`, pinned ref) and register them in the sirocampus catalog; YASA is already there.
   - One line in `px-analysis-checkpoints`: before validating a detector or a primitive with a published
     counterpart, read the reference implementation (Grep over the mirror; `codio_discover` / `rag_query` on
     `codelib` optional) and note any difference in the result note.
   - Next relevant: SPD's marker + watershed version, the joint spindle detector (SP-O04), topography.
   - Report back to projio-manager after the next few such sessions: was the reference read, what did it catch,
     which parts of codio were used (mirror only, Grep, discover, RAG). That report reopens this decision.
5. **largescale-infraslow (another project) · drop the codio routing table** from its CLAUDE.md (8 tools for a
   subsystem it has not enabled). Pass on at the next round there; low priority.

## What pixecog must change

Nothing for `func_doc`. For the trial: the checkpoint line and the two mirrors (kickoff 4). If pixecog's
`.mcp.json` sirocampus entry lists codio tools explicitly, it keeps them after opt-in (to be confirmed by
kickoff 1).

## Ideas (parked)

- After the trial: if only `func_doc` and plain mirrors are used, fold `func_doc` into projio core under a neutral
  name (deprecated alias for one release) and keep `codio mirror sync` as the only codio feature; or archive.
- A pyright/LSP setup pointed at the pixi env could replace `func_doc` with hover signatures. Not tried.

## Fixes that hold under any option (kickoffs 2, 3, 5)

- pipeio's compute-library lookup (`packages/pipeio/src/pipeio/mcp.py`, two places) calls a `Registry.load` that
  does not exist; it has never worked. Either fix it (and read the module name from the entry, not
  `runtime_import`) or replace it with a scan of `code/lib/*` that needs no codio.
- codio README: `.codio/` → `.projio/codio/`.
- largescale-infraslow's CLAUDE.md routing table lists 8 codio tools that project has not enabled.

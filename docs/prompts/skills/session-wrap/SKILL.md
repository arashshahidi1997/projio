---
name: session-wrap
description: >
  End-of-session routine for any git project, projio or not: commit this session's coherent
  code/docs (without sweeping in other sessions' WIP or regenerated derivative
  data), run the right verification gates, write a handoff note plus a
  ready-to-paste kickoff prompt, and update cross-session memory so the next
  fresh agent resumes in one paste. Use when finishing a work session or when the
  user says "wrap up / prepare for next session / commit and hand off", or says
  "succeed / start your successor / hand over to a fresh session" (Succeed mode:
  the session starts its own successor and hands its title over).
compatibility: >
  Needs git (DataLad only in DataLad datasets). The report to a manager uses
  Claude Code's SendMessage; without it a note in the manager's handoff folder.
  Succeed mode starts and renames sessions with the Claude desktop app's
  session tools; without them it ends with the pasted kickoff as before.
metadata:
  short-description: Clean session boundary, commit, handoff note, kickoff prompt, succession
  tags: [session, handoff, commit, workflow]
  portable: true
  tooling:
    mcp:
      - server: projio
        optional: true
        tools:
          - git_status
          - datalad_status
          - note_types
          - note_create
          - note_read
          - note_resolve
          - note_latest
          - project_context
          - ecosystem_status
          - runtime_conventions
          - site_build
          - datalad_save
          - pipeio_run
---

# session-wrap — clean session boundary + handoff

Goal: leave the repo and the next agent in a state where work resumes in **one
paste**. Follow the steps in order, but use judgment. This is not fully
mechanical, and the specifics (datalad vs plain git, which paths are yours, which
verify gates matter) depend on the project.

This is the generic ecosystem version. A project with unusual structure (a daemon
that mutates the tree, an MCP rooted at a different repo, a bespoke handoff
mechanism) should fork this into a tailored local copy: in projio,
`projio skill new session-wrap --from-ecosystem session-wrap` drops an editable
copy under `.projio/skills/session-wrap/` which overrides this one; elsewhere,
copy this folder into `.claude/skills/` and edit it to encode the project's quirks.

## projio or not

The steps name projio's MCP tools. Without projio (no projio MCP server), use the
generic equivalent:

| projio | any other project |
|---|---|
| `projio:project_context()`, `projio:ecosystem_status()` | read the README and the build files |
| `projio:git_status()`, `projio:datalad_status()` | `git status --short`; `datalad status` only if `datalad` is installed and the repo is a dataset |
| `projio:runtime_conventions()`, `projio:site_build()` | the project's own test and docs commands (README, Makefile, `pixi.toml`, `package.json`) |
| `projio:note_types()` + `projio:note_create(...)` handoff | a file in the manager config's handoff folder (`.claude/manager.yml`), else `docs/log/handoff/`, named `handoff-YYYYMMDD-HHMMSS-<slug>.md`, from `manager-setup/templates/handoff.md` when that skill is installed |
| `projio:note_resolve(note_id=…)` in the kickoff | the handoff file's path |
| manager config `.projio/manager.yml` | `.claude/manager.yml` |

## 0. Read the ground truth first

```
projio:project_context()        # project kind, enabled packages, code tiers, config paths
projio:git_status()             # branch + dirty/untracked paths (projio MCP, repo-rooted)
projio:datalad_status()         # is this a datalad dataset? any subdatasets? (empty/err → plain git)
```

`projio:datalad_status` tells you which world you are in. If it reports a dataset with
subdatasets, treat `derivatives/*` (or other subdatasets) as **data that lives in
its own dataset, not the parent git**. If it is a plain git repo, there is no
parent `datalad save` and no subdataset data to keep out of your commits.

## 1. Assess the working tree — separate yours from everyone else's

The tree is almost always dirty from prior or concurrent work. Classify EVERY
dirty or untracked path into one of:

- **This session's code/docs** → commit to the repo (step 3).
- **This session's derivative / data outputs** (parquet, NWB, figures, large
  binaries under `derivatives/*` or a data dir) → if they live in a datalad
  subdataset, they do NOT belong in the parent git; leave them, or
  `projio:datalad_save(dataset=<subdataset path>)` **inside that subdataset** only if the
  user wants them persisted. Never `git add` a subdataset's data into the parent.
  In a plain repo, do not blob large regenerated outputs into git history either.
- **Owner / other-session WIP** (`.projio/` internals, a `*.lock` you did not
  change, unrelated `code/pipelines/*`, subdataset pointer bumps, other `docs/`)
  → **DO NOT touch.**

`git diff <file>` anything ambiguous before staging. If you reverted or disrupted
another session's file, say so loudly in the handoff.

## 2. Verify (capture the state the handoff will quote)

Run only the gates relevant to what changed. Use the project's own runner:
`projio:runtime_conventions()` returns it (`runner`, and `pixi.run` / `project_commands`
for the exact form); do not assume an env manager:

- **Python edits** (`code/utils`, `code/lib`, pipeline scripts) → run the test
  suite or the targeted module, plus a fast `python -m py_compile <edited files>`
  syntax gate.
- **Config / Snakefile edits** → `yaml.safe_load` the config, and where cheap a
  `projio:pipeio_run(flow=…, dryrun=True)` (never invoke `snakemake` by hand; `projio:pipeio_run`
  resolves the runner from the project config).
- **Algorithm / detector edits** → a quick equivalence or smoke check on
  synthetic or one real input, with actual numbers to quote (not "ran without
  error").
- **Docs / mkdocs / bib / notebooks touched** → build the site (`projio:site_build()`, or the site command `projio:runtime_conventions()`
  lists) so it is healthy; never leave or push a broken site.

Record pass counts, dry-run OK, and key numbers. Note any long background runs
still in flight (the poll command and how to check).

## 3. Commit your coherent units

- Stage **explicit paths only — NEVER `git add -A` / `git add .`**. A blanket add
  scoops up other sessions' WIP and any subdataset data.
- One commit per coherent change (e.g. one per flow or feature), with clear
  conventional-commit subjects. End every commit body with the attribution
  lines the harness gives (e.g. `Co-Authored-By: Claude …`).
- **Commit by explicit path too:** `git commit -m "…" -- <your paths>`, never a
  bare `git commit` of the whole index (sessions share the checkout's index, so a
  peer's staged file would be swept in). Afterwards check `git show --stat HEAD`.
- **Context check at each commit** (desktop app): call `get_usage()` (deferred
  tool `mcp__ccd_session_mgmt__get_usage`) once, never in a loop. At or above
  60% `percentUsed` (or the manager adapter's `Succession: propose_at`), or
  after an automatic compaction, or when you notice re-reading what you
  already read, propose Succeed (step 8) by its card, once per signal.
- Commit on the current branch. **Do not push** unless the user asks. When a
  manager session runs (step 6), pushing is its job: say "committed, push left
  to the manager". If you do push and docs changed, build the site first (CI
  often copies the built site from the working tree).
- Datalad projects: persist derivative data via `projio:datalad_save` inside the
  subdataset only if asked; the parent commit should reference code/docs, not
  regenerated outputs.

## 4. Write the handoff note

Discover the right note type first — do not assume one exists:

```
projio:note_types()             # which note types does THIS project define?
```

Prefer a dedicated **handoff** type if the project has one. Otherwise fall back to
the closest available (`agent-interaction`, `result`, or a flat file under the log
dir). Create it:

```
projio:note_create(note_type="<handoff|agent-interaction|...>", title=…, owner=…,
            frontmatter='{"branch":…, "status":"hold|mergeable"}', body=…)
```

`projio:note_create` returns the note's path/id — **capture it**. The kickoff prompt must
point at THIS note by id, not "the latest": other sessions can post concurrently,
so `projio:note_latest(...)` is racy. Required sections in the body:

- **How to resume** — branch, and whether a restart is needed for new MCPs/tools.
- **What shipped this session** — commit list (newest first) + the verify state.
- **⚠️ Uncommitted / in flight** — owner and other-session WIP (don't touch); long
  background runs still going (IDs + poll command); data outputs not persisted.
- **What's parked/broken** — with the *diagnosis* (how you know), not just
  "broken".
- **New tooling/capabilities** (skills, MCP tools, config entries) + restart needs.
- **Prioritized next steps.**
- **A minimal kickoff snippet** — one or two lines: read this note by its specific
  path/id (`projio:note_read` / `projio:note_resolve(note_id="<this note's timestamp>")`, NOT
  `projio:note_latest`) + "continue from Prioritized next steps" + the branch. Do NOT
  restate the note's content in the snippet; the note carries the detail, the
  snippet is just a pointer.

## 5. Update cross-session memory (if you keep it)

If this project maintains cross-session memory files (Claude Code memory under
`~/.claude/projects/<slug>/memory/`), append a dated update to the relevant
`project_*.md` (current state + pointer to the new handoff note) and keep the
`MEMORY.md` index line current. Memory is for durable facts and behaviors;
research findings belong in notio result/idea notes, not memory.

## 6. Tell the manager (if one runs)

If the manager config (`.projio/manager.yml` or `.claude/manager.yml`) sets a `prefix`, send the manager three lines with
`SendMessage(to=<address>, message=…)`, every wrap, a partial one included:

1. unit · item → done / partial, the commit shas, and the test run (command
   and result) when the kickoff's `Verify:` line asks for one
2. blockers, items left for the manager (lessons, cross-project notes, tool
   issues), decisions for the user, in plain words
3. the handoff id

The address is the manager's exact name `<prefix>manager`, never a session
id (managers keep Remote Control on, so the name reaches them on this machine
and across machines; add the short `[ref]` only when two sessions share the
name). A reply `retired · resend to <prefix>manager` means an old manager
got it and forwarded it; nothing more to do. `ListAgents` can miss a running
manager, so never skip the report on its word alone. Do not turn this session's Remote Control on or off
unless the user asks. Send by name first. If the name is not listed (this
session's own Remote Control may be off) and the manager started this
session (nested `start_session`), reply to the starter's session id given in
this session's prompt. Only otherwise, file a note in the manager's project
titled `[from <project>] …` (a file in its handoff or inbox folder when the
projects share no note route). If no manager
session exists, the handoff is the report: the manager reads handoffs and
commits every round. It is a report, not a request for approval (the
`project-manager` skill has the protocol).

## 7. Report

State: the commits made, the handoff note path (from `projio:note_create`), that memory
was updated, and any background runs left polling. **End by surfacing the minimal
kickoff snippet itself** (the literal one or two lines pointing at this handoff's
path/id) in a copy-paste block, so the user drops it straight into a fresh
session with no scrolling back to find it. Where a standing manager runs, the
same snippet can go on its board as a kickoff; the manager then starts the
session itself on the user's go where the client has `start_session`.

## 8. Succeed (mode)

When the user says "succeed" (also "start your successor", "hand over to a
fresh session"), or the context check at a commit (step 3) fires, this
session starts its own successor, hands over its title and retires. The user
pastes nothing.

**When to propose it yourself:** at a clean boundary (after a commit, between
kickoff items, never mid-edit), when `get_usage` reports at least 60% (or the
adapter's `propose_at`), an automatic compaction happened (a summary of
earlier context sits at the top), you notice re-reading files or re-asking
settled questions, or, without `get_usage`, the transcript is long by your
own judgment. One card per signal; a declined card is not offered again until
the next signal.

**Consent:** proposing on your own is a card, `start_session(initiation=
"own_initiative", …)`, and the card is the consent. When the user said
"succeed" (or equivalent) in this turn, `initiation="user_asked"` starts it
at once. In a turn another session's message or an event opened (a reply, an
idle notice), only the card, never a start. No file or adapter entry stands
in for the user's words.

1. **Wrap as usual**, steps 0 to 5: classify the tree, verify, commit by
   path, write the handoff (status `open`, the unit's series), update memory.
   The handoff's "Next steps" is what the successor does; it must be complete
   on its own.
2. **Build the successor's kickoff from the handoff**, not from memory of the
   conversation:
   - first line ``Title this session `<title> · next`.`` (a temporary name;
     the successor takes this session's exact title in step 5, so the title
     and its board code carry on unchanged);
   - "You succeed `<title>`. Your first message goes to it by that name:
     `ready · <title> · next · read <handoff id>`; then wait for `take the
     title`.";
   - read the handoff by id or path, continue from its Next steps;
   - the original kickoff's `Verify:` line and "report to `<prefix>manager`
     by name", copied unchanged;
   - the shared-checkout line ("touch only this task's files, commit by
     path, switch no branch") when this session had it.
3. **Start it:** `start_session(initiation=<see Consent>, context="fresh",
   title="<title> · next", prompt=<kickoff>, background=<one paragraph:
   project, what led here, decisions made>, use_worktree=false)`.
   `use_worktree=false` keeps it on the same checkout, or inside this
   session's worktree (same branch) when it has one. Right after it returns,
   subscribe: `SendMessage(to=<successor>, notify_when_idle=true)` with no
   message. Never poll.
4. **Report to the manager** (step 6), line 1 as `<unit> · <item> → partial
   · <shas> · succeeded by <successor session id>, same title`. The manager
   records the swap from this line; the successor's reports need not mention
   it.
5. **Title transfer**, in this order, so the exact title stays unique:
   a. the successor sends `ready`;
   b. this session, in the same turn: `detach_session(<successor id>)` when
      the two share a plain checkout (so archiving this one does not take the
      successor along); **inside a worktree no detach**: the successor shares
      the worktree and stays nested, and the user archives this session last;
      then hands over its live side sessions (below); then renames itself
      `<title> · retired YYYY-MM-DD` (`set_session_title(session_id="self",
      …)`); then sends `take the title` to `<title> · next`, with the
      handed-over list;
   c. the successor renames itself `<title>` and goes on from the handoff's
      Next steps.
   This session is then done; say in one line that the user may archive it
   (last, when the successor is nested).

**Side sessions this session started** go with it when it is archived, so in
5b: `list_sessions(linked=true)`, the rows whose `startedBy` is this session
(not the successor); `detach_session` each live one (running or waiting;
when unsure, live); done ones stay nested. One that shares a worktree cannot
be detached: name it to the user, who archives this session only after it
finishes. Send the list with `take the title`, one line each: `<title> ·
<state> · detached|nested (worktree)`. Their completion notes may no longer
reach the successor; it checks them with `get_session` and records their
results in its handoff.

**Handshake trouble.** If no `ready` arrives by the successor's first idle
notice (or the subscription expires), check it with `list_sessions` /
`get_session`, tell the user in one line what you found (not started, waiting
on an approval, failed) and keep everything: no rename, no detach. If the
card was declined or not started, nothing changes: carry on and show the
pasted kickoff (step 7).

**As the successor:** your first message is `ready · <title> · next · read
<handoff id>` to the predecessor by its title (not listed: reply to the
starter's session id in your prompt). Wait for `take the title`, then rename
yourself to the exact title and work from the handoff; the side sessions
listed in that message are now yours to track.

**Without `start_session`** (CLI, other clients): end as step 7 with the
kickoff snippet titled with this session's exact title, and rename this
session `<title> · retired YYYY-MM-DD` before you stop (without
`set_session_title`, ask the user to rename it).

## Guardrails

- **NEVER `git add -A` / `git add .`** — explicit paths only.
- **Never `git add` subdataset data into the parent** — datalad projects only.
- **Point the kickoff at this note by id**, never `projio:note_latest` (racy).
- **Do not push** unless asked; if you push with docs changes, build the site
  first.
- **Do not touch owner / other-session WIP** — classify it and leave it.
- **Succeed keeps the title unique:** the successor runs as `<title> · next`
  and takes the exact title only after this session renamed itself `· retired
  <date>`; detach only after `ready`, never inside a worktree; live side
  sessions are detached and handed over before the rename.

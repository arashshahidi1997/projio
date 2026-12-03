---
name: manager-setup
description: >
  Set up a standing manager session for a project, projio or not: ask the
  title prefix and what the manager is for, survey the repo read-only, write
  the manager config and the `<prefix>manager` adapter skill from templates,
  install the project-manager core, create the board with the first kickoff and
  write the first manager handoff. Use when the user asks to "set up a manager"
  for a project, or opens a session titled `<prefix>manager-setup`. Works with
  git and a handoff folder only (no .projio, notio or projio needed).
compatibility: >
  Claude Code. Needs git and Python 3.9+ (the project-manager helpers). Remote
  Control, the sidebar and starting the manager's session need the Claude
  desktop app; without it the user pastes the kickoff.
metadata:
  short-description: Set up the project-manager adapter, board and first kickoff in any project
  tags: [manager, orchestration, setup, adapter]
  portable: true
  tooling:
    mcp:
      - server: projio
        optional: true
        tools:
          - note_resolve
          - note_create
---

# manager-setup

Creates a project's manager from the `project-manager` core, so every manager
is set up the same way instead of from a hand-written kickoff. Read the core
(`project-manager` skill) first: this skill writes its adapter and does not
repeat its rules.

The session is titled `<prefix>manager-setup`; when the prefix is not known
yet, title it once step 1 settles it.

Session tools: the desktop-app steps here (`set_session_title`,
`set_remote_control`, the sidebar, `show_pane`, `start_session`) fall back as
the core's Check your tools says; the setup itself needs only git and Python.

Templates are in this skill's folder (the base directory Claude Code shows on
load; `.claude/skills/manager-setup/` after `projio sync` or a copy):
`templates/manager.yml`, `templates/adapter.md`, `templates/handoff.md`. Fill
every `{{…}}` placeholder; a placeholder with nothing to say becomes a short
"none" line, never stays in the file.

## When to use

- A project has sessions to coordinate and no `<prefix>manager` yet.
- An existing manager drifted from the core (redo steps 3-5 against its
  current files, keep the user's dated decisions).

## Workflow

1. **Ask** (one `AskUserQuestion` batch, recommended option first):
   - the **prefix**: short, ends in `-`, unique across projects. List the ones
     already in use to avoid: titles ending in `manager` from `ListAgents`
     and the client's session list (`list_sessions`), and the other projects'
     configs if a cross-project registry is at hand. Propose one derived from
     the repo name.
   - **what the manager is for**: the kinds of work it tracks (issues from
     other projects, analysis runs, releases, a paper…). This becomes the
     adapter's description, so it must say when to use it.
   - the **working copy**: which clone of the repo sessions work in (when
     there are several, e.g. a shared and a personal one).
   - **push rules**: push only when the user asks (default), or a standing
     approval the user states now (record it dated in the adapter).
   - **scope** (for the routines `good-night`, `good-morning`,
     `board-meeting`, `desk-housekeeping`): this project only (default,
     `scope.role: project`, with the name of a top manager above it if one
     runs), or a top manager over other projects' managers
     (`scope.role: top`, each one's exact name, project root and SSH
     connection if remote, in `scope.below`).
   Then title the session `<prefix>manager-setup` (without
   `set_session_title`, ask the user to rename it).

2. **Detect the layout and survey, read-only.**
   - Layout: **projio** when `.projio/` exists (config `.projio/manager.yml`,
     adapter in `.projio/skills/<prefix>manager/`, installed by `projio sync`);
     else **generic** (config `.claude/manager.yml`, adapter in
     `.claude/skills/<prefix>manager/`). Whether the `projio` command is on
     PATH decides only how the core is installed (step 5).
   - Units: top-level folders, `git log --name-only` of recent commits (which
     paths change together), subrepos or subdatasets (`git submodule status`).
     A unit is what one session owns at a time.
   - Notes: folders where other projects drop notes (`docs/log/issue`,
     `docs/log/idea` in projio; an `inbox/` or `issues/` folder elsewhere),
     and how they name their sender (a `[from <project>]` title, a body line).
     None is a fine answer.
   - Handoffs: an existing handoff folder; else propose `docs/handoffs` (a
     projio project uses `docs/log/handoff` and notio's handoff type).
   - Opener and wrap: the skills sessions start and end with (`projio-orient`
     and `session-wrap` in projio; in a generic project, the handoff by path
     to open and the core's report-back protocol to close).
   - Protected processes: run the core's `procs.py` (read-only) and note
     long-lived servers that must never be proposed for a kill.
   Show the user the proposed units, folders and protected processes, and
   adjust before writing.

3. **Write the config** from `templates/manager.yml` to the layout's path.
   Leave out keys that equal the defaults only when the file stays clear;
   keep `prefix`, `adapter_skill`, `handoffs.dir`, `board.path`, `units`,
   and `scope` when it is not the default (project only, no manager above).
   Create the handoff folder if missing (with a `.gitkeep`).

4. **Write the adapter skill** `<prefix>manager` from `templates/adapter.md`,
   sections in this order: Names · Board · Units of work · What belongs to the
   sessions · Collision unit · Integration · project-specific round sections ·
   Not the manager's. Only what is specific to this project: **no copies of
   core rules** (states, levels, commit and push, decisions, report-back). The
   frontmatter `description` says when to use it.

5. **Gitignore the board and the inbox, install the core.**
   - Add the board's folder (`.scratch/`) and the file inbox (`files_inbox`,
     default `inbox/`; create that folder) to `.gitignore` unless
     `git check-ignore -q` already passes for them. In projio, `projio init`
     and `projio sync` put `/.scratch/` and the inbox in the `# >>> projio >>>`
     block and create the inbox folder; never edit that block by hand (sync
     rewrites it). `.scratch/` is the recommended home for all
     scratch (drafts, reports, viewable outputs), since the Claude app's file
     pane opens only files inside the project; it is never required.
   - projio layout with `projio` on PATH: `projio sync` (copies the core,
     this skill and the adapter into `.claude/skills/`). It also copies other
     skills; tell the user if other sessions have uncommitted skills.
   - Installed as a plugin (the core and this skill from one marketplace):
     nothing to copy; the plugin's skill folders are used as they are.
   - Otherwise: copy the core's folder next to this one,
     `cp -r <this skill's folder>/../project-manager .claude/skills/` (and
     this skill's folder, so the project can redo the setup). The helpers are
     stdlib Python 3.9+; PyYAML is optional.
   - Check: `python3 .claude/skills/project-manager/round.py config` names
     the config, the layout, the folders found (the inbox among them) and
     "gitignored" for the board; `round.py scope` names the role and the
     managers above or below.

6. **Create the board and the first kickoff.**
   `python3 .claude/skills/project-manager/round.py board`, then under
   Delegate add the kickoff that starts the standing manager, coded (e.g.
   `MGR`), tagged **independent**, its prompt in a ```` ```text ```` block
   whose first line is ``Title this session `<prefix>manager`.`` (the
   standing manager's title carries no code), then: turn this session's
   Remote Control on if it is off (`set_remote_control(session_id="self",
   enabled=true)`; the app may show an approval card) and say so in one line,
   unless the user said otherwise; file itself in the sidebar section
   `managers` where the client has one (the core's Start) and say so in one
   line (without Remote Control, it tells the user once that the phone cannot
   reach it); at a laptop it runs in the desktop app (the core's Session
   home); read the first manager handoff (step 7) by
   path (or `projio:note_resolve` in projio), load the `<prefix>manager` skill, run a
   round, stay open as observer and dispatcher, the push rule. Write Delegate's **Recommended now** block
   (`MGR`: start the standing manager) and fill What's up and Sync (names
   only, never a session id: the core's Messaging).
   Kickoffs may instead be files (the core's Board, Kickoffs as data):
   `round.py kickoff new MGR --item "standing manager"`, fill the body, set
   `title: "<prefix>manager"`, and `round.py board` renders Delegate from
   it. A hand-written Delegate is fine too; a board without kickoff files
   works as before.

7. **Write the first manager handoff** from `templates/handoff.md` (in
   projio: a notio note of type handoff) with `series: manager`,
   `status: open`, `git_commit: <HEAD sha after step 8's commit>`. What
   finished: the setup. Decisions the user made: prefix, purpose, working
   copy, push rule (dated). Open: whatever the survey found for the first
   round. The kickoff snippet matches the board's.

8. **Commit by path**: the config, the adapter skill, the handoff folder,
   `.gitignore`, and (generic) the copied skill folders if the project keeps
   `.claude/skills/` in git. `git commit -m "…" -- <paths>`; amend nothing
   another session wrote. Then set the handoff's `git_commit`, commit it.
   No push unless the user's push rule says so.

9. **Report**: the board path (open it with `show_pane`, or give the path), the kickoff code to
   start, and anything left for the user. Where the client has
   `start_session`, offer to start the `MGR` kickoff on the user's go (the
   core's Levels, Dispatcher); otherwise the user pastes it and tells the
   manager the new session's id.

## Packaging (for projects without projio)

`project-manager` and `manager-setup` are plain folders: copy both into a
project's `.claude/skills/` (or `~/.claude/skills/` for every project). The
helpers import nothing from projio. To ship them as a Claude Code plugin, a
repo with `.claude-plugin/plugin.json` and the two folders under `skills/`
works; the helpers are then run from the plugin's folder, the base directory
Claude Code shows when the skill loads.

**Updates.** However the core was installed, a new manager gets updates the
same way as every other: the manager of the project that owns the core
announces each release by message, and this project's manager applies it,
reloads and confirms (the core's Core updates). Put the owning project's
manager in the board's Sync so its messages are recognized; a plugin install
is the simplest to keep current (`claude plugin update <plugin>@<marketplace>`,
once per machine).

## Hard rules

- Survey read-only; write only the files in steps 3-8.
- Never touch another session's uncommitted files; commit by path.
- No core rules in the adapter: it names the project's specifics and points
  to the core.
- Every kickoff's first line is ``Title this session `<…>`.``; a work
  session's title carries the kickoff code, `<prefix><unit> · <CODE> · <item>`.
- The standing manager starts a kickoff's session itself only on the user's
  go and where the client has `start_session` (nested under it, as the
  core's Levels, Dispatcher says); otherwise the user pastes the kickoff.
- The standing manager files itself in the sidebar section `managers` where
  the client has one.
- The standing manager keeps Remote Control on and is addressed by its exact
  session name, never a session id, in the board, kickoffs and memory (the
  core's Messaging); a `[from <project>]` note only when an end has Remote
  Control off or the send fails.
- One standing manager per project, at a laptop in the desktop app (the
  core's Session home).
- Push only by the push rule the user gave.

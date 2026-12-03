---
name: good-night
description: >
  A manager's evening routine: before the user sleeps, collect what each manager in scope recommends starting
  next, pick the kickoffs that can run unattended overnight, let the user choose, start them as sessions on the
  right machine, tell each manager, and leave the board ready for the morning. Use when the user says "good
  night", says they are going to sleep or signing off and asks what to schedule ("I'm going to sleep, any work
  to schedule?", "what can run overnight?"). Runs in a top manager over several projects, or inside one
  project's manager for that project alone (scope from the manager config). Pairs with good-morning.
compatibility: >
  Claude Code. Starting sessions, cards and messaging need the Claude desktop app (start_session,
  SendMessage); without them the user starts the picks from the board. The helpers need git, Python 3.9+
  and, for remote projects, ssh.
metadata:
  short-description: Evening routine - pick and start unattended overnight kickoffs across managers
  tags: [manager, orchestration, routine, overnight, sessions]
  portable: true
---

# good-night: start overnight work

Runs in a standing manager session (`<prefix>manager`). It only **starts kickoffs the managers already wrote**:
it never writes new work for another project and never edits another project's files. Read the
`project-manager` core first; this skill uses its Board, Levels (Dispatcher), Kickoffs as data and Messaging
without repeating them.

**Helpers.** `PM` is the core's folder: `.claude/skills/project-manager` after `projio sync` or a copy, or the
plugin's `skills/project-manager` (the base directory Claude Code shows when the core loads). Run from this
manager's repo root:

```text
python3 $PM/round.py scope                          # role, the managers below or above, peers
python3 $PM/round.py boards recommended [ROOT ...]  # each board's Delegate opening (Recommended now, Running, Hold)
python3 $PM/round.py boards kickoff ROOT CODE ...   # the kickoff prompt for each code
```

Without ROOTs, `boards recommended` reads the roots in scope. A ROOT is a local path or `host:path` (read over
`ssh host`).

## Scope (from the manager config)

`scope` in `.projio/manager.yml` or `.claude/manager.yml` (`round.py scope` shows it). Both modes are
first-class:

- **Top manager** (`scope.role: top`): covers the managers listed in `scope.below`, each with its exact name,
  project root and SSH connection when remote. Never reach outside that list: projects in another top
  manager's scope stay there, and nothing from one scope goes into another scope's files, boards or messages.
- **Inside one project** (`scope.role: project`, the default): a project manager runs the routine for its own
  project only. Its root is `.`; it starts picks with `cwd` = this repo and `use_worktree: false`; step 5 is
  skipped (this manager is the one told). If `scope.above` names a top manager, send it one line at the end:
  `overnight · <project> · <codes> started on the user's pick`.

## 0. For the board

Every run: refresh this manager's board section **For the board** (`decide` / `needs` / `blocked` lines, at most
3, plain words; a `discuss` line asks for a meeting). When a meeting is due (the user asks, a top manager asks)
and `scope.chair` is set, run the `board-meeting` skill. Skip when nothing is listed.

## 1. Collect

1. **Managers in scope.** Top manager: the names in `scope.below`; confirm each is live with `list_sessions`
   (a session titled exactly `<name>`, unarchived). Skip `· retired <date>` and `· next` rows (a succession in
   progress). Inside one project: this session.
2. `round.py boards recommended` in one call. Note which kickoff sessions are already running (titles in
   `list_sessions`, or each board's Sessions table and Running line), so nothing starts twice.
3. **Kickoff files.** A root whose Delegate is rendered from kickoff files (`.scratch/kickoffs/*.md`, an
   `auto:recommended` block) keeps its state there: run `python3 $PM/round.py kickoff list` in that root (over
   `ssh <host> 'cd <root> && …'` for a remote one, with that machine's copy of the core). Before starting a pick,
   `round.py kickoff check <CODE>` there (the collision guard); a refusal keeps the pick off tonight's list.

## 2. Pick what can run overnight

From each board's **Recommended now** (the manager's order is authoritative; never start what it puts on Hold),
keep the kickoffs that can run unattended:

- **Good overnight:** headless re-runs and compute, read-only surveys, commit-only cleanups the user already
  readied, doc fold-ins, small closes.
- **Not overnight:** anything the board marks as the user's steer or as needing the user live (reviews, "show
  the user", design choices up front), anything tagged *depends on* something unfinished, anything that pushes,
  deletes, releases, pays or sends to people, and anything already running.
- **Collisions:** two picks must not write the same unit (same thread, doc, subdataset, package or folder).
  When two share files, keep the manager's higher pick, or start both only if their kickoffs split the files;
  say so in the prompts.
- **B after A:** a pick that depends on another pick tonight can still start now when the dependency is only
  on shared files: B's prompt says "analyze now; write <the shared files> only after A's commit (`git log`
  shows it)". A session cannot start B later from an event turn, so this is the only way B runs overnight. A
  dependency on A's results (not its files) waits for the morning.

## 3. Ask

Say up front, in one chat line, how many picks can start: the app starts at most **5 sessions working at once
and 10 per user message**; picks beyond that become cards (step 4).

`AskUserQuestion`, `multiSelect: true`, at most 4 options per question; group by kind (analysis vs tooling and
housekeeping, or by project). Each option: project and code in the label, one plain line on what it does and
why it suits the night, the manager's top safe pick marked (Recommended). Say in the question that nothing
pushes and that sessions needing an answer wait until morning. Name what was left out and why in the option
text or one chat line, not as options.

## 4. Start

For each chosen kickoff, `round.py boards kickoff <root> <CODE>` (or `round.py kickoff show <CODE> --json` in
that root for kickoff files), then `start_session`:

- `initiation: "user_asked"` (the user's pick is the go), `context: "fresh"`, `title` = the kickoff's session
  title (its `Title this session` line), `name` = the code in lowercase.
- **Where:** a preset matching the project if `list_start_targets` has one; else for a remote root
  `target: "ssh"`, `host: <the entry's host>`, `cwd: <root path>`, `use_worktree: false`; for a local one
  `cwd: <root>`, `use_worktree: false` (inside one project: this repo).
- **prompt** = the kickoff text verbatim, plus:
  - file boundaries against the other picks in the same project, if they share a checkout;
  - the closing line: `Started overnight while the user sleeps (<date>): work unattended as far as you can; if you need the user's decision, ask once and wait, don't guess.`
- **background** (80+ characters): the project, its manager, that it is that manager's pick, that the user
  chose it overnight through this manager, and what runs beside it.
- **Limits.** Over Remote Control (the user on another device), sessions on another host (SSH or a preset)
  cannot be started; only local ones can. Say so and leave those picks on the board for the morning. And
  `start_session` is refused on a turn started by an event or another session's message: start only on the
  user's own turn.
- **Start caps:** at most 5 sessions working at once and 10 started per user message. Picks over the cap, and
  any start that is refused, become cards (`start_session` with `initiation: "own_initiative"` and the same
  prompt) for the user to click; list them on the board.
- **Kickoff files:** after each start, `round.py kickoff start <CODE> --session <id>` in that root.
- Mark a chapter first ("Overnight sessions") when starting two or more, and write one bold title line before
  the calls.
- Without `start_session` (another client): put each pick's kickoff on the board and tell the user to start
  them; record the ids they report.

## 5. Tell the managers (top manager only)

One message per manager below, by exact name: `delegated <CODE>[, <CODE>] · started overnight by <this
manager> on the user's pick (<date>)`, then code → session title, "reports to you at wrap", and what was not
started. If a manager cannot be reached (not listed, Remote Control off, the send fails), use the core's
Messaging fallback (a `[from <project>]` note in its project) or tell the user.

## 6. Board and good night

- This manager's board: add each session to Sessions, by state (running, machine, who it reports to), and one
  What's up line: `Overnight (your pick, HH:MM): <codes by project>. Managers told. Anything needing you waits
  till morning; nothing pushes.` Inside one project, this is the project's own board.
- Reply in a few lines: what runs per project (session links), which managers were told and how, what waits
  for the user in the morning, and where the board is.
- Overnight, as sessions finish: verify each claim against commits (`git -C <root> log`, over ssh for remote
  ones), update the board, one chat line per outcome. Questions they raise go on the board's Decisions for the
  morning; never answer them for the user.

## Hard rules

- Start only kickoffs a manager wrote and the user picked tonight; the pick covers only those sessions.
- Never push, delete, release, pay or send to people, and never start what a manager put on Hold.
- Stay inside the configured scope; write nothing from one scope into another's files, boards or messages.
- No time estimates.

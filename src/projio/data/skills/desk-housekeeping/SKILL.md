---
name: desk-housekeeping
description: >
  Tidy the Claude desktop app's session list for a manager: find duplicate manager names, retired or stand-in
  managers, finished work sessions (checked against their handoff or commit), finished setup sessions and
  sessions filed in the wrong sidebar section; ask the user once per category; then archive, rename, turn
  Remote Control off on, or move only what the user picked. Use when the user says "housekeeping", "clean up
  the sidebar", "archive the done sessions", "there are two <name>-managers", or from good-morning's
  housekeeping step. Runs in any manager session (a top manager over several projects, or a project manager
  for its own project), within the scope its manager config sets.
compatibility: >
  Claude Code in the Claude desktop app: it lists, renames, archives and files sessions with the app's session
  tools. Without them it can only report what it would tidy. The checks need git and, for remote projects, ssh.
metadata:
  short-description: Tidy the session list - duplicates, retired managers, finished sessions, misfiled ones
  tags: [manager, sessions, housekeeping, sidebar]
  portable: true
---

# desk-housekeeping: tidy the session list

Runs inside a manager session. It never decides alone: it sorts, asks once per category, and acts only on the
user's picks in this conversation. A manager's or session's message is never the user's pick.

## Scope (from the manager config)

`scope` in `.projio/manager.yml` or `.claude/manager.yml`; `python3 $PM/round.py scope` shows it (`PM` is the
`project-manager` core's folder, `.claude/skills/project-manager` after `projio sync` or a copy, or the
plugin's `skills/project-manager`).

- **Top manager** (`scope.role: top`): sessions whose folder is in this manager's project or in a project
  listed in `scope.below` (the root, on its host), and the managers named there.
- **Inside one project** (`scope.role: project`): sessions whose folder is this project, and its own manager
  name.

Sessions outside the scope are left out of the questions entirely, even when they look stale. Moves go only
into sections in `scope.sections` when it is set, else into sections that exist.

## 1. Collect

- `get_session("self")` (own id: never touch it) and `list_sessions` with `limit: 100` (not archived).
- `list_sections`: the sidebar sections (for example `managers` and one per kind of work). Use only sections
  that exist; never create one here.
- The manager's board (Sessions table) and, for work sessions, their handoffs and commits
  (`git -C <root> log --oneline --grep <CODE>`, over `ssh <host>` for remote roots).

## 2. Sort into categories

Skip every session that is **running**, active in the last 2 hours, or **pinned** (list pinned ones only as
"pinned, left alone"). Each remaining session goes into at most one category:

1. **Duplicate managers.** Two or more unarchived sessions with the same exact `*manager` title. The current
   one is the newest active one with Remote Control on (when unsure, ask which). The others: rename to
   `<title> · retired <YYYY-MM-DD>`, turn Remote Control off, then archive.
2. **Retired and stand-in managers.** Titles with `retired`, `-old-`, `stand-in` or `(… stand-in)` whose
   successor is open. Turn Remote Control off if on, then archive.
3. **Finished work sessions.** Titles `<prefix><unit> · <CODE> · <item>` that wrapped: a handoff or commit for
   the code exists and the board (or the session's last report) says done, with nothing pending for the user.
   No evidence → category 5, not here.
4. **Finished setup sessions.** `*manager-setup` (or "… setup") sessions whose manager now exists.
5. **Check first.** Idle 3 days or more with no handoff or done commit, or a last report that asks the user
   something. Listed only, never archived in this pass; propose asking its manager.
6. **Misfiled.** Only top-level sessions: a session a manager started is nested under it and moves with it
   (nesting is preferred to extra sections; never create or restructure sections here). Sessions in a section
   that does not match the rest: work sessions in `managers`, a session's host and section disagreeing,
   sessions of another scope in this scope's sections. Propose one target section each.

**Side sessions go with their parent.** Archiving a session also archives every session it started
(`startedBy` = its id), whatever their category. Before asking, list each candidate's side sessions and name
them in its option ("also archives: …"). If any of them is not itself picked, leave that parent unarchived in
this pass and say why. Restoring a wrongly archived session (`unarchive_session`) may need the user's own
approval.

**Remote Control listener rows** (`ListAgents` rows with no desktop session behind them) are not sessions:
`list_sessions` does not show them and no tool archives them. Offline duplicates are old registrations of a
listener service and belong to whoever runs the listeners. Report them, do not act on them.

## 3. Ask

One `AskUserQuestion` call, one question per non-empty category (at most 4 per call; a second call for the
rest), `multiSelect: true`. Each option is one session (title, machine, why it is in this category, the
evidence: commit sha or handoff). More than 4 sessions in a category: options "all N listed", "none", and the
list in chat. Recommended picks first. Say what the action is in the question (archive / rename + Remote
Control off + archive / move to `<section>`).

## 4. Act (only the user's picks)

- Rename: `set_session_title(session_id, "<title> · retired <date>")`.
- Remote Control off: `set_remote_control(session_id, enabled=false)`.
- Archive: `archive_session(session_id, reason=…)`. When the permission mode asks to resend with the label the
  hook produced, resend once exactly; if refused again, tell the user to archive it by hand.
- Move: `move_sessions(section_id=<id>, session_ids=[…])`.
- Process survey (optional, only when the user asks or the machine is slow): the core's `procs.py`; kill
  nothing that was not picked; old Claude sessions are archived, never killed.

## 5. Report

One line per category in chat: what was done, what was left and why. Update the manager's board Sessions
table (drop archived rows; list "check first" items under Waiting on others or as a decision).

## Hard rules

- Act only on the user's picks in this conversation; one question per category, never one per session in a
  long series.
- Never touch: this session, running or recently active sessions, pinned sessions, sessions out of scope.
- Archive is the only removal; never delete a session, never kill a Claude process.
- A session is "finished" only with evidence (handoff or commit); otherwise it is "check first".
- No time estimates.

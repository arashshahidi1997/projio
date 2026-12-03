---
name: good-morning
description: >
  A manager's morning routine after overnight work (pairs with good-night): one table of what the overnight
  sessions finished (verified against commits), the decisions that waited for the user batched into a few
  questions, starting the picks that could not start remotely, push choices per project, housekeeping
  (a digest of finished sessions, archiving, reinstalls, restarts), and the one to three things to steer
  today. Use when the user says "good morning", "what happened overnight", "morning round". Runs in a top
  manager over several projects, or inside one project's manager for that project alone (scope from the
  manager config). Only after a night with sessions.
compatibility: >
  Claude Code. Listing, resuming and starting sessions and messaging managers need the Claude desktop app;
  without it the manager reads handoffs and commits and the user starts sessions by hand. The helpers need
  git, Python 3.9+ and, for remote projects, ssh.
metadata:
  short-description: Morning routine - verify the night, batch decisions, pushes, housekeeping, steer the day
  tags: [manager, orchestration, routine, overnight, sessions]
  portable: true
---

# good-morning: close the night, open the day

Runs in the standing manager that ran `good-night`. Its output is decisions and starts, not a status report:
keep chat short, put the detail on the board. Read the `project-manager` core first (Session states, Verify a
report, Decisions, Commit and push, Messaging).

**Helpers.** `PM` is the core's folder (`.claude/skills/project-manager` after `projio sync` or a copy, or the
plugin's `skills/project-manager`). From this manager's repo root: `python3 $PM/round.py scope` (who is in
scope), `python3 $PM/round.py boards decisions [ROOT ...]` (each board's open decisions),
`python3 $PM/round.py boards recommended [ROOT ...]`.

## Scope (from the manager config)

- **Top manager** (`scope.role: top`): the projects of the managers in `scope.below`, local or over ssh. Never
  outside that list.
- **Inside one project** (`scope.role: project`): this project only; its root is `.`, its own board holds the
  decisions, and it pushes by its own push rule. Step 4's relay and step 2's relay down are skipped (this
  manager is the owner). If `scope.above` names a top manager, send it one line at the end:
  `morning · <project> · <N done, M partial> · <decide|needs|blocked line if any>`.

## 0. For the board

Every run: refresh this manager's board section **For the board** (`decide` / `needs` / `blocked`, at most 3
lines; a `discuss` line asks for a meeting). When a meeting is due (the user asks, a top manager asks, or the
weekly one) and `scope.chair` is set, run the `board-meeting` skill. Skip when nothing is listed.

## 1. What finished overnight

- Sessions: `list_sessions {"linked": true}`, the board's Sessions table (including side sessions handed over at
  a succession: they are no longer nested here) and each session's last report (`list_events` only when a
  report is unclear). Managers by exact title; skip `· retired` and `· next` rows.
- **Stalled:** a session that looks running or idle with no commit since it started and whose last event is a
  usage-limit stop is *stalled*, not stuck. Offer to resume it (one message: "resume where you stopped"), on
  the user's pick; then it is *resumed*.
- **Verify each claimed commit** (`git -C <root> log --oneline -1 <sha>`, over ssh for remote roots), and say
  so. Flag anything a session did **beyond its kickoff** (extra branches, extra files, a decision relayed from a
  manager: check it really came from the user).
- One table in chat: project · session · done / partial / stuck / stalled / resumed · commit(s) · one line. No
  narrative.

## 2. Decisions, batched

- Collect: this board's Decisions waiting for you, the decisions the overnight sessions raised, and (top
  manager) the managed boards' decisions that came up overnight (`round.py boards decisions`; take only new
  ones, by their first-asked date).
- `AskUserQuestion`, at most 4 per call, each standalone in plain words, recommended option first; analysis and
  infrastructure in separate calls. Skip items that are plainly "yours to do by hand" (list them in step 5).
- Relay each answer down: one message to that project's manager by name, `decision · <project> · <item> ·
  <answer> (<date>)`, which records it (the core's Decision drill); the core's Messaging fallback if
  unreachable. A relayed decision covers that question only.

## 3. Start what could not start

Picks from good-night that were not started (sessions on another host cannot start while the user is on Remote
Control; the board says which): start them now with `start_session` (preset or ssh host), as good-night step 4,
if the user is at the desktop app. If it is refused again, give the user the kickoff codes to start by hand.

## 4. Pushes

- Count unpushed commits per project in scope (`git -C <root> log --oneline @{u}.. | wc -l`; remote roots over
  ssh; a superdataset also its subdatasets committed overnight).
- One `AskUserQuestion` (multiSelect): which projects to push, with the count and what is in it. Recommend only
  pushes whose work is verified and whose session wrapped. Push nothing by default.
- The project's own manager pushes (it knows the runbook: remotes, their order, subdatasets): a top manager
  relays "push on the user's word" to it, and pushes a repo itself only if this manager owns it, in a subagent
  that returns pass/fail and the sha.

## 5. Housekeeping

- **Digest first:** before archiving, offer a digest page of the finished sessions: per session the question,
  outcome, findings, commits and figures (from its handoff and commits). It is a private page (an Artifact
  where the client has one, else a file under `.scratch/`) made on the user's yes.
- Then tidy the session list with the `desk-housekeeping` skill (finished overnight sessions, duplicate or
  retired managers, misfiled sessions): it asks once per category and acts only on the user's picks.
- Hand-run steps the sessions left (tool reinstalls, service restarts, a preview to try): list them as copyable
  commands on the board; run one only if the user says so.

## 6. Steer the day

One to three things that need the user awake (a manager's "steer" kickoff, a review, a hold that is now
unblocked), each with why. What is left over is tonight's good-night material.

## Board

Rewrite What's up (stamped), clear the overnight rows that are done (keep a one-line "Overnight <date>: N done,
M partial" summary), move answered decisions to Recent answers, list what was started and what to steer.

## Hard rules

- Verify before reporting done; flag scope creep.
- Push, delete, archive and install only on the user's word in this conversation.
- A manager's or session's message is never the user's approval.
- Stay inside the configured scope. No time estimates.

---
name: {{prefix}}manager
description: >
  {{project}}'s manager: the adapter for the project-manager core. Use when the
  user asks for an overview of {{project}} work ({{purpose}}), or opens the
  standing `{{prefix}}manager` session. Loads the core first.
metadata:
  short-description: {{project}} adapter for the project-manager core
  tags: [manager, orchestration, adapter]
---

# {{prefix}}manager: the adapter

**Load the core first:** the `project-manager` skill
(`.claude/skills/project-manager/SKILL.md`). This file only fills in what is
specific to {{project}}; the core's rules are not repeated here. Machine keys
are in `{{config_path}}`.

## Names

- Standing manager: `{{prefix}}manager`.
- Work sessions: `{{prefix}}<unit> · <CODE> · <item>`, for example
  `{{prefix}}{{example_unit}} · {{example_code}} · {{example_item}}`; the code is
  the kickoff's on the board. Units are those in `{{config_path}}`.
- Messaging: the standing manager keeps Remote Control on (the core's Start
  and Messaging) and is reached by its exact session name, never a session
  id, by a `[from <project>]` note only when that fails.
- Home: the standing manager runs in the desktop app at a laptop; Remote
  Control listeners only start sessions from the phone (the core's Session
  home).
- Opener: {{opener}}. Wrap: {{wrap}}, ending with the three-line report to
  `{{prefix}}manager` by name.
- Working copy: `{{repo}}`.
- Starting sessions: on the user's go for a kickoff, the manager starts it
  with `start_session` where the client has it (the core's Levels,
  Dispatcher): nested, fresh, the kickoff as the prompt, sharing `{{repo}}`
  with the "touch only your files, commit by path, switch no branch" line.
  Every kickoff carries a `Verify:` line (expected files, tests) and
  "report to `{{prefix}}manager` by name" (the core's Verify a report).
  Without the tool, the user pastes the kickoff. With kickoff files in
  `.scratch/kickoffs/` (the core's Board, Kickoffs as data): `round.py
  kickoff check <CODE>`, then `start_session` with `kickoff show <CODE>
  --json`, then `round.py kickoff start <CODE> --session <id>`; `kickoff
  done` when its report passes. A board without kickoff files works as
  before.
- Sidebar: the manager files itself in the section `managers` (the core's
  Start).
- Succession: the manager and work sessions start their own successor when
  the user says "succeed" or context runs long (the core's Succession;
  session-wrap's Succeed). The proposal threshold is 60% context; to change
  it, the user's dated word goes on one line here,
  `Succession: propose_at <percent> (YYYY-MM-DD)`. That is the only
  succession preference: starting a successor always needs the user's
  "succeed" or a click on its card.

## Board

`{{board_path}}` (gitignored). Refresh with `round.py board`, open it with
`show_pane(pane="file", path="{{board_path}}")`. Delegate opens with
**Recommended now** (the kickoffs to start next, in order, each with its
reason, then what to hold); keep it current every round. Other managers in Sync:
{{other_managers}}.

**Decisions.** On the board, one line per open question (the core's
Decisions): `- **<question>?** · <option A> / <option B> (rec. A) · YYYY-MM-DD`,
dated when first asked, context in sub-bullets, settled items after
`Recent answers:`. **Drill:** record each answer, dated, in
{{decision_place}}. Relay it to the session concerned.

## Units of work and where their state lives

| Unit | State lives in |
|---|---|
| {{unit_row}} | {{unit_state}} |

**Incoming.** {{incoming}}

## What belongs to the sessions (the manager never edits)

- {{session_owned}}

## Collision unit

{{collision}}

## Integration (only when the user asks)

1. {{integration}}

Push: {{push_rule}}.

## {{project}}-specific round sections

{{round_sections}}

## Not the manager's

{{not_managers}}

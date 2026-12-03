---
title: "{{title}}"
date: {{date}}
timestamp: {{timestamp}}
series: "{{series}}"
status: open
git_commit: "{{git_commit}}"
refs: []
---

<!-- File name: handoff-{{timestamp}}-<slug>.md in the handoffs folder (handoffs.dir in the manager config).
     status: open | consumed. When writing a new handoff in a series, set the previous one to consumed.
     A manager handoff has series: manager and git_commit: <HEAD sha>, the watermark `round.py since` reads.
     A work session's handoff has series: <unit> and these sections instead: What shipped · Uncommitted /
     in flight · Parked or broken · Next steps · Kickoff prompt. A work session that succeeds itself
     (session-wrap, Succeed) builds its successor's kickoff from this handoff: first line
     `Title this session `<title> · next`.`, then "You succeed `<title>`. Your first message goes to it by
     that name: `ready · <title> · next · read <handoff id>`; then wait for `take the title`.", the handoff
     to read, the original Verify: line and report line, and the shared-checkout line if it had one. -->

**How to resume (one paste):** the kickoff snippet at the end.

## What finished
-

## Decisions the user made (don't re-ask)
-

## Open, for the next manager
1.

## Kickoff snippet

Successor (started by this manager with `start_session`; the project-manager core's Succession):

```text
Title this session `{{prefix}}manager · next`. You succeed `{{prefix}}manager`. Read the handoff {{handoffs_dir}}/handoff-{{timestamp}}-<slug>.md, then load the {{prefix}}manager skill (it loads the project-manager core). Your first message goes to `{{prefix}}manager` by that name: `ready · {{prefix}}manager · next`; if that name is not listed, send it to the starter's session id given with this prompt. Then wait for `take the name`. On it, rename this session `{{prefix}}manager`, put the side sessions listed in that message on your board's Sessions table, run the core's Start steps (Remote Control on, file into `managers`), send `moved · {{prefix}}manager · <machine>` to the cross-project manager in scope if one runs, send `named · {{prefix}}manager` to `{{prefix}}manager · retired <date>`, and run a round. Stay open as observer and dispatcher (start a kickoff's session yourself with start_session on my go where the app has it); decisions to me through AskUserQuestion; commit by path; {{push_rule}}.
```

Pasted (no `start_session`; the old manager renamed itself `{{prefix}}manager · retired <date>` first):

```text
Title this session `{{prefix}}manager`. Turn this session's Remote Control on if it is off and tell me in one line. File this session in the sidebar section `managers` where the app has one and tell me in one line. Read the handoff {{handoffs_dir}}/handoff-{{timestamp}}-<slug>.md, then load the {{prefix}}manager skill (it loads the project-manager core) and run a round. Stay open as observer and dispatcher (start a kickoff's session yourself with start_session on my go where the app has it); decisions to me through AskUserQuestion; commit by path; {{push_rule}}.
```

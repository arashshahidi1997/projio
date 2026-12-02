# Session succession: a session starts its own successor

**Status:** Approved 2026-12-02, pending implementation. The user answered the five open questions
(see Decisions at the end): propose at 60%; a work-session successor keeps the same title; no `mode: ask`;
no detach inside a worktree; the manager records the swap from the report line.
**Session:** `projio-core · SUCC · spec session succession` (spec only)

## Summary

A manager or a work session whose context runs long writes its handoff, starts its successor itself
with `start_session`, hands over by a short message exchange, and retires. The user no longer pastes a
kickoff. Today the pieces exist apart: session-wrap writes a handoff plus a kickoff snippet, and the
project-manager core's "Stay lean, restart" writes a manager handoff and asks the user to start the new
manager. Succession joins them and adds the start and the handshake.

It ships in the portable skills (projio-workflow plugin), so it works in any git project. It lands as a
`succeed` mode of session-wrap plus a "Succession" section in the project-manager core that replaces
"Stay lean, restart" (which stays as the fallback).

## 1. Name and trigger

- **Name:** succession. **Trigger word:** the user says "succeed" (also "start your successor",
  "hand over to a fresh session"). That loads session-wrap (its description names the word) or, in a
  manager, the core section.
- **Context is measurable in the desktop app.** The brief assumed agents cannot read their context use.
  They can there: `get_usage()` (deferred tool `mcp__ccd_session_mgmt__get_usage`) returns this
  session's `percentUsed` and `autoCompactsAtPercent`. Measured in this session: 12% of a 1M window,
  auto-compact at 97%. Outside the desktop app (CLI, other clients) there is no such reading, and the
  session falls back to the signals below.
- **When a session proposes it on its own:** at a clean boundary (after a commit, between kickoff
  items, never mid-edit), when any of these holds:
  1. `get_usage` reports context at or above **60%** (an adapter may change it: `succession.propose_at`);
  2. an automatic compaction happened (the session sees the summary of earlier context at its top);
  3. it notices it is re-reading files or notes it already read this session, or re-asking settled
     questions;
  4. without `get_usage`: the transcript is long by its own judgment (many rounds, many large reads).
  A manager checks `get_usage` once per round; a work session at each commit. Never poll.
- Proposing is one card (section 2), once per signal; a declined card is not offered again until the
  next signal.

## 2. Consent

The app's rules: `start_session` with `initiation="user_asked"` needs the user's own words in this
turn; `"own_initiative"` shows a card the user starts with a click; a turn that another session's
message or an automated event opened cannot start a session (it may still show a card).

**Decision:**

- **Card by default.** A session that proposes succession on its own calls `start_session(initiation=
  "own_initiative", …)` with the full kickoff as the prompt. The card is the consent: one click starts
  the successor.
- **`user_asked` when the user said "succeed"** (or equivalent) in this turn. No card, it starts.
- **Peer-opened turns** (a report, a core update, an idle notice): card only, never a start.
- **No standing approval to start.** An adapter cannot turn a file entry into the user's words, and the
  app would rightly treat it as own initiative. The only preference an adapter may record (dated) is
  the threshold, `succession: {propose_at: <percent>}`. The card is always the ask.

## 3. Steps for a work session (session-wrap, mode `succeed`)

1. **Wrap as usual**, steps 0 to 5: classify the tree, verify, commit by path, write the handoff
   (status `open`, the unit's series), update memory. The handoff's "Next steps" is what the successor
   does; it must be complete on its own.
2. **Build the successor's kickoff from the handoff**, not from memory of the conversation:
   - first line ``Title this session `<title> · next`.``, a temporary name; the successor takes the
     predecessor's exact title in step 5, so the title (and its board code) carries on unchanged;
   - "You succeed `<title>`. Your first message goes to it by that name: `ready · <title> · next ·
     read <handoff id>`; then wait for `take the title`." (section 5);
   - read the handoff by id or path, continue from its Next steps;
   - the original kickoff's `Verify:` line and "report to `<prefix>manager` by name", copied unchanged;
   - the shared-checkout line ("touch only this task's files, commit by path, switch no branch") when
     the predecessor had it.
3. **Start it:** `start_session(initiation=<section 2>, context="fresh", title="<title> · next",
   prompt=<kickoff>, background=<one paragraph: project, what led here, decisions made>,
   use_worktree=false)`. `use_worktree=false` keeps it on the same checkout, or inside the
   predecessor's worktree (same branch) when the predecessor has one.
4. **Report to the manager**, the usual three lines, line 1 as `<unit> · <item> → partial · <shas> ·
   succeeded by <successor session id>, same title`. The manager records the swap on its board from
   this line (Sessions table; with kickoff files the kickoff's `session_id`, see section 7). The
   successor's own reports need not mention it.
5. **Title transfer**, the same order as managers (section 4), so the exact title stays unique:
   a. the successor sends `ready` (section 5);
   b. the predecessor, in the same turn: `detach_session(<successor id>)` when the two share a plain
      checkout (so archiving the predecessor does not take the successor along); **inside a worktree
      no detach**: the successor shares the worktree and stays nested, and the user archives the
      predecessor last; then renames itself `<title> · retired YYYY-MM-DD`; then sends `take the
      title` to `<title> · next`;
   c. the successor renames itself `<title>` and goes on from the handoff's Next steps.
   The predecessor's state becomes `done`; it says in one line that the user may archive it (last,
   when the successor is nested).

## 4. Steps for a manager (project-manager core, section Succession)

The exact name `<prefix>manager` must stay unique, and messages must keep a home. The successor starts
under a temporary name and takes the exact one only after the predecessor gave it up.

1. **Predecessor writes the manager handoff** as "Stay lean, restart" says today (series `manager`,
   `git_commit` watermark, previous handoff `consumed`), commits it by path.
2. **Starts the successor** (consent as section 2): title `<prefix>manager · next`, the handoff's
   kickoff snippet as the prompt, `context="fresh"`, `use_worktree=false`. The snippet tells it: read
   the handoff, load the adapter (which loads the core), send the predecessor `ready · <prefix>manager
   · next` by the name `<prefix>manager`, and wait for `take the name`.
3. **On `ready`** the predecessor, in the same turn:
   a. `detach_session(<successor id>)` (a nested manager would be archived with its parent and could
      not be filed in `managers` on its own);
   b. renames itself `<prefix>manager · retired YYYY-MM-DD`;
   c. sends `take the name` to `<prefix>manager · next`.
   The name has no owner between b and the successor's rename. A send in that gap fails and the sender
   falls back to its note (Messaging), which is safer than two sessions sharing the name.
4. **The successor** renames itself `<prefix>manager`, runs Start (Remote Control on for its own
   session, file into `managers`), sends worklog-manager (or the cross-project manager in scope) the
   one line `moved · <prefix>manager · <machine>`, sends the predecessor (`<prefix>manager · retired
   YYYY-MM-DD`) `named · <prefix>manager`, then runs a round.
5. **On `named`** the predecessor turns its Remote Control off, tells the user in one line that it is
   retired and may be archived, and stops. Messages that still reach it get the Messaging reply
   (`retired · resend to <prefix>manager`, forward once).

Remote Control stays on at the predecessor until step 5, so peers and the phone reach a manager at every
step except the short gap in 3.

## 5. Handshake

- **The successor's first message** (`ready`) goes to the predecessor by name (work session: the
  predecessor's title; manager: `<prefix>manager`), and the predecessor answers `take the title` /
  `take the name` to `<title> · next` / `<prefix>manager · next`. If the name is not listed, it replies to the starter's session id
  given in its own prompt (it was started nested), the same rule as the report-back protocol.
- **The predecessor subscribes, never polls:** right after `start_session` returns, it calls
  `SendMessage(to=<successor>, notify_when_idle=true)` with no message.
- **If no handshake arrives** by the successor's first idle notice (or the subscription expires): the
  predecessor checks it with `list_sessions` / `get_session`, then tells the user in one line what it
  found (not started, waiting on an approval, failed) and keeps everything: no rename, no Remote
  Control change, no detach. The handoff and the paste-ready kickoff (section 6) stay valid.
- **If the card was declined or not started:** nothing changes; the predecessor carries on and shows
  the paste-ready kickoff.

## 6. Fallback without `start_session` (CLI, other clients)

As today. session-wrap ends with the kickoff snippet in a copy block, titled with the predecessor's
exact title (the predecessor renames itself `<title> · retired YYYY-MM-DD` before it stops, or the user
renames it); a manager shows its handoff's kickoff snippet and follows
the current name transfer: it retires itself (rename, Remote Control off where it can) before it stops,
and the new manager takes the name and sends `moved`. Without `set_session_title`, the user renames.

## 7. Where it lands and how it ships

**Decision: no new skill.** Succession reuses the handoff, the kickoff shape, the report and the
Messaging rules these two skills already hold; a separate skill would repeat them and need its own
trigger.

- `session-wrap/SKILL.md`: a step 8 "Succeed (mode)" with section 3; description gains "or says
  succeed / start your successor"; context check at commits (section 1).
- `project-manager/SKILL.md`: section "Succession" (sections 1, 2, 4, 5) replaces "Stay lean, restart",
  which keeps its handoff format and becomes the fallback paragraph; Hard rules get two lines (the
  name and title order of sections 3 and 4; detach only after `ready`, never inside a worktree).
- `manager-setup/templates/handoff.md`: the kickoff snippet gets the successor variant (`· next` title,
  `ready` / `take the name` lines); `adapter.md` gets an optional `Succession: propose_at <percent>`
  line.
- `round.py`: `kickoff succeed <CODE> --session <id>` records the new session id on a started kickoff
  (today `kickoff start` refuses a non-proposed one).

**Ships** as projio-workflow **0.7.0** (behavior change, minor bump in `.claude-plugin/marketplace.json`),
exported with `projio skills export --marketplace <projio-plugins dir>`, committed there by path, pushed
on the user's word, then announced by the core-update message to each manager.

**Consumer projects:** update the plugin (`claude plugin marketplace update`, then `claude plugin update
projio-workflow@<marketplace>`) or re-copy the skill folders; reload the core (the manager's Core
updates steps). projio projects also get the copies from `projio sync`. Nothing else is required; the
adapter's `Succession:` line is optional.

## Decisions (user, 2026-12-02)

1. **Threshold:** propose at 60% context (`propose_at` in the adapter may change it).
2. **Work-session title:** the successor keeps the same title. During the overlap it runs as
   `<title> · next`; the predecessor renames itself `<title> · retired YYYY-MM-DD` before the successor
   takes the title (section 3, step 5), the same order as managers.
3. **No `mode: ask`:** the card is enough; `propose_at` is the only preference.
4. **Worktrees:** no detach there. `detach_session` refuses a side session that shares another
   session's worktree, so the successor shares the worktree and stays nested; the user archives the
   predecessor last.
5. **Board:** the manager records the swap from the predecessor's report line.

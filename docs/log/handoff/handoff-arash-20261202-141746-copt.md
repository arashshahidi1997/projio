---
title: "projio-core COPT, codio tools opt-in except func_doc (figio folded in)"
date: 2026-12-02
timestamp: 20261202-141746
tags: [handoff]
series: ""
branch: master
status: mergeable
git_commit: "88c9895"
refs: [docs/specs/codio-decision.md, docs/specs/figio-decision.md]
---

## How to resume

Branch `master`. Committed, not pushed (push left to the manager). Running MCP servers keep the old
tool set until restarted: after a restart, projects that do not enable codio or figio lose those tools.

## What shipped this session

- 88c9895 feat(mcp): COPT, codio and figio tools opt-in, codio_func_doc stays on
  - `src/projio/mcp/toolset.py`: `OPT_IN` gains `figio` and `codio` (FIGT from figio-decision folded in, it
    had not landed). New `OPT_IN_EXEMPT = {"codio": ("codio_func_doc",)}` keeps func_doc on everywhere.
    New `opt_in_state(spec, enabled)` → per group `on` / `named` / `off`.
  - `ecosystem_status` returns `opt_in_tools` from `opt_in_state` (no server introspection, so it is safe
    inside a running tool call).
  - `_generate_claude_md` (init.py): a `codio_func_doc` row in the always-on part of the routing table. The
    codio and figio rows were already gated on `packages.yml`, which matches the opt-in trigger.
  - Instructions: repo CLAUDE.md (mcp/codio.py, mcp/figio.py lines), `docs/reference/mcp-tools.md` (codio
    note + new "Opt-in tool groups" section), skills codelib-discovery, pipeio-guide, pipeio-flow-create,
    projio-orient, questio-ground/-investigate/-iterate/-session, mcp-tool-scaffold (OPT_IN/OPT_IN_EXEMPT
    step), literature-presentation and progress-report-deck (figio), project skill figio-guide. docs/prompts
    copies synced.
  - Worklog instructions (the rule's places 1 and 2): no codio or figio rows there, nothing to change.
- Verify: `PYTHONPATH=src /storage2/arash/infra/uv-tools/projio/bin/python3 -m pytest tests -q` → 679 passed,
  2 skipped (tests/test_mcp_codio.py and test_mcp_figio.py green). New toolset tests: exemption, explicit list,
  opt_in_state. Live check on the real server with no packages.yml: 165 tools, of codio/figio/present only
  `codio_func_doc` (plus `manuscript_figure_*`) remain; stderr "opt-in groups left out: codio, figio, present".

## Explicit PROJIO_MCP_TOOLS and opt-in (asked by the kickoff)

- A list that names single tools keeps exactly those, whether or not the group is enabled: pixecog's
  sirocampus entry (`rag,paper_*,citekey_resolve,library_get,codio_get,codio_list,codio_func_doc,codio_discover,
  codio_vocab,codio_registry`) keeps all six codio tools it names (checked against the real server's names).
- The enabled check reads `.projio/packages.yml` under that entry's `PROJIO_ROOT`. sirocampus and pixecog both
  have `codio: enabled: true` (pixecog also figio), so neither project loses anything; pixecog changes nothing.
- A non-empty list is itself a filter: a list that does not name `codio_func_doc` leaves it out, the exemption
  only applies to the default (unset or removal-only) set. Written in mcp-tools.md.

## Decisions taken here

- `manuscript_figure_build_all` / `manuscript_figure_insert` stay in the manuscript group (on); they degrade
  without figio. `present_figure_insert` is already opt-in with `present`.

## ⚠️ Uncommitted / in flight (not mine, untouched)

`docs/log/handoff/index.md`, `docs/log/issue/index.md`, `packages/biblio` pointer, untracked issue note.

## Prioritized next steps

1. Restart MCP servers where wanted; largescale-infraslow's CLAUDE.md routing table lists 8 codio tools it has
   not enabled (codio-decision "Fixes"): regenerate it with `projio sync` or enable codio there.
2. Kickoffs 2-4 of codio-decision (pipeio dead `Registry.load`, codio README, pixecog trial) are unchanged.

## Kickoff

Read `docs/log/handoff/handoff-arash-20261202-141746-copt.md`, continue from Prioritized next steps, branch master.

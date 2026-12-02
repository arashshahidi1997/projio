---
title: "projio-site · HBOOK · handbook triage"
date: 2026-12-02
timestamp: 20261202-031500-hbook01
tags: [handoff]
series: "projio-site"
branch: "master"
status: open
git_commit: "f04a03e"
refs: [docs/specs/projio-site-from-workshop.md, docs/log/handoff/handoff-arash-20261202-023500-qhome01.md]
---

# projio-site · HBOOK · handbook triage

**How to resume (one paste):** branch `master`, commit `f04a03e`, not pushed (push is the manager's call). Read `docs/specs/projio-site-from-workshop.md` §1 Handbook and §5, then this note. No restart needed.

## What shipped

- `f04a03e` docs(handbook): 18 pages published on the Quarto site (`docs/_quarto.yml` render list + `handbook` sidebar + navbar "Handbook" → `handbook/index.qmd`):
  index, 00 why-this-stack, 00 single-author-fragility, 10 (all 3), 20 (all 3), 30 (all 4), 40 reactive-cells + analysis-notebooks, 50 quarto-for-the-site (rewritten from "MkDocs for the site") + quarto-for-deliverables, 99 honest gaps (trimmed to 5 gaps).
- Port: `.md` → `.qmd` (git renames), front matter, callouts; removed the "Sources & anchors" blocks, outline-shorthand "Frame" sections, TODO placeholders, September-workshop framing and day mapping. Stale facts fixed: DataLad from PATH + `projio sibling` / `projio-remotes` (was labpy conda wrap), no lab env names in Snakemake commands, figio/codio described as little-used, no worklog anywhere in published pages.
- Workshop visuals folded in (12): concept-two-arrows, concept-entropy, concept-bids-r2, concept-raw-derived, concept-datalad, overview-datalad, concept-snakemake-dag, concept-wildcards, concept-rule-script, concept-marimo-reactive, concept-marimo-pair, concept-quarto-r3. Synced and committed by WFLOW (`fd1deb0`, `ca04e39`).
- `mkdocs.yml`: handbook nav line removed and `/handbook/` added to `exclude_docs`, so unpublished drafts (including chapter 80 and 70/captures-tasks-queues) are on neither site. `docs/handbook/mkdocs.yml` removed.
- Outside my boundary, by necessity: two old log task notes (`task-arash-20260507-222028-504938`, `task-arash-20260511-handbook-90-future-directions`) had 3 links repointed `.md` → `.qmd`, else MkDocs `--strict` fails.

## Verify

- Quarto: the committed tree (checked out from the commit's index into scratch) renders with `quarto render docs` (pixi `site` env, 1.9.38): exit 0, no warnings.
- `grep -ri worklog` over the 18 published `.qmd` files and their rendered HTML: empty. Remaining worklog mentions are only in unpublished drafts (70, 80, 90, references, _outline, why-interactivity).
- MkDocs `--strict` (scratch output dir): only remaining warning is an untracked `docs/index.html` stray render artifact ("conflicts with index.md"), not from this commit; it comes from in-place renders in the shared checkout (see below).
- Preview: `quarto preview` of a scratch copy of docs/ on port 8707 (http://localhost:8707/handbook/). Snapshot from ~03:05, includes WFLOW's pages as they were then.

## Uncommitted / in flight

- Not mine: WFLOW's hunks in `docs/_quarto.yml` and `mkdocs.yml`, its staged renames under docs/tutorials|how-to|explanation, `docs/log/handoff/index.md`, `docs/log/issue/*`, `.claude/`.
- Stray in-place render output appears in docs/ (`docs/index.html`, and earlier `docs/handbook/**/*.html`, which I deleted). Sources: a QHOME-era `quarto preview docs --port 8704` still running since 02:21 (serves a "Quarto Render Error" page now) and a long `quarto render docs` from another session. Concurrent in-place renders race (one failed with lstat ENOENT on a handbook .html). Render a copy, or `--output-dir`, while sessions share the checkout.
- `pixi run -e site …` currently fails to solve (certifi pin conflict after SKSRV relock); `pixi run --frozen -e site …` works.

## Parked (not published, stay as .md drafts, out of both sites)

- 00 why-interactivity: built around a worklog goal graph and a placeholder explorable (E1). Needs a rewrite without worklog.
- 40 handbook-explorables: zero examples; publish once a first explorable exists (gap 4).
- 50 two-surfaces-one-cross-link-protocol: premise was MkDocs handbook + Quarto workshop; obsolete now both are Quarto. Candidate for deletion (user's call).
- 60 projio (6): May 2026 state; stale against today (biblio CLI-first with 34 deprecated MCP tools, figio parked, codio pre-alpha, questio gone, RAG not trusted). Needs a fact-check pass against the code before publishing; figio/codio chapters probably wait on those decisions.
- 70 agentic: claude-code-and-mcp, permissions, skills mention worklog and questio/conda; captures-tasks-queues is worklog throughout. Strip worklog, update to plugin skills, then publish the first three.
- 80 orchestration: worklog, never public. Kept in the repo as drafts (not deleted). If the user wants them out of the repo too, or a private copy elsewhere, that is their decision.
- 90 future directions: heavy worklog; rewrite or drop.
- references.md, _outline.md: internal.
- Prose style: the ported chapters keep many em-dashes from the May drafts; new and rewritten text avoids them. A style pass is open.

## For agw-manager (workshop repo, not touched)

- `shared/visuals/concept-bids-r2/` names its files `_concept-bids-web.md` (no `-r2`), unlike other revisions; WFLOW's sync now handles it, but a consistent naming rule would help.
- The handbook now credits the course on 00 why-this-stack, 00 single-author-fragility, 99 and the handbook index.

## Prioritized next steps

1. Manager/user: review the published handbook (preview 8707 or a fresh render), then push with QHOME/WFLOW.
2. Kickoff: 70 agentic triage (strip worklog, plugin skills, publish 3 chapters).
3. Kickoff: 60 projio fact-check against current code (notio, pipeio, biblio/indexio first).
4. User decision: delete or keep 80, 90, two-surfaces drafts.
5. Stop the stale 8704 preview (`pkill -f "quarto preview docs"` kills the in-place one; mine on 8707 is `quarto preview …/scratchpad/docs`).

## Kickoff prompt
> Read handoff `docs/log/handoff/handoff-arash-20261202-031500-hbook01.md` (`note_resolve(note_id="20261202-031500-hbook01")`) and continue from Prioritized next steps on `master`.

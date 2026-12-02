---
title: "projio-site · WFLOW · workflow pages and the Quarto port"
date: 2026-12-02
timestamp: 20261202-030116-wflow01
tags: [handoff]
series: "projio-site"
branch: "master"
status: open
git_commit: "6779066"
refs: [docs/specs/projio-site-from-workshop.md, docs/log/handoff/handoff-arash-20261202-023500-qhome01.md]
---

# projio-site · WFLOW · workflow pages and the Quarto port

**How to resume (one paste):** branch `master`, not pushed (push is the manager's call). Read
`docs/specs/projio-site-from-workshop.md` sections 2 and 5, then this note.

**Restart needed (new MCP tools)?** no

## What shipped this session

- New pages (spec 2.1 ranks 2, 3, 7): `docs/workflow.qmd` (eleven visuals, one habit each, each linked to the page
  that does it with projio), `docs/get-started.qmd` (terminal, Git, pixi, uv, Claude Code, optional DataLad/Quarto,
  `uv tool install "projio[all]"`, a ready-check), `docs/explanation/working-with-an-agent.qmd` (the cheat sheet's
  do/why table with a projio column, context budget, where a skill lives, patterns, the skill-install warning).
- Ported all of `docs/tutorials/`, `docs/how-to/`, `docs/explanation/` from MkDocs `.md` to Quarto `.qmd`
  (`git mv`, so history follows), except the five retired questio/presentio pages, which stay `.md` on MkDocs under
  `/dev/`. Each page was checked against the current CLI and code, adapted per spec 2.1 ranks 4–6 and 8, and given
  its 2.2 visuals; pages that adapt workshop text end with a `.foot` line linking the course page. New tutorial
  `docs/tutorials/pipeline.qmd` ("Your first pipeline", rank 6). No worklog, questio or presentio as current anywhere.
- Section index pages rewritten (`tutorials/`, `how-to/`, `explanation/index.qmd`) and grouped by habit.
- `docs/_quarto.yml`: render list (WFLOW block), navbar (The workflow, Get started, Docs menu to the Quarto
  sections), one docked sidebar per section. `mkdocs.yml`: the three sections leave the nav, replaced by links to the
  Quarto site. `docs/index.md` (MkDocs home at `/dev/`) is now a short developer landing page; it no longer presents
  questio/presentio as current. MkDocs-side links into moved pages (`reference/skills.md`, `specs/deliverables.md`,
  `tutorials/questio-setup.md`) now point at the published Quarto URLs.
- `docs/index.qmd`: home links go to the Quarto pages; the "moving page by page" line now points at `/dev/` for
  reference and developer docs.
- `docs/theme.scss`: `.visual-note`, `.visual-tool`, `.foot` available on every page (home.css keeps home layout).
- Visuals: 38 more synced (43 in `docs/assets/workshop/`, 23 MB, plain git), manifest updated.
  `scripts/workshop_visuals.py`: `files_for` now finds the web file of revised folders (`overview-subagents-r2`
  holds `_overview-subagents-web.md`). `check`: all 43 current against workshop 57d63b5.
- Verify: `quarto render docs` on an isolated copy of `docs/` (the shared `docs/_site` was being emptied by another
  session's render/preview): 53 pages, no warnings, 7 min. `mkdocs build --strict`: passes (65 s). Output scanned for
  leftover `:::`, `!!!`, `{{<`: none. Visual layout not checked in a browser; a preview of the verified build ran on
  port 8708 (this machine's preview range) from the scratchpad.
- Commits: `6779066` (pages and config), `ca04e39` (sync reads `license`/`credit` from the workshop's
  `catalog.yml` first, then `meta.yml`; `concept-bids-r2`, `concept-git-r2` synced for HBOOK), `fd1deb0` (36 visuals).

## Uncommitted / in flight

- Not mine, left alone: `docs/handbook/**` (HBOOK committed its own hunks of the shared configs in f04a03e); `src/**`
  (SKSRV); `.claude-plugin/marketplace.json`, `CHANGELOG.md`, `pyproject.toml`, `packages/*` pointers,
  `docs/log/{handoff,issue}/index.md`, `docs/reference/configuration.md`.
- A `quarto preview` on port 8704 was running in this checkout (not started by WFLOW). A preview watching `docs/`
  re-renders into `docs/_site/` and can collide with a full `quarto render` (seen once: a rename error on a handbook
  page). Stop previews before a full render.

## What's parked / broken

- Render time: a full `quarto render docs` takes well over ten minutes on gamma2; the inlined steppers (300–650 KB
  each, fonts inlined per visual) dominate. `workflow.qmd` carries eleven of them (about 4 MB). An improvement:
  preview.png thumbnails on the workflow page linking to the stepper on the target page, or a shared font file.
- The engineering/science diagram on `explanation/delegation-model.qmd` was removed (the Excalidraw SVG shows questio);
  V3 (VIZP) replaces it.
- `concept-git-r2` is synced but placed nowhere yet (its target, a data-versioning tutorial, does not exist);
  `concept-bids-r2` is used by HBOOK in handbook 10.
- Code issues found while checking the pages (not fixed, `src/` and `packages/` were out of scope):
  1. `projio add claude` hardcodes `mcp__worklog__*` into `.claude/settings.json` (`src/projio/init.py` ~1721,
     1738): personal tooling in shipped output.
  2. `projio init --kind study` still writes `mkdocs.yml` and questio stubs (`plan/questions.yml`,
     `plan/milestones.yml`), against study-template-defaults D1/D5; `projio site` has no Quarto framework.
  3. `biblio rag sync` / `biblio_rag_sync` default to `.projio/biblio/rag.yaml` and `codio rag sync` (CLI) to
     `infra/indexio/config.yaml`; new projects use `.projio/indexio/config.yaml`. The search tutorial passes
     `--config` explicitly.
  4. biblio registers docling texts as corpus `bib`, but the `literature-discovery` skill queries `corpus="papers"`.
  5. `src/projio/mcp/report.py` progress template: embed hint uses `../../../code/...`; from
     `docs/deliverables/reports/<name>/` the root is four levels up (the bib path in the same file uses four).
  6. `marimo-session` skill points to `docs/tutorials/marimo-notebooks.md` (now `.qmd`); `pipeio-flow-create`
     templates import `sutil.repo_root` (lab-specific).
  7. figio and codio opt-in (decided) is not in `src/projio/mcp/toolset.py` (only `present` is opt-in).
  8. notio's result template still has questio-era fields (`question`, `milestone`, `source_flow`); no shipped
     `decision`/`handoff` note templates in notio itself.
  9. `docs/reference/workspace-layout.md` documents `.projio/projio.yml`, `state/`, `cache/`, which init never writes.

## For agw-manager (workshop repo, not touched)

- 36 more visuals now copied into projio (list in `docs/assets/workshop/manifest.yml`); a change to any of them in the
  workshop should be followed by `scripts/workshop_visuals.py sync` here.
- Revised folders name their web file without the revision suffix (`overview-subagents-r2/_overview-subagents-web.md`)
  while others keep it (`overview-literature-r3/_overview-literature-r3-web.md`); one rule would help.
- Still open from QHOME: `license:`/`credit:` keys in each `meta.yml`, `shared/visuals/catalog.yml`, a projio row in
  the cheat sheet's "Where to go next".

## Prioritized next steps

1. Manager/user: review the site in preview, then push together with QHOME's commits (the `/dev/` URL move decision
   from QHOME still applies; tutorials/how-to/explanation URLs change from `/projio/<path>/` to
   `/projio/<path>.html`).
2. File the code issues above as projio issues (projio-core), worklog hardcoding first.
3. Render speed / page weight (see parked).
4. Reference pages (CLI, workspace layout, configuration, MCP tools, skills) are the last reader-facing section on
   MkDocs; port them next, fixing workspace-layout's stale folders.

## Kickoff prompt (paste into the next session)

> Read handoff `docs/log/handoff/handoff-arash-20261202-030116-wflow01.md` (`note_resolve(note_id="20261202-030116-wflow01")`) and
> continue from Prioritized next steps on `master`.

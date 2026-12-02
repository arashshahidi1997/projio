---
title: "projio-site · QHOME · Quarto reader-facing site skeleton"
date: 2026-12-02
timestamp: 20261202-023500-qhome01
tags: [handoff]
series: "projio-site"
branch: "master"
status: open
git_commit: "b8d0add"
refs: [docs/specs/projio-site-from-workshop.md]
---

# projio-site · QHOME · Quarto reader-facing site skeleton

**How to resume (one paste):** branch `master`, commits `88449a6` and `b8d0add`, not pushed (push is the manager's call). Read `docs/specs/projio-site-from-workshop.md` (WSITE) sections 2 to 5, then this note.

**Restart needed (new MCP tools)?** no

## What shipped this session

- `b8d0add` ci(docs): `.github/workflows/docs.yml` builds Quarto (`quarto render docs` -> `docs/_site/`), then MkDocs `--strict -d site`, copies it to `docs/_site/dev/`, uploads `docs/_site` as the Pages artifact. `mkdocs.yml`: `site_url` now `.../projio/dev/`, `exclude_docs` for the Quarto files (`_site/`, `_quarto.yml`, `_brand.yml`, `theme.scss`, `*.qmd`, `assets/home.css`, `assets/workshop/`), and five pages retired from the nav (tutorials/questio-setup, tutorials/presentio-deck, how-to/presentio-cross-project, explanation/questio, explanation/presentio; files kept, still built, reachable by link). `pixi.toml`: env `site` (Quarto 1.9.x only, no default feature) with tasks `site-build`, `site-preview`; task `docs-dev` in the default env (MkDocs into `site/`, copied to `docs/_site/dev/`).
- `88449a6` feat(site): `docs/_quarto.yml` (render allowlist: `index.qmd` only; navbar links into `/dev/...` root-relative, which Quarto rewrites to relative), `docs/_brand.yml` and `docs/theme.scss` (workshop copies with source notes, projio name, `assets/logo-mark.png`: a cropped transparent version of `logo.png`), `docs/assets/home.css`, `docs/index.qmd` (hero question, entropy-desk/shelves pair, concept-entropy, overview-context, concept-project-memory, four habit cards naming the projio part second, install, package table, course credit footer), `docs/assets/workshop/` (5 visuals: `_<name>-web.md` + `preview.png`, 2.9 MB, plain git) with `manifest.yml`, and `scripts/workshop_visuals.py sync|check` (PyYAML + stdlib; workshop path from `--workshop` or `PROJIO_WORKSHOP_ROOT`).
- Verify: `pixi run -e site site-build` renders with no warnings; `pixi run docs-dev` (MkDocs `--strict`) passes; preview checked at 1400 px and 390 px (brand, fonts, five visuals, cards). `PYTHONPATH=src .../uv-tools/projio/bin/python3 -m pytest tests -q`: 656 passed (no test covers docs or the script). `workshop_visuals.py check`: all current against workshop commit 57d63b5.

## CI change, reviewed (not run: no push)

- Order matters: Quarto first (a full render empties `docs/_site/`), MkDocs second. The assemble step fails loudly if Quarto produced no `index.html` or if `dev/` already exists.
- Quarto pinned to 1.9.38 via `quarto-dev/quarto-actions/setup@v2` (the release exists; it is what pixi's `site` env resolves). Bump both together.
- No pixi in CI on purpose: the default pixi env installs every editable package from `packages/`, which the plain checkout does not have. MkDocs keeps the existing `pip install '.[docs]'` path.
- Includes are inlined at render, so the workshop visuals need no annex or workshop access in CI.
- URL change on the first deploy: every MkDocs page moves from `/projio/<path>` to `/projio/dev/<path>`. Old deep links (PyPI page, package READMEs, other sites) break until updated or until each page moves into Quarto at its old path. No redirects were added. Worth a decision before pushing.
- Risk not checked: GitHub Pages serves `dev/404.html` only under `/dev/`; the root has no 404 page (Quarto made none).

## Uncommitted / in flight

- Not mine, left alone: `docs/log/handoff/index.md`, `docs/log/issue/index.md`, `docs/log/issue/issue-arash-20261124-015509-368164.md`, `packages/biblio` pointer, `.claude/skills/`, `.claude/worktrees/`.
- `pixi.lock` also refreshed the editable metadata of `packages/biblio` (0.4.1 -> 0.5.0, `mcp>=2.3`) and `packages/figio` (hash): pixi re-reads editable packages on any lock. That reflects the checkout's current submodules, not a change of mine.
- A Quarto preview may still run on port 8704 (this machine's preview range) from this session; stop it with the session or `pkill -f "quarto preview docs"`.

## What's parked / broken

- The MkDocs home (`docs/index.md`, now served at `/dev/`) and the section index pages still present questio and presentio as current; they were outside this kickoff's files. WFLOW should fix them as it ports.
- `docs/_site/dev/` in local preview: starting `site-preview` empties `docs/_site/`; run `pixi run docs-dev` after it for the `/dev/` links to work (noted in `_quarto.yml`).
- Shared code with QSITE: none needed. `src/projio/site.py` untouched. If QSITE grows a "Quarto front door + MkDocs under a subpath" build for study projects, the CI assemble step here is the pattern to reuse.
- Visual licenses: `license: null` for all five in the manifest (the workshop's `meta.yml` has no `license:`/`credit:` keys; credit is set to "The Agentic Research Workflow course").

## For agw-manager (workshop repo, not touched)

- Add `license:` and `credit:` keys to each visual's `meta.yml` (the sync script picks them up automatically).
- Fill `shared/visuals/catalog.yml` (status: current/retired, reusable outside the course).
- The five visuals copied into projio: entropy-desk, entropy-shelves, concept-entropy, overview-context, concept-project-memory (workshop commit 5e27cd3 for all). A change to these in the workshop should be followed by `workshop_visuals.py sync` in projio.
- Cheat sheet "Where to go next": a projio row (unchanged from the WSITE list).

## New tooling / capabilities

- `scripts/workshop_visuals.py sync [NAME ...] | check` (maintainer step, not CI).
- pixi env `site`; tasks `site-build`, `site-preview` (extra args pass through, e.g. `--port N`), `docs-dev`.

## Prioritized next steps

1. Manager/user: decide on the `/dev/` URL move (accept, or add redirect stubs) before pushing `88449a6`/`b8d0add`; then push and watch the first `docs` run.
2. WFLOW: port pages into Quarto (each added to the `render:` list and the navbar, and removed from `mkdocs.yml` nav in the same change), sync the rest of the 2.2 visuals with `workshop_visuals.py sync NAME`.
3. HBOOK can start in parallel (handbook stays on MkDocs under `/dev/handbook/` until then).
4. Consider a root `404.qmd` in the render list.

## Kickoff prompt (paste into the next session)
> Read handoff `docs/log/handoff/handoff-arash-20261202-023500-qhome01.md` (`note_resolve(note_id="20261202-023500-qhome01")`, not note_latest) and continue from Prioritized next steps on `master`.

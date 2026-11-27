# projio site from the workshop's content

Status: draft, for the user's review (2026-11-27, session WSITE). Plan only; no site changes yet.

The agentic-workshop (`/storage2/arash/teaching/agentic-workshop`, its own repo and manager `agw-manager`) teaches
the agentic research workflow that projio implements. Its Quarto course site (`course/`) has explanations and about
sixty studio visuals that projio's MkDocs site lacks. This spec says what to bring over, where the shared material
lives, which site framework it lands in, and the sessions that do it.

Sources read (read-only): the workshop's `course/_quarto.yml` (render list), `index.qmd`, `primer.md`, `setup.md`,
`resources.md`, `game.qmd`, `_brand.yml`, the four day handouts and slide outlines, `talks/`, `extend/cheatsheet.qmd`,
`modules/`, and `shared/visuals/` (each `meta.yml`); projio's `mkdocs.yml`, `docs/index.md`, tutorials, how-to,
explanation, reference, handbook (with `_outline.md`), `docs/assets/`, `.github/workflows/docs.yml`, and
`docs/specs/study-template-defaults.md`.

## 0. What the two sites are today

**Workshop course site.** Quarto website, `_brand.yml` (IBM Plex, ink `#151b23`, burnt orange `#b5541f`), `theme.scss`,
`assets/home.css`. Published to GitHub Pages from the `public/` subdataset
(`arashshahidi1997.github.io/agentic-workshop/course/`); the main repo is on GitLab LRZ and is not public. Four parts
(Explore & consolidate, Ground, Organize, Extend), each a handout + one deck + numbered exercises on one running
example (Evolution of Trust, then OpenNeuro ds007822). Visuals live in `shared/visuals/<name>/` as studio deliveries:
`_<name>-web.md` (a self-contained raw-HTML stepper with fonts inlined, about 600 KB, included with
`{{< include >}}`), `_<name>-click.md` (deck version), an SVG, `preview.png`, `meta.yml` (title, message, audience,
credits) and `NOTES.md`. The SVG/PNG/HTML files are git-annexed there. `shared/visuals/catalog.yml` exists but lists
nothing yet.

**projio site.** MkDocs Material + `monorepo` + `ezlinks`, built `--strict` in CI (`.github/workflows/docs.yml`,
`pip install '.[docs]'`). Nav: Home, Handbook (sub-site), Tutorials (13), How-to (9), Explanation (10), Reference (5),
Specs, Deliverables, Pipelines, Log (notio sub-sites). Visuals: five Excalidraw SVGs and one PNG. A local
`mkdocs build --strict` from the pixi-global mkdocs fails on the missing `monorepo` plugin (CI installs it; the local
tool env does not), and Material now prints its MkDocs 2.0 notice.

Problems on the projio side that this work will run into, whatever the framework:

- The home page and tutorials describe the tool, package by package. Nothing shows what working this way looks
  like end to end, which is what the workshop does best.
- The Handbook calls itself a "stub", is a "companion to the September 2026 workshop" with a day mapping the workshop
  no longer uses, and its chapters are drafts from May 2026.
- Handbook chapter 80 (Worklog overview, goals, cross-project dispatch) and 70/captures-tasks-queues document the
  personal worklog hub, which should not be in shipped docs.
- Tutorials and explanation still carry deprecated subsystems as first-class pages: questio (replaced by analysis
  threads, `study-template-defaults.md` D5) and presentio (deprecated; decks are Quarto reveal.js).
- No "get started" for someone who has never used pixi, Claude Code or a terminal workflow; Quickstart assumes all of
  it.

## 1. Overlap map

Rows follow projio's nav. "Workshop" names the page or section, then the visuals (folder names under
`shared/visuals/`). "Gap" says what each side lacks.

### Front door

| projio page | Workshop coverage | Gap |
|---|---|---|
| `index.md` (Home) | `index.qmd`: hero question "Could someone, or a fresh agent, continue your project without you?", the entropy-desk/shelves pair, the four parts as cards with one habit each. Visuals: `entropy-desk`, `entropy-shelves`, `concept-two-arrows`, `overview-week` | projio's home opens with packages and tables; no why, no picture of the workflow. Workshop home has no tool layer (by design). |
| *missing:* "The workflow" (what projio is for, in one page) | `talks/recap.qmd` (the whole course as ~20 visual slides), `extend/cheatsheet.qmd` "The course in one line per part" | projio has no single page tying the stack together; the recap deck is the best existing one. |
| *missing:* Get started / setup for newcomers | `setup.md` (per-OS install: pixi, Git Bash, Claude), `primer.md` (shell, config vs code, Git identity; a ready-check) | projio's Quickstart starts at `pip install projio`. |
| *missing:* Cheat sheet | `extend/cheatsheet.qmd`: commands, pixi/uv/conda table, "Working with an agent" do/why table, patterns (interviewer, ground truth, reproducer, claim auditor), where to go next | none in projio. |

### Tutorials

| projio page | Workshop coverage | Gap |
|---|---|---|
| Quickstart | `explore/exercises/00-setup.qmd` (clone, check the agent) | workshop's setup is tied to the eot project. |
| Ecosystem Overview | none (workshop is tool-agnostic) | projio-only. Needs one picture of where each package sits on the workflow (new visual V1). |
| Project Setup Workflow | `organize/index.qmd` "Your project, session after session" (spec, progress file, CLAUDE.md, fresh session); exercise 25 | projio page is mechanics of `projio init`; the workshop has the habit around it. |
| Note-Driven Workflow | `overview-context`, `concept-project-memory`, `concept-decision-records`, `concept-coming-back-r2` | projio has the tooling; the workshop has the reason. |
| Semantic Search Pipeline | Ground 12 (grep first, then search by meaning). `concept-retrieval-r3`, `concept-evidence-chain`, `concept-llm-wiki` | workshop is honest about when retrieval loses; projio's page is not. |
| Agent-Driven Ingestion | Ground 10–11: Docling, read with a Skill. `overview-literature-r3`, `concept-docling`, `concept-read-paper-skill` | close match to biblio + `paper-text` / `literature-sourcing`. |
| Shared Code Library | Explore 05 (modularize). `concept-modularize`, `overview-promote`, `concept-explore-consolidate` | projio's code tiers (notebook → script → utils → lib) are exactly the workshop's promote story. |
| Agent Orchestration | Extend deck "Hand it over". `overview-subagents-r2`, `concept-subagents-r2`, `concept-context-budget-r2`, `concept-threads` | projio page is about its own tools. |
| Grand Routine | Ground 14–16 (decide, plan with "wrong if", interpret). `overview-idea-loop`, `concept-plan-first`, `overview-plan`, `concept-plan-mode`, `concept-research-loop` | grand routine predates analysis threads; workshop's loop is the cleaner statement. |
| Research Orchestration (Questio) | none | deprecated subsystem; retire the page, point to analysis threads. |
| Site & Docs Workflow | Ground 13 (review in Quarto). `concept-quarto-basics`, `concept-quarto-r3` | projio page is MkDocs-centric, against the Quarto default. |
| Marimo Reactive Notebooks | Explore 01–04, `explore/marimo.qmd`. `overview-marimo`, `concept-marimo-reactive`, `concept-marimo-pair` | good match; workshop has the pairing habit (specify, delegate, inspect, correct). |
| Presentio Deck Iteration | Extend "Present your result". `concept-result-slide` | deprecated subsystem; retire, point to `quarto-talks`. |
| *missing:* Snakemake pipeline (pipeio) from scratch | Explore 06–09, `game.qmd`. `concept-snakemake-dag`, `concept-wildcards`, `concept-rule-script`, `overview-rulegraph`, `overview-snakemake-report`; the card game | projio has pipeio specs, no beginner path. |
| *missing:* Data versioning (DataLad + BIDS) | Organize 20–24. `concept-git-r2`, `concept-datalad`, `overview-datalad`, `concept-bids-r2`, `overview-bids`, `concept-raw-derived`, `overview-trace-figure` | projio has how-to/siblings and handbook drafts only. |

### How-to

| projio page | Workshop coverage | Gap |
|---|---|---|
| Initialize, MCP, Siblings, Site, Dev env, Report, Skills without projio | Siblings: Organize 21; Task running / dev env: `concept-environments` + cheat-sheet pixi/uv/conda table; Report: Ground 13 + `concept-quarto-r3`; Skills without projio: `skills-where`, `skills-in-action-slides-r2`, `overview-routine-skill`, `skills-community` | how-to pages stay task recipes; each gains one visual at most. |
| Presentio Cross-Project Imports | none | deprecated; retire. |

### Explanation

| projio page | Workshop coverage | Gap |
|---|---|---|
| Ecosystem, Architecture, Workspace Architecture, Package Integration | `overview-context`, `concept-project-memory` (one home per question) | projio's core principle ("the repository is the primary unit of knowledge") has no picture; these two visuals are it. |
| Delegation Model | `concept-explore-consolidate` (two speeds), `concept-raw-derived` | partial; projio's engineering/science split needs its own visual (redo of the Excalidraw one, V3). |
| Search Before Creation | `concept-retrieval-r3`, `concept-evidence-chain` | partial: the workshop's "every tool loses somewhere" belongs here. |
| Agent Safety & Permissions | `concept-verification`, `concept-agent-loop`, cheat-sheet "Before you install someone else's Skill" | projio page lacks the verification kinds (it ran / the method fits / the claim holds). |
| Questio, Presentio | none | deprecated; move under a "Deprecated" heading or drop from nav. |
| *missing:* What an agent is, and why structure | Explore opening deck: `concept-agent-loop(-talk)`, `concept-autonomy`, `entropy-desk`, `concept-entropy`, `entropy-shelves`, `concept-two-arrows` | the "why projio" argument, which projio states nowhere as clearly. |

### Reference

CLI, Workspace Layout, Configuration, MCP Tools, Skills: projio-only. The workshop has no counterpart and needs none.
Skills reference could link the workshop's `skills-where` visual.

### Handbook

| Handbook chapter | Workshop coverage | Gap |
|---|---|---|
| 00 Frame | Explore opening (entropy, sustainability, two arrows) | the handbook frame is long prose; the workshop says it in three visuals. |
| 10 BIDS, 20 DataLad, 30 Snakemake, 40 Marimo | Organize 21–23, Explore 01–09, `modules/organize-version.md`, `modules/pipeline.md`, `modules/explore.md` (instructor plans, tied to ds004148) | heavy overlap; the handbook drafts go deeper (strict raw root, RIA, snakebids), the workshop is better taught. |
| 50 Publication | Ground 13 | "MkDocs for the site" contradicts the Quarto default. |
| 60 projio | none | projio-only, keep. |
| 70 Agentic | Extend deck, cheat sheet "Working with an agent" | close match; workshop version is tighter and sourced. |
| 80 Orchestration (worklog) | none | personal tooling; remove from the public site. |
| 90 Future directions, 99 Honest gaps | Extend "what must remain human" discussion | keep projio's; link the workshop discussion slides. |

### Workshop-side gaps (for `agw-manager`, not acted on here)

- No pointer from the course to the tools that carry its habits further (projio, the `projio-workflow` skill plugin:
  `session-wrap`, `always-complete`, `literature-sourcing`, `analysis-log`). A "Where to go next" row in the cheat
  sheet would do.
- `shared/visuals/catalog.yml` is empty, so nothing records which visuals are current, retired, or safe to reuse
  outside the course. Section 3 depends on it.
- Visual credits live only in each `meta.yml` free text (for example "Art: Nicky Case · ncase.me/trust · CC0"). A
  `license:` and `credit:` key per visual would let projio print them without reading prose.
- The deck-only visual `overview-bids` has no `_web.md` (the Organize deck includes `steps/step-1.svg` directly).

## 2. What to bring over, ranked by value to a new projio user

### 2.1 Text to adapt

The workshop teaches a habit to a person in a room with a running example; projio's docs should describe the same
habit as a standing practice with the tool that supports it. Each adaptation therefore (a) drops the running example
(Evolution of Trust, ds007822) or keeps it only as a link to the course, (b) replaces "in exercise N you…" with "in
your project you…", and (c) adds the projio piece (skill, CLI command, MCP tool) after the habit, never before.

| Rank | Workshop source | projio target | How it changes |
|---|---|---|---|
| 1 | `index.qmd` hero question + four parts | Home | The question becomes projio's opening line; the four parts become four cards, each naming the habit and then the projio part (pipeio, biblio, DataLad helpers, skills). Package tables move below the fold. |
| 2 | `talks/recap.qmd` + cheat sheet "one line per part" | new page "The workflow" | Deck turned into a scroll page: one visual and two sentences per step, each step linking to the tutorial that does it with projio. |
| 3 | cheat sheet "Working with an agent" + "Patterns to try next" | new page "Working with an agent" (Explanation) or folded into Agent Safety | Keep the do/why table and its sources nearly verbatim; add the projio skill that automates each row where one exists (session-wrap for the progress file, subagent reviewer, always-complete). |
| 4 | `organize/index.qmd` "Your project, session after session" + slides "Start · work · end", "'Done' means a check passed" | Project Setup Workflow tutorial | The three stops (start, midway, end) become the frame around `projio init`; files named as projio creates them. |
| 5 | Ground handout + slides (Discover, Investigate) | Agent-Driven Ingestion, Semantic Search, Grand Routine | Docling → read with a Skill → grep then search → plan with "wrong if" becomes the biblio + analysis-thread path; replaces questio language. "Every tool loses somewhere" goes into Search Before Creation. |
| 6 | Explore handout 01–09 | Marimo tutorial, Shared Code Library, new pipeline tutorial | Explore → promote → rule → report, with projio's code tiers and pipeio commands; the card game linked, not embedded. |
| 7 | `setup.md` + `primer.md` | new "Get started" (before Quickstart) | Keep the per-OS install and the ready-check; drop the course env and dates; point to pixi and Claude Code; say which parts projio needs and which are optional. |
| 8 | cheat sheet pixi/uv/conda table + `concept-environments` | How-to: Run tasks / Dev environment | Table as is; matches projio's runner selection (pixi, none, conda legacy). |
| 9 | Extend "what must remain human", "Individual gains, collective questions" | Handbook 99 / 90 | Link or short quote; it is opinion with sources, kept with its slides. |

### 2.2 Visuals to reuse as is

Studio deliveries, current revision, generic enough that a projio reader does not need the course. Ranked.

| Rank | Visual | projio target |
|---|---|---|
| 1 | `overview-context` (the chat forgets, the project remembers) | Home or The workflow; Workspace Architecture |
| 2 | `concept-project-memory` (one home per question) | Note-Driven Workflow; Workspace Architecture |
| 3 | `entropy-desk`, `entropy-shelves`, `concept-entropy` | Home hero; Explanation "why structure" |
| 4 | `concept-agent-loop` | Explanation "what an agent is"; Handbook 70 |
| 5 | `overview-idea-loop`, `concept-plan-first`, `concept-research-loop` | Grand Routine / analysis threads |
| 6 | `concept-explore-consolidate`, `overview-promote`, `concept-modularize` | Shared Code Library; code tiers |
| 7 | `overview-literature-r3`, `concept-docling`, `concept-read-paper-skill`, `concept-evidence-chain`, `concept-retrieval-r3`, `concept-llm-wiki` | Ingestion, Search, Search Before Creation |
| 8 | `concept-verification`, `overview-subagents-r2`, `concept-subagents-r2`, `concept-context-budget-r2` | Agent Safety; Agent Orchestration |
| 9 | `skills-where`, `skills-in-action-slides-r2`, `overview-routine-skill` | Reference: Skills; Skills without projio |
| 10 | `concept-snakemake-dag`, `concept-wildcards`, `concept-rule-script`, `overview-snakemake-report` | pipeline tutorial; Handbook 30 |
| 11 | `concept-marimo-reactive`, `concept-marimo-pair`, `overview-marimo` | Marimo tutorial; Handbook 40 |
| 12 | `concept-git-r2`, `concept-datalad`, `overview-datalad`, `concept-raw-derived`, `concept-bids-r2` | data-versioning tutorial; Handbook 10/20; Siblings how-to |
| 13 | `concept-environments`, `concept-quarto-basics`, `concept-quarto-r3`, `concept-decision-records`, `concept-coming-back-r2`, `concept-two-arrows` | Dev env; Report; Note workflow; Home |

Not reused: every superseded revision (the `-r2`/`-r3` older siblings), `-talk` variants (deck pacing), and
`overview-trace-figure` (built on the ds007822 figure; reuse only if the studio makes a generic cut).

### 2.3 Visuals to redo or make new (briefs for the viz studio, via `viz-draft`)

| ID | Visual | Brief (one line) | Kind |
|---|---|---|---|
| V1 | projio on the workflow | The four workshop habits as a horizontal band; under each, the projio pieces that carry it (pipeio, biblio/indexio, notio, DataLad helpers, skills), one MCP server underneath. | new |
| V2 | projio shape (redo) | Redo `docs/assets/excalidraw/projio-shape` in the workshop house style; drop questio and presentio, add analysis threads and the skills layer. | redo |
| V3 | engineering vs science (redo) | Redo `delegation-model`: pipeio builds the machinery, result notes and threads carry findings, deliverables tell the story; arrows point one way. | redo |
| V4 | code tiers as promotion | `overview-promote` generalized: notebook → flow script → `code/utils` → `code/lib` with the codio role at each step; no EoT names. | redo of a workshop visual |
| V5 | a session's lifecycle | Kickoff → orient → work with checks → session-wrap (commit, handoff, report); the next session reads the handoff. Built from `concept-coming-back-r2` and `overview-context`. | new |
| V6 | bib pipeline (redo) | Redo `bib-pipeline`: srcbib → merge → compiled.bib, plus docling/grobid derivatives the agent reads, in the house style. | redo |
| V7 | trace a figure (generic cut) | `overview-trace-figure` with a neutral study (one subject, one rule, one figure), so it is not tied to ds007822. | redo of a workshop visual |

All go through `viz-draft` from this repo; deliveries land in projio (`docs/assets/viz/<name>/`), owned by projio, and
`agw-manager` is told so the workshop can reuse them back.

### 2.4 Workshop-only

Stays in the course; projio links to the published page at most.

- Dated material: `runs.qmd`, `feedback.qmd`, `talks/archive/`, the GSN retreat and lab-meeting talks, every
  `content-visible when-profile="run"` block, `_quarto-2026-10.yml`.
- Exercises tied to a run: all `*/exercises/*.qmd`, `ground/idea-bank.qmd`, `extend/take-home.qmd`, the presentation
  guidance in `extend/index.qmd`.
- Games and the running examples: `game.qmd` and `snakemake-game-*` (link from the pipeline tutorial), `eot-game`,
  `eot-population`, `overview-project-flow` (all its cuts), `overview-week`, the EoT character art.
- Course chrome: `site-cat`, `site-peeps`, the day-1 sidebar drawing, the course QR code.
- Instructor material: `modules/`, `_authoring/`, `run-of-show.md`, `plan.md`, `spec.md`.

## 3. Single source

Constraints found: the workshop repo lives on GitLab LRZ and is not public; only `public/` (the built site) is on
GitHub. projio is public on GitHub and deploys from CI with a plain `actions/checkout`, so it cannot pull a private
subdataset or annexed content at build time. The workshop's visuals are annexed; projio's `.gitattributes` keeps
`*.svg`, `*.html`, `*.md` and `docs/assets/**` in git, so copies land in plain git.

Decision proposed: **copies with a source note, refreshed by a script, owned by the workshop.**

1. `docs/assets/workshop/manifest.yml` lists each reused visual: name, workshop path, studio `delivered` date, the
   workshop commit it was copied from, credit and license (from `meta.yml` until the catalog carries them).
2. `docs/assets/workshop/<visual>/` holds only what the site renders: `_<visual>-web.md` (or `-web.html`) and
   `preview.png`. No `-click`, steps or notes.
3. A small stdlib script in projio (`scripts/workshop_visuals.py sync|check`) copies the listed files from a local
   workshop checkout (path from an env var, never hardcoded) and rewrites the manifest's commit; `check` reports
   visuals whose workshop copy changed since. CI does not run it (no checkout there); it is a maintainer step.
4. Text is adapted, never copied verbatim at length. A page that adapts workshop text says so in a footer line with a
   link to the published course page.
5. Changes flow workshop → projio only. A fix to a reused visual is made in the workshop (via the studio) and synced.
   Visuals made for projio (section 2.3) are owned by projio and offered back the same way in reverse.

Rejected for now: a shared public "visuals" dataset as a subdataset of both repos. It is the cleanest long-term home
and removes the copy step, but it changes where the studio delivers and how the workshop builds. Listed for
`agw-manager` as an option. Linking only (no copies) is used for the games, exercises and decks, but is too thin for
the core visuals, which need to sit inside projio pages.

## 4. Framework: move to Quarto now, or content first

**Recommendation: move the reader-facing site to Quarto now, as the first step, and bring the content in directly
there.** Specs, Log, Pipelines and Deliverables stay on MkDocs until the migration spec that
`study-template-defaults.md` D4 calls for ("projio's own docs get their own spec"); this section is the reader-facing
half of that spec.

Content first (stay on MkDocs) costs:

- Every workshop visual is a Quarto `{{< include >}}` of a raw-HTML block (` ```{=html} `). MkDocs needs each one
  adapted (fence stripped, or an iframe of `-web.html`) and the stepper script checked against Material's instant
  loading. That adapter is thrown away at the move.
- The brand (`_brand.yml`, `theme.scss`, `home.css`, the card grids) has to be redone as Material CSS, then redone
  again in Quarto.
- New pages (Home, The workflow, Get started) get written against MkDocs syntax (`!!!` admonitions, ezlinks) and
  edited again at the move.
- It invests in MkDocs, which is deprecated for study projects and now shows Material's MkDocs 2.0 notice.

Move now costs:

- A second site config in the repo for a while: `docs/_quarto.yml` with a `render:` allowlist (the workshop's
  pattern), building Home, Get started, The workflow, Tutorials, How-to, Explanation, Reference and Handbook; MkDocs
  keeps building the rest. The two link to each other by URL until the migration spec moves or retires the rest.
- CI: `docs.yml` builds both (Quarto into the site root, MkDocs into `/dev/` or similar) or the user picks which is
  the front door. Needs Quarto in CI (`quarto-dev/quarto-actions/setup`).
- Syntax port of the moved pages: `!!!` admonitions → callouts, `[[wikilinks]]` → links (few in these sections; most
  are in Log), Mermaid stays (Quarto renders it). About 50 pages, mechanical.
- Local build parity: projio's own build must not depend on this machine; Quarto from pixi (`pixi.toml` task) and CI.

Reuse from the workshop: `_brand.yml` (copied with a source note and given projio's name and logo), the `theme.scss`
rules, `home.css` card grids, the sidebar-per-section pattern, the `render:` allowlist and its "publish only what is
complete" comment. Not reused: profiles (projio has no runs), `freeze` (no executed code yet).

## 5. Session plan

The first kickoff is coded QHOME on the manager board (QSITE was taken by the study-project Quarto framework kickoff). The user decided 2026-11-27: Quarto now for the reader-facing site; the Quarto site is the front door during the overlap; projio carries the workshop look (projio name and logo); the worklog parts of the handbook wait for HBOOK.

Unit `projio-site` for all of them. Each kickoff opens with `projio-orient` and this spec.

| Code | Item | Files | Depends |
|---|---|---|---|
| QHOME | Quarto skeleton for the reader-facing site: `docs/_quarto.yml` with render allowlist, brand and theme from the workshop (source note), Home rewritten from section 2.1 rank 1 with the entropy pair and `overview-context`, the visuals sync script and manifest (section 3) with the first five visuals, CI building both sites, `pixi` task for preview. Retire questio/presentio pages from the nav. | `docs/_quarto.yml`, `docs/_brand.yml`, `docs/theme.scss`, `docs/index.qmd`, `docs/assets/workshop/`, `scripts/workshop_visuals.py`, `.github/workflows/docs.yml`, `pixi.toml` | this spec approved; framework choice in section 4 confirmed |
| WFLOW | The workflow, Get started, Working with an agent (2.1 ranks 2, 3, 7) and the rest of the 2.2 visuals placed on their pages; port the tutorials/how-to/explanation pages to Quarto syntax, adapting text per 2.1 ranks 4–6 and 8. | `docs/workflow.qmd`, `docs/get-started.qmd`, `docs/explanation/*`, `docs/tutorials/*`, `docs/how-to/*`, manifest | QHOME |
| HBOOK | Handbook triage: drop the September-workshop framing and day mapping, remove chapter 80 and the worklog parts of 70 from the public site, fold workshop visuals into 00–50, decide which drafts are complete enough to publish (the rest leave the render list). | `docs/handbook/**` | QHOME (can run beside WFLOW: no shared files) |
| VIZP | Visual briefs V1–V7 drafted with `viz-draft` and queued to the studio; review deliveries; place them. | `docs/assets/viz/**`, the pages they land on | QHOME for placement; drafting can start now |

Also for `agw-manager` (workshop repo, not done here): fill `shared/visuals/catalog.yml` (status, tags) and add
`license:`/`credit:` per visual; add a projio row to the cheat sheet's "Where to go next"; consider the shared public
visuals dataset (section 3).

Open questions for the user:

1. Section 4: Quarto now for the reader-facing site, or MkDocs until the full migration spec?
2. Which site is the front door at `arashshahidi1997.github.io/projio/` during the overlap?
3. May projio's site carry the workshop's look (IBM Plex, burnt orange), or should projio get its own palette from the
   same `_brand.yml` structure?

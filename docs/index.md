# projio: developer docs

This part of the site holds projio's reference and developer material: the CLI, configuration and MCP tool
reference, the specs, the project log, pipelines and deliverables. It is built with MkDocs and served under `/dev/`.

The reader-facing documentation lives on the [main site](https://arashshahidi1997.github.io/projio/), built
with Quarto:

- [Home](https://arashshahidi1997.github.io/projio/): what projio is for
- [The workflow](https://arashshahidi1997.github.io/projio/workflow.html): the way of working, one picture per habit
- [Get started](https://arashshahidi1997.github.io/projio/get-started.html): install the tools, then projio
- [Tutorials](https://arashshahidi1997.github.io/projio/tutorials/), [How-to guides](https://arashshahidi1997.github.io/projio/how-to/), [Explanation](https://arashshahidi1997.github.io/projio/explanation/)

## Here

- [Reference](reference/index.md): CLI, workspace layout, configuration, MCP tools, skills
- Specs: [pipeio](specs/pipeio/index.md), [agent interface layers](specs/agent-interface-layers.md),
  [deliverables](specs/deliverables.md), [study template defaults](specs/study-template-defaults.md)
- Log, pipelines and deliverables: the sections in the navigation

Deprecated subsystems keep their pages here until they are removed: questio (replaced by analysis threads, see
the study template defaults spec, D5) and presentio (decks are Quarto reveal.js now).

## Install

```bash
uv tool install "projio[all]"     # or: pip install "projio[all]"
```

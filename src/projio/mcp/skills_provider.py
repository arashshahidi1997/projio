"""Serve projio's skills over MCP (SEP-2640 skills extension), behind ``skills.serve: mcp``.

docs/specs/skills-over-mcp.md. The server serves the same skills ``skill_read``
finds, in the same order: project skills (``.projio/skills/`` via the layout),
then skills shipped by installed packages (``projio.skills`` entry point and
ecosystem packages, ``package_skill_dirs``), then projio's bundled skills. The
first root wins a name, so a project skill overrides a package or bundled one.
URIs are flat, ``skill://<name>/SKILL.md``; Claude Code prefixes the server name
(``projio:<name>``).

Which skills:

- ``skills.disabled`` in the project config applies, as it does for ``projio sync``.
- Deprecated skills (description starting with ``Deprecated``, or listed in
  ``NEVER_SERVED``) and the questio skills are never served (D4).
- The portable skills of the projio-workflow plugin are served too (D2). A
  project that also enables the plugin gets them twice; list them in
  ``skills.disabled`` to keep only the plugin's copy.

When: only when the project config sets ``skills.serve: mcp`` (default
``files``: ``projio sync`` writes ``.claude/skills/`` copies as before), and only
when ``PROJIO_MCP_TOOLS`` is unset or names ``skills`` (a second, tool-only
server entry such as the shared-lab one serves no skills, D5). ``-skills`` in
``PROJIO_MCP_TOOLS`` turns serving off; a removal-only list keeps it on.

Build debris (``__pycache__``, ``*.pyc``) and hidden files are not served. A
skill folder that is not a valid Agent Skill (its frontmatter ``name`` differs
from the folder name, or a limit is exceeded) is skipped with a warning on
stderr; the server still starts.

The selection functions need only the standard library and PyYAML, so
``projio sync`` can use them; the provider itself needs FastMCP 4.2+.
"""
from __future__ import annotations

import os
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

SERVE_FILES = "files"
SERVE_MCP = "mcp"
SKILLS_TOKEN = "skills"            # the PROJIO_MCP_TOOLS token that selects skill serving

# Never served over MCP, whatever the config says (D4). Deprecated skills are
# also caught by their description; the names here keep them out even if that
# wording changes.
NEVER_SERVED: tuple[str, ...] = ("questio-*", "literature-presentation", "progress-report-deck")

# The projio-workflow plugin's skills (.claude-plugin/marketplace.json). Served
# too (D2); named here for the duplicate warning in the docs and tests.
PORTABLE: tuple[str, ...] = ("always-complete", "analysis-log", "analysis-orientation", "board-meeting",
                             "desk-housekeeping", "good-morning", "good-night", "manager-setup",
                             "project-manager", "session-wrap")


def serve_mode(root: str | Path) -> str:
    """``skills.serve`` of the effective config: ``files`` (default) or ``mcp``."""
    try:
        from projio.config import load_effective_config
        cfg = load_effective_config(root)
    except Exception:
        return SERVE_FILES
    value = str((cfg.get("skills") or {}).get("serve") or SERVE_FILES).strip().lower()
    return SERVE_MCP if value == SERVE_MCP else SERVE_FILES


def tools_spec_serves_skills(spec: str | None) -> bool:
    """Whether a ``PROJIO_MCP_TOOLS`` value lets the server serve skills.

    Unset, empty or removal-only: yes, unless it removes ``skills``. A list that
    names what to keep: only if it names ``skills``.
    """
    tokens = [t for t in re.split(r"[,\s]+", spec or "") if t]
    if f"-{SKILLS_TOKEN}" in tokens:
        return False
    include = [t for t in tokens if not t.startswith("-")]
    return not include or SKILLS_TOKEN in include


def serving_enabled(root: str | Path, spec: str | None = None) -> bool:
    """``skills.serve: mcp`` and *spec* (default ``$PROJIO_MCP_TOOLS``) allows skills."""
    from .toolset import ENV_VAR
    spec = os.environ.get(ENV_VAR, "") if spec is None else spec
    return serve_mode(root) == SERVE_MCP and tools_spec_serves_skills(spec)


def is_never_served(skill: dict[str, Any]) -> bool:
    """Deprecated or questio: never served over MCP."""
    if any(fnmatchcase(skill["name"], p) for p in NEVER_SERVED):
        return True
    desc = str(skill.get("full_description") or skill.get("description") or "").lstrip()
    return desc.lower().startswith("deprecated")


def served_skills(root: str | Path) -> dict[str, Path]:
    """Skill name -> skill folder, for every skill the server serves when serving is on.

    Same discovery and precedence as ``skill_read`` and ``projio sync``, minus
    ``skills.disabled`` and the never-served skills. Does not look at the switch.
    """
    from projio.skills import disabled_skills, is_disabled

    root = Path(root).expanduser().resolve()
    old = os.environ.get("PROJIO_ROOT")
    os.environ["PROJIO_ROOT"] = str(root)
    try:
        from .context import _discover_skills
        skills = _discover_skills(root)
    finally:
        if old is None:
            os.environ.pop("PROJIO_ROOT", None)
        else:
            os.environ["PROJIO_ROOT"] = old
    disabled = disabled_skills(root)
    out: dict[str, Path] = {}
    for s in skills:
        if s["name"] in out or is_disabled(s["name"], disabled) or is_never_served(s):
            continue
        md = Path(s["path"])
        md = md if md.is_absolute() else root / md
        if md.is_file():
            out[s["name"]] = md.parent
    return out


def skill_files(folder: Path) -> dict[str, bytes]:
    """The files of a skill folder to serve: no hidden files, ``__pycache__`` or ``*.pyc``."""
    files: dict[str, bytes] = {}
    for f in sorted(folder.rglob("*")):
        rel = f.relative_to(folder)
        if any(p.startswith(".") or p == "__pycache__" for p in rel.parts):
            continue
        if f.suffix in (".pyc", ".pyo") or not f.is_file() or f.is_symlink():
            continue
        files[rel.as_posix()] = f.read_bytes()
    return files


def build_catalog(root: str | Path) -> dict[str, Any]:
    """``{name: fastmcp.skills.Skill}`` for the served skills; invalid folders skipped with a warning."""
    import logging

    from fastmcp.skills import Skill

    # FastMCP logs an INFO line per skill whose frontmatter `metadata` holds lists
    # (projio's tags and tooling); they are served as written, so keep stderr quiet.
    snap_log = logging.getLogger("fastmcp.skills._snapshot")
    level = snap_log.level
    snap_log.setLevel(logging.WARNING)
    catalog: dict[str, Any] = {}
    try:
        for name, folder in served_skills(root).items():
            try:
                skill = Skill.from_files(skill_files(folder))
                if skill.name != folder.name:
                    raise ValueError(f"frontmatter name {skill.name!r} differs from the folder name")
            except (OSError, ValueError) as exc:
                print(f"[projio mcp] skill {name!r} not served ({folder}): {exc}", file=sys.stderr)
                continue
            catalog[name] = skill
    finally:
        snap_log.setLevel(level)
    return catalog


def make_provider(root: str | Path):
    """A FastMCP ``SkillCatalogProvider`` over the served skills (read once, at startup)."""
    from fastmcp.skills.provider import SkillCatalogProvider

    return SkillCatalogProvider(build_catalog(root))


def apply_skills(server, root: str | Path | None = None, spec: str | None = None) -> int:
    """Add the skills provider to *server* when serving is on; return the number of skills served.

    *root* defaults to ``$PROJIO_ROOT`` or the cwd, *spec* to ``$PROJIO_MCP_TOOLS``.
    """
    root = Path(root or os.environ.get("PROJIO_ROOT") or os.getcwd())
    if not serving_enabled(root, spec):
        return 0
    try:
        from fastmcp.skills.provider import SkillCatalogProvider
        catalog = build_catalog(root)
    except ImportError as exc:     # FastMCP < 4.2: keep serving tools
        print(f"[projio mcp] skills.serve: mcp needs fastmcp>=4.2 ({exc}); skills not served",
              file=sys.stderr)
        return 0
    server.add_provider(SkillCatalogProvider(catalog))
    n = len(catalog)
    print(f"[projio mcp] serving {n} skills over MCP (skills.serve: mcp)", file=sys.stderr)
    return n

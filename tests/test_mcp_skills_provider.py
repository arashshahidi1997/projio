"""Skills over MCP (docs/specs/skills-over-mcp.md): which skills, the switch, sync and usage."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from projio.mcp import skills_provider as sp
from projio.mcp.context import _BUNDLED_SKILLS_DIR, _parse_yaml_frontmatter, package_skill_dirs


def _skill(dir_: Path, name: str, desc: str = "Do it. Use when asked.", fm_name: str | None = None) -> Path:
    d = dir_ / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {fm_name or name}\ndescription: {desc}\n---\n\n# {name}\n")
    return d


def _project(tmp_path: Path, serve: str | None = None, disabled: list[str] | None = None) -> Path:
    (tmp_path / ".projio").mkdir(exist_ok=True)
    skills: dict = {}
    if serve:
        skills["serve"] = serve
    if disabled:
        skills["disabled"] = disabled
    import yaml
    (tmp_path / ".projio" / "config.yml").write_text(yaml.safe_dump({"skills": skills} if skills else {}))
    return tmp_path


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    """A project whose skills come only from tmp folders: project, one package, a fake bundle."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))            # no user config
    monkeypatch.delenv("PROJIO_MCP_TOOLS", raising=False)
    pkg = tmp_path / "pkgskills"
    bundle = tmp_path / "bundle"
    monkeypatch.setattr("projio.mcp.context.package_skill_dirs", lambda: [("biblio", pkg)])
    monkeypatch.setattr("projio.mcp.context._BUNDLED_SKILLS_DIR", bundle)
    _skill(bundle, "session-wrap")
    _skill(bundle, "shared", "Bundled copy.")
    _skill(bundle, "questio-next")
    _skill(bundle, "old-deck", "\"Deprecated: use quarto-talks.\"")
    _skill(bundle, "literature-presentation", "Build a deck.")
    pm = _skill(bundle, "project-manager")
    (pm / "__pycache__").mkdir()
    (pm / "__pycache__" / "round.cpython-312.pyc").write_bytes(b"\0")
    (pm / "round.py").write_text("print('hi')\n")
    (pm / "stale.pyc").write_bytes(b"\0")
    (pm / ".hidden").write_text("x\n")
    _skill(pkg, "paper-text")
    _skill(pkg, "shared", "Package copy.")
    _skill(tmp_path / ".projio" / "skills", "shared", "Project copy.")
    return _project(tmp_path)


def test_served_skills_precedence_and_exclusions(isolated):
    served = sp.served_skills(isolated)
    assert sorted(served) == ["paper-text", "project-manager", "session-wrap", "shared"]
    assert served["shared"] == (isolated / ".projio" / "skills" / "shared").resolve()      # project wins


def test_disabled_applies(isolated):
    _project(isolated, serve="mcp", disabled=["session-wrap", "paper-*"])
    assert sorted(sp.served_skills(isolated)) == ["project-manager", "shared"]


def test_skill_files_skip_debris(isolated):
    files = sp.skill_files(isolated / "bundle" / "project-manager")
    assert sorted(files) == ["SKILL.md", "round.py"]


@pytest.mark.parametrize("spec,expected", [
    ("", True), (None, True), ("skills", True), ("codio,skills", True), ("-biblio_*", True),
    ("codio,biblio,rag", False), ("-skills", False), ("skills,-skills", False),
])
def test_tools_spec(spec, expected):
    assert sp.tools_spec_serves_skills(spec) is expected


def test_switch_defaults_to_files(isolated):
    assert sp.serve_mode(isolated) == "files"
    assert not sp.serving_enabled(isolated, "")
    _project(isolated, serve="mcp")
    assert sp.serve_mode(isolated) == "mcp"
    assert sp.serving_enabled(isolated, "")
    assert not sp.serving_enabled(isolated, "codio,biblio,rag")          # the lab entry: tool-only


def test_apply_skills_off_adds_nothing(isolated):
    class S:
        added = []
        def add_provider(self, p):
            self.added.append(p)
    s = S()
    assert sp.apply_skills(s, isolated, "") == 0 and not s.added


def test_skill_names_match_folders():
    """Every shipped skill's frontmatter name equals its folder (the URI's last segment must)."""
    roots = [_BUNDLED_SKILLS_DIR, *[d for _, d in package_skill_dirs()]]
    project = Path(__file__).resolve().parent.parent / ".projio" / "skills"
    if project.is_dir():
        roots.append(project)
    bad = []
    for root in roots:
        for md in sorted(root.glob("*/SKILL.md")):
            name = _parse_yaml_frontmatter(md.read_text(encoding="utf-8")).get("name")
            if name != md.parent.name:
                bad.append(f"{md}: name {name!r}")
    assert not bad, "\n".join(bad)


def test_portable_skills_match_the_plugin():
    root = Path(__file__).resolve().parent.parent
    market = json.loads((root / ".claude-plugin" / "marketplace.json").read_text())
    shipped = {Path(p).name for plugin in market["plugins"] for p in plugin["skills"]}
    assert shipped == set(sp.PORTABLE)


# --- with FastMCP 4.2 -------------------------------------------------------------

def test_provider_serves_over_the_skills_extension(isolated):
    pytest.importorskip("fastmcp.skills.provider")
    from fastmcp import Client, FastMCP
    from fastmcp.skills import SkillsClientExtension

    _skill(isolated / ".projio" / "skills", "wrong-name", fm_name="other-name")
    _project(isolated, serve="mcp")
    server = FastMCP("projio")
    n = sp.apply_skills(server, isolated, "")
    assert n == 4                                                       # wrong-name skipped

    async def go():
        async with Client(server, extensions=[SkillsClientExtension()]) as c:
            listed = await c.list_skills()
            entries = getattr(listed, "skills", listed)
            text = await c.read_skill("skill://shared/SKILL.md")
            return entries, text
    entries, text = asyncio.run(go())
    assert len(entries) == 4
    assert b"Project copy." in text.files["SKILL.md"]


def test_provider_lab_entry_serves_none(isolated):
    pytest.importorskip("fastmcp.skills.provider")
    from fastmcp import FastMCP

    _project(isolated, serve="mcp")
    assert sp.apply_skills(FastMCP("lab"), isolated, "codio,biblio,rag") == 0


# --- sync and usage ---------------------------------------------------------------

def test_sync_skips_served_skills(isolated):
    from projio import sync as sync_mod

    res = sync_mod._sync_claude_skills(isolated)
    assert {"session-wrap", "questio-next", "shared"} <= set(res["written"])
    _project(isolated, serve="mcp")
    res = sync_mod._sync_claude_skills(isolated)
    assert set(res["removed"]) == {"paper-text", "project-manager", "session-wrap", "shared"}
    left = {d.name for d in (isolated / ".claude" / "skills").iterdir()}
    assert left == {"questio-next", "old-deck", "literature-presentation"}    # never served: still copied


def test_usage_counts_served_names(isolated, tmp_path):
    from projio import skill_usage as su

    _project(isolated, serve="mcp")
    (isolated / ".mcp.json").write_text(json.dumps({"mcpServers": {
        "projio": {"command": "python", "args": ["-m", "projio.mcp.server"]},
        "lab": {"command": "python", "args": ["-m", "projio.mcp.server"]},
        "other": {"command": "node", "args": ["x.js"]}}}))
    assert su.mcp_server_names(isolated) == {"projio", "lab"}
    assert su.local_name("projio:session-wrap", {"projio"}) == "session-wrap"
    assert su.local_name("projio-workflow:session-wrap", {"projio"}) == "projio-workflow:session-wrap"
    t = tmp_path / "t"
    t.mkdir()
    recs = [{"type": "user", "uuid": "u1", "timestamp": "2026-12-01T10:00:00Z",
             "message": {"role": "user", "content": "go"}},
            {"type": "assistant", "uuid": "a1", "timestamp": "2026-12-01T10:01:00Z",
             "message": {"role": "assistant", "content": [
                 {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "projio:session-wrap"}}]}},
            {"type": "user", "uuid": "u2", "timestamp": "2026-12-01T10:02:00Z", "message": {
                "role": "user", "content": "<command-name>/projio:session-wrap</command-name>"}}]
    (t / "s.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    rows = {r["skill"]: r for r in su.skill_usage(isolated, transcripts=t)["skills"]}
    assert rows["session-wrap"]["uses"] == 2 and rows["session-wrap"]["status"] == "served"
    assert "projio:session-wrap" not in rows


# --- server smoke test (spec §1 step 3: the guard for the next FastMCP bump) -------

def test_server_registers_tools_and_skill_read(monkeypatch):
    from fastmcp import Client

    root = Path(__file__).resolve().parent.parent
    monkeypatch.setenv("PROJIO_ROOT", str(root))
    from projio.mcp.server import server

    async def go():
        async with Client(server) as c:
            tools = await c.list_tools()
            res = await c.call_tool("skill_read", {"name": "session-wrap"})
            return tools, res
    tools, res = asyncio.run(go())
    names = {t.name for t in tools}
    assert len(names) >= 150 and {"skill_read", "agent_instructions", "paper_lookup"} <= names
    payload = res.structured_content or json.loads(res.content[0].text)
    assert payload.get("name") == "session-wrap" and "content" in payload

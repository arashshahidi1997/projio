"""boards.py (round.py scope / round.py boards): the routines' read-only view of other managers' boards."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

HELPERS = Path(__file__).resolve().parents[1] / "src" / "projio" / "data" / "skills" / "project-manager"
sys.path.insert(0, str(HELPERS))
import boards  # noqa: E402

FENCE = "```"
BOARD = f"""# demo-manager board

Updated 2026-12-03 10:00

## What's up

As of 2026-12-03 10:00.

## For the board

- decide · release the plugin now or after the trial

## Delegate

<!-- auto:recommended -->
**Recommended now** (from the kickoff files by rank; rewritten by round.py board):

1. `ABC`: first pick
<!-- /auto:recommended -->

**Hold:** `XYZ` waits on the user.

### ABC · demo-core · ABC · first pick
**independent**

````text
Title this session `demo-core · ABC · first pick`.
Do the thing. An example inside the prompt:
{FENCE}text
### NOT · a heading
## Not a section
{FENCE}
Verify: src/x.py. Report to `demo-manager` by name.
````

### XYZ · demo-docs · XYZ · second
**depends on ABC**

{FENCE}text
Title this session `demo-docs · XYZ · second`.
{FENCE}

## Decisions waiting for you

- **Ship now?** · yes / no (rec. yes) · 2026-12-02

## Sessions, by state

| Session | State | Notes |
"""


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HELPERS / "round.py"), *args], cwd=repo,
                          capture_output=True, text=True)


def _project(path: Path, prefix: str, config: str = "") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / ".claude").mkdir()
    (path / ".claude" / "manager.yml").write_text(f'prefix: "{prefix}"\n' + config)
    (path / ".scratch").mkdir()
    return path


def test_sections_keep_fenced_headings_and_auto_content():
    heads = [h for h, _ in boards.sections(BOARD)]
    assert heads == ["What's up", "For the board", "Delegate", "Decisions waiting for you", "Sessions, by state"]
    rec = boards.recommended(BOARD)
    assert rec.startswith("**Recommended now**") and "`ABC`: first pick" in rec and "**Hold:**" in rec
    assert "auto:" not in rec and "### ABC" not in rec


def test_kickoff_prompt_survives_inner_fences():
    k = boards.kickoff(BOARD, "ABC")
    assert k.splitlines()[0] == "### ABC · demo-core · ABC · first pick"
    assert k.splitlines()[1] == "**independent**"
    assert "### NOT · a heading" in k and "## Not a section" in k and k.endswith("Report to `demo-manager` by name.")
    assert boards.kickoff_title(k) == "demo-core · ABC · first pick"
    assert boards.kickoff(BOARD, "xyz").splitlines()[1] == "**depends on ABC**"
    assert boards.kickoff(BOARD, "NOT") is None
    assert boards.kickoff(BOARD, "AB") is None


def test_split_remote():
    assert boards.split_remote("server:/srv/proj") == ("server", "/srv/proj")
    assert boards.split_remote("/srv/proj") == ("", "/srv/proj")
    assert boards.split_remote("./proj") == ("", "./proj")
    assert boards.split_remote("C:\\proj") == ("", "C:\\proj")


def test_scope_defaults_to_inside_one_project(tmp_path: Path):
    repo = _project(tmp_path / "solo", "solo-")
    (repo / ".scratch" / "solo-manager-board.md").write_text(BOARD)
    out = _run(repo, "scope").stdout
    assert "project manager solo-manager" in out and "inside one project" in out and "(none: no top manager" in out
    rec = _run(repo, "boards", "recommended").stdout
    assert rec.startswith("=== .") and "`ABC`: first pick" in rec
    dec = _run(repo, "boards", "decisions").stdout
    assert "**Ship now?**" in dec


def test_top_manager_reads_the_boards_below(tmp_path: Path):
    a = _project(tmp_path / "alpha", "alpha-", "board:\n  path: .scratch/custom.md\n")
    (a / ".scratch" / "custom.md").write_text(BOARD)
    b = _project(tmp_path / "beta", "beta-")  # no board
    peer = tmp_path / "peer-board.md"
    peer.write_text("## For the board\n\n- needs · a reviewer\n")
    top = _project(tmp_path / "top", "top-", f"""scope:
  role: top
  below:
    - {{name: alpha-manager, root: {a}, host: ""}}
    - {{name: beta-manager, root: {b}}}
  peers:
    - {{name: other-manager, board: {peer}}}
  chair: true
""")
    (top / ".scratch" / "top-manager-board.md").write_text("## For the board\n\n- decide · cadence\n")
    out = _run(top, "scope").stdout
    assert "top manager top-manager" in out and "alpha-manager" in out and str(b) in out
    assert "other-manager" in out and "chairs board meetings" in out
    rec = _run(top, "boards", "recommended").stdout
    assert f"=== {a}" in rec and "`ABC`: first pick" in rec and f"=== {b}\n(no board)" in rec
    k = _run(top, "boards", "kickoff", str(a), "ABC", "NOPE")
    assert k.returncode == 1 and "Title this session `demo-core · ABC · first pick`." in k.stdout
    assert "(no kickoff with this code)" in k.stdout
    fb = _run(top, "boards", "forboard").stdout
    assert "decide · cadence" in fb and "needs · a reviewer" in fb


def test_scope_without_pyyaml_reader():
    from _common import read_yaml

    cfg = {"scope": read_yaml("scope:\n  role: top\n  below:\n    - {name: a-manager, root: /x, host: srv}\n"
                              "  chair: false\n  sections: [managers, work]\n")["scope"]}
    sc = boards.scope(cfg)
    assert sc["role"] == "top" and sc["chair"] is False and sc["sections"] == ["managers", "work"]
    assert boards.roots(cfg) == ["srv:/x"]
    assert boards.roots({}) == ["."]
    assert boards.scope({"scope": {"role": "bogus"}})["role"] == "project"


@pytest.mark.parametrize("args", [[], ["nope"], ["kickoff", "."]])
def test_boards_usage(tmp_path: Path, args):
    repo = _project(tmp_path / "u", "u-")
    assert _run(repo, "boards", *args).returncode == 2

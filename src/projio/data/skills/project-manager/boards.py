"""Other managers' boards and this manager's scope, for the routines (good-night, good-morning, board-meeting,
desk-housekeeping). Read-only. Run through round.py from anywhere in the repo:

  python3 .claude/skills/project-manager/round.py scope                          # role, the managers above / below / peers
  python3 .claude/skills/project-manager/round.py boards recommended [ROOT ...]  # each board's Delegate opening
  python3 .claude/skills/project-manager/round.py boards kickoff ROOT CODE [CODE ...]   # a kickoff's prompt
  python3 .claude/skills/project-manager/round.py boards forboard [BOARD ...]    # each board's "For the board" section
  python3 .claude/skills/project-manager/round.py boards decisions [ROOT ...]    # each board's open decisions

Scope comes from the manager config's `scope` key (see manager-setup's templates/manager.yml):

  scope:
    role: project | top     # project: the routines cover this project only ("inside one project", the default)
    above: ""               # project role: the exact name of the top manager above this one, "" when none runs
    below: []               # top role: [{name: <prefix>manager, root: <project path>, host: <ssh connection or "">}]
    peers: []               # other top managers whose For the board a board meeting reads: [{name, board, host}]
    chair: false            # this manager chairs board meetings in its scope
    sections: []            # sidebar sections desk-housekeeping may file sessions into; [] = those that exist

ROOT is a project root: a local path (relative to this repo's root, or absolute), or `host:path` for a remote one
read with `ssh host`. Without ROOTs, `recommended` and `decisions` read the roots in scope: each manager below for
a top manager, this project (`.`) for a project manager. A local root's board is `board.path` of its own manager
config; a remote one's is the first `.scratch/*manager-board.md` there. BOARD for `forboard` is a board file
(local or `host:path`); without one it reads this manager's board and the peers' boards.

Kickoffs kept as files (`.scratch/kickoffs/`) are rendered into Delegate by `round.py board`, so `kickoff` reads
them from the board too; their state changes (`round.py kickoff check|start`) are run in that project's root.
"""

from __future__ import annotations

import glob
import os
import re
import shlex
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import board_path, load_adapter  # noqa: E402

SSH_TIMEOUT = 40
REMOTE_BOARD_GLOB = ".scratch/*manager-board.md"
MARKER = re.compile(r"^\s*<!-- /?auto:\w+ -->\s*$")
WINDOWS_PATH = re.compile(r"^[A-Za-z]:[\\/]")


# ---- scope -------------------------------------------------------------------------------------------------

def _entries(value) -> list[dict]:
    out = []
    for e in value or []:
        if isinstance(e, str):
            e = {"name": e}
        if isinstance(e, dict) and e.get("name"):
            out.append({k: ("" if v is None else v) for k, v in e.items()})
    return out


def scope(cfg: dict) -> dict:
    """The `scope` key normalized: role (project|top), above, below, peers, chair, sections."""
    s = cfg.get("scope") or {}
    role = str(s.get("role") or "project").strip().lower()
    if role not in ("project", "top"):
        role = "project"
    return {"role": role, "above": str(s.get("above") or ""), "below": _entries(s.get("below")),
            "peers": _entries(s.get("peers")), "chair": bool(s.get("chair")),
            "sections": [str(x) for x in s.get("sections") or []]}


def where(entry: dict, key: str = "root") -> str:
    """`host:path` for a remote entry, the path for a local one."""
    path = str(entry.get(key) or "")
    host = str(entry.get("host") or "")
    return "%s:%s" % (host, path) if host and path else path


def roots(cfg: dict) -> list[str]:
    """The project roots the routines cover: each manager below for a top manager, `.` for a project manager."""
    sc = scope(cfg)
    if sc["role"] == "top":
        return [where(e) for e in sc["below"] if e.get("root")]
    return ["."]


# ---- reading a board ---------------------------------------------------------------------------------------

def split_remote(spec: str) -> tuple[str, str]:
    """("host", "path") for `host:path`, ("", spec) for a local path (a Windows drive letter is local)."""
    if ":" in spec and not spec.startswith(("/", ".", "~")) and not WINDOWS_PATH.match(spec):
        host, path = spec.split(":", 1)
        return host, path
    return "", spec


def _ssh_cat(host: str, cmd: str) -> str | None:
    try:
        out = subprocess.run(["ssh", host, cmd], capture_output=True, text=True, timeout=SSH_TIMEOUT)
    except (subprocess.TimeoutExpired, OSError):
        return None
    return out.stdout or None


def _local_board(root: str) -> str:
    """The board file of a local project root: its manager config's `board.path`, else the glob."""
    root = os.path.expanduser(root)
    here = os.getcwd()
    try:
        os.chdir(root)
        path = board_path(load_adapter())
        if os.path.isfile(path):
            return os.path.join(root, path)
    except OSError:
        return ""
    finally:
        os.chdir(here)
    hits = sorted(glob.glob(os.path.join(root, REMOTE_BOARD_GLOB)))
    return hits[0] if hits else ""


def read_board(spec: str) -> str | None:
    """The board text for a project root or a board file (`.md`), local or `host:path`; None when there is none."""
    host, path = split_remote(spec)
    if host:
        if path.endswith(".md"):
            cmd = "cat %s 2>/dev/null" % shlex.quote(path)
        else:
            cmd = "cd %s 2>/dev/null && cat $(ls %s 2>/dev/null | head -1) 2>/dev/null" % (
                shlex.quote(path.rstrip("/") or "/"), REMOTE_BOARD_GLOB)
        return _ssh_cat(host, cmd)
    path = os.path.expanduser(path)
    f = path if path.endswith(".md") else _local_board(path)
    if not f or not os.path.isfile(f):
        return None
    with open(f, encoding="utf-8", errors="replace") as fh:
        return fh.read()


# ---- board sections ----------------------------------------------------------------------------------------

def sections(text: str) -> list[tuple[str, str]]:
    """(heading, body) per `## ` section in file order. A `## ` line inside a code fence is body; the auto
    marker comments are dropped and their content kept."""
    out: list[tuple[str, list[str]]] = []
    fence = ""
    for line in text.splitlines():
        ticks = re.match(r"`{3,}", line)
        if ticks and not fence:
            fence = ticks.group(0)
        elif ticks and ticks.group(0) == fence and not line.strip("`").strip():
            fence = ""
        if not fence and line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and not (not fence and MARKER.match(line)):
            out[-1][1].append(line)
    return [(h, "\n".join(b).strip("\n")) for h, b in out]


def section(text: str, name: str) -> str:
    """The body of the first section whose heading starts with `name` (case-insensitive), or ""."""
    name = name.lower()
    return next((b for h, b in sections(text) if h.lower().startswith(name)), "")


def _kickoff_starts(body: str) -> list[tuple[int, str]]:
    """(line index, heading) of each `### ` kickoff heading outside a code fence."""
    out, fence = [], ""
    for i, line in enumerate(body.splitlines()):
        ticks = re.match(r"`{3,}", line)
        if ticks and not fence:
            fence = ticks.group(0)
            continue
        if ticks and ticks.group(0) == fence and not line.strip("`").strip():
            fence = ""
            continue
        if not fence and line.startswith("### "):
            out.append((i, line))
    return out


def recommended(text: str) -> str:
    """Delegate's opening: everything before its first kickoff (Recommended now, Running, Hold)."""
    delegate = section(text, "Delegate")
    starts = _kickoff_starts(delegate)
    lines = delegate.splitlines()
    return "\n".join(lines[: starts[0][0]] if starts else lines).strip()


def kickoff(text: str, code: str) -> str | None:
    """`### <CODE> · <title>`, its tag line, and the prompt of the first fenced block under it."""
    lines = section(text, "Delegate").splitlines()
    starts = _kickoff_starts("\n".join(lines))
    want = re.compile(r"^### " + re.escape(code) + r"(\s|·|$)", re.I)
    for n, (i, head) in enumerate(starts):
        if not want.match(head):
            continue
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        block = lines[i + 1:end]
        tag, prompt, fence = "", [], ""
        for ln in block:
            ticks = re.match(r"`{3,}", ln)
            if not fence and ticks:
                fence = ticks.group(0)
                continue
            if fence and ticks and ticks.group(0) == fence and not ln.strip("`").strip():
                break
            if fence:
                prompt.append(ln)
            elif not tag and ln.strip():
                tag = ln.strip()
        body = "\n".join(prompt) if fence else "\n".join(block).strip()
        return "\n".join(x for x in (head, tag if fence else "", body) if x)
    return None


def kickoff_title(kick: str) -> str:
    """The session title from a kickoff's `Title this session `…`.` line, or ""."""
    m = re.search(r"Title this session `([^`]+)`", kick or "")
    return m.group(1) if m else ""


# ---- CLI ---------------------------------------------------------------------------------------------------

def show_scope(cfg: dict) -> None:
    sc = scope(cfg)
    me = (cfg.get("prefix") or "") + "manager"
    print("## scope: %s manager %s (config %s)" % (sc["role"], me, cfg.get("_config") or "none, defaults only"))
    if sc["role"] == "project":
        print("  inside one project: the routines cover this project only")
        print("  above          %s" % (sc["above"] or "(none: no top manager to tell)"))
    else:
        if not sc["below"]:
            print("  below          (none listed: add scope.below to the manager config)")
        for e in sc["below"]:
            print("  below          %-24s %s" % (e["name"], where(e) or "(no root)"))
    for e in sc["peers"]:
        print("  peer           %-24s %s" % (e["name"], where(e, "board") or "(no board)"))
    print("  chair          %s" % ("yes: chairs board meetings in this scope" if sc["chair"] else "no"))
    print("  sections       %s" % (", ".join(sc["sections"]) or "(the sidebar sections that exist)"))


def cli(argv: list[str], cfg: dict) -> int:
    if not argv or argv[0] not in ("recommended", "kickoff", "forboard", "decisions"):
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "kickoff":
        if len(args) < 2:
            print("usage: round.py boards kickoff ROOT CODE [CODE ...]", file=sys.stderr)
            return 2
        text = read_board(args[0])
        if not text:
            print("(no board) " + args[0])
            return 1
        rc = 0
        for code in args[1:]:
            k = kickoff(text, code)
            print("##### " + code)
            print(k if k else "(no kickoff with this code)")
            print()
            rc |= 0 if k else 1
        return rc
    if cmd == "forboard":
        specs = args or [board_path(cfg)] + [where(e, "board") for e in scope(cfg)["peers"] if e.get("board")]
        for spec in specs:
            text = read_board(spec)
            print("=== " + spec)
            print((section(text, "For the board") or "(no For the board section)") if text else "(no board)")
            print()
        return 0
    for root in args or roots(cfg):
        text = read_board(root)
        print("=== " + root)
        if not text:
            print("(no board)")
        elif cmd == "recommended":
            print(recommended(text) or "(no Delegate section)")
        else:
            print(section(text, "Decisions") or "(no Decisions section)")
        print()
    return 0

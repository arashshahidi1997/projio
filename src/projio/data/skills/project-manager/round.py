"""What changed since the last manager round (skill project-manager). Run from anywhere in the repo:

  python3 .claude/skills/project-manager/round.py                     # inbox, handoffs, since, dirty
  python3 .claude/skills/project-manager/round.py handoffs since      # chosen sections
  python3 .claude/skills/project-manager/round.py since --since <sha>
  python3 .claude/skills/project-manager/round.py board               # rewrite the manager board
  python3 .claude/skills/project-manager/round.py config              # which config, layout and paths are used
  python3 .claude/skills/project-manager/round.py scope               # role and the managers above / below (boards.py)
  python3 .claude/skills/project-manager/round.py boards recommended  # other boards, for the routines (boards.py)

All sections but `board` are read-only. The config is found as described in _common.py ($MANAGER_CONFIG,
.projio/manager.yml, .claude/manager.yml); every key has a default and missing folders are skipped.

Sections:
  inbox     files in the file inbox (`files_inbox`, default `inbox/`), newest first, with size and age: downloads
            dropped into the project, for the manager to propose where each goes. Lists only; moves nothing.
            Off (one warning line) when it equals, sits inside or contains an `incoming.dirs` folder.
  handoffs  newest open handoff per series in `handoffs.dir`; a series with more than one open handoff is flagged
  since     commits since the watermark, with the units each touched. The watermark is `git_commit` of the
            newest `series: manager` handoff, or two days when there is none. Sessions often wrap without
            reporting, so this is how the manager sees what finished.
  dirty     uncommitted paths grouped by unit (`units` in .projio/manager.yml): two live sessions in one unit
            is a collision; subdatasets with their own uncommitted changes or a moved pointer
  board     rewrites the board (`board.path`, default .scratch/<prefix>manager-board.md) and prints its path.
            The hand-written text of every section is kept; the blocks between `<!-- auto:… -->` markers
            (newest handoffs and dirty units under Sessions, unpushed commits under Sync) are regenerated.
            The "As of" line of What's up and the "Updated" line get the same stamp, the time of the rewrite.
            Delegate gets a "Recommended now" placeholder on top when it has none; once written, it is kept.
            Warns when the board is not gitignored.
  config    the config file, layout (projio or generic) and resolved paths, and which of them exist
  kickoff   kickoffs as data: `round.py kickoff list|show|new|check|start|succeed|done|retire …` (see kickoffs.py). When the
            kickoff folder has files, `board` renders Delegate from them: "Recommended now" on top and the
            kickoffs after the hand-written text, each between auto markers. Closed kickoffs show as one
            "Closed:" line until the next `series: manager` handoff, which records them.
  scope     the manager's scope (`scope` in the config): project (inside one project) or top (over the managers
            listed in `below`), the manager above, peers, chair. Read by good-night, good-morning, board-meeting
            and desk-housekeeping.
  boards    other managers' boards, read-only: `round.py boards recommended|kickoff|forboard|decisions …`
            (see boards.py); local roots or `host:path` over ssh.
"""

from __future__ import annotations

import collections
import glob
import datetime as dt
import os
import re
import socket
import subprocess
import sys

sys.dont_write_bytecode = True  # the synced copy of this folder must stay byte-identical
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import age, board_path, existing, files_inbox, front, git, load_adapter, stamp, to_root, unit_of  # noqa: E402
import boards  # noqa: E402
import kickoffs  # noqa: E402


def handoff_rows(cfg: dict) -> list[dict]:
    rows = []
    for f in glob.glob(os.path.join(cfg["handoffs"]["dir"], "*.md")):
        if os.path.basename(f) == "index.md":
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            fm, _ = front(fh.read())
        nid = os.path.basename(f)[:-3]
        ts = stamp(fm.get("timestamp", "") or nid) or stamp(fm.get("date", "")) or dt.datetime.fromtimestamp(
            os.path.getmtime(f))
        rows.append({"path": f, "id": ts.strftime("%Y%m%d-%H%M%S") if ts else nid, "ts": ts,
                     "series": fm.get("series", "") or "-", "status": fm.get("status", ""),
                     "title": fm.get("title", ""), "git_commit": fm.get("git_commit", "")})
    rows.sort(key=lambda r: r["id"], reverse=True)
    return rows


def show_handoffs(rows: list[dict], cfg: dict) -> None:
    if not existing([cfg["handoffs"]["dir"]]):
        print("## handoffs: %s not found (handoffs.dir); none read" % cfg["handoffs"]["dir"])
        return
    open_by = collections.defaultdict(list)
    for r in rows:
        if r["status"] == "open":
            open_by[r["series"]].append(r)
    print("## handoffs: newest open per series (%d series)" % len(open_by))
    for series, rs in sorted(open_by.items(), key=lambda x: x[1][0]["id"], reverse=True):
        r = rs[0]
        more = "  (+%d older open: consume?)" % (len(rs) - 1) if len(rs) > 1 else ""
        print("  %-22s %s %4s  %s%s" % (series[:22], r["id"], age(r["ts"]), r["title"][:80], more))


def watermark(rows: list[dict], given: str) -> tuple[str, str]:
    if given:
        return given + "..HEAD", "given " + given
    for r in rows:
        sha = r["git_commit"]
        if r["series"] == "manager" and sha and git("cat-file", "-t", sha).strip() == "commit":
            return sha + "..HEAD", "manager handoff %s (%s)" % (r["id"], sha[:9])
    return "", "two days (no manager handoff with git_commit)"


def show_since(rows: list[dict], cfg: dict, given: str) -> None:
    rng, why = watermark(rows, given)
    args = ["log", "--format=\x1e%h %ad %s", "--date=short", "--name-only"]
    args += [rng] if rng else ["--since=2.days"]
    out = git(*args)
    commits = [c.strip().splitlines() for c in out.split("\x1e") if c.strip()]
    print("## since %s: %d commits" % (why, len(commits)))
    for c in commits:
        units = sorted({unit_of(p, cfg["units"]) for p in c[1:] if p.strip()})
        print("  %s  [%s]" % (c[0][:110], ",".join(units) or "-"))


def inbox_files(cfg: dict) -> tuple[str, list[tuple[str, int, float]]]:
    """The inbox folder ("" when off) and its files as (path, bytes, mtime), newest first; hidden files skipped."""
    folder, _ = files_inbox(cfg)
    if not folder or not os.path.isdir(folder):
        return folder, []
    files = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in filenames:
            if name.startswith("."):
                continue
            path = os.path.join(dirpath, name)
            st = os.stat(path)
            files.append((path, st.st_size, st.st_mtime))
    return folder, sorted(files, key=lambda f: -f[2])


def _size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024
    return "?"


def show_inbox(cfg: dict) -> None:
    folder, files = inbox_files(cfg)
    if not folder:
        clash = files_inbox(cfg)[1]
        print("## inbox: off (%s)" % ("files_inbox %r overlaps incoming.dirs %r: notes, not downloads; set "
                                      "files_inbox to another folder to use one" % (cfg.get("files_inbox"), clash)
                                      if clash else "files_inbox is empty"))
        return
    if not os.path.isdir(folder):
        print("## inbox: %s/ does not exist" % folder)
        return
    print("## inbox: %d files in %s/%s" % (len(files), folder, " (propose where each goes; move nothing unasked)" if files else ""))
    for path, size, mtime in files:
        print("  %-60s %9s  %s" % (path, _size(size), age(dt.datetime.fromtimestamp(mtime))))


def dirty_lines(cfg: dict) -> list[str]:
    by_unit = collections.defaultdict(list)
    for line in git("status", "--porcelain", "--untracked-files=all").splitlines():
        path = line[3:].split(" -> ")[-1].strip('"')
        by_unit[unit_of(path, cfg["units"])].append(line[:2] + " " + path)
    out = ["dirty: %d paths in %d units" % (sum(map(len, by_unit.values())), len(by_unit))]
    for u, ps in sorted(by_unit.items(), key=lambda x: -len(x[1])):
        out.append("%-14s %3d  %s%s" % (u, len(ps), "; ".join(ps[:4]), " …" if len(ps) > 4 else ""))
    subs = [line.split() for line in git("submodule", "status").splitlines() if line.strip()]
    for s in subs:
        mark, path = s[0][0], s[1]
        own = len(git("status", "--porcelain", cwd=path).splitlines()) if os.path.isdir(path) else 0
        if mark == "+" or own:
            out.append("subdataset %-20s %s%s" % (path, "pointer moved; " if mark == "+" else "",
                                                  "%d uncommitted inside" % own if own else ""))
    return out


def show_dirty(cfg: dict) -> None:
    lines = dirty_lines(cfg)
    print("## " + lines[0])
    for line in lines[1:]:
        print("  " + line)


# The board: sections in order, with the heading and text a new board starts from. An existing section is matched
# by the start of its heading (any of BOARD_ALIASES) and keeps its heading, so a manager may rename one.
BOARD_ALIASES = {"whatsup": ("what",), "copy": ("copy", "delegate", "kickoff"), "decisions": ("decision",), "sessions": ("session",),
                 "waiting": ("waiting",), "sync": ("sync",)}
BOARD_SECTIONS = [
    ("whatsup", "What's up",
     "As of {stamp}.\n\n- Running now: nothing yet.\n- Latest: nothing yet.\n- Waiting on you: nothing yet.\n"
     "- Next to start: nothing yet."),
    ("copy", "Delegate",
     "{recommended}\n\nNothing to delegate. Each kickoff goes here under `### <CODE> · <session title>` (a short unique code, "
     "e.g. SPD; the title carries it too: `<prefix><unit> · <CODE> · <item>`, the prompt's first line "
     "Title this session `…`., a Verify: line with the files expected to change and the tests, and the line "
     "report to `<prefix>manager` by name), with a tag line (**independent** or **depends on <CODE or what>**) and a ```text block; say "
     "\"delegated <CODE>\" or \"delegated all\" once started (by you, or by the manager on your go)."),
    ("decisions", "Decisions waiting for you",
     "None open. One line per open question: `- **<question>?** · <option A> / <option B> (rec. A) · YYYY-MM-DD` "
     "(the date it was first asked), context in indented sub-bullets; settled items after a plain "
     "\"Recent answers:\" paragraph or struck through."),
    ("sessions", "Sessions, by state", "| Session | State | Notes |\n|---|---|---|"),
    ("waiting", "Waiting on others", "_None._"),
    ("sync", "Sync", "This manager: {manager} · {host}\n\n"
                     "Other managers (`name · machine · last contact`; the exact name is the address, never a session "
                     "id, which changes on restart):\n\n- none yet"),
]
# Delegate opens with the manager's pick; added on top when a board's Delegate has none, kept once hand-written.
RECOMMENDED = ("**Recommended now** (the manager's pick, in order): none yet. One line per kickoff to start next, "
               "`<CODE>`: why now (completion first: bugs, partial or untested work, uncommitted or unpushed work, "
               "then the rest); then Hold: what waits and why.")
HAS_RECOMMENDED = re.compile(r"recommended now", re.I)
STRUCTURE = re.compile(r"^(\s*[-*|]|\s*\d+\.|```|###)", re.M)  # content beyond a placeholder sentence
# The stamp line of What's up: "As of <date time>" or a stale "As of this afternoon", optionally in *…* or _…_.
AS_OF = re.compile(r"^([*_]*\s*)As of (?:\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?::\d{2})?|[^.(*_\n]*[^.(*_\n\s])", re.M)
AUTO = re.compile(r"\n*<!-- auto:(\w+) -->.*?<!-- /auto:\1 -->\n*", re.S)


def _auto(name: str, title: str, lines: list[str]) -> str:
    body = "\n".join(lines) if lines else "(none)"
    return "<!-- auto:%s -->\n%s (from the files, rewritten by round.py board):\n\n```text\n%s\n```\n<!-- /auto:%s -->" % (
        name, title, body, name)


def unpushed_lines() -> list[str]:
    up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip()
    if not up:
        return ["no upstream for %s" % (git("branch", "--show-current").strip() or "HEAD")]
    log = git("log", "--format=%h %ad %s", "--date=short", "@{u}..").splitlines()
    return ["%d commits ahead of %s" % (len(log), up)] + log[:20] + (["…"] if len(log) > 20 else [])


def handoff_lines(rows: list[dict]) -> list[str]:
    seen, out = set(), []
    for r in rows:
        if r["status"] == "open" and r["series"] not in seen:
            seen.add(r["series"])
            out.append("%-18s %s %4s  %s" % (r["series"][:18], r["id"], age(r["ts"]), r["title"][:70]))
    return out


def parse_board(text: str) -> tuple[list[str], list[tuple[str | None, str, str]]]:
    """Preamble lines, and the sections in file order as (key or None, heading, hand-written text).

    A `## ` line inside a code fence (a kickoff) is text, not a heading.
    """
    preamble, sections, fence = [], [], ""
    for line in text.splitlines():
        ticks = re.match(r"`{3,}", line)
        if ticks and not fence:
            fence = ticks.group(0)
        elif ticks and ticks.group(0) == fence and not line.strip("`").strip():
            fence = ""
        if not fence and line.startswith("## "):
            sections.append((line[3:].strip(), []))
        elif sections:
            sections[-1][1].append(line)
        elif line.strip() and not line.startswith("# ") and not line.startswith("Updated "):
            preamble.append(line)
    out = []
    for heading, lines in sections:
        key = next((k for k, al in BOARD_ALIASES.items() if heading.lower().startswith(al)), None)
        out.append((key, heading, AUTO.sub("\n\n", "\n".join(lines)).strip("\n")))
    return preamble, out


def stamp_whatsup(text: str, now: str) -> str:
    """Set the first "As of …" stamp to `now`, or put one on top; every other line stays as written."""
    if AS_OF.search(text):
        return AS_OF.sub(lambda m: m.group(1) + "As of " + now, text, count=1)
    return "As of %s.\n\n%s" % (now, text) if text.strip() else "As of %s." % now


def write_board(cfg: dict, rows: list[dict]) -> str:
    """Rewrite the board. Known sections come in BOARD_SECTIONS order, each followed by its auto blocks; a section
    the board has twice is kept once when the copies match, and copies that are only a placeholder sentence yield
    to one with content (a list, table, code block or subheading).
    Unknown sections stay after the section they followed. Hand-written text is never dropped."""
    path = board_path(cfg)
    manager = (cfg.get("prefix") or "") + "manager"
    host = socket.gethostname().split(".")[0]
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    old = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    preamble, sections = parse_board(old)
    defaults = {k: (h, d.format(manager=manager, host=host, stamp=now, recommended=RECOMMENDED))
                for k, h, d in BOARD_SECTIONS}
    known: dict = {k: [] for k in defaults}
    after: dict = {None: []}  # unknown sections, by the known key they followed
    last = None
    for key, heading, text in sections:
        if key is None:
            after.setdefault(last, []).append((heading, text))
            continue
        last = key
        if all(text.strip() != t.strip() for _, t in known[key]):
            known[key].append((heading, text))
    for key, entries in known.items():
        real = [e for e in entries if STRUCTURE.search(e[1])]
        known[key] = real or entries[:1] or [defaults[key]]
    known["whatsup"] = [(h, stamp_whatsup(t, now)) for h, t in known["whatsup"]]
    kicks = kickoffs.load_all(cfg)
    if not kicks and not any(HAS_RECOMMENDED.search(t) for _, t in known["copy"]):
        h, t = known["copy"][0]
        known["copy"][0] = (h, RECOMMENDED + ("\n\n" + t if t.strip() else ""))
    auto = {
        "sessions": [_auto("handoffs", "Newest open handoff per series", handoff_lines(rows)),
                     _auto("dirty", "Uncommitted, by unit", dirty_lines(cfg))],
        "sync": [_auto("unpushed", "Unpushed commits", unpushed_lines())],
    }
    first = {}  # auto blocks that go before a section's hand-written text
    if kicks:
        first["copy"] = [kickoffs.recommended_md(kicks)]
        last = next((r["ts"] for r in rows if r["series"] == "manager" and r["ts"]), None)
        auto["copy"] = [kickoffs.kickoffs_md(kicks, since=last)]
    out = ["# %s board" % manager, "",
           "Updated %s on %s. Rewritten every round; gitignored. Chat replies point here." % (now, host)]
    if preamble:
        out += [""] + preamble

    def emit(heading: str, blocks: list[str]) -> None:
        out.extend(["", "## " + heading])
        for block in blocks:
            if block.strip():
                out.extend(["", block])

    for heading, text in after[None]:
        emit(heading, [text])
    for key, _, _ in BOARD_SECTIONS:
        entries = known[key]
        for i, (heading, text) in enumerate(entries):
            emit(heading, (first.get(key, []) if i == 0 else []) + [text] +
                 (auto.get(key, []) if i == len(entries) - 1 else []))
        for heading, text in after.get(key, []):
            emit(heading, [text])
    body = "\n".join(out).rstrip() + "\n"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    return path


def show_board(cfg: dict, rows: list[dict]) -> None:
    path = write_board(cfg, rows)
    print("## board: wrote %s" % os.path.abspath(path))
    if subprocess.run(["git", "check-ignore", "-q", path]).returncode != 0:
        print("warning: %s is not gitignored; add it (or its folder) to .gitignore" % path, file=sys.stderr)
        print("  warning: not gitignored")


def show_config(cfg: dict) -> None:
    print("## config: %s (layout %s)" % (cfg["_config"] or "none, defaults only", cfg["_layout"]))
    print("  prefix         %r; standing manager %smanager; adapter skill %s" % (
        cfg["prefix"], cfg["prefix"], cfg["adapter_skill"] or "-"))
    for d in cfg["incoming"]["dirs"]:
        print("  incoming       %-40s %s" % (d, "ok" if existing([d]) else "missing"))
    if not cfg["incoming"]["dirs"]:
        print("  incoming       (none configured)")
    d = cfg["handoffs"]["dir"]
    print("  handoffs       %-40s %s" % (d, "ok" if existing([d]) else "missing"))
    b = board_path(cfg)
    ignored = subprocess.run(["git", "check-ignore", "-q", b], capture_output=True).returncode == 0
    print("  board          %-40s %s" % (b, "gitignored" if ignored else "NOT gitignored"))
    inbox, clash = files_inbox(cfg)
    print("  files_inbox    %-40s %s" % ((inbox + "/") if inbox else ("(off: overlaps incoming %s)" % clash if clash else "(off)"),
                                         ("ok" if os.path.isdir(inbox) else "missing") if inbox else ""))
    print("  units          %s" % (", ".join(u["name"] for u in cfg["units"]) or "(none: top-level folders)"))


def main(argv: list[str]) -> int:
    to_root()
    cfg = load_adapter()
    given = ""
    if "--since" in argv:
        i = argv.index("--since")
        given = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    if argv[:1] == ["kickoff"]:
        return kickoffs.cli(argv[1:], cfg)
    if argv[:1] == ["boards"]:
        return boards.cli(argv[1:], cfg)
    sections = [a for a in argv if not a.startswith("-")] or ["inbox", "handoffs", "since", "dirty"]
    rows = handoff_rows(cfg)
    for s in sections:
        if s == "inbox":
            show_inbox(cfg)
        elif s == "handoffs":
            show_handoffs(rows, cfg)
        elif s == "since":
            show_since(rows, cfg, given)
        elif s == "dirty":
            show_dirty(cfg)
        elif s == "board":
            show_board(cfg, rows)
        elif s == "config":
            show_config(cfg)
        elif s == "scope":
            boards.show_scope(cfg)
        else:
            print("unknown section: " + s, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

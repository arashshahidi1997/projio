#!/usr/bin/env python3
"""Copy the workshop's studio visuals that projio's site reuses, and check them.

The visuals are made for and owned by the agentic-workshop course
(``shared/visuals/<name>/`` in that repository). projio's site renders a copy of
each one it lists in ``docs/assets/workshop/manifest.yml``; this script is the
only thing that writes those copies. Changes flow workshop -> projio: a fix to a
visual is made in the workshop and synced here.

    python scripts/workshop_visuals.py sync              # refresh every listed visual
    python scripts/workshop_visuals.py sync NAME ...     # refresh (or add) these
    python scripts/workshop_visuals.py check             # what changed since the last sync

The workshop checkout comes from ``--workshop PATH`` or the ``PROJIO_WORKSHOP_ROOT``
environment variable; nothing is hardcoded. Without a checkout, ``check`` only
verifies the local copies against the manifest's hashes. CI does not run this:
it is a maintainer step (see docs/specs/projio-site-from-workshop.md, section 3).

Needs Python 3.9+ and PyYAML (a projio dependency).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
DEST = REPO / "docs" / "assets" / "workshop"
MANIFEST = DEST / "manifest.yml"
ENV_VAR = "PROJIO_WORKSHOP_ROOT"
VISUALS_DIR = Path("shared") / "visuals"
COURSE_URL = "https://arashshahidi1997.github.io/agentic-workshop/course/"

HEADER = """\
# Workshop visuals reused by projio's site. Written by scripts/workshop_visuals.py;
# edit only `visuals[].name`, `credit` and `license` by hand, then run `sync`.
# Source: the agentic-workshop course (shared/visuals/<name>/), owned by the workshop.
# Changes flow workshop -> projio only; see docs/specs/projio-site-from-workshop.md section 3.
"""


def files_for(name: str, src: Path | None = None) -> list[str]:
    """What the site renders: the web include and the still preview.

    A revised visual's folder carries the revision (``overview-subagents-r2``) while its
    web file may not (``_overview-subagents-web.md``); with ``src`` given, the one
    ``_*-web.md`` found there is used.
    """
    web = f"_{name}-web.md"
    if src is not None and not (src / web).exists():
        found = sorted(p.name for p in src.glob("_*-web.md"))
        if len(found) == 1:
            web = found[0]
    return [web, "preview.png"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else ""


def load_manifest() -> dict:
    if not MANIFEST.exists():
        return {"source": {}, "visuals": []}
    data = yaml.safe_load(MANIFEST.read_text()) or {}
    data.setdefault("source", {})
    data.setdefault("visuals", [])
    return data


def save_manifest(data: dict) -> None:
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)
    MANIFEST.write_text(HEADER + body)


def workshop_root(arg: str | None, required: bool) -> Path | None:
    raw = arg or os.environ.get(ENV_VAR)
    if not raw:
        if required:
            sys.exit(f"error: give --workshop PATH or set {ENV_VAR} to a local agentic-workshop checkout")
        return None
    root = Path(raw).expanduser().resolve()
    if not (root / VISUALS_DIR).is_dir():
        sys.exit(f"error: {root} has no {VISUALS_DIR}/ (is it the agentic-workshop repository root?)")
    return root


def read_meta(folder: Path) -> dict:
    meta = folder / "meta.yml"
    return (yaml.safe_load(meta.read_text()) or {}) if meta.exists() else {}


def read_catalog(root: Path) -> dict:
    """The workshop's word on each visual (``shared/visuals/catalog.yml``: ``<folder>: {status, tags, note,
    license, credit}``). It wins over the studio's ``meta.yml``; empty or missing is fine."""
    path = root / VISUALS_DIR / "catalog.yml"
    data = (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}
    return {k: v for k, v in data.items() if isinstance(v, dict)} if isinstance(data, dict) else {}


def pick(key: str, *sources: dict, default=None):
    """First source that sets ``key`` (catalog, then meta.yml, then the manifest entry)."""
    for src in sources:
        if src.get(key) is not None:
            return src[key]
    return default


def cmd_sync(root: Path, names: list[str]) -> int:
    data = load_manifest()
    entries = {v["name"]: v for v in data["visuals"]}
    catalog = read_catalog(root)
    targets = names or list(entries)
    if not targets:
        sys.exit("error: the manifest lists no visuals; name some: sync NAME ...")
    for name in targets:
        src = root / VISUALS_DIR / name
        if not src.is_dir():
            sys.exit(f"error: no visual {name!r} at {src}")
        meta = read_meta(src)
        entry = entries.get(name, {"name": name})
        hashes = {}
        (DEST / name).mkdir(parents=True, exist_ok=True)
        for fname in files_for(name, src):
            f = src / fname
            if not f.exists():  # an annexed file whose content is not present resolves to nothing
                sys.exit(f"error: {f} is missing or not retrieved (try: git -C {root} annex get {f.relative_to(root)})")
            shutil.copyfile(f, DEST / name / fname)
            hashes[fname] = sha256(f)
        rel = str(VISUALS_DIR / name)
        entry.update(
            {
                "name": name,
                "title": meta.get("title", entry.get("title", "")),
                "path": rel,
                "delivered": str(meta.get("delivered", entry.get("delivered", ""))),
                "commit": git(root, "log", "-1", "--format=%H", "--", rel),
                "files": hashes,
                "credit": pick("credit", catalog.get(name, {}), meta, entry,
                               default="The Agentic Research Workflow course"),
                "license": pick("license", catalog.get(name, {}), meta, entry),
            }
        )
        entries[name] = entry
        print(f"synced {name} ({entry['commit'][:9] or 'uncommitted'})")
    data["visuals"] = list(entries.values())
    data["source"] = {
        "repository": "agentic-workshop (shared/visuals/)",
        "course": COURSE_URL,
        "commit": git(root, "rev-parse", "HEAD"),
        "synced": _dt.date.today().isoformat(),
    }
    save_manifest(data)
    return 0


def cmd_check(root: Path | None) -> int:
    data = load_manifest()
    problems = 0
    for entry in data["visuals"]:
        name = entry["name"]
        for fname, recorded in (entry.get("files") or {}).items():
            local = DEST / name / fname
            if not local.exists():
                print(f"MISSING  {name}/{fname}: not in docs/assets/workshop (run sync)")
                problems += 1
            elif sha256(local) != recorded:
                print(f"EDITED   {name}/{fname}: local copy differs from the manifest (edits belong in the workshop)")
                problems += 1
            if root is None:
                continue
            upstream = root / entry.get("path", str(VISUALS_DIR / name)) / fname
            if not upstream.exists():
                print(f"GONE     {name}/{fname}: not in the workshop checkout (removed, renamed, or not annex-got)")
                problems += 1
            elif sha256(upstream) != recorded:
                print(f"CHANGED  {name}/{fname}: the workshop has a newer version (run sync {name})")
                problems += 1
    scope = "local copies and workshop" if root else f"local copies only ({ENV_VAR} not set)"
    print(f"{len(data['visuals'])} visuals checked ({scope}): " + (f"{problems} problem(s)" if problems else "all current"))
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--workshop", help=f"agentic-workshop checkout (default: ${ENV_VAR})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("sync", help="copy listed (or named) visuals and update the manifest")
    sp.add_argument("names", nargs="*", help="visual names; new names are added to the manifest")
    sub.add_parser("check", help="report visuals that changed since the last sync")
    args = ap.parse_args(argv)
    if args.cmd == "sync":
        return cmd_sync(workshop_root(args.workshop, required=True), args.names)
    return cmd_check(workshop_root(args.workshop, required=False))


if __name__ == "__main__":
    raise SystemExit(main())

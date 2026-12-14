#!/usr/bin/env python3
"""Build a filterable local index of wilsonfreitas/awesome-quant.

Inputs : README.upstream.md  (downloaded from the upstream repository)
         data/github_meta.json (optional, produced by enrich_github.py)
Outputs: data/projects.json
         data/projects.csv
         index.html            (single self-contained file, works offline)
"""

from __future__ import annotations

import csv
import json
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/wilsonfreitas/awesome-quant"

ENTRY_RE = re.compile(r"^(?P<indent>\s*)- \[(?P<name>.+?)\]\((?P<url>.+?)\)\s*[-–—]\s*(?P<rest>.*)$")
TAG_LEAD_RE = re.compile(r"^\s*`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
GH_RE = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")

# The tag cloud is free-form upstream; fold the known duplicate spellings.
TAG_ALIASES = {
    "CPP": "C++",
    "CSharp": "C#",
    "Golang": "Go",
    "Pine Script": "Pine",
}
# Sections that are directories of services rather than code.
SERVICE_SECTIONS = {"Commercial & Proprietary Services", "Historical & Archived Projects"}


def strip_links(text: str) -> tuple[str, list[dict]]:
    """Split trailing markdown links (e.g. [GitHub](..)) off a description."""
    links = [{"label": m.group(1).strip(), "url": m.group(2).strip()} for m in LINK_RE.finditer(text)]
    return LINK_RE.sub("", text).strip(), links


def parse(readme: str) -> list[dict]:
    entries: list[dict] = []
    section = ""
    parent: str | None = None
    order = 0

    for lineno, line in enumerate(readme.splitlines(), 1):
        if line.startswith("## "):
            section = line[3:].strip()
            parent = None
            continue
        if line.startswith("# ") or line.startswith("### "):
            continue
        m = ENTRY_RE.match(line)
        if not m:
            continue
        if section in ("", "Contents"):
            continue

        indent = len(m.group("indent").expandtabs(4))
        rest = m.group("rest").strip()

        tags: list[str] = []
        while True:
            tm = TAG_LEAD_RE.match(rest)
            if not tm:
                break
            tags.append(tm.group(1).strip())
            rest = rest[tm.end():].lstrip()
            if rest.startswith("-") or rest.startswith("–") or rest.startswith("—"):
                rest = rest[1:].lstrip()
                break
        desc, links = strip_links(rest)
        desc = re.sub(r"\s+", " ", desc).strip()

        github = None
        for cand in [m.group("url")] + [link["url"] for link in links]:
            gm = GH_RE.search(cand)
            if gm:
                repo = f"{gm.group(1)}/{gm.group(2)}"
                if repo.endswith(".git"):
                    repo = repo[:-4]
                # skip org-level links such as github.com/stellar-deprecated
                github = repo
                break
        domain = re.sub(r"^https?://(www\.)?", "", m.group("url")).split("/")[0]

        if indent > 0 and entries and entries[-1]["section"] == section:
            parent = entries[-1]["name"] if parent is None else parent
        else:
            parent = None

        entries.append(
            {
                "i": order,
                "section": section,
                "name": m.group("name").strip(),
                "url": m.group("url").strip(),
                "domain": domain,
                "tags": [TAG_ALIASES.get(t, t) for t in tags],
                "desc": desc,
                "github": github,
                "parent": parent,
                "nested": indent > 0,
                "links": links,
                "line": lineno,
            }
        )
        order += 1

    return entries


def load_dates(blame_path: Path) -> dict[int, dict]:
    """Map README line number -> last-touch date/author from `git blame --line-porcelain`."""
    if not blame_path.exists():
        return {}
    meta: dict[str, dict] = {}
    order: list[str] = []
    cur_sha = ""
    for raw in blame_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if raw.startswith("\t"):
            order.append(cur_sha)
            continue
        parts = raw.split()
        if parts and len(parts[0]) == 40:
            cur_sha = parts[0]
            meta.setdefault(cur_sha, {})
        elif parts and parts[0] in ("committer-time", "author-time"):
            meta[cur_sha][parts[0]] = int(parts[1])
        elif parts and parts[0] == "author":
            meta[cur_sha]["author"] = " ".join(parts[1:])

    dates: dict[int, dict] = {}
    for lineno, sha in enumerate(order, 1):
        m = meta.get(sha) or {}
        stamp = m.get("committer-time") or m.get("author-time")
        if stamp:
            dates[lineno] = {
                "date": time.strftime("%Y-%m-%d", time.gmtime(stamp)),
                "author": m.get("author", ""),
            }
    return dates


def attach_dates(entries: list[dict], dates: dict[int, dict]) -> None:
    for e in entries:
        hit = dates.get(e["line"])
        if not hit:
            continue
        e["updated"] = hit["date"]
        e["by"] = hit["author"]


def enrich(entries: list[dict]) -> None:
    meta_path = ROOT / "data" / "github_meta.json"
    if not meta_path.exists():
        return
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    for e in entries:
        m = meta.get(e["github"] or "")
        if not m:
            continue
        e["stars"] = m.get("stars")
        e["pushed"] = m.get("pushed")
        e["archived"] = m.get("archived")
        e["lang"] = m.get("language")


def build_stats(entries: list[dict]) -> dict:
    sections: dict[str, int] = {}
    tags: dict[str, int] = {}
    for e in entries:
        sections[e["section"]] = sections.get(e["section"], 0) + 1
        for t in e["tags"]:
            tags[t] = tags.get(t, 0) + 1
    return {
        "total": len(entries),
        "with_github": sum(1 for e in entries if e["github"]),
        "sections": dict(sorted(sections.items(), key=lambda kv: -kv[1])),
        "tags": dict(sorted(tags.items(), key=lambda kv: (-kv[1], kv[0]))),
        "enriched": any("stars" in e for e in entries),
        "dated": sum(1 for e in entries if e.get("updated")),
        "fresh90": sum(
            1 for e in entries if (e.get("updated") or "") >= (date.today() - timedelta(days=90)).isoformat()
        ),
        "latest": max((e.get("updated") or "" for e in entries), default=""),
    }


def write_csv(entries: list[dict], path: Path) -> None:
    cols = ["i", "section", "name", "url", "domain", "tags", "desc", "github", "parent", "nested",
            "stars", "pushed", "archived", "updated", "by", "line"]
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for e in entries:
            row = dict(e)
            row["tags"] = " ".join(e["tags"])
            w.writerow(row)


def main() -> int:
    readme_path = ROOT / "README.upstream.md"
    if not readme_path.exists():
        print(f"missing {readme_path}", file=sys.stderr)
        return 1
    entries = parse(readme_path.read_text(encoding="utf-8"))
    attach_dates(entries, load_dates(ROOT / "data" / "blame.txt"))
    enrich(entries)
    stats = build_stats(entries)

    (ROOT / "data").mkdir(exist_ok=True)
    payload = {"source": REPO, "built": date.today().isoformat(), "stats": stats, "entries": entries}
    (ROOT / "data" / "projects.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    write_csv(entries, ROOT / "data" / "projects.csv")

    template = (ROOT / "template.html").read_text(encoding="utf-8")
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = template.replace("__DATA__", blob)
    (ROOT / "index.html").write_text(html, encoding="utf-8")

    print(f"entries={stats['total']} sections={len(stats['sections'])} tags={len(stats['tags'])} "
          f"github={stats['with_github']} dated={stats['dated']} fresh90={stats['fresh90']} "
          f"latest={stats['latest']} enriched={stats['enriched']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

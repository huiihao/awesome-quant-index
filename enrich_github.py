#!/usr/bin/env python3
"""Optional: pull GitHub metadata (stars / archived / last push) for every repo.

Unauthenticated GitHub allows 60 requests per hour, so a full pass over the
645 linked repositories needs a token:

    GITHUB_TOKEN=ghp_xxx python enrich_github.py

The script is resumable: results are written to data/github_meta.json as it
goes, already-fetched repositories are skipped on the next run, and it stops
cleanly when the rate limit is hit. Re-run `python build.py` afterwards to fold
the data into index.html.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
META = ROOT / "data" / "github_meta.json"


def fetch(repo: str, token: str | None) -> dict | None:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "awesome-quant-local-index",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as fh:
            data = json.load(fh)
            return {
                "stars": data.get("stargazers_count"),
                "pushed": (data.get("pushed_at") or "")[:10],
                "archived": data.get("archived", False),
                "language": data.get("language"),
            }
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"missing": True}
        if exc.code in (403, 429):
            print("rate limited — stopping here, re-run later", file=sys.stderr)
            raise SystemExit(2)
        print(f"  {repo}: HTTP {exc.code}", file=sys.stderr)
        return None
    except Exception as exc:  # noqa: BLE001 - network flakiness is expected
        print(f"  {repo}: {exc}", file=sys.stderr)
        return None


def main() -> int:
    projects = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
    repos = sorted({e["github"] for e in projects["entries"] if e.get("github")})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    meta: dict[str, dict] = {}
    if META.exists():
        meta = json.loads(META.read_text(encoding="utf-8"))

    todo = [r for r in repos if r not in meta]
    print(f"repos={len(repos)} cached={len(meta)} todo={len(todo)} token={'yes' if token else 'no'}")
    if not token and len(todo) > 50:
        print("note: without a token only ~60 requests/hour are allowed", file=sys.stderr)

    for n, repo in enumerate(todo, 1):
        got = fetch(repo, token)
        if got:
            meta[repo] = got
        if n % 25 == 0 or n == len(todo):
            META.parent.mkdir(exist_ok=True)
            META.write_text(json.dumps(meta, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
            print(f"  {n}/{len(todo)} saved")
        time.sleep(0.1 if token else 1.5)

    META.write_text(json.dumps(meta, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print(f"wrote {META.relative_to(ROOT)} ({len(meta)} repos) — now run: python build.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

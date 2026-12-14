#!/usr/bin/env bash
# Re-sync the index with the upstream README.
#   ./refresh.sh            # pull upstream, re-blame, rebuild
#   ./refresh.sh --deps     # also install python deps (none beyond stdlib)
set -euo pipefail
cd "$(dirname "$0")"

REPO_URL="https://github.com/wilsonfreitas/awesome-quant.git"

if [ -d upstream/.git ]; then
  echo "==> pulling upstream"
  git -C upstream pull --ff-only --quiet
else
  echo "==> cloning upstream"
  git clone --quiet "$REPO_URL" upstream
fi

cp upstream/README.md README.upstream.md
echo "==> blaming README (per-line last-change dates)"
git -C upstream blame --line-porcelain README.md > data/blame.txt

echo "==> building"
python build.py

echo
echo "open: $(pwd)/index.html"

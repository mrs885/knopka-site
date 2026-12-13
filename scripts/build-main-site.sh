#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
site_root="$repo_root/.main-site"

if [[ "$site_root" != "$repo_root/.main-site" ]]; then
  echo "Unexpected site root: $site_root" >&2
  exit 1
fi

cd "$repo_root"
python3 scripts/generate-platform-pages.py --check
node root-check.mjs

rm -rf -- "$site_root"
mkdir -p "$site_root"
install -m 0644 index.html styles.css "$site_root/"
for directory in assets android ios macos windows manuals; do
  cp -a "$directory" "$site_root/"
done
touch "$site_root/.nojekyll"

python3 scripts/check-main-site.py "$site_root"
echo "Main site artifact: $site_root"


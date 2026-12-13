#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo_root"

if [[ -z "${CLOUDFLARE_API_TOKEN:-}" ]]; then
  echo "CLOUDFLARE_API_TOKEN is required" >&2
  exit 1
fi

scripts/build-main-site.sh
npx --yes wrangler@4.173.1 deploy \
  --config wrangler-main-site.toml \
  --message "knopka-site $(git rev-parse --short HEAD)"

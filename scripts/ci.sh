#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Re-render our own configuration. Drift or missing files must fail the PR check.
python3 scripts/bootstrap.py . --base main --check-script scripts/ci.sh \
  --release-script scripts/package.sh --asset github-harness-bootstrap.zip \
  --tag-pattern 'v*' --runner ubuntu-latest |
  python3 -c 'import json, sys; r = json.load(sys.stdin); sys.exit("Harness files need regeneration") if r["would_create"] or "release_candidate" in r else None'

temp_dir=$(mktemp -d)
trap 'rm -rf "$temp_dir"' EXIT
bash scripts/package.sh v0-ci "$temp_dir/github-harness-bootstrap.zip"

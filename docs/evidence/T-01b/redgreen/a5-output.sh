#!/bin/bash
# T-01b red/green driver for scope 7 (lead note L4: A5 must not touch what it checks). Host only.
# Usage: docs/evidence/T-01b/redgreen/a5-output.sh CLONE_DIR   (a clean clone: 3007b6d for red, the new code for green)
# Runs `make a5-check` twice with a fake, empty SDP tree (A5 item 5 then compares against nothing) and prints, after
# each run, the git-status item, the verdict and `git status --porcelain`.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: a5-output.sh CLONE_DIR"; exit 2; }
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "a5-output: $clone is not clean"; exit 2; }
w=build/rg-a5
rm -rf "$w"
mkdir -p "$w/sdp/host/linux/x86_64"
export QNX_HOST="$clone/$w/sdp/host/linux/x86_64"
echo "commit: $(git rev-parse HEAD)"
echo "sha256 $(sha256sum Makefile | cut -d' ' -f1)  Makefile"
echo "sha256 $(sha256sum host/a5-check.sh | cut -d' ' -f1)  host/a5-check.sh"
for i in 1 2; do
  echo "=== make a5-check, run $i"
  make --no-print-directory a5-check > "$w/run$i.out" 2>&1
  echo "exit=$?"
  grep -E '^(PASS|FAIL)  git status|^A5 |^report:' "$w/run$i.out"
  echo "git status --porcelain after run $i: [$(git status --porcelain | tr '\n' ' ')]"
done
git checkout -q -- . 2>/dev/null
rm -rf "$w" build/a5
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"

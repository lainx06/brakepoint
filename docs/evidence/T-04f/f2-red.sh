#!/bin/bash
# T-04f stop finding F2, shown on a clean clone: T-04b's tool tests with the held-back edits of docs/controller-guide.md
# and docs/device-contract.md applied (red), then with those two files back at HEAD (green).
# Usage, from the repository's top folder: bash f2-red.sh DIFF CLONE   (CLONE must not exist)
set -u
exec < /dev/null
diff_file=$(cd -- "$(dirname -- "$1")" && pwd -P)/$(basename -- "$1")
clone=$2
[ ! -e "$clone" ] || { echo "CLONE exists"; exit 2; }
echo "# repository HEAD $(git rev-parse HEAD); diff sha256 $(sha256sum -- "$diff_file" | cut -d' ' -f1)"
git clone -q . "$clone" || exit 2
cd -- "$clone" || exit 2
echo "# clone HEAD $(git rev-parse HEAD); git status --porcelain lines: $(git status --porcelain | wc -l)"
patch -s -p1 < "$diff_file"; echo "# patch -s -p1 exit=$?"
sha256sum docs/controller-guide.md docs/device-contract.md | sed 's/^/# /'
echo "## red: python3 -I tests/host/run.py docs/evidence/T-04b/tools \"host-test (docs/evidence/T-04b/tools)\""
python3 -I tests/host/run.py docs/evidence/T-04b/tools "host-test (docs/evidence/T-04b/tools)" 2>&1 \
  | grep -a -E '^(FAIL:|CHECK FAIL|package check|Ran |FAILED|OK|host-test)'
echo "red exit=${PIPESTATUS[0]}"
git checkout -q -- docs/controller-guide.md docs/device-contract.md
echo "# both files back at HEAD; git status --porcelain lines: $(git status --porcelain | wc -l)"
echo "## green: the same command"
python3 -I tests/host/run.py docs/evidence/T-04b/tools "host-test (docs/evidence/T-04b/tools)" 2>&1 \
  | grep -a -E '^(FAIL:|CHECK FAIL|package check|Ran |FAILED|OK|host-test)'
echo "green exit=${PIPESTATUS[0]}"

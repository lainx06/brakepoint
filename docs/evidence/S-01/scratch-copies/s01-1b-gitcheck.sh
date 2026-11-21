#!/bin/bash
# THROWAWAY, NOT PRODUCT CODE. S-01 part 1b, after B1 (R215): does the chain refuse when a GIT_* variable is set?
# Runs the committed s01-rr-1b.sh unchanged, in a fake HOME with no image (no QEMU can start), from the repository
# root, with the HEALTH-LIMITS line added to prerun-part1b.md but not yet committed. Writes only under
# build/s01-1b/gitcheck. Prints variable names only, never values.
# Usage, from the repository root:  bash docs/evidence/S-01/scratch-copies/s01-1b-gitcheck.sh > docs/evidence/S-01/trial-1b-git.txt
set -uo pipefail
C=docs/evidence/S-01/scratch-copies
P=docs/evidence/S-01/prerun-part1b.md
TB=$PWD/build/s01-1b/gitcheck
[ -f "$C/s01-rr-1b.sh" ] && [ -f "$P" ] || { echo "run from the repository root"; exit 1; }
rm -rf -- "${TB:?}"
TH=$TB/home; mkdir -p "$TH/s01-scratch/bin" "$TH/s01-scratch/runs" "$TB/fakeqnx/usr/bin"
cp "$C/s01-rr-1b.sh" "$C/s01-1b.py" "$TH/s01-scratch/bin/"
printf '#!/bin/sh\nexit 1\n' > "$TB/fakeqnx/usr/bin/traceprinter"; chmod +x "$TB/fakeqnx/usr/bin/traceprinter"
scrub() { sed -e "s#${HOME}#~#g; s#${PWD}/##g"; }
UNSET=(); for n in $(env | grep -o '^GIT_[^=]*'); do UNSET+=(-u "$n"); done
X=(env HOME="$TH" QNX_HOST="$TB/fakeqnx" bash "$TH/s01-scratch/bin/s01-rr-1b.sh")
case_run() { echo "\$ $1"; shift; "$@" </dev/null 2>&1 | scrub; echo "(exit ${PIPESTATUS[0]})"
  echo "folders under the fake runs/: $(cd "$TH/s01-scratch/runs" && ls -A | tr '\n' ' ')"; }

echo "# S-01 part 1b: the chain with and without a GIT_* variable (R215 question)"
echo "git HEAD: $(git rev-parse --short HEAD); prerun-part1b.md changed against HEAD: $(git diff --quiet HEAD -- "$P" && echo no || echo yes)"
echo "HEALTH-LIMITS lines in prerun-part1b.md: $(grep -c '^HEALTH-LIMITS ' "$P")"
sha256sum "$C/s01-rr-1b.sh" "$C/s01-1b.py" | scrub
echo "GIT_* names in this shell (the sandbox sets them): $(env | grep -o '^GIT_[^=]*' | sort | tr '\n' ' ')"

echo; echo "## 1. chain, with this shell's GIT_* variables (expected: refuses, names the GIT_* reason, no folder)"
case_run "chain (GIT_* set)" "${X[@]}" chain
echo; echo "## 2. chain, one GIT_* variable only, all others unset (expected: the same refusal)"
case_run "chain (only GIT_TRIAL=1)" env "${UNSET[@]}" GIT_TRIAL=1 "${X[@]}" chain
echo; echo "## 3. chain, no GIT_* variable, limits line not yet committed (expected: refuses, 'differs from the commit')"
case_run "chain (no GIT_*)" env "${UNSET[@]}" "${X[@]}" chain
echo; echo "## 4. health, GIT_* set (expected: warns, then judges against the frozen limits only)"
ln -s "$HOME/s01-scratch/runs/N1c" "$TH/s01-scratch/runs/N1c"
case_run "health N1c (GIT_* set)" "${X[@]}" health N1c
rm -f -- "${TH:?}/s01-scratch/runs/N1c"
echo; echo "gitcheck done"

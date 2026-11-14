#!/bin/sh
# T-04a, ruling R63: owner-baseline.md's steps 2 and 3, made in a scratch clone of HEAD (never in this tree) with this
# tree's docs/evidence/T-04a/proposed-baseline.json; then, on the same clone, the gate of eb9ece6 run as before
# (--repo only) and the new gate naming eb9ece6's baseline (the owner's R60 file). Expected: exit 0, then 1 and 1.
# Usage, from the repository root, in a plain shell or the sandbox: docs/evidence/T-04a/r63/owner-steps-check.sh
# Writes only under a folder made by mktemp -d, removed at the end. Paths are printed as $R (this tree) and $D.
set -u
for v in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done
R=$(pwd)
[ -f "$R/docs/evidence/T-04a/proposed-baseline.json" ] || { echo "run it from the repository root"; exit 2; }
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
show() { sed -e "s#$D#\$D#g" -e "s#$R#\$R#g"; }
g() { git -c user.name=owner-steps -c user.email=owner-steps@example.invalid -c commit.gpgsign=false "$@"; }
HEAD_SHA=$(git -C "$R" rev-parse HEAD)
echo "HEAD $HEAD_SHA; proposed-baseline.json sha256 $(sha256sum "$R/docs/evidence/T-04a/proposed-baseline.json" | cut -d' ' -f1)"
g clone -q --no-local "$R" "$D/tree" && g -C "$D/tree" checkout -q -b owner-steps "$HEAD_SHA" || exit 2
cd "$D/tree" || exit 2

echo "--- step 2, in the scratch clone: the proposed baseline committed as tests/baseline/verdicts.json"
cp "$R/docs/evidence/T-04a/proposed-baseline.json" tests/baseline/verdicts.json
g add tests/baseline/verdicts.json && g commit -q -m "scratch: owner: T-04a verdict baseline (R63)"
B=$(git rev-parse HEAD)
echo "B=$B"
echo "--- step 3: the gate of B, outside the clone"
mkdir "$D/gate"
git show "$B:host/baseline_gate.py" > "$D/gate/baseline_gate.py"
python3 -I "$D/gate/baseline_gate.py" --repo . --baseline-commit "$B" > "$D/out.txt" 2>&1; rc=$?
show < "$D/out.txt"; echo "exit=$rc"

echo "--- the gate of eb9ece6, as it was run before R63 (--repo only), on the same clone"
mkdir "$D/old"
git show "eb9ece6:host/baseline_gate.py" > "$D/old/baseline_gate.py"
python3 -I "$D/old/baseline_gate.py" --repo . > "$D/out.txt" 2>&1; rc=$?
show < "$D/out.txt"; echo "exit=$rc"

echo "--- the gate of B naming eb9ece6's baseline (the owner's R60 file)"
python3 -I "$D/gate/baseline_gate.py" --repo . --baseline-commit eb9ece6 > "$D/out.txt" 2>&1; rc=$?
show < "$D/out.txt"; echo "exit=$rc"

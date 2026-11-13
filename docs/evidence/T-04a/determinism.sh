#!/usr/bin/env bash
# T-04a determinism (WORKFLOW "Evidence checks"): the checker run again gives byte-identical reports, in this tree
# and from a second path (a fresh clone of HEAD in a temporary folder). Run from the repository root, in the sandbox
# or in a plain shell; it writes only under a temporary folder, which it removes.
set -euo pipefail
RUN=docs/evidence/T-03a/runs/lab-20261113T155416Z
ROWS=C1,C2,C3,C4,C5,C6,C7,C8
CAL=docs/evidence/T-04a/calibration
D=$(mktemp -d)
trap 'rm -rf -- "${D:?}"' EXIT

# both sides of a comparison must exist and be non-empty before "identical" means anything
n=$(find "$CAL" -maxdepth 1 -type f | wc -l)
[ "$n" -eq 18 ] || { echo "determinism: $CAL holds $n files, 18 expected"; exit 1; }
for f in "$CAL"/*; do [ -s "$f" ] || { echo "determinism: $f is empty"; exit 1; }; done
echo "committed calibration: $n files, none empty"

python3 -I checker/check.py matrix "$RUN" --rows "$ROWS" --out "$D/again" > "$D/again.txt"
n2=$(find "$D/again" -maxdepth 1 -type f | wc -l)
[ "$n2" -eq 18 ] || { echo "determinism: the second run wrote $n2 files"; exit 1; }
for f in "$D/again"/*; do [ -s "$f" ] || { echo "determinism: second run: $f is empty"; exit 1; }; done
diff -r "$CAL" "$D/again" && echo "second run, same tree: $n2 files, byte-identical to the committed calibration"

git clone -q . "$D/clone2"
echo "second path: a clone of HEAD $(git -C "$D/clone2" rev-parse --short HEAD)"
( cd "$D/clone2" && python3 -I checker/check.py matrix "$RUN" --rows "$ROWS" --out "$D/clone2-out" > "$D/clone2.txt" )
n3=$(find "$D/clone2-out" -maxdepth 1 -type f | wc -l)
[ "$n3" -eq 18 ] || { echo "determinism: the clone's run wrote $n3 files"; exit 1; }
for f in "$D/clone2-out"/*; do [ -s "$f" ] || { echo "determinism: clone: $f is empty"; exit 1; }; done
diff -r "$CAL" "$D/clone2-out" && echo "run from the second path: $n3 files, byte-identical to the committed calibration"
echo "determinism: PASS"

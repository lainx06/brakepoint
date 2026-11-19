#!/bin/bash
# T-04d (R165; owner-baseline.md): the rehearsal of owner-baseline.md's steps 1-3 for checker-v7 in a throwaway clone
# (the form of docs/evidence/T-04c/gate-trial-v6.sh). Runs in a plain shell from the repository root; writes only inside
# a folder from mktemp -d (under /tmp when TMPDIR is unset), deleted at the end. Nothing is committed in this
# repository, tests/baseline/ is not touched, no tag is made (step 4 is not rehearsed).
#   docs/evidence/T-04d/gate-trial-v7.sh COMMIT   (COMMIT: the commit that holds owner-baseline.md and the proposal)
# 1. A clone at COMMIT. Before step 2, the gate of the owner's checker-v6 baseline dac28f4 on it: expected not to pass
#    (milestone 1 changed files that baseline guards). The clone's tags are listed: the fixed run gate resolves them.
# 2. owner-baseline.md's code blocks 1-3, extracted from the clone's copy and run there as written (the scratch
#    commit of step 2 is made with a scratch identity set in the clone only), then the expected lines checked.
set -u
C=${1:?usage: gate-trial.sh COMMIT}
REPO=$(pwd -P)
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
G() { env $U git "$@"; }
fail=0
check() {   # check WHAT CONDITION-RESULT(0 = held)
  if [ "$2" = 0 ]; then echo "CHECK PASS $1"; else echo "CHECK FAIL $1"; fail=1; fi
}
# the proposal the owner's steps use, and its size and SHA-256 as owner-baseline.md states them
P=docs/evidence/T-04d/proposed-baseline-v7.json
SIZE=18716
SHA=3c26d9f731946dfc4d3b84168032fbe276e30589f16de37a4bb740039c6b29ff
MSG="owner: T-04d checker-v7 verdict baseline (R165)"
DOC=docs/evidence/T-04d/owner-baseline.md
OLD=dac28f4
echo "COMMIT $(G -C "$REPO" rev-parse "$C")"
G clone -q --no-hardlinks "$REPO" "$D/c" && G -C "$D/c" checkout -q "$C" || exit 2
G -C "$D/c" config user.name scratch && G -C "$D/c" config user.email scratch@invalid || exit 2
for f in "$P" "$DOC" tests/baseline/verdicts.json; do
  [ -s "$D/c/$f" ]; check "input $f exists and is not empty ($(wc -c < "$D/c/$f") bytes)" $?
done
[ "$(wc -c < "$D/c/$P")" = "$SIZE" ]; check "the proposal is $SIZE bytes" $?
[ "$(sha256sum < "$D/c/$P" | cut -d' ' -f1)" = "$SHA" ]; check "the proposal's SHA-256 is $SHA" $?
grep -qF "$SHA" "$D/c/$DOC" && grep -qF "${SIZE:0:2} ${SIZE:2}" "$D/c/$DOC" && grep -qF "${P#docs/evidence/T-04d/}" "$D/c/$DOC"
check "owner-baseline.md states that file, size and SHA-256" $?
echo "the clone's tags: $(G -C "$D/c" tag --list | tr '\n' ' ')"
[ "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["card"])' "$D/c/$P")" = \
  "$(tr -d '\n' < "$D/c/locks/card")" ]
check "the proposal's card is the clone's locks/card ($(tr -d '\n' < "$D/c/locks/card")), R132 #4" $?
[ -z "$(G -C "$D/c" status --porcelain)" ]; check "the clone's tree is clean" $?

echo "== before step 2: the gate of the owner's checker-v6 baseline $OLD, at COMMIT"
G -C "$D/c" show "$OLD:host/baseline_gate.py" > "$D/gate-old.py"
env $U python3 -I "$D/gate-old.py" --repo "$D/c" --baseline-commit "$OLD" > "$D/old.txt" 2>&1
rc=$?; sed -e "s#$D#<tmp>#g" "$D/old.txt" | grep -E 'baseline gate: (PASS|FAIL|DIFFERS)|GATE|changed' | head -20
echo "exit=$rc"
[ "$rc" != 0 ]; check "the checker-v6 baseline's gate does not pass at COMMIT (exit $rc)" $?

echo "== owner-baseline.md, code blocks 1-3, run as written"
awk '/^ *```/{n++; next} n % 2 == 1 {sub(/^   /, ""); print > (dir "/block" (n + 1) / 2 ".sh")}' dir="$D" "$D/c/$DOC"
nb=$(ls "$D"/block*.sh 2>/dev/null | wc -l)
[ "$nb" = 4 ]; check "owner-baseline.md has 4 code blocks (steps 1-4; step 4, the tag, is not run)" $?
cat "$D/block1.sh" "$D/block2.sh" "$D/block3.sh" > "$D/steps.sh"
echo "-- the commands run:"
cat "$D/steps.sh"
echo "-- their output:"
( cd "$D/c" && env $U bash "$D/steps.sh" ) > "$D/out.txt" 2>&1
rc=$?
B=$(G -C "$D/c" rev-parse HEAD)
sed -e "s#$D#<tmp>#g" -e "s#$B#<scratch baseline>#g" "$D/out.txt"
echo "(the steps' shell exited $rc)"
grep -qx SAME "$D/out.txt"; check "step 1 prints SAME" $?
cmp -s "$D/c/tests/baseline/verdicts.json" "$D/c/$P"; check "step 2: the clone's tests/baseline/verdicts.json is the proposal" $?
[ "$(G -C "$D/c" log -1 --format=%s)" = "$MSG" ]
check "step 2's commit is the clone's HEAD" $?
grep -qx 'exit=0' "$D/out.txt"; check "step 3: the gate exits 0" $?
for want in "previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal" \
            "previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal" \
            "previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal" \
            "previous 61385e5:tests/baseline/verdicts.json: 55 of 55 cells equal" \
            "previous 2dbbe4a:tests/baseline/verdicts.json: 55 of 55 cells equal" \
            "previous 60132b2:tests/baseline/verdicts.json: 55 of 55 cells equal" \
            "previous dac28f4:tests/baseline/verdicts.json: 55 of 55 cells equal" \
            "previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json: 25 of 25 cells equal" \
            "previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json: 25 of 25 cells equal" \
            "previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json: 25 of 25 cells equal" \
            "previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json: 25 of 25 cells equal" \
            "previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json: 25 of 25 cells equal" \
            "previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json: 25 of 25 cells equal" \
            "previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json: 25 of 25 cells equal" \
            "previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json: 25 of 25 cells equal" \
            "previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json: 25 of 25 cells equal" \
            "previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json: 25 of 25 cells equal" \
            "previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json: 10 of 10 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json: 55 of 55 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json: 25 of 25 cells equal" \
            "previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json: 25 of 25 cells equal" \
            "previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json: 55 of 55 cells equal"; do
  grep -qF "$want" "$D/out.txt"; check "step 3 prints: $want" $?
done
[ "$(grep -E '^baseline gate: (PASS|FAIL)' "$D/out.txt" | tail -1)" = \
  "baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)" ]
check "step 3's last verdict line is the gate's PASS" $?
! grep -q '^GATE FAIL' "$D/out.txt"
check "step 3: no GATE FAIL line (no finding, the run folders of the records among them, R122)" $?
echo "T-04d owner-baseline (checker-v7) rehearsal: $([ "$fail" = 0 ] && echo 'every CHECK passed' || echo 'a CHECK failed')"
exit "$fail"

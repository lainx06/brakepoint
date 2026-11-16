#!/bin/bash
# T-03c milestone 1, the baseline gate's trial (plan sections 6 and 9; card A5). Runs in a plain shell from the
# repository root; writes only inside a throwaway folder from mktemp -d, deleted at the end. Nothing is committed in
# this repository and tests/baseline/ is not touched; the scratch baseline exists only in the throwaway clone.
#   docs/evidence/T-03c/gate-trial-m1.sh FIX
# Part 1, R122 red then green, Codex C1's reproducer: a clone at 7f0e136 (the reviewed code), the owner's T-03b
#   baseline 4552fdc, `--previous 8d32963:<T-05 matrix>`, and the T-05 run's result.txt changed from status=COMPLETE to
#   status=FAILED in the clone. The gate of 7f0e136 passes it (red); the gate of FIX, on part 2's scratch baseline,
#   finds the same edit (green, exit 1; a gate runs only as its own baseline's copy).
# Part 2, the three earlier records on checker-v3: a clone at FIX, a scratch baseline made by FIX's checker on the
#   owner's T-03b baseline run (rows C1-C9, I1, I2; the T-03b guards plus target/include/lab_judge.h, which a6 reads
#   since R113), committed in the clone only; FIX's gate from outside the clone with --previous 52c59b5 (T-03a, 32
#   cells), 8d32963's T-05 matrix (8 cells) and 4552fdc (T-03b, 55 cells): exit 0 expected, every cell equal.
set -u
FIX=${1:?usage: gate-trial-m1.sh FIX}
REPO=$(pwd -P)
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
G() { env $U git -c user.name=scratch -c user.email=scratch@invalid "$@"; }
T05=8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json
RES=docs/evidence/T-05/runs/lab-20261114T043339Z/result.txt
fail=0
expect() {   # expect WHAT WANT_EXIT GOT_EXIT
  if [ "$2" = "$3" ]; then echo "CHECK PASS $1 (exit $3)"; else echo "CHECK FAIL $1 (exit $3, expected $2)"; fail=1; fi
}
echo "FIX $(G -C "$REPO" rev-parse "$FIX")"

echo "== part 1: R122, Codex C1's reproducer"
G clone -q --no-hardlinks "$REPO" "$D/c1" && G -C "$D/c1" checkout -q 7f0e136 || exit 2
G -C "$REPO" show 7f0e136:host/baseline_gate.py > "$D/gate-old.py"
grep -q '^status=COMPLETE$' "$D/c1/$RES" || { echo "CHECK FAIL result.txt is not status=COMPLETE"; exit 1; }
sed -i 's/^status=COMPLETE$/status=FAILED/' "$D/c1/$RES"
echo "edited: $RES -> $(grep '^status=' "$D/c1/$RES")"
env $U python3 -I "$D/gate-old.py" --repo "$D/c1" --baseline-commit 4552fdc --previous "$T05" > "$D/old.txt" 2>&1
rc=$?; sed -e "s#$D#<tmp>#g" "$D/old.txt" | grep -E 'previous|baseline gate: (PASS|FAIL|DIFFERS)|GATE'
expect "red: the gate of 7f0e136 passes the changed result.txt" 0 "$rc"

echo "== part 2: the three earlier records on FIX's checker"
G clone -q --no-hardlinks "$REPO" "$D/c2" && G -C "$D/c2" checkout -q "$FIX" || exit 2
( cd "$D/c2" && env $U python3 -I checker/check.py baseline docs/evidence/T-03b/runs/lab-20261115T211523Z \
    --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c \
    --guard host/baseline_gate.py --guard target/include/lab_judge.h > "$D/proposed.json" )
expect "FIX's checker writes a scratch baseline on lab-20261115T211523Z" 0 "$?"
echo "scratch baseline sha256 $(sha256sum < "$D/proposed.json" | cut -d' ' -f1), $(wc -c < "$D/proposed.json") bytes"
cp "$D/proposed.json" "$D/c2/tests/baseline/verdicts.json"
G -C "$D/c2" add tests/baseline/verdicts.json && G -C "$D/c2" commit -q -m "scratch: trial baseline (throwaway clone)"
B=$(G -C "$D/c2" rev-parse HEAD)
G -C "$D/c2" show "$B":host/baseline_gate.py > "$D/gate-b.py"
env $U python3 -I "$D/gate-b.py" --repo "$D/c2" --baseline-commit "$B" --previous 52c59b5:tests/baseline/verdicts.json \
  --previous "$T05" --previous 4552fdc:tests/baseline/verdicts.json > "$D/b.txt" 2>&1
rc=$?; sed -e "s#$D#<tmp>#g" -e "s#$B#<scratch baseline>#g" "$D/b.txt"
expect "the gate on the scratch baseline, with the three earlier records" 0 "$rc"
for want in "previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal" \
            "previous $T05: 8 of 8 cells equal" "previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal"; do
  grep -qF "$want" "$D/b.txt" && echo "CHECK PASS $want" || { echo "CHECK FAIL missing: $want"; fail=1; }
done
echo "== part 1, green: the same edit in the part-2 clone, FIX's gate on its own (scratch) baseline"
# (a gate always runs as the copy from its baseline's commit: FIX's gate on 4552fdc refuses to run as not that
# baseline's gate, so the green uses the scratch baseline, which guards FIX's gate)
sed -i 's/^status=COMPLETE$/status=FAILED/' "$D/c2/$RES"
echo "edited: $RES -> $(grep '^status=' "$D/c2/$RES")"
env $U python3 -I "$D/gate-b.py" --repo "$D/c2" --baseline-commit "$B" --previous "$T05" > "$D/new.txt" 2>&1
rc=$?; sed -e "s#$D#<tmp>#g" -e "s#$B#<scratch baseline>#g" "$D/new.txt" | grep -E 'GATE|baseline gate: (PASS|FAIL|DIFFERS)'
expect "green: the gate of FIX finds the changed result.txt" 1 "$rc"
grep -q "run file docs/evidence/T-05/runs/lab-20261114T043339Z/result.txt changed since the record's commit 8d32963" \
  "$D/new.txt" && echo "CHECK PASS green: it names result.txt" || { echo "CHECK FAIL green: result.txt not named"; fail=1; }
echo "gate trial m1: $([ "$fail" = 0 ] && echo 'every CHECK passed' || echo 'a CHECK failed')"
exit "$fail"

#!/bin/sh
# T-03b M3, R100 Q-M3-6: the owner's baseline steps (owner-baseline.md, steps 1-3), once, in a throwaway clone under
# /tmp, deleted afterwards. Step 4 (the tag) is not run. Nothing is copied back; nothing is pushed.
set -u
REPO=$1
T=$(mktemp -d)
echo "## the throwaway clone: <clone> (a mktemp -d folder under /tmp), of $(git -C "$REPO" rev-parse HEAD)"
git clone -q --no-local "$REPO" "$T/repo" || exit 1
cd "$T/repo" || exit 1
echo "\$ git status --short   (empty: a clean tree)"; git status --short
echo; echo "## step 1"
echo "\$ python3 -I checker/check.py baseline docs/evidence/T-03b/runs/lab-20261115T211523Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py | diff - docs/evidence/T-03b/proposed-baseline.json && echo SAME"
python3 -I checker/check.py baseline docs/evidence/T-03b/runs/lab-20261115T211523Z \
    --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
    --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
    | diff - docs/evidence/T-03b/proposed-baseline.json && echo SAME
echo; echo "## step 2 (in the clone, with a placeholder committer identity given on the command line)"
cp docs/evidence/T-03b/proposed-baseline.json tests/baseline/verdicts.json
git add tests/baseline/verdicts.json
git -c user.name=owner-step-trial -c user.email=owner-step-trial@example.invalid -c commit.gpgsign=false \
    commit -q -m "owner: T-03b checker-v2 verdict baseline (R100) -- TRIAL in a throwaway clone"
B=$(git rev-parse HEAD); echo "B=$B (the trial's commit; the owner's will differ)"
echo; echo "## step 3"
D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
echo "\$ python3 -I \"\$D/baseline_gate.py\" --repo . --baseline-commit \"\$B\" --previous 52c59b5:tests/baseline/verdicts.json --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json; echo \"exit=\$?\""
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" \
    --previous 52c59b5:tests/baseline/verdicts.json \
    --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json; echo "exit=$?"
rm -rf -- "${D:?}"
echo; echo "## step 4 (the tag) not run: the owner's (R100: no tag)"
cd / && rm -rf -- "${T:?}"
echo "## the clone is deleted: $( [ -e "$T" ] && echo NO || echo yes)"

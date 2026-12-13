#!/bin/bash
# T-12b step 15, A7 (card: "a dry run of the swap on a scratch clone passes the suite with the new pins and verify.sh
# on v8, the INCONCLUSIVE and one-byte-edit rows giving their expected results"; R410, R411).
#   timeout 5400 bash --norc docs/evidence/T-12b/swap/dryrun.sh COMMIT OUT     (repository root; OUT under build/)
# In order, all in OUT (made here, refused if it exists); nothing in this repository's tree, index, refs or tags is
# changed (checked at the end):
#   1. OUT/clone: a `git clone --shared` of this repository, checked out at COMMIT (whose docs/evidence/T-12b/swap/
#      must be this tree's, byte for byte); swap.sh on it (its one commit).
#   2. THE STAND-IN FOR THE OWNER'S BASELINE STEP (a dry run only: the owner's real step is theirs, after the swap
#      commit): `checker/check.py baseline` on the baseline's run writes tests/baseline/verdicts.json in the clone,
#      `checker/check.py matrix` writes docs/verify-v8/<run> for every run of docs/verify-runs.txt (R411 item 3),
#      both committed in the clone; the tag checker-v8 is made at the swap commit IN THE CLONE ONLY (R411 item 2:
#      never in this repository, never pushed).
#   3. the baseline gate, as docs/WORKFLOW.md runs it (a copy of the clone's gate outside it), on the clone's stand-in
#      baseline, alone (wanted: exit 0) and with --previous naming checker-v7's baseline of this repository (fbc7860).
#      With --previous the gate's documented result for a stricter checker is exit 3, "none toward PASS"
#      (host/baseline_gate.py's header: "Exit 3 ...: a verdict that moved away from PASS"); wanted here: exit 0, or
#      exit 3 with no GATE FAIL line and every GATE DIFF cell one that docs/evidence/T-12b/v8b-list.txt names for
#      the baseline's run. (Run 1 of this script wanted exit 0 only and printed A7_GATE=FAIL on exit 3: the
#      expectation was the script's error, corrected here; dryrun.md keeps run 1's lines.)
#   4. the suite in the clone: make host-test, make hero-test (an environment made for them).
#   5. ./verify.sh --evidence-only in the clone.
# Prints facts and the A7 lines; the logs stay in OUT (their sha256 printed). Exit 0 only when A7=PASS.
set -u
C=${1:?usage: dryrun.sh COMMIT OUT}
OUT=${2:?usage: dryrun.sh COMMIT OUT}
die() { echo "dryrun: $*"; exit 1; }
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || die "run it from the repository root"
case $OUT in build/*) ;; *) die "OUT must be under build/" ;; esac
[ ! -e "$OUT" ] || die "$OUT exists already"
S=docs/evidence/T-12b/swap
C=$(git rev-parse --verify -q "$C^{commit}") || die "no such commit"
git diff --quiet "$C" -- "$S" || die "this tree's $S is not the commit's"
[ -z "$(git status --porcelain -- "$S")" ] || die "$S holds a file the commit does not"
[ -z "$(git tag -l checker-v8)" ] || die "this repository has a tag checker-v8"
before=$(git status --porcelain | sha256sum | cut -c1-64); refs_before=$(git for-each-ref | sha256sum | cut -c1-64)
mkdir -p -- "$OUT/tmp" "$OUT/home" || die "cannot make $OUT"
# the home made for the run has a git identity, as the owner's has: tests/host/test_t04d_r165.py's FreezeNewestTag
# tests commit in scratch repositories (run 1 had none: 5 errors, "empty ident name")
HM=$OUT/home
git config -f "$HM/.gitconfig" user.name swap-dry-run || die "git identity"
git config -f "$HM/.gitconfig" user.email swap@invalid || die "git identity"
OUT=$(cd -- "$OUT" && pwd)
CL=$OUT/clone
E=(env -i PATH=/usr/bin:/bin HOME="$OUT/home" LANG=C.UTF-8 TMPDIR="${TMPDIR:-/tmp}")
RUN=docs/evidence/T-03c/runs/lab-20261116T222413Z
ROWS=C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2
echo "# dryrun.sh sha256 $(sha256sum < "$S/dryrun.sh" | cut -c1-64); swap.sh $(sha256sum < "$S/swap.sh" | cut -c1-64)"
echo "commit=$C patches=$(ls "$S"/patches/*.diff | wc -l)"
git clone -q --shared . "$CL" || die "clone"
git -C "$CL" checkout -q --detach "$C" || die "checkout"
bash --norc "$S/swap.sh" "$CL" > "$OUT/swap.txt" 2>&1 || { tail -n 3 "$OUT/swap.txt"; die "swap.sh failed"; }
SWAP=$(git -C "$CL" rev-parse HEAD)
echo "swap: $(grep -c '^swap: applied ' "$OUT/swap.txt") patches applied; swap commit (clone only) $SWAP"

# 2. the stand-in for the owner's baseline step
( cd "$CL" && "${E[@]}" python3 -I -B checker/check.py baseline "$RUN" --rows "$ROWS" --guard host/src_stamp.py \
    --guard tests/host/sim_replay.c --guard host/baseline_gate.py --guard host/freeze_check.py \
    --guard target/include/lab_judge.h > "$OUT/verdicts.json" 2> "$OUT/baseline.err" < /dev/null )
rc=$?
[ $rc -eq 0 ] && [ -s "$OUT/verdicts.json" ] || { tail -n 3 "$OUT/baseline.err"; die "check.py baseline: exit $rc"; }
cp -- "$OUT/verdicts.json" "$CL/tests/baseline/verdicts.json" || die "copy the stand-in baseline"
n=0
while read -r run rows rest; do
  case $run in ''|'#'*) continue ;; esac
  ( cd "$CL" && "${E[@]}" python3 -I -B checker/check.py matrix "$run" --rows "$rows" \
      --out "docs/verify-v8/${run##*/}" > "$OUT/v8-${run##*/}.txt" 2>&1 < /dev/null )
  rc=$?
  [ $rc -eq 0 ] || [ $rc -eq 3 ] || die "check.py matrix on $run: exit $rc"
  n=$((n + 1))
done < "$CL/docs/verify-runs.txt"
git -C "$CL" add -- tests/baseline/verdicts.json docs/verify-v8 || die "git add"
git -C "$CL" -c user.name=swap-dry-run -c user.email=swap@invalid commit -q --no-verify \
  -m "dry run: stand-in for the owner's checker-v8 baseline step (scratch clone)" || die "commit"
BASE=$(git -C "$CL" rev-parse HEAD)
git -C "$CL" tag checker-v8 "$SWAP" || die "tag in the clone"
echo "stand-in baseline: commit (clone only) $BASE; verify-v8 records $n; tag checker-v8 at $SWAP in the clone only"
echo "stand-in baseline rows by verdict: $(python3 -I -B -c '
import collections, json, sys
b = json.load(open(sys.argv[1]))
c = collections.Counter("does not apply" if r["verdict"] is None else r["verdict"] for r in b["rows"])
print("rows=%d guarded=%d %s" % (len(b["rows"]), len(b["guarded"]), " ".join("%s=%d" % kv for kv in sorted(c.items()))))
' "$OUT/verdicts.json")"

# 3. the baseline gate on the clone, from outside it
mkdir -- "$OUT/gate" || die "gate folder"
git -C "$CL" show "$BASE:host/baseline_gate.py" > "$OUT/gate/baseline_gate.py" || die "the gate's copy"
( cd "$OUT/gate" && "${E[@]}" python3 -I -B baseline_gate.py --repo "$CL" --baseline-commit "$BASE" \
    > "$OUT/gate.txt" 2>&1 < /dev/null )
g1=$?
( cd "$OUT/gate" && "${E[@]}" python3 -I -B baseline_gate.py --repo "$CL" --baseline-commit "$BASE" \
    --previous fbc7860:tests/baseline/verdicts.json > "$OUT/gate-previous.txt" 2>&1 < /dev/null )
g2=$?
echo "gate: exit=$g1 last line: $(tail -n 1 "$OUT/gate.txt")"
echo "gate --previous fbc7860:tests/baseline/verdicts.json: exit=$g2 last line: $(tail -n 1 "$OUT/gate-previous.txt")"
grep -c 'is new' "$OUT/gate-previous.txt" | sed 's/^/gate --previous: lines saying a rule is new: /'
moved=$(python3 -I -B -c '
import re, sys
gate, lst, run = sys.argv[1:4]
diff = re.compile(r"^GATE DIFF: previous \S+: row (\S+) .* (K\d): PASS -> INCONCLUSIVE \(away from PASS\)$")
lines = [l for l in open(gate, encoding="utf-8").read().split("\n") if l.startswith(("GATE DIFF", "GATE FAIL"))]
cells = [diff.match(l) for l in lines]
named = set()
for l in open(lst, encoding="utf-8").read().split("\n"):
    f = l.split(" ")
    if len(f) > 5 and f[0] == "CELL" and f[1] == run and f[4].endswith("verdict=PASS") \
            and f[5].endswith("verdict=INCONCLUSIVE"):
        named.add((f[2], f[3]))
got = set((m.group(1), m.group(2)) for m in cells if m)
other = sum(1 for m in cells if not m)
print("lines=%d other_lines=%d cells=%d listed=%d unlisted=%d list_only=%d" % (
    len(lines), other, len(got), len(got & named), len(got - named), len(named - got)))
' "$OUT/gate-previous.txt" docs/evidence/T-12b/v8b-list.txt "${RUN##*/}")
echo "gate --previous: GATE lines against v8b-list.txt (PASS to INCONCLUSIVE on ${RUN##*/}): $moved"

# 4. the suite in the clone
t0=$(date +%s)
( cd "$CL" && "${E[@]}" timeout --kill-after=60 3000 make host-test > "$OUT/host-test.txt" 2>&1 < /dev/null )
h=$?
( cd "$CL" && "${E[@]}" timeout --kill-after=30 600 make hero-test > "$OUT/hero-test.txt" 2>&1 < /dev/null )
r=$?
echo "suite: make host-test exit=$h ($(( $(date +%s) - t0 )) s with hero-test); make hero-test exit=$r"
grep '^host-test: ' "$OUT/host-test.txt" | sed 's/^/suite: /'
grep '^hero-test: ' "$OUT/hero-test.txt" | sed 's/^/suite: /'

# 5. verify.sh on v8 in the clone
( cd "$CL" && "${E[@]}" timeout --kill-after=30 1800 bash verify.sh --evidence-only > "$OUT/verify.txt" 2>&1 \
    < /dev/null )
v=$?
echo "verify: ./verify.sh --evidence-only exit=$v"
echo "verify: run lines ending verdicts EQUAL  replay SAME: $(
  grep -c '  verdicts EQUAL  replay SAME$' "$OUT/verify.txt")"
echo "verify: report lines EQUAL EQUAL: $(
  grep -c '^  report verdicts EQUAL  report text EQUAL  ' "$OUT/verify.txt")"
grep '  planted edit \|  planted cut ' "$OUT/verify.txt" | sed 's/^/verify: /'
grep '^The .* committed report(s) state \|^checker: \|^reports from: ' "$OUT/verify.txt" | sed 's/^/verify: /'
e=$(grep -c '  planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells  ' "$OUT/verify.txt")
c=$(grep -c '  planted cut EXPECTED  a6 FAIL  checker exit 0  INCONCLUSIVE 40 of 40 cells  refused whole: simd.M3 ' \
  "$OUT/verify.txt")

for f in swap.txt verdicts.json gate.txt gate-previous.txt host-test.txt hero-test.txt verify.txt; do
  echo "log sha256 $(sha256sum < "$OUT/$f" | cut -c1-64) $(wc -c < "$OUT/$f") bytes  $f"
done
after=$(git status --porcelain | sha256sum | cut -c1-64); refs_after=$(git for-each-ref | sha256sum | cut -c1-64)
tree=same
[ "$before" = "$after" ] && [ "$refs_before" = "$refs_after" ] && [ -z "$(git tag -l checker-v8)" ] || tree=CHANGED
echo "this repository: status and refs before and after: $tree; tag checker-v8 here: $(git tag -l checker-v8 | wc -l)"
ok=PASS
[ $h -eq 0 ] && [ $r -eq 0 ] && grep -q '^host-test: PASS ' "$OUT/host-test.txt" || ok=FAIL
echo "A7_SUITE=$ok"
gok=FAIL
if [ $g1 -eq 0 ] && [ $g2 -eq 0 ]; then gok=PASS; fi
if [ $g1 -eq 0 ] && [ $g2 -eq 3 ] && [[ $moved == *" other_lines=0 "*" unlisted=0 "* ]]; then gok=PASS; fi
echo "A7_GATE=$gok (the dry run's stand-in baseline; the owner's baseline is not made)"
vok=PASS; [ $v -eq 0 ] && [ "$e" = 1 ] && [ "$c" = 1 ] || vok=FAIL
echo "A7_VERIFY=$vok exit=$v edit_row_expected=$e cut_row_expected=$c"
if [ $ok = PASS ] && [ $gok = PASS ] && [ $vok = PASS ] && [ $tree = same ]; then echo "A7=PASS"; exit 0; fi
echo "A7=FAIL"; exit 1

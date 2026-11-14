#!/bin/bash
# T-04a (card acceptance A1-A7; rulings R58-R64): the mechanical checks, on the one recorded run the card names
# (T-03a's acceptance lab run) and on the owner's baseline of commit BASE_COMMIT (R64).
# - A1: the calibration result of scope 4, from the committed reports and from the checker run again here. The
#       reports print the checker's file hashes, and R63 changed checker/evidence_in.py, so each report written now
#       must be the committed one with the changed files' hashes replaced, byte for byte, and nothing else.
# - A2: every checker mutant makes the test named for it fail (all 21 run again here); the drop sweep with the R63
#       forms (counted from its committed output; --rerun-sweep runs it again).
# - A3: missing or broken evidence gives INCONCLUSIVE, never PASS (five edited copies of the recorded run).
# - A4: the independence test, with the audit hook (R63); it fails on km12 and km14.
# - A5: the gate's tests; the gate on the owner's baseline (R63 command: --baseline-commit), from a copy outside the
#       tree; and, in a temporary clone, each guarded file and each run file changed, a change in HEAD, Codex's two
#       gate attacks (B-T04a-03, B-T04a-04), and each move the real run can show, with edited baselines committed in
#       the clone.
# - A6: the approved hashes, the order of the commits, and the ruled text changes of the rules document (R60, R63).
# - A7: report.md is there.
# - Also: determinism (a second run, and a run from a second path: a clone of HEAD) and make host-test.
# commit 9 (2b2041d) ran this script's earlier version; its output, acceptance-checks.txt, is kept as that record.
# Host only. No network. Runs in the sandbox or in a plain shell: temporary files go where `mktemp -d` puts them, and
# no sandbox-only variable is used. It writes nothing in the repository except what make host-test builds under
# build/. It never writes tests/baseline/: edited baselines are commits in the temporary clone. In what it prints,
# its temporary folder is shown as $D and Python's temporary folder (the mutant runs) as $TMP.
# Usage, from anywhere:  docs/evidence/T-04a/acceptance-checks.sh [--rerun-sweep]
#   --rerun-sweep  also runs the drop sweep again (256 mutants; about 30 minutes) instead of only counting its
#                  committed output.
# The mutant runs need checker/, host/, tests/host/ and the mutants folder as committed (the mutant script refuses
# otherwise, and that is a CHECK FAIL here).
# Prints each command's result; exit 0 only if every check gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
RERUN=0
case "${1:-}" in
  "") ;;
  --rerun-sweep) RERUN=1 ;;
  *) echo "usage: $0 [--rerun-sweep]"; exit 2 ;;
esac
# R42/R43: the lab's evidence check refuses to run with any GIT_* variable set; everything below runs without them.
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"

E=docs/evidence/T-04a
RUN=docs/evidence/T-03a/runs/lab-20261113T155416Z
RUN_COMMIT=5d95174dd03422e6b6b0220627bbf60e62cbdcf8      # T-03a's FINAL (its acceptance-checks.sh)
ROWS=C1,C2,C3,C4,C5,C6,C7,C8
BASE=tests/baseline/verdicts.json
BASE_COMMIT=52c59b589a0f793f8f2ba525e8605e473d955ce2    # the owner's baseline commit (R64)
CAL_COMMIT=80fb2e9                                       # the calibration (R59)
THRESHOLDS_SHA=d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6    # R59, at 3d720a0
RULES_SHA_3D720A0=63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018   # R59, at 3d720a0
RULES_SHA_R60=fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a       # R60/R61, at e854b85
RULES_SHA=e2f7450dce5f3be03d2741a75058bc33d8cdf1ae9a820aade8862bc3b0b60aea           # R63/R64, at 55e52ba
REPORTED=(checker/check.py checker/evidence_in.py checker/rules.py checker/report.py host/evidence.py)   # in reports
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
# printed outputs name this script's temporary folder as $D and Python's (the mutant runs') as $TMP, never the path
TMPROOT=$(python3 -I -c 'import tempfile; print(tempfile.gettempdir())')
shown() { sed -e "s#$D#\$D#g" -e "s#$TMPROOT#\$TMP#g"; }
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')" | shown; bad=1; fi; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
count() { grep -c -- "$1" "$2" || true; }                 # grep -c prints 0 and exits 1 when nothing matches
nonempty_files() {   # nonempty_files DIR: how many regular, non-empty files DIR holds directly
  find "$1" -maxdepth 1 -type f -size +0c | wc -l
}
g() { git -c user.name=acceptance -c user.email=acceptance@example.invalid -c commit.gpgsign=false \
          -c core.hooksPath=/dev/null "$@"; }

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh checker/check.py checker/evidence_in.py checker/rules.py checker/report.py \
         checker/thresholds.json docs/checker-rules.md host/baseline_gate.py host/evidence.py host/a6_check.py \
         $BASE $E/proposed-baseline.json; do
  echo "sha256 $(sha "$f")  $f"
done
python3 --version
expect "$(find "$RUN" -maxdepth 1 -type f | wc -l)/$(find "$RUN" -maxdepth 1 -type f -size 0 | sed 's#.*/##' | tr '\n' ' ')" "11/qemu.stdout " \
       "the recorded run $RUN holds 11 files; the only empty one is qemu.stdout (as recorded in T-03a)"
expect "$(sed -n 's/^git_commit=//p' "$RUN/deploy-manifest.txt")" "$RUN_COMMIT" "it is T-03a's acceptance lab run (manifest git_commit)"

echo; echo "## A1: the calibration result (card scope 4)"
python3 -I $E/calibration_check.py > "$D/cal-check.txt"; rc=$?
shown < "$D/cal-check.txt"
expect "$rc/$(count '^CHECK PASS' "$D/cal-check.txt")/$(count '^CHECK FAIL' "$D/cal-check.txt")" "0/34/0" \
       "calibration_check.py on the committed reports: exit 0, 34 CHECK PASS, 0 CHECK FAIL"
python3 -I checker/check.py matrix "$RUN" --rows "$ROWS" --out "$D/cal" > "$D/cal.txt"; rc=$?
shown < "$D/cal.txt"
expect "$rc" 0 "the checker run again on the recorded run, rows $ROWS: exit 0"
expect "$(nonempty_files $E/calibration)/$(nonempty_files "$D/cal")" "18/18" "18 non-empty files committed, 18 written now"
subst=(); changed=""; olds=()
for f in "${REPORTED[@]}"; do
  old=$(git show "$CAL_COMMIT:$f" | sha256sum | cut -d' ' -f1); new=$(sha "$f")
  if [ "$old" != "$new" ]; then subst+=(-e "s/$old/$new/g"); changed="$changed$f "; olds+=("$old"); echo "  $f: $old at $CAL_COMMIT, now $new"; fi
done
expect "$changed" "checker/evidence_in.py " "of the files whose hashes the reports print, only checker/evidence_in.py changed since $CAL_COMMIT (R63)"
[ "${#subst[@]}" -gt 0 ] || subst=(-e 's/^//')            # nothing to replace: compare the bytes as they are
same=0; holding=0
for f in $E/calibration/*; do
  n=$(basename "$f")
  if [ -s "$f" ] && [ -s "$D/cal/$n" ] && sed "${subst[@]}" "$f" | cmp -s - "$D/cal/$n" && \
     [ "$(wc -c < "$f")" = "$(wc -c < "$D/cal/$n")" ]; then same=$((same + 1)); else echo "  differs or missing: $n"; fi
  if grep -q -- "${olds[0]:-none}" "$f"; then holding=$((holding + 1)); fi
done
expect "$same" 18 "each of the 18 reports written now is the committed one, same size, with that file's hash replaced, byte for byte"
expect "$holding" 17 "the replaced hash was in 17 of the 18 committed reports (all but matrix.md)"
python3 -I -c '
import json, sys
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
cells = lambda m: {(r["row"], k): (v["applies"], v["verdict"]) for r in m["rows"] for k, v in r["rules"].items()}
print("%d %d" % (len(cells(b)), sum(1 for k, v in cells(b).items() if cells(a).get(k) == v)))
' $E/calibration/matrix.json "$D/cal/matrix.json" > "$D/cells.txt"
expect "$(cat "$D/cells.txt")" "32 32" "matrix.json written now: 32 cells, each equal to the committed one (applies and verdict)"
echo "the sentence of every FAIL (from the reports written now):"
grep -h '^\*\*FAIL\|^FAIL' "$D"/cal/C?.md | sed 's/^/  /'
expect "$(grep -l 'in emulation, under these assumptions' "$D"/cal/C?.md | wc -l)" 8 \
       "each of the 8 row reports says \"in emulation, under these assumptions\""

echo; echo "## A2: checker mutants and the drop sweep"
expect "$(ls $E/mutants/*.patch | wc -l)" 21 "21 mutant patches (km1-km15, gm1-gm6)"
MUT_HEAD=$(sed -n '1s/^HEAD //p' $E/r63/mutation-run.txt)
SWEEP_HEAD=$(sed -n '1s/^HEAD //p' $E/r63/drop-sweep.txt)
echo "committed mutant run on $MUT_HEAD; committed sweep on $SWEEP_HEAD (r63/)"
expect "$(git diff --name-only "$MUT_HEAD" HEAD -- checker host tests/host $E/mutants $E/checker_mutants.py $E/checker_drop_sweep.py | wc -l)" 0 \
       "no file of checker/, host/, tests/host/, the mutants or the two scripts changed since the committed mutant run"
expect "$MUT_HEAD" "$SWEEP_HEAD" "the committed sweep ran on the same commit"
expect "$(count '=> CAUGHT' $E/r63/mutation-run.txt)/$(count '=> NOT CAUGHT' $E/r63/mutation-run.txt)" "21/0" "r63/mutation-run.txt: 21 CAUGHT, 0 NOT CAUGHT"
expect "$(grep -cx 'checker mutants: 21, caught 21, not caught 0' $E/r63/mutation-run.txt)" 1 "r63/mutation-run.txt: its summary line"
expect "$(count '^KILLED ' $E/r63/drop-sweep.txt)/$(count '^SURVIVED ' $E/r63/drop-sweep.txt)" "256/0" "r63/drop-sweep.txt: 256 KILLED, 0 SURVIVED"
expect "$(grep -cx 'checker drop sweep: 97 statements, 97 dropped, 97 killed, 0 survived' $E/r63/drop-sweep.txt)/$(grep -cx 'checker drop sweep (R63 forms included): 256 mutants, 256 run, 256 killed, 0 survived' $E/r63/drop-sweep.txt)" "1/1" \
       "r63/drop-sweep.txt: its two summary lines"
python3 -I -c '
import re, sys
pairs = re.findall(r"(\d+) (?:statements )?found by parsing, (\d+) by the separate listing", open(sys.argv[1]).read())
print("%d/%d" % (len(pairs), sum(1 for a, b in pairs if a != b)))
' $E/r63/drop-sweep.txt > "$D/sweep-counts.txt"
expect "$(cat "$D/sweep-counts.txt")" "13/0" \
       "r63/drop-sweep.txt: 13 counts by parsing (4 files' statements, 3 files x 3 R63 forms), none unequal to its separate listing"
echo "all 21 mutants again, now, each in a fresh clone of HEAD:"
python3 -I $E/checker_mutants.py > "$D/mutants.txt" 2>&1; rc=$?
grep '^HEAD\|^unpatched\|^[gk]m[0-9]*: \|FAILS  \|=> \|^checker mutants\|refus' "$D/mutants.txt" | shown
expect "$rc/$(count '=> CAUGHT' "$D/mutants.txt")/$(count '=> NOT CAUGHT' "$D/mutants.txt")" "0/21/0" "run now: exit 0, 21 CAUGHT, 0 NOT CAUGHT"
expect "$(grep -c '^unpatched clone: exit 0, 236 tests run, failing: none$' "$D/mutants.txt")" 1 "the unpatched clone passes its 236 checker tests first"
if [ "$RERUN" = 1 ]; then
  python3 -I $E/checker_drop_sweep.py > "$D/sweep.txt" 2>&1; rc=$?
  grep '^checker drop sweep' "$D/sweep.txt" | shown
  expect "$rc/$(count '^KILLED ' "$D/sweep.txt")/$(count '^SURVIVED ' "$D/sweep.txt")" "0/256/0" "the drop sweep run again now: exit 0, 256 KILLED, 0 SURVIVED"
else
  echo "(the drop sweep was not run again: counted from its committed output; --rerun-sweep runs it)"
fi
echo "B-T04a-02: the gates on edited copies of the recorded run under its own name:"
python3 -I -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p test_checker_recorded_run.py > "$D/recorded.txt" 2>&1; rc=$?
grep ' \.\.\. \|^Ran ' "$D/recorded.txt" | shown
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/recorded.txt")/$(count ' \.\.\. ok$' "$D/recorded.txt")" "0/6/6" "test_checker_recorded_run: exit 0, 6 tests, 6 ok"

echo; echo "## A3: missing or broken evidence gives INCONCLUSIVE, never PASS"
python3 -I $E/a3_copies.py > "$D/a3.txt"; rc=$?
shown < "$D/a3.txt"
expect "$rc" 0 "a3_copies.py: exit 0"
expect "$(grep -c '^A3 .* cells=32 PASS=0 FAIL=0 INCONCLUSIVE=32 does-not-apply=0$' "$D/a3.txt")" 5 \
       "each of the 5 edited copies (corrupt, lost, a6-failure, replay, no-fault-line): 32 cells, all INCONCLUSIVE"
expect "$(grep -c '^A3 control .* PASS=20 FAIL=4 INCONCLUSIVE=0 does-not-apply=8$' "$D/a3.txt")" 1 \
       "the unedited copy: 20 PASS, 4 FAIL, 0 INCONCLUSIVE, 8 does-not-apply (so each INCONCLUSIVE is the edit's)"
expect "$(tail -1 "$D/a3.txt")" "A3 copies: 6 cases, 6 as expected, 0 not" "a3_copies.py: its summary line"

echo; echo "## A4: independence"
# -W: an older test file that the checker's test helper loads leaves ResourceWarnings in the middle of result lines
python3 -I -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p test_checker_independence.py > "$D/indep.txt" 2>&1; rc=$?
grep ' \.\.\. \|^Ran \|^OK\|^FAILED' "$D/indep.txt" | shown
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/indep.txt")/$(count ' \.\.\. ok$' "$D/indep.txt")" "0/8/8" \
       "the independence test: exit 0, 8 tests run, 8 ok (5 of A4, 3 of the audit hook, R63)"
for m in km12 km14; do
  sed -n "/^$m: /,/=> /p" "$D/mutants.txt" > "$D/$m.txt"
  shown < "$D/$m.txt"
  expect "$(count "^$m: " "$D/$m.txt")/$(count '=> CAUGHT' "$D/$m.txt")" "1/1" "$m (see its line above for what it changes), in the mutant run above: CAUGHT"
done
expect "$(count 'FAILS   test_checker_independence.Independence.test_the_checker_holds' "$D/km12.txt")" 1 \
       "km12 (an import of the simulator's model) is caught by the independence test itself"
expect "$(count 'FAILS   test_checker_independence.FilesRead.test_matrix_opens_only_its_inputs' "$D/km14.txt")" 1 \
       "km14 (Codex's B-T04a-05 line: a threshold read from simulator source) is caught by the audit hook"

echo; echo "## A5: the baseline gate"
( cd tests/host && python3 -W ignore::ResourceWarning -m unittest -v test_checker_baseline_gate ) > "$D/gate-tests.txt" 2>&1; rc=$?
grep '^Ran \|^OK\|^FAILED' "$D/gate-tests.txt" | shown
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/gate-tests.txt")/$(count ' \.\.\. ok$' "$D/gate-tests.txt")" "0/45/45" \
       "the gate's tests: exit 0, 45 tests run, 45 ok"
for t in test_fail_to_inconclusive_is_toward_pass test_fail_to_pass_is_toward_pass test_inconclusive_to_pass_is_toward_pass \
         test_removed_row test_renamed_row test_each_guarded_file_in_the_working_copy test_each_guarded_file_in_head \
         test_the_working_copys_baseline_must_be_the_commits test_heads_baseline_must_be_the_commits \
         test_the_grid_must_be_whole test_a_guarded_file_changed_while_the_checker_runs \
         test_the_checker_runs_on_heads_snapshot test_codex_gcc_wrapper_changes_a_guarded_file_while_the_gate_runs \
         test_codex_rows_removed_from_the_working_copys_baseline; do
  expect "$(grep -c "^$t (.*) \.\.\. ok$" "$D/gate-tests.txt")" 1 "gate test $t: ok"
done

echo "the owner's baseline:"
expect "$(git ls-files $BASE)" "$BASE" "$BASE is tracked"
git log --format='  %h %s' -- tests/baseline
expect "$(git log --format='%s' -- tests/baseline | grep -vc '^owner: ')" 0 "every commit that touched tests/baseline/ is an owner commit (subject)"
expect "$(git log -1 --format=%H -- "$BASE")" "$BASE_COMMIT" "the last commit that touched it is the baseline commit R64 names, ${BASE_COMMIT:0:12}"
expect "$(git status --porcelain -- tests/baseline | wc -l)" 0 "tests/baseline/ is as committed"
if [ -s "$BASE" ] && [ -s $E/proposed-baseline.json ] && cmp -s "$BASE" $E/proposed-baseline.json; then same=yes; else same=no; fi
expect "$same/$(wc -c < "$BASE")" "yes/11741" "it is byte-identical to proposed-baseline.json (both non-empty; 11741 bytes)"
python3 -I -c '
import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8"))
v = [r["verdict"] if r["applies"] else "does-not-apply" for r in b["rows"]]
print("rows=%d PASS=%d FAIL=%d INCONCLUSIVE=%d does-not-apply=%d guarded=%d run_files=%d" % (
    len(v), v.count("PASS"), v.count("FAIL"), v.count("INCONCLUSIVE"), v.count("does-not-apply"),
    len(b["guarded"]), len(b["run"]["files"])))
for p in sorted(b["guarded"]):
    print("guarded " + p)
for n in sorted(b["run"]["files"]):
    print("runfile " + n)
' "$BASE" > "$D/base-listing.txt"
head -1 "$D/base-listing.txt"
expect "$(head -1 "$D/base-listing.txt")" "rows=32 PASS=20 FAIL=4 INCONCLUSIVE=0 does-not-apply=8 guarded=16 run_files=11" "the baseline's counts"

mkdir "$D/gate"
git show "$BASE_COMMIT:host/baseline_gate.py" > "$D/gate/baseline_gate.py"
expect "$([ -s "$D/gate/baseline_gate.py" ] && echo yes)" yes "a copy of host/baseline_gate.py from the baseline's commit ${BASE_COMMIT:0:12}, outside the tree"
gate() {   # gate TREE [COMMIT]: runs the outside copy naming COMMIT (default: the baseline commit); output in $D/gate.txt
  python3 -I "$D/gate/baseline_gate.py" --repo "$1" --baseline-commit "${2:-$BASE_COMMIT}" > "$D/gate.txt" 2>&1
  echo $?
}
rc=$(gate .); shown < "$D/gate.txt"
expect "$rc/$(tail -1 "$D/gate.txt")" "0/baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)" \
       "the gate on the owner's baseline, on this tree, from the outside copy: PASS, exit 0"
python3 -I host/baseline_gate.py --repo . --baseline-commit "$BASE_COMMIT" > "$D/gate.txt" 2>&1; rc=$?
expect "$rc/$(count 'REFUSED: this gate file is inside the tree it checks' "$D/gate.txt")" "1/1" "the gate run from inside the tree refuses: exit 1"
python3 -I "$D/gate/baseline_gate.py" --repo . > "$D/gate.txt" 2>&1; rc=$?
expect "$rc/$(count 'the following arguments are required: --baseline-commit' "$D/gate.txt")" "2/1" "the gate without --baseline-commit: exit 2"
rc=$(gate . HEAD)
expect "$rc/$(count "^GATE FAIL: --baseline-commit takes a commit hash (7 to 40 hex digits), not 'HEAD'" "$D/gate.txt")" "1/1" \
       "the gate naming HEAD instead of a commit hash: exit 1"

echo "in a temporary clone of HEAD (the repository itself is not changed):"
git clone -q . "$D/clone"
C="$D/clone"
rc=$(gate "$C")
expect "$rc" 0 "control: the gate on the unchanged clone: exit 0"
n=0; ok=0
while read -r _ path; do
  n=$((n + 1))
  printf '\n' >> "$C/$path"
  rc=$(gate "$C")
  if [ "$rc" = 1 ] && grep -q "^GATE FAIL: guarded file $path changed or is gone in the working copy" "$D/gate.txt"; then ok=$((ok + 1)); else echo "  not caught: $path (exit $rc)"; fi
  git -C "$C" checkout -q -- "$path"
done < <(grep '^guarded ' "$D/base-listing.txt")
expect "$ok/$n" "16/16" "each of the 16 guarded files, one byte added in the working copy: exit 1 and \"guarded file <path> changed or is gone in the working copy\""
n=0; ok=0
while read -r _ name; do
  n=$((n + 1))
  printf '\n' >> "$C/$RUN/$name"
  rc=$(gate "$C")
  if [ "$rc" = 1 ] && grep -q "^GATE FAIL: run file $name changed or is gone in the working copy" "$D/gate.txt"; then ok=$((ok + 1)); else echo "  not caught: $name (exit $rc)"; fi
  git -C "$C" checkout -q -- "$RUN/$name"
done < <(grep '^runfile ' "$D/base-listing.txt")
expect "$ok/$n" "11/11" "each of the 11 files of the recorded run, one byte added: exit 1 and \"run file <name> changed or is gone in the working copy\""
rm -f -- "${C:?}/checker/thresholds.json"
rc=$(gate "$C")
expect "$rc/$(count '^GATE FAIL: guarded file checker/thresholds.json changed or is gone in the working copy' "$D/gate.txt")" "1/1" "the thresholds file removed: exit 1"
git -C "$C" checkout -q -- checker/thresholds.json
printf '# an extra file\n' > "$C/checker/extra.py"
rc=$(gate "$C")
expect "$rc/$(count '^GATE FAIL: checker/extra.py in the working copy is not guarded by the baseline' "$D/gate.txt")" "1/1" "a Python file added to checker/: exit 1"
rm -f -- "${C:?}/checker/extra.py"
printf '\n' >> "$C/checker/rules.py"
g -C "$C" commit -q -a -m "acceptance: rules.py changed in HEAD" && git -C "$C" checkout -q HEAD~1 -- checker/rules.py
rc=$(gate "$C")
expect "$rc/$(count '^GATE FAIL: guarded file checker/rules.py changed or is gone in HEAD.s snapshot' "$D/gate.txt")/$(count 'in the working copy (baseline' "$D/gate.txt")" "1/1/0" \
       "checker/rules.py changed in a commit, the working copy put back: exit 1, found in HEAD's snapshot (and not in the working copy)"
g -C "$C" commit -q -a -m "acceptance: rules.py back"
rc=$(gate "$C")
expect "$rc/$(git -C "$C" status --porcelain | wc -l)" "0/0" "control again: the clone's files are as cloned and the gate gives exit 0"

echo "Codex's gate attacks (B-T04a-03, B-T04a-04), in the clone:"
mkdir "$D/bin"
printf '#!/bin/sh\nprintf "%%s\\n" "# changed during the gate run" >> "$ATTACK_TREE/checker/rules.py"\nexec %s "$@"\n' "$(command -v gcc)" > "$D/bin/gcc"
chmod +x "$D/bin/gcc"
for target in "$C" .; do
  where=$([ "$target" = . ] && echo "HEAD's snapshot" || echo "the working copy")
  ATTACK_TREE="$target" PATH="$D/bin:$PATH" python3 -I "$D/gate/baseline_gate.py" --repo "$C" --baseline-commit "$BASE_COMMIT" > "$D/gate.txt" 2>&1; rc=$?
  grep '^GATE' "$D/gate.txt" | shown | sed 's/^/  /'
  expect "$rc/$(count "^GATE FAIL: while the checker ran: guarded file checker/rules.py changed or is gone in $where" "$D/gate.txt")" "1/1" \
         "a gcc on PATH that changes checker/rules.py while the gate runs, in $where: exit 1"
  git -C "$C" checkout -q -- checker/rules.py
done
python3 -I -c '
import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8"))
b["rows_judged"].remove("C3")
b["rows"] = [r for r in b["rows"] if r["row"] != "C3"]
json.dump(b, open(sys.argv[1], "w", encoding="utf-8"))
' "$C/$BASE"
rc=$(gate "$C"); grep '^GATE' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: tests/baseline/verdicts.json in the working copy is not the baseline commit.s' "$D/gate.txt")" "1/1" \
       "C3 removed from both lists of the working copy's baseline (Codex's B-T04a-04): exit 1"
git -C "$C" checkout -q -- "$BASE"

echo "edited baselines, each committed in the clone and named (tests/baseline/ of this tree is not touched):"
edit_base() {   # edit_base PYTHON-STATEMENTS: commits the clone's baseline changed by the statements (b = the object)
  git -C "$C" checkout -q "$BASE_COMMIT" -- "$BASE"
  python3 -I -c '
import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8"))
def row(label, rule):
    return next(r for r in b["rows"] if r["row"] == label and r["rule"] == rule)
exec(sys.argv[2])
json.dump(b, open(sys.argv[1], "w", encoding="utf-8"))
' "$C/$BASE" "$1"
  g -C "$C" commit -q -m "acceptance: an edited baseline" -- "$BASE"
  git -C "$C" rev-parse HEAD
}
B1=$(edit_base 'assert row("C2", "K1")["verdict"] == "PASS"; row("C2", "K1")["verdict"] = "FAIL"')
rc=$(gate "$C" "$B1"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: row C2 reference x f1.scn (none) K1: FAIL -> PASS (toward PASS)' "$D/gate.txt")" "1/1" \
       "a baseline that says FAIL where the checker says PASS (FAIL -> PASS): exit 1"
B2=$(edit_base 'assert row("C2", "K2")["verdict"] == "PASS"; row("C2", "K2")["verdict"] = "INCONCLUSIVE"')
rc=$(gate "$C" "$B2"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: row C2 reference x f1.scn (none) K2: INCONCLUSIVE -> PASS (toward PASS)' "$D/gate.txt")" "1/1" \
       "a baseline that says INCONCLUSIVE where the checker says PASS (INCONCLUSIVE -> PASS): exit 1"
B3=$(edit_base 'assert row("C3", "K1")["verdict"] == "FAIL"; row("C3", "K1")["verdict"] = "PASS"')
rc=$(gate "$C" "$B3"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE DIFF: row C3 buggy-fast x f1.scn (none) K1: PASS -> FAIL (away from PASS)' "$D/gate.txt")" "3/1" \
       "a baseline that says PASS where the checker says FAIL (away from PASS): exit 3, not 0"
B4=$(edit_base '[r.update(controller="reference2") for r in b["rows"] if r["row"] == "C8"]')
rc=$(gate "$C" "$B4"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: row C8 reference2 x f5.scn (none) K. is gone or renamed' "$D/gate.txt")" "1/4" \
       "a baseline whose rows the checker no longer gives (C8 renamed): exit 1, its 4 rows gone or renamed"
B5=$(edit_base 'assert row("C1", "K1")["applies"] is False; row("C1", "K1").update(applies=True, verdict="PASS")')
rc=$(gate "$C" "$B5"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: row C1 reference x f0.scn (none) K1: applies was True, now False' "$D/gate.txt")" "1/1" \
       "a baseline whose row applies where the checker says it does not: exit 1"
B6=$(edit_base 'b["rows"] = [r for r in b["rows"] if (r["row"], r["rule"]) != ("C3", "K2")]')
rc=$(gate "$C" "$B6"); grep '^GATE\|^baseline gate: [FDP]' "$D/gate.txt" | shown | sed 's/^/  /'
expect "$rc/$(count '^GATE FAIL: the baseline has 0 rows for C3 K2' "$D/gate.txt")/$(count 'run in a snapshot' "$D/gate.txt")" "1/1/0" \
       "a baseline without C3 K2 (its grid not whole, R63): exit 1, before HEAD is copied"
echo "FAIL -> INCONCLUSIVE cannot be shown on the recorded run without changing a guarded file (which fails first);"
echo "it is shown by the gate test test_fail_to_inconclusive_is_toward_pass (above) and by the mutant gm1."
expect "$(git status --porcelain -- tests/baseline | wc -l)" 0 "tests/baseline/ of this tree is still as committed"

echo; echo "## A6: the rules and the thresholds, approved before first use"
expect "$(sha checker/thresholds.json)" "$THRESHOLDS_SHA" "checker/thresholds.json has the SHA-256 approved in R59"
expect "$(git show 3d720a0:checker/thresholds.json | sha256sum | cut -d' ' -f1)" "$THRESHOLDS_SHA" "and so does it at 3d720a0"
expect "$(git log --format=%h 3d720a0..HEAD -- checker/thresholds.json | wc -l)" 0 "no commit after 3d720a0 touched checker/thresholds.json"
expect "$(git show 3d720a0:docs/checker-rules.md | sha256sum | cut -d' ' -f1)" "$RULES_SHA_3D720A0" "docs/checker-rules.md at 3d720a0 has the SHA-256 approved in R59"
expect "$(git show e854b85:docs/checker-rules.md | sha256sum | cut -d' ' -f1)" "$RULES_SHA_R60" "at e854b85 it has the SHA-256 accepted in R61 (R60)"
expect "$(sha docs/checker-rules.md)" "$RULES_SHA" "now it has the SHA-256 accepted in R64 (R63)"
expect "$(git log --format=%h 3d720a0..HEAD -- docs/checker-rules.md | tr '\n' ' ')" "55e52ba e854b85 " "the only commits after 3d720a0 that touched it are e854b85 (R60) and 55e52ba (R63)"
git diff --word-diff=porcelain 3d720a0 HEAD -- docs/checker-rules.md | grep '^[+-]' | grep -v '^+++ \|^--- ' > "$D/doc-diff.txt"
cat > "$D/doc-diff-want.txt" <<'EOF'
-Neither is
+The thresholds file has not
+since. This
+document has:
-a result.
+the calibration it was corrected in text only, on the lead's rulings R60 and R63, each recorded
+in that file with the document's new hash. No threshold changed with them.
+- If the lidar reported the person but no tick is judged (from tick `r` on, the person is behind the robot's rear at
+  every tick), no tick shows the rule holding: INCONCLUSIVE, never PASS.
+- the SCENARIO line has the keys `docs/trace-format.md` documents (T-03a form), in that order, each once; and no
+  FAULT or SUMMARY line of the section and no RUN or SPAWN line of `runner.<label>` repeats a key (a repeated key
+  would otherwise be read as its last copy);
+K2 with no tick to judge;
-"never";
+"never".
+   A tick k whose tick k-1 has the TRACE contact flag set is not counted: the stop the plant itself makes after a
+   contact is not braking;
EOF
shown < "$D/doc-diff.txt"
expect "$([ -s "$D/doc-diff.txt" ] && cmp -s "$D/doc-diff.txt" "$D/doc-diff-want.txt" && echo yes)" yes \
       "since 3d720a0 the document changed in exactly the 17 word-diff lines of R60 (r60.md) and R63 (thresholds-approval.md)"
has() { grep -q -- "$1" "$2" && echo yes || echo no; }
expect "$(has "$THRESHOLDS_SHA" $E/thresholds-approval.md)/$(has "$RULES_SHA_3D720A0" $E/thresholds-approval.md)/$(has "$RULES_SHA_R60" $E/thresholds-approval.md)/$(has "$RULES_SHA" $E/thresholds-approval.md)" "yes/yes/yes/yes" \
       "thresholds-approval.md records the four hashes (R59: both files; R60 and R63: the document's new ones)"
expect "$(git show --name-only --format= 3d720a0 | tr '\n' ' ')" "checker/thresholds.json docs/checker-rules.md docs/evidence/T-04a/plan.md tests/host/test_checker_thresholds.py " \
       "3d720a0 holds the two files, their test and the plan; no checker code"
FIRST_CODE=$(git log --reverse --format=%h --diff-filter=A -- 'checker/*.py' host/baseline_gate.py | head -1)
FIRST_CAL=$(git log --reverse --format=%h --diff-filter=A -- $E/calibration | head -1)
expect "$FIRST_CODE/$FIRST_CAL" "3a81444/80fb2e9" "the first commit with checker code is 3a81444; the first with calibration reports is 80fb2e9"
order=""
for pair in "3d720a0 68fc005" "68fc005 3a81444" "3a81444 80fb2e9" "80fb2e9 e854b85" "e854b85 eb9ece6" "eb9ece6 55e52ba" "55e52ba $BASE_COMMIT"; do
  set -- $pair
  if [ "$1" != "$2" ] && git merge-base --is-ancestor "$1" "$2"; then order="$order<"; else order="$order?"; fi
done
expect "$order" "<<<<<<<" "commit order: 3d720a0 (rules, thresholds) < 68fc005 (approval) < 3a81444 (first code) < 80fb2e9 (calibration) < e854b85 (R60) < eb9ece6 (the owner's first baseline) < 55e52ba (R63) < ${BASE_COMMIT:0:7} (the owner's baseline, R64)"
expect "$(grep -L "$THRESHOLDS_SHA" "$D"/cal/* | sed 's#.*/##' | tr '\n' ' ')" "matrix.md " \
       "the reports written now print the thresholds file's SHA-256: all but matrix.md (the summary table; matrix.json has it)"

echo; echo "## A7: the report"
expect "$([ -s $E/report.md ] && grep -c '^## T-04a report' $E/report.md)" 1 "$E/report.md is there, with the template's heading"

echo; echo "## Wording"
expect "$(grep -rniE '\b(proven|verified|safe|secure|guaranteed|certified|real-time)\b' checker docs/checker-rules.md host/baseline_gate.py "$D/cal" | wc -l)" 0 \
       "none of the words CLAUDE.md rules out in the checker, the gate, the rules document or the reports written now"

echo; echo "## Determinism (a second run, and a run from a second path: a clone of HEAD)"
# determinism.sh (commit 80fb2e9) compares with the committed calibration byte for byte, which R63's hash change
# ends by design (A1 above shows the rest); here the runs of now are compared with each other.
python3 -I checker/check.py matrix "$RUN" --rows "$ROWS" --out "$D/cal2" > /dev/null 2>&1; rc=$?
diff -r "$D/cal" "$D/cal2" > /dev/null && same=yes || same=no
expect "$rc/$same/$(nonempty_files "$D/cal2")" "0/yes/18" "a second run, same tree: exit 0, its 18 files byte-identical to the first run's"
git clone -q . "$D/clone2"
python3 -I "$D/clone2/checker/check.py" matrix "$D/clone2/$RUN" --rows "$ROWS" --out "$D/cal3" > /dev/null 2>&1; rc=$?
diff -r "$D/cal" "$D/cal3" > /dev/null && same=yes || same=no
expect "$rc/$same/$(nonempty_files "$D/cal3")" "0/yes/18" "a run from a second path (a clone of HEAD, its own checker): exit 0, its 18 files byte-identical"

echo; echo "## make host-test"
make host-test > "$D/host-test.txt" 2>&1; rc=$?
tail -1 "$D/host-test.txt" | shown
expect "$rc/$(tail -1 "$D/host-test.txt")" "0/host-test: PASS (701 tests, 0 skipped)" "make host-test: exit 0, 701 tests, 0 skipped"
expect "$(grep -c '^test.* (test_checker_.*) \.\.\. ok$' "$D/host-test.txt")" 236 "236 of them are the checker's tests (test_checker_*), each ok"

echo
if [ "$bad" = 0 ]; then echo "T-04a acceptance checks: ALL PASS"; else echo "T-04a acceptance checks: FAIL"; fi
exit "$bad"

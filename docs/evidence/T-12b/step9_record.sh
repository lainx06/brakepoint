#!/bin/bash
# step9_record.sh: T-12b plan step 9, the report and the command (NEXT 119 item 2; plan sections 2.7 and 8 step 9;
# D2.1 (a), D4.8 (a), D5.3 (a) ruled by R255; R394 item 5 (Q-K6b (a)); R392 item 3 with R180 (Q-V2 (a)); R231;
# R399 item 1): checker8/check.py runs D2.1's steps 1-8 (the row gate with the allowance schedule's check, the doubts
# before the timing gate, the witness beside the final verdicts, the run scope) and exits 3 on an integrity refusal;
# checker8/report.py prints K6, K8, the run scope as checker-v7 words it, the doubts and stated limits, the timing
# line, the witness's line, K5's description and the contract line; checker8/evidence_in.py reads the integrity
# forms, the controller list (checker8/controllers.json, new) and Requirement 4.A's values; checker8/gates.py's K8
# span (R399 item 1); checker8/rules.py's RULES with K6 and K8; the rules document.
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step9_record.sh
# Red: a clone of HEAD with the step's test files copied in and staged (tests/host/test_t12b_pipeline.py, new, and
# the three it changes). Green: the working tree: the four test files, then every test file of T-12 and T-12b. Probes:
# docs/evidence/T-12b/step9_probes.py (the run gate on four one-byte changes of a committed run's copy). Controllers:
# docs/evidence/T-12b/step9_controllers.py. Mutants: a clone of HEAD with the step's files copied in and staged;
# docs/evidence/T-12b/step9_mutants.py seeds each change there and runs the new test file. Calibration:
# calibration_list.py remade into the scratch folder, its rows compared with the tree's list; cal_inputs.py (R398 item
# 2). No A4 at this step: plan step 11 makes docs/evidence/T-12b/v8b-list.txt before v8's new parts run on a committed
# run (step9.md). Writes docs/evidence/T-12b/step9/{red,green,probes,controllers,mutants,calibration}.txt; every child
# runs under env -i with PATH and TMPDIR only (TMPDIR is build/t12b/step9-rec/tmp; the broad test run also HOME). The
# repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step9_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step9
SCR=build/t12b/step9-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/cal" "${SCR:?}/probes"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_pipeline.py
TESTS=("$TEST" tests/host/test_t12_rules.py tests/host/test_t12_independence.py tests/host/test_t12b_timing.py)
NEW=(checker8/controllers.json docs/evidence/T-12b/step9_controllers.py docs/evidence/T-12b/step9_probes.py)
CODE=(checker8/check.py checker8/doubts.py checker8/evidence_in.py checker8/gates.py checker8/report.py
      checker8/rules.py)
STEP=("${NEW[@]}" "${CODE[@]}" docs/checker-rules-v8.md "${TESTS[@]}")
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step9_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}" docs/evidence/T-12b/step9_mutants.py docs/evidence/T-12b/step9_record.sh; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step9_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step9_record: $f differs from its staged copy" >&2; exit 1; }
done
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover -t tests/host
    -s tests/host -v -p)
keep() { grep -E '\.\.\. |^Ran |^OK|^FAILED|^(FAIL|ERROR): |^AssertionError|Error: T12|^[A-Za-z]+Error: '; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")" && cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}

clone_with "$SCR/red" "${TESTS[@]}" || { echo "step9_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 9 (the report and the command) red: a clone of HEAD $HEAD_SHA with the step's test files copied"
  echo "# in and staged"
  (cd "$SCR/red" && hashes "${TESTS[@]}")
  (cd "$SCR/red" && for f in "${NEW[@]}"; do [ -e "$f" ] && echo "# $f exists" || echo "# $f does not exist"; done)
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
{
  echo "# T-12b step 9 (the report and the command) green: the working tree at HEAD $HEAD_SHA with the change"
  hashes "${STEP[@]}"
  for f in "${TESTS[@]}"; do
    echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
    echo "#   -t tests/host -s tests/host -v -p ${f#tests/host/}"
    "${UT[@]}" "${f#tests/host/}" 2>&1 | keep
  done
  echo "# every test file of T-12 and T-12b (tests/host/test_t12*.py, this step's among them), found by discovery from"
  echo "# tests/host so that their helpers import as in the suite (HOME set as the suite sets it):"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest discover"
  echo "#   -s tests/host -p 'test_t12*.py'"
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest discover \
    -s tests/host -p 'test_t12*.py' 2>&1 | grep -E '^Ran |^OK|^FAILED|^(FAIL|ERROR): '
} > "$OUT/green.txt"
{
  echo "# T-12b step 9 probes: the run gate on one changed byte in copies of a committed run (Q-V2 (a); information)"
  hashes docs/evidence/T-12b/step9_probes.py host/a6_forms8.py checker8/evidence_in.py
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12b/step9_probes.py <repo>/$SCR/probes"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12b/step9_probes.py "$PWD/$SCR/probes" 2>&1
  echo "exit=$?"
} > "$OUT/probes.txt"
{
  echo "# T-12b step 9: checker8/controllers.json against the controller names of every committed RUN line"
  hashes docs/evidence/T-12b/step9_controllers.py checker8/controllers.json
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step9_controllers.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step9_controllers.py 2>&1
  echo "exit=$?"
} > "$OUT/controllers.txt"

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step9_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 9 (the report and the command) mutants: a clone of HEAD $HEAD_SHA with the step's files copied"
  echo "# in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step9_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step9_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step9_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12b step 9 calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
  hashes docs/evidence/T-12b/calibration_list.py docs/evidence/T-12b/calibration.txt
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/cal/calibration.txt"
  mkdir -p "$SCR/cal"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py "$SCR/cal/calibration.txt" 2>&1 |
    tail -3
  echo "exit=${PIPESTATUS[0]}"
  C="$SCR/cal/calibration.txt"
  [ -s "$C" ] && [ -s docs/evidence/T-12b/calibration.txt ] || echo "CAL_ROWS_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$C" | cut -c1-64), $(wc -c < "$C") bytes"
  if cmp -s <(grep -v '^#' "$C") <(grep -v '^#' docs/evidence/T-12b/calibration.txt); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$C") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# R398 item 2: the list's input hashes (the header's, an addendum's in their place) against HEAD; a MOVED line"
  echo "# names an input a commit since the list changed; an INDEX line one this step stages with another blob"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py 2>&1 | grep -v '^SAME '
  echo "exit=${PIPESTATUS[0]}"
} > "$OUT/calibration.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    if repo in t:
        with open(f, "w", encoding="utf-8") as h:
            h.write(t.replace(repo, "<repo>"))
' "$OUT"/red.txt "$OUT"/green.txt "$OUT"/probes.txt "$OUT"/controllers.txt "$OUT"/mutants.txt \
  "$OUT"/calibration.txt
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
grep -E '^(PROBE|  INTEGRITY|exit=)' "$OUT/probes.txt"
grep -E '^(CONTROLLERS|exit=)' "$OUT/controllers.txt"
tail -2 "$OUT/mutants.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"

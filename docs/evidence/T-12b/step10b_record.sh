#!/bin/bash
# step10b_record.sh: T-12b plan step 10b, R400 item 1 (NEXT 120 item 2; plan sections 2 and 8 step 10; docs/spec-v1.md
# Requirement 5.A): rule 9's second replay, under a perfect 10 ms clock, compares exactly the determinism claim's lines
# (host/a6_forms8.py's claim(): every TRACE field but wall_ns, every CONTACT and FAULT line, the WRITER, ACCEPT and LOG
# lines), on every form; the first replay, under the run's recorded wall times, is unchanged. The rules document's run
# gate section says so; tests/host/test_t12_rule9.py's pinned perfect-clock line moves to the claim's words (R400 item
# 1; step10b.md says why).
# Run from the repository root with the change in the working tree and its files staged (tests list files with git):
# timeout 7200 bash --norc docs/evidence/T-12b/step10b_record.sh
# Red: a clone of HEAD with the step's two test files copied in and staged. Pre-scan: in that clone (HEAD's
# host/a6_forms8.py), docs/evidence/T-12b/step10b_prescan.py copied in: every section rule 9 replays, with a6's plant()
# and with the claim's comparison (R400 item 1: a difference is a stop). Green: the working tree: the two test files,
# then every test file of T-12 and T-12b. Gate: HEAD's host/a6_forms8.py (in the red clone) and the tree's, each on
# every committed runs folder, their output compared. Mutants: a clone of HEAD with the step's files copied in and
# staged; docs/evidence/T-12b/step10b_mutants.py seeds each change there and runs the new test file. Calibration:
# calibration_list.py remade into the scratch folder, its rows compared with the tree's list; cal_inputs.py (R398 item
# 2). No A4 at this step (plan step 11 makes v8b-list.txt first; step9.md). Writes
# docs/evidence/T-12b/step10b/{red,prescan,green,gate,mutants,calibration}.txt; every child runs under env -i with PATH
# and TMPDIR (TMPDIR under build/t12b/step10b-rec/; the broad test run, the pre-scan and the gate also HOME). The
# repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step10b_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step10b
SCR=build/t12b/step10b-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD" "$TMPD/gate"
rm -rf -- "${SCR:?}/red" "${SCR:?}/mut" "${SCR:?}/cal" "${SCR:?}/gate"
HEAD_SHA=$(git rev-parse HEAD)
TEST=tests/host/test_t12b_claim.py
TESTS=("$TEST" tests/host/test_t12_rule9.py)
PRESCAN=docs/evidence/T-12b/step10b_prescan.py
CODE=(host/a6_forms8.py)
STEP=("${CODE[@]}" docs/checker-rules-v8.md "${TESTS[@]}")
git cat-file -e "HEAD:$TEST" 2>/dev/null &&
  { echo "step10b_record: $TEST is committed already: the red would not be this step's" >&2; exit 1; }
for f in "${STEP[@]}" docs/evidence/T-12b/step10b_mutants.py docs/evidence/T-12b/step10b_record.sh "$PRESCAN"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step10b_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step10b_record: $f differs from its staged copy" >&2; exit 1; }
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

clone_with "$SCR/red" "${TESTS[@]}" || { echo "step10b_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b step 10b (R400 item 1) red: a clone of HEAD $HEAD_SHA with the step's test file copied in and staged"
  (cd "$SCR/red" && hashes "${TESTS[@]}" "${CODE[@]}")
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin gcc --version | head -1)"
  for f in "${TESTS[@]}"; do
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W ignore::ResourceWarning -m unittest"
    echo "#   discover -t tests/host -s tests/host -v -p ${f#tests/host/})"
    (cd "$SCR/red" && "${UT[@]}" "${f#tests/host/}" 2>&1 | keep)
  done
} > "$OUT/red.txt"
mkdir -p "$SCR/red/$(dirname "$PRESCAN")" "$TMPD/prescan" && cp -- "$PRESCAN" "$SCR/red/$PRESCAN"
{
  echo "# T-12b step 10b (R400 item 1) pre-scan: in the red clone (HEAD $HEAD_SHA, its host/a6_forms8.py), the script"
  echo "# copied in; R400 item 1: a section whose claim lines differ under the perfect clock is a stop"
  (cd "$SCR/red" && hashes "$PRESCAN" host/a6_forms8.py host/a6_check.py)
  echo "# the script's claim (CLAIM and claim()'s return line) against the tree's host/a6_forms8.py:"
  if cmp -s <(grep -E '^CLAIM = |^    return \[\(" "\.join' "$PRESCAN") \
            <(grep -E '^CLAIM = |^    return \[\(" "\.join' host/a6_forms8.py) &&
     [ "$(grep -c -E '^CLAIM = |^    return \[\(" "\.join' "$PRESCAN")" = 2 ]; then
    echo "CLAIM_SAME=YES"; else echo "CLAIM_SAME=NO"; fi
  echo "# (cd <clone> && env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -I -B $PRESCAN)"
  (cd "$SCR/red" && env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD/prescan" timeout 3000 python3 -I -B \
    "$PRESCAN" 2>&1)
  echo "exit=$?"
} > "$OUT/prescan.txt"
{
  echo "# T-12b step 10b (R400 item 1) green: the working tree at HEAD $HEAD_SHA with the change"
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
mkdir -p "$SCR/gate"
{
  echo "# T-12b step 10b: the run gate before and after the change on every committed runs folder (git's tree at HEAD"
  echo "# $HEAD_SHA): HEAD's host/a6_forms8.py (the red clone's) and the tree's, each run as"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ TMPDIR=<tmp> python3 -I -B <gate> <repo>/<folder>"
  (cd "$SCR/red" && hashes host/a6_forms8.py)
  hashes host/a6_forms8.py
  n=0; same=0
  for d in $(git ls-tree -r -d --name-only HEAD docs/evidence | grep -E '/runs$'); do
    n=$((n + 1)); k=$(echo "$d" | tr '/' '_')
    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD/gate" timeout 1800 python3 -I -B "$SCR/red/host/a6_forms8.py" \
      "$PWD/$d" > "$SCR/gate/$k.head" 2>&1; rh=$?
    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD/gate" timeout 1800 python3 -I -B host/a6_forms8.py \
      "$PWD/$d" > "$SCR/gate/$k.tree" 2>&1; rt=$?
    if [ -s "$SCR/gate/$k.head" ] && [ "$rh" = "$rt" ] && cmp -s "$SCR/gate/$k.head" "$SCR/gate/$k.tree"; then
      same=$((same + 1)); r=SAME; else r=DIFFERS; fi
    echo "GATE $d exit_head=$rh exit_tree=$rt lines=$(wc -l < "$SCR/gate/$k.tree") $r: $(tail -1 "$SCR/gate/$k.tree")"
  done
  [ "$same" = "$n" ] && echo "GATE_SAME=YES ($n folders)" || echo "GATE_SAME=NO ($same of $n folders)"
} > "$OUT/gate.txt"

clone_with "$SCR/mut" "${STEP[@]}" || { echo "step10b_record: the mutants' clone failed" >&2; exit 1; }
{
  echo "# T-12b step 10b (R400 item 1) mutants: a clone of HEAD $HEAD_SHA with the step's files copied in and staged"
  (cd "$SCR/mut" && hashes "${STEP[@]}")
  hashes docs/evidence/T-12b/step10b_mutants.py
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step10b_mutants.py <clone> <tmp>"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/step10b_mutants.py "$SCR/mut" "$TMPD" 2>&1
  echo "exit=$?"
} > "$OUT/mutants.txt"
{
  echo "# T-12b step 10b calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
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
' "$OUT"/red.txt "$OUT"/prescan.txt "$OUT"/green.txt "$OUT"/gate.txt "$OUT"/mutants.txt "$OUT"/calibration.txt
for f in red green; do echo "== $f: $(grep -E '^(Ran|OK|FAILED)' "$OUT/$f.txt" | tr '\n' ' ')"; done
grep -E '^CLAIM_SAME|^CONTROL|^PRESCAN10B|^exit=' "$OUT/prescan.txt"
grep -E '^GATE_SAME|DIFFERS' "$OUT/gate.txt"
tail -2 "$OUT/mutants.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"

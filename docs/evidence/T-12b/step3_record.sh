#!/bin/bash
# step3_record.sh: throwaway (T-12b step 3, NEXT 115 item 3; R392 items 1 and 3; R394 item 15 = Q-S1 (a); plan
# sections 4 and 8 step 3): the rules document's T-12b sections (A2) and the calibration list.
#   timeout 1200 bash --norc docs/evidence/T-12b/step3_record.sh
# In order, each child under env -i with PATH (and TMPDIR = build/t12b/step3-rec/tmp for the test runs) only:
#   a2-red      T-12b's A2 on HEAD's docs/checker-rules-v8.md (written to build/t12b/step3-rec/doc-before.md): FAIL;
#   a2-green    T-12b's A2 on the working tree's document: PASS; T-12's A2 (docs/evidence/T-12/a2_rules.py, unchanged)
#               on it too: PASS (T-12's sections kept);
#   a2-planted  T-12b's A2 --red: every planted copy caught;
#   tests       tests/host/test_t12b_rules_doc.py red in a clone of HEAD with this step's a2_rules.py and test copied in
#               and staged (HEAD's document), green in the working tree, beside T-12's two rules-document test files;
#   calibration calibration_list.py writes docs/evidence/T-12b/calibration.txt; its output and the list's sha256.
# Writes docs/evidence/T-12b/calibration.txt and docs/evidence/T-12b/step3/{a2-red,a2-green,a2-planted,tests-red,
# tests-green,calibration-run}.txt; the repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step3_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step3
SCR=build/t12b/step3-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red"
BASE=$(git rev-parse HEAD)
git cat-file blob "$BASE:docs/checker-rules-v8.md" > "$SCR/doc-before.md"
[ -s "$SCR/doc-before.md" ] || { echo "step3_record: HEAD's document is empty" >&2; exit 1; }
cmp -s "$SCR/doc-before.md" docs/checker-rules-v8.md &&
  { echo "step3_record: the working tree's document is HEAD's: nothing to record" >&2; exit 1; }
PY=(env -i PATH=/usr/bin:/bin python3 -I -B)
A2=docs/evidence/T-12b/a2_rules.py
A2_T12=docs/evidence/T-12/a2_rules.py
CAL=docs/evidence/T-12b/calibration_list.py
TEST=tests/host/test_t12b_rules_doc.py
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
    -t tests/host -s tests/host -v -p)
head_lines() {
  echo "# base HEAD $BASE"
  echo "#   $(sha256sum "$SCR/doc-before.md" | cut -c1-64)  docs/checker-rules-v8.md at HEAD"
  for f in docs/checker-rules-v8.md docs/spec-v1.md docs/evidence/T-12b/step3_record.sh "$A2" "$A2_T12" "$CAL" \
           "$TEST"; do
    echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
  done
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"
}
{
  echo "# T-12b step 3 red: T-12b's A2 on HEAD's rules document"
  head_lines
  echo "# ${PY[*]} $A2 --doc $SCR/doc-before.md"
  "${PY[@]}" "$A2" --doc "$SCR/doc-before.md" 2>&1
  echo "exit=$?"
} > "$OUT/a2-red.txt"
{
  echo "# T-12b step 3 green: T-12b's A2, then T-12's, on the working tree's rules document"
  head_lines
  echo "# ${PY[*]} $A2"
  "${PY[@]}" "$A2" 2>&1
  echo "exit=$?"
  echo "# ${PY[*]} $A2_T12"
  "${PY[@]}" "$A2_T12" 2>&1
  echo "exit=$?"
} > "$OUT/a2-green.txt"
{
  echo "# T-12b step 3: T-12b's A2 on planted copies of the working tree's document (each expected caught)"
  head_lines
  echo "# ${PY[*]} $A2 --red"
  "${PY[@]}" "$A2" --red 2>&1
  echo "exit=$?"
} > "$OUT/a2-planted.txt"
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/red" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/red" checkout -q --detach "$BASE" ||
  { echo "step3_record: the red clone failed" >&2; exit 1; }
mkdir -p "$SCR/red/docs/evidence/T-12b"
cp -- "$A2" "$SCR/red/$A2"
cp -- "$TEST" "$SCR/red/$TEST"
env -i PATH=/usr/bin:/bin git -C "$SCR/red" add -- "$A2" "$TEST" ||
  { echo "step3_record: git add in the red clone failed" >&2; exit 1; }
cmp -s "$SCR/red/docs/checker-rules-v8.md" "$SCR/doc-before.md" ||
  { echo "step3_record: the red clone's document is not HEAD's" >&2; exit 1; }
{
  echo "# T-12b step 3 red: a clone of HEAD $BASE (its own rules document) with this step's A2 and test copied in"
  echo "# and staged"
  head_lines
  echo "# (cd $SCR/red && ${UT[*]} test_t12b_rules_doc.py)"
  (cd "$SCR/red" && "${UT[@]}" test_t12b_rules_doc.py 2>&1)
  echo "exit=$?"
} > "$OUT/tests-red.txt"
{
  echo "# T-12b step 3 green: the working tree at HEAD $BASE with this step's document, A2 and test"
  head_lines
  for p in test_t12b_rules_doc.py test_t12_rules_doc.py test_t12_rules.py; do
    echo "# ${UT[*]} $p"
    "${UT[@]}" "$p" 2>&1
    echo "exit=$?"
  done
} > "$OUT/tests-green.txt"
{
  echo "# T-12b step 3: the calibration list (R392 item 3), written before any rule of T-12b runs on its rows"
  head_lines
  echo "# ${PY[*]} $CAL docs/evidence/T-12b/calibration.txt"
  "${PY[@]}" "$CAL" docs/evidence/T-12b/calibration.txt 2>&1
  echo "exit=$?"
  echo "# $(sha256sum docs/evidence/T-12b/calibration.txt | cut -c1-64)  docs/evidence/T-12b/calibration.txt" \
       "($(wc -l < docs/evidence/T-12b/calibration.txt) lines, $(wc -c < docs/evidence/T-12b/calibration.txt) bytes)"
} > "$OUT/calibration-run.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/a2-red.txt" "$OUT/a2-green.txt" "$OUT/a2-planted.txt" "$OUT/tests-red.txt" "$OUT/tests-green.txt" \
  "$OUT/calibration-run.txt"
for f in a2-red a2-green a2-planted tests-red tests-green calibration-run; do
  echo "== $OUT/$f.txt"
  grep -E '^(A2|A2_RED|exit=|Ran |OK|FAILED|CAL=|# [0-9a-f]{64}  docs/evidence/T-12b/calibration)' "$OUT/$f.txt"
done

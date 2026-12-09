#!/bin/bash
# step2_record.sh: throwaway (T-12b step 2, NEXT 115 item 3; R392 item 2; plan sections 2.8 and 8 step 2): the spec
# amendment "Amendments from T-11b and T-12, 2026-12-09", red, made, green, and the planted copies.
#   timeout 600 bash --norc docs/evidence/T-12b/step2_record.sh
# Base: HEAD (its docs/spec-v1.md must be the working tree's, byte for byte). In order, each under env -i with PATH only:
#   red      step2_amend_check.py --base HEAD on the spec as it stands (no section): FAIL expected;
#   amend    step2_amend.py --rev HEAD: appends the section, quoting the cards' blobs at HEAD;
#   green    step2_amend_check.py --base HEAD on the amended spec: PASS expected;
#   planted  step2_amend_check.py --base HEAD --red: five copies changed in memory, each caught;
#   spec     SP-01's spec check (docs/evidence/SP-01/spec_check.py, unchanged) on the amended spec and on HEAD's blob
#            (written to build/t12b/step2-rec/spec-before.md), --rev HEAD both: data, as T-07b's stop 2 recorded it.
# Writes docs/spec-v1.md (the append) and docs/evidence/T-12b/step2/{red,amend,green,planted,spec-check}.txt; the
# repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step2_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step2
SCR=build/t12b/step2-rec
mkdir -p "$OUT" "$SCR"
BASE=$(git rev-parse HEAD)
git cat-file blob "$BASE:docs/spec-v1.md" > "$SCR/spec-before.md"
cmp -s "$SCR/spec-before.md" docs/spec-v1.md ||
  { echo "step2_record: docs/spec-v1.md is not HEAD's blob: refused" >&2; exit 1; }
PY=(env -i PATH=/usr/bin:/bin python3 -I -B)
CHECK=docs/evidence/T-12b/step2_amend_check.py
AMEND=docs/evidence/T-12b/step2_amend.py
head_lines() {
  echo "# base HEAD $BASE; docs/spec-v1.md sha256 $(sha256sum docs/spec-v1.md | cut -c1-64)"
  for f in docs/evidence/T-12b/step2_record.sh "$AMEND" "$CHECK" docs/evidence/SP-01/spec_check.py; do
    echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
  done
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"
}
{
  echo "# T-12b step 2 red: the check on the spec before the section"
  head_lines
  echo "# ${PY[*]} $CHECK --base $BASE"
  "${PY[@]}" "$CHECK" --base "$BASE" 2>&1
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12b step 2: the section appended"
  head_lines
  echo "# ${PY[*]} $AMEND --rev $BASE"
  "${PY[@]}" "$AMEND" --rev "$BASE" 2>&1
  echo "exit=$?"
} > "$OUT/amend.txt"
{
  echo "# T-12b step 2 green: the check on the amended spec"
  head_lines
  echo "# ${PY[*]} $CHECK --base $BASE"
  "${PY[@]}" "$CHECK" --base "$BASE" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12b step 2: the check on five planted copies of the amended spec (each expected caught)"
  head_lines
  echo "# ${PY[*]} $CHECK --base $BASE --red"
  "${PY[@]}" "$CHECK" --base "$BASE" --red 2>&1
  echo "exit=$?"
} > "$OUT/planted.txt"
{
  echo "# T-12b step 2: SP-01's spec check, data (no verdict of this step rests on it)"
  head_lines
  echo "# (1) ${PY[*]} docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev $BASE"
  "${PY[@]}" docs/evidence/SP-01/spec_check.py docs/spec-v1.md --rev "$BASE" > "$SCR/after.txt" 2>&1
  echo "exit=$?"
  grep -E '^(CHECK|spec_check)' "$SCR/after.txt"
  echo "# (2) ${PY[*]} docs/evidence/SP-01/spec_check.py build/t12b/step2-rec/spec-before.md --rev $BASE"
  "${PY[@]}" docs/evidence/SP-01/spec_check.py "$SCR/spec-before.md" --rev "$BASE" > "$SCR/before.txt" 2>&1
  echo "exit=$?"
  grep -E '^(CHECK|spec_check)' "$SCR/before.txt"
  echo "# CHECK lines that differ (< before the section, > with it):"
  diff <(grep '^CHECK ' "$SCR/before.txt") <(grep '^CHECK ' "$SCR/after.txt") | grep '^[<>]'
  echo "# PATH failure lines with the section:"
  sed -n '/^CHECK PATH FAIL/,/^CHECK /p' "$SCR/after.txt" | grep '^  '
} > "$OUT/spec-check.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/amend.txt" "$OUT/green.txt" "$OUT/planted.txt" "$OUT/spec-check.txt"
for f in red amend green planted spec-check; do
  echo "== $OUT/$f.txt"
  grep -E '^(AMEND|amend_check|step2_amend|RED|red=|exit=|spec_check: FAIL|spec_check: PASS|[<>] )' "$OUT/$f.txt"
done

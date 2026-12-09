#!/bin/bash
# r397_record.sh: throwaway (T-12b, NEXT 117 item 2; R396 items 1, 2 and 4; R397 items 1-4): the one commit before
# plan step 4: the spec amendment's items 4 and 5, the rules document's K3, K8 and doubts sections, and the
# calibration list with R396's rows and T-07b's F8 rows.
#   timeout 1200 bash --norc docs/evidence/T-12b/r397_record.sh
# In order, each child under env -i with PATH (and TMPDIR = build/t12b/r397-rec/tmp for the test runs) only:
#   amend-red      r397_amend_check.py on HEAD's docs/spec-v1.md (refused unless the tree's file is HEAD's): FAIL;
#   amend          r397_amend.py appends items 4 and 5;
#   amend-green    r397_amend_check.py --red: PASS, and each of its five planted copies caught;
#   doc-red/green  the rules document's ruled sentences counted in HEAD's document and in the tree's: R396 items 1 and
#                  2, R397 items 1, 2 and 3 cited, and the "Not ruled" K8 bullet gone;
#   a2             T-12b's and T-12's A2 on the tree's document, with T-12b's --red, and the two rules-document tests;
#   calibration    calibration_list.py writes docs/evidence/T-12b/calibration.txt; its output, its sha256 and HEAD's,
#                  and the rows whose line changed (id, rule, expected) against HEAD's list;
#   pairing        a copy of calibration_list.py under build/ with R397 item 2's pairing taken out: T-07b's F8 rows'
#                  K8 must then turn INCONCLUSIVE for the open motor doubt (the pairing is what closes it).
# Writes docs/spec-v1.md, docs/evidence/T-12b/calibration.txt and docs/evidence/T-12b/r397/*.txt; the repository's
# absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "r397_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/r397
SCR=build/t12b/r397-rec
TMPD="$PWD/$SCR/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
BASE=$(git rev-parse HEAD)
PY=(env -i PATH=/usr/bin:/bin python3 -I -B)
CHK=docs/evidence/T-12b/r397_amend_check.py
CAL=docs/evidence/T-12b/calibration_list.py
LIST=docs/evidence/T-12b/calibration.txt
git cat-file blob "$BASE:docs/spec-v1.md" > "$SCR/spec-before.md"
[ -s "$SCR/spec-before.md" ] && cmp -s "$SCR/spec-before.md" docs/spec-v1.md ||
  { echo "r397_record: docs/spec-v1.md is not HEAD's: refused" >&2; exit 1; }
git cat-file blob "$BASE:docs/checker-rules-v8.md" > "$SCR/doc-before.md"
[ -s "$SCR/doc-before.md" ] && ! cmp -s "$SCR/doc-before.md" docs/checker-rules-v8.md ||
  { echo "r397_record: the rules document is empty at HEAD or unchanged in the tree" >&2; exit 1; }

head_lines() { echo "# base HEAD $BASE"; echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"; }

{ head_lines; echo "# ${PY[*]} $CHK --base $BASE   (HEAD's spec, before the append)"
  "${PY[@]}" "$CHK" --base "$BASE"; echo "exit=$?"; } > "$OUT/amend-red.txt" 2>&1
{ head_lines; echo "# ${PY[*]} docs/evidence/T-12b/r397_amend.py --rev $BASE"
  "${PY[@]}" docs/evidence/T-12b/r397_amend.py --rev "$BASE"; echo "exit=$?"; } > "$OUT/amend.txt" 2>&1
{ head_lines; echo "# ${PY[*]} $CHK --base $BASE --red   (the tree's spec, after the append)"
  "${PY[@]}" "$CHK" --base "$BASE" --red; echo "exit=$?"; } > "$OUT/amend-green.txt" 2>&1

doc_counts() {
  local f=$1 s
  for s in "R396 item 1" "R396 item 2" "R396 items 1 and 2" "R397 item 1" "R397 item 2" "R397 item 3" \
           "Not ruled: K8"; do
    printf '%s\t%s\n' "$(grep -c -F -- "$s" "$f")" "$s"
  done
}
{ head_lines; echo "# lines of HEAD's docs/checker-rules-v8.md holding each text (grep -c -F); red: R397 cited 0"
  doc_counts "$SCR/doc-before.md"; } > "$OUT/doc-red.txt"
{ head_lines; echo "# lines of the tree's docs/checker-rules-v8.md holding each text (grep -c -F); green: each ruling"
  echo "# cited, 'Not ruled: K8' 0"
  doc_counts docs/checker-rules-v8.md; } > "$OUT/doc-green.txt"

{ head_lines
  echo "# ${PY[*]} docs/evidence/T-12b/a2_rules.py"; "${PY[@]}" docs/evidence/T-12b/a2_rules.py | tail -1
  echo "# ${PY[*]} docs/evidence/T-12b/a2_rules.py --red"; "${PY[@]}" docs/evidence/T-12b/a2_rules.py --red | tail -3
  echo "# ${PY[*]} docs/evidence/T-12/a2_rules.py"; "${PY[@]}" docs/evidence/T-12/a2_rules.py | tail -1
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<repo>/$SCR/tmp python3 -B -m unittest -v tests/host/test_t12b_rules_doc.py"
  echo "#   tests/host/test_t12_rules_doc.py   (-W ignore::ResourceWarning)"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest -v \
    tests/host/test_t12b_rules_doc.py tests/host/test_t12_rules_doc.py 2>&1 | grep -E '\.\.\. |^Ran |^OK|^FAILED'
} > "$SCR/a2.txt" 2>&1

git cat-file blob "$BASE:docs/evidence/T-12b/calibration.txt" > "$SCR/cal-before.txt"
{ head_lines; echo "# ${PY[*]} $CAL docs/evidence/T-12b/calibration.txt"
  "${PY[@]}" "$CAL" docs/evidence/T-12b/calibration.txt; echo "exit=$?"
  echo "# docs/evidence/T-12b/calibration.txt sha256 at HEAD $(sha256sum "$SCR/cal-before.txt" | cut -c1-64)"
  echo "# docs/evidence/T-12b/calibration.txt sha256 now     $(sha256sum "$LIST" | cut -c1-64)"
} > "$OUT/calibration-run.txt" 2>&1
{ head_lines; echo "# rows whose line changed against HEAD's list: < HEAD's, > the new list (id rule expected)"
  diff <(grep -v '^#' "$SCR/cal-before.txt") <(grep -v '^#' docs/evidence/T-12b/calibration.txt) |
    grep '^[<>]' | awk '{print $1, $2, $3, $4}'
  echo "changed_lines=$(diff <(grep -v '^#' "$SCR/cal-before.txt") <(grep -v '^#' docs/evidence/T-12b/calibration.txt) |
    grep -c '^[<>]')"
} > "$OUT/calibration-diff.txt"

"${PY[@]}" - "$CAL" "$SCR/calibration_list_m.py" > "$SCR/mutant-make.txt" 2>&1 <<'EOF'
import sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()
old = "            others = set()     # R397 item 2: from N on, the restarted controller counts as the controller"
if t.count(old) != 1:
    sys.exit("pairing mutant: the line is not there once")
open(dst, "w", encoding="utf-8").write(t.replace(old, "            pass   # MUTANT: R397 item 2's pairing taken out"))
print("pairing mutant written")
EOF
{ head_lines; echo "# $(cat "$SCR/mutant-make.txt")"
  echo "# ${PY[*]} $SCR/calibration_list_m.py $SCR/cal-mutant.txt   (R397 item 2's pairing taken out)"
  "${PY[@]}" "$SCR/calibration_list_m.py" "$SCR/cal-mutant.txt" | tail -1
  echo "# T-07b's K8 lines in the mutant's list: id rule expected, and whether the motor doubt is named"
  grep -E '^f8[abct] K8 ' "$SCR/cal-mutant.txt" | while read -r id rule exp rest; do
    case "$rest" in *"another client was given the motor"*) d=named;; *) d=not-named;; esac
    echo "$id $rule $exp motor-doubt=$d"
  done
} > "$OUT/pairing-mutant.txt" 2>&1

"${PY[@]}" - "$PWD" "$SCR/a2.txt" "$OUT/a2.txt" <<'EOF'
import sys
repo, src, dst = sys.argv[1:]
text = open(src, encoding="utf-8").read().replace(repo, "<repo>")
open(dst, "w", encoding="utf-8").write(text)
EOF
for f in amend-red amend amend-green doc-red doc-green a2 calibration-run calibration-diff pairing-mutant; do
  printf '%s: %s\n' "$f" "$(tail -1 "$OUT/$f.txt")"
done

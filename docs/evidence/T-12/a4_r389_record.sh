#!/bin/bash
# a4_r389_record.sh: throwaway (T-12 step 7, NEXT 111 item 2; R389 items 1 and 2): A4 again after the blocked() fix,
# with a4_compare.py's K7 rule for refused rows, green and red (both counts).
#   timeout 7200 bash --norc docs/evidence/T-12/a4_r389_record.sh
# checker-v7: a clone of this repository in build/t12/a4r/v7-clone checked out at the tag checker-v7 (its run gate reads
# git). Green: this repository's checker-v8-pre. Red (R389 item 2): a clone of HEAD in build/t12/a4r/plant-start with K4
# case 4's span starting one tick before R_t (checker8/rules.py, case 4: range(r_t, held_to) made range(r_t - 1,
# held_to)), on the records and the unrecorded folders. Writes docs/evidence/T-12/step7/a4-r389-{green,red}.txt; stop
# 7's records (a4-green.txt, a4-red-plan.txt, a4-info-start.txt) stay as they are. Every child under env -i with PATH
# and TMPDIR only (TMPDIR is build/t12/step7-tmp); the repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "a4_r389_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step7
A4=build/t12/a4r
TMPD="$PWD/build/t12/step7-tmp"
mkdir -p "$OUT" "$A4" "$TMPD"
rm -rf -- "${A4:?}/v7-clone" "${A4:?}/plant-start" "${A4:?}/green" "${A4:?}/red"
HEAD_SHA=$(git rev-parse HEAD)
clone() {   # clone <folder> <commit-ish>
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$1" || return 1
  env -i PATH=/usr/bin:/bin git -C "$1" checkout -q --detach "$2"
}
clone "$A4/v7-clone" checker-v7 || { echo "a4_r389_record: the checker-v7 clone failed" >&2; exit 1; }
clone "$A4/plant-start" "$HEAD_SHA" || { echo "a4_r389_record: a clone failed" >&2; exit 1; }
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import sys
p = sys.argv[1] + "/checker8/rules.py"
s = open(p, encoding="utf-8").read()
old = "        held_to = total + 1\n        below = next((k for k in range(r_t, held_to)"
if s.count(old) != 1:
    sys.exit("plant: the text is not in one place")
open(p, "w", encoding="utf-8").write(s.replace(old, old.replace("range(r_t, held_to)", "range(r_t - 1, held_to)")))
' "$A4/plant-start" || exit 1
CMP=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12/a4_compare.py)
{
  echo "# T-12 step 7 A4 (R389) green: checker-v8-pre at HEAD $HEAD_SHA; checker-v7 from the clone at checker-v7"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12/a4r/green"
  echo "#   --v7-root build/t12/a4r/v7-clone"
  "${CMP[@]}" "$A4/green" --v7-root "$A4/v7-clone" 2>&1
  echo "exit=$?"
} > "$OUT/a4-r389-green.txt"
{
  echo "# T-12 step 7 A4 (R389 item 2) red: a clone of HEAD $HEAD_SHA with K4 case 4's span starting one tick"
  echo "# before R_t (checker8/rules.py, case 4: range(r_t, held_to) made range(r_t - 1, held_to)), both counts"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12/a4r/red"
  echo "#   --v7-root build/t12/a4r/v7-clone --v8-root build/t12/a4r/plant-start"
  "${CMP[@]}" "$A4/red" --v7-root "$A4/v7-clone" --v8-root "$A4/plant-start" 2>&1
  echo "exit=$?"
} > "$OUT/a4-r389-red.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/a4-r389-green.txt" "$OUT/a4-r389-red.txt"
for f in a4-r389-green a4-r389-red; do
  echo "== $OUT/$f.txt"
  grep -E '^(INPUTS|INPUT |A4 REFUSED|CELLS|DIFF|exit=)' "$OUT/$f.txt" | head -n 60
done

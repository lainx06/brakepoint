#!/bin/bash
# step7_a4_record.sh: throwaway (T-12 step 7, NEXT 110 item 3; R384 item 3; R385 item 2; plan section 2, "How every
# other row is checked (A4)"): docs/evidence/T-12/a4_compare.py, green and red.
#   timeout 7200 bash --norc docs/evidence/T-12/step7_a4_record.sh
# checker-v7: a clone of this repository in build/t12/a4/v7-clone, checked out at the tag checker-v7 (its run gate
# reads git, so an export without git objects cannot run it). Green: this repository's checker-v8-pre. Red (the
# plan's): a clone of HEAD in build/t12/a4/plant-span with K4 case 4 judged to ticks_total - 1 (checker8/rules.py's
# `held_to = total + 1` in case 4 made `held_to = total`), on the records only. Information: a clone of HEAD in
# build/t12/a4/plant-start with case 4's span starting one tick before R_t, on the records only. Writes
# docs/evidence/T-12/step7/{a4-green,a4-red-plan,a4-info-start}.txt. Every child under env -i with PATH and TMPDIR
# only (TMPDIR is build/t12/step7-tmp); the repository's absolute path is written `<repo>` in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step7_a4_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step7
A4=build/t12/a4
TMPD="$PWD/build/t12/step7-tmp"
mkdir -p "$OUT" "$A4" "$TMPD"
rm -rf -- "${A4:?}/v7-clone" "${A4:?}/plant-span" "${A4:?}/plant-start" "${A4:?}/green" "${A4:?}/red-plan" \
  "${A4:?}/info-start"
HEAD_SHA=$(git rev-parse HEAD)
clone() {   # clone <folder> <commit-ish>
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$1" || return 1
  env -i PATH=/usr/bin:/bin git -C "$1" checkout -q --detach "$2"
}
clone "$A4/v7-clone" checker-v7 || { echo "step7_a4_record: the checker-v7 clone failed" >&2; exit 1; }
clone "$A4/plant-span" "$HEAD_SHA" || { echo "step7_a4_record: a clone failed" >&2; exit 1; }
clone "$A4/plant-start" "$HEAD_SHA" || { echo "step7_a4_record: a clone failed" >&2; exit 1; }
plant() {   # plant <clone> <old> <new>: one exact replacement in checker8/rules.py, which must occur once
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import sys
p = sys.argv[1] + "/checker8/rules.py"
s = open(p, encoding="utf-8").read()
if s.count(sys.argv[2]) != 1:
    sys.exit("plant: the text is not in one place")
open(p, "w", encoding="utf-8").write(s.replace(sys.argv[2], sys.argv[3]))
' "$@"
}
plant "$A4/plant-span" '        held_to = total + 1
' '        held_to = total
' || exit 1
plant "$A4/plant-start" '        held_to = total + 1
        below = next((k for k in range(r_t, held_to)' '        held_to = total + 1
        below = next((k for k in range(r_t - 1, held_to)' || exit 1
CMP=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12/a4_compare.py)
{
  echo "# T-12 step 7 A4 green: checker-v8-pre at HEAD $HEAD_SHA; checker-v7 from the clone at checker-v7"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12/a4/green"
  echo "#   --v7-root build/t12/a4/v7-clone"
  "${CMP[@]}" "$A4/green" --v7-root "$A4/v7-clone" 2>&1
  echo "exit=$?"
} > "$OUT/a4-green.txt"
{
  echo "# T-12 step 7 A4 red (the plan's): a clone of HEAD $HEAD_SHA with K4 case 4 judged to ticks_total - 1"
  echo "# (checker8/rules.py, case 4: held_to = total + 1 made held_to = total)"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12/a4/red-plan"
  echo "#   --v7-root build/t12/a4/v7-clone --v8-root build/t12/a4/plant-span --only-recorded"
  "${CMP[@]}" "$A4/red-plan" --v7-root "$A4/v7-clone" --v8-root "$A4/plant-span" --only-recorded 2>&1
  echo "exit=$?"
} > "$OUT/a4-red-plan.txt"
{
  echo "# T-12 step 7 A4, information (not the plan's red): a clone of HEAD $HEAD_SHA with K4 case 4's span starting"
  echo "# one tick before R_t (checker8/rules.py, case 4: range(r_t, held_to) made range(r_t - 1, held_to))"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12/a4/info-start"
  echo "#   --v7-root build/t12/a4/v7-clone --v8-root build/t12/a4/plant-start --only-recorded"
  "${CMP[@]}" "$A4/info-start" --v7-root "$A4/v7-clone" --v8-root "$A4/plant-start" --only-recorded 2>&1
  echo "exit=$?"
} > "$OUT/a4-info-start.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/a4-green.txt" "$OUT/a4-red-plan.txt" "$OUT/a4-info-start.txt"
for f in a4-green a4-red-plan a4-info-start; do
  echo "== $OUT/$f.txt"
  grep -E '^(INPUTS|INPUT |A4 REFUSED|CELLS|DIFF|exit=)' "$OUT/$f.txt" | head -n 40
done

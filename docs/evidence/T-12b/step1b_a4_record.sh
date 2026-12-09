#!/bin/bash
# step1b_a4_record.sh: throwaway (T-12b step 1b, NEXT 115 item 2; R393 item 4, R394 item 1): T-12's A4 again after
# step 1b's fixes, with T-12's own script unchanged (docs/evidence/T-12/a4_compare.py): DIFF=0 and DIFF_V7=0 are asked;
# any other count is a stop (stop-1b2.md).
#   timeout 7200 bash --norc docs/evidence/T-12b/step1b_a4_record.sh
# checker-v7: a clone of this repository in build/t12b/a4/v7-clone checked out at the tag checker-v7 (its run gate
# reads git). checker-v8-pre: this repository's working tree, with the fixes. The run folders and records are
# HEAD's (a4_compare.py checks each against its blob at HEAD). Writes docs/evidence/T-12b/step1b/a4-green.txt. Every
# child under env -i with PATH and TMPDIR only (TMPDIR is build/t12b/a4/tmp); the repository's absolute path is
# written `<repo>` in the record.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step1b_a4_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step1b
A4=build/t12b/a4
TMPD="$PWD/$A4/tmp"
mkdir -p "$OUT" "$A4" "$TMPD"
rm -rf -- "${A4:?}/v7-clone" "${A4:?}/green"
HEAD_SHA=$(git rev-parse HEAD)
grep -q '^def f6_problem(row):' checker8/rules.py ||
  { echo "step1b_a4_record: the working tree's checker8/rules.py has no fix" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$A4/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$A4/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step1b_a4_record: the checker-v7 clone failed" >&2; exit 1; }
CMP=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12/a4_compare.py)
{
  me=docs/evidence/T-12b/step1b_a4_record.sh
  echo "# T-12b step 1b A4 (R393 item 4): checker-v8-pre in the working tree at HEAD $HEAD_SHA with step 1b's fixes;"
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  echo "# script $me sha256 $(sha256sum "$me" | cut -c1-64)"
  echo "# docs/evidence/T-12/a4_compare.py sha256 $(sha256sum docs/evidence/T-12/a4_compare.py | cut -c1-64)"
  for f in checker8/check.py checker8/evidence_in.py checker8/geometry.py checker8/rules.py checker8/report.py \
           checker8/thresholds.json host/a6_forms8.py host/evidence8.py host/evidence.py; do
    echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
  done
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/a4_compare.py build/t12b/a4/green"
  echo "#   --v7-root build/t12b/a4/v7-clone"
  "${CMP[@]}" "$A4/green" --v7-root "$A4/v7-clone" 2>&1
  echo "exit=$?"
} > "$OUT/a4-green.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/a4-green.txt"
echo "== $OUT/a4-green.txt"
grep -E '^(INPUTS|A4 REFUSED|CELLS|DIFF|exit=)' "$OUT/a4-green.txt" | head -n 60

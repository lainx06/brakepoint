#!/bin/bash
# throwaway evidence script, not product code (T-12b plan step 16, NEXT 131; R391 item 3: one full checker-v8-pre
# report of a chosen run, read by the lead and the owner before the swap). The run: block L's L1 run
# lab-20261212T170149Z, from its committed copy (docs/evidence/T-12b/block-l/l1/; serial-log.txt is the run's
# serial.log), remade under build/t12b/step16/runs/ (removed first) as docs/evidence/T-12b/readout_l.py remakes it, and
# judged by checker8/check.py matrix on the rows checker-v8-pre judges in a lab run (C1-C9, I1, I2, as
# docs/verify-runs.txt lists a lab run's rows; lab_test's own L1-L3 and D1 have no simd/runner section to judge).
# checker8 writes the report to build/t12b/step16/out/ (removed first); every file of it but matrix.json is copied to
# docs/evidence/T-12b/step16/report-l1/ (removed first). matrix.json is left out because tests/host/test_t12_aisle.py
# (:93, T12-A5-rows) takes every committed docs/evidence/*matrix.json as a verdict record whose run must have a folder
# under docs/evidence/*/runs/, and block L's copy is kept outside runs/ (R407 item 4); matrix.md holds the same matrix
# for a reader, and the sha256 of all 24 files is printed. Run from the repository root:
#   bash --norc docs/evidence/T-12b/step16/make_report.sh > docs/evidence/T-12b/step16/make-report.txt 2>&1
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "make_report: run it from the repository root" >&2; exit 1; }
ID=lab-20261212T170149Z
SRC=docs/evidence/T-12b/block-l/l1/$ID
RUN=build/t12b/step16/runs/$ID
OUT=build/t12b/step16/out
DEST=docs/evidence/T-12b/step16/report-l1
ROWS=C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2
rmd() { python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$1"; }
rmd build/t12b/step16/runs
rmd "$OUT"
rmd "$DEST"
mkdir -p -- build/t12b/step16/runs
cp -r -- "$SRC" "$RUN" && mv -- "$RUN/serial-log.txt" "$RUN/serial.log" || { echo "make_report: copy failed"; exit 1; }
echo "# make_report.sh sha256 $(sha256sum < docs/evidence/T-12b/step16/make_report.sh | cut -c1-64);" \
  "HEAD $(git rev-parse HEAD)"
for f in checker8/*.py checker8/*.json host/a6_forms8.py host/evidence8.py; do
  echo "#   $(sha256sum < "$f" | cut -c1-64)  $f"
done
echo "# the run folder, as remade: $(find "$RUN" -type f | wc -l) files; serial.log sha256" \
  "$(sha256sum < "$RUN/serial.log" | cut -c1-64)"
echo "# env -i PATH=/usr/bin:/bin HOME=<HOME> LANG=C.UTF-8 python3 -I -B checker8/check.py matrix $RUN \\"
echo "#   --rows $ROWS --out $OUT"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B checker8/check.py matrix "$RUN" --rows "$ROWS" \
  --out "$OUT" > build/t12b/step16/check-stdout.txt 2>&1 < /dev/null
rc=$?
echo "# exit $rc; its last line: $(tail -n 1 build/t12b/step16/check-stdout.txt)"
(cd "$OUT" && sha256sum -- *) | sed 's/^/  /'
mkdir -p -- "$DEST"
for f in "$OUT"/*; do
  [ "${f##*/}" = matrix.json ] || cp -- "$f" "$DEST/"
done
echo "REPORT files=$(ls "$OUT" | wc -l) copied=$(ls "$DEST" | wc -l) (all but matrix.json) exit=$rc"

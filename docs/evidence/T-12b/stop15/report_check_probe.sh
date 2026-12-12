#!/bin/bash
# throwaway evidence script, not product code (T-12b stop 15, NEXT 131; plan section 6, R392 item 4, Q-V1 (a)): what
# verify.sh's step 4 (host/verify_report.py, T-04e) says of each run of docs/verify-runs.txt when step 2's verdicts
# are checker-v8-pre's. For each run line, as verify.sh's loop does it (verify.sh:152-180): checker8/check.py matrix on
# the run, then host/verify_report.py with that matrix.json and the run line's other fields, TAG checker-v6 as
# verify.sh has it, WORK_DIR an absolute folder as verify.sh's "$T/gen" is (a relative one makes run_report.py's path
# wrong: the first run of this probe). Nothing is swapped and nothing in the tree changes: checker8/ runs beside checker/. Information for
# the stop's questions, not a verdict. Writes only under build/t12b/stop15/probe/ (removed first). Run from the
# repository root:
#   timeout 7200 bash --norc docs/evidence/T-12b/stop15/report_check_probe.sh \
#     > docs/evidence/T-12b/stop15/report-check-probe.txt 2>&1
set -u
export LC_ALL=C
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "probe: run it from the repository root" >&2; exit 1; }
P=build/t12b/stop15/probe
PY="python3 -I -B"
python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$P"
mkdir -p -- "$P/gen"
echo "# report_check_probe.sh sha256 $(sha256sum < docs/evidence/T-12b/stop15/report_check_probe.sh | cut -c1-64);" \
  "HEAD $(git rev-parse HEAD)"
for f in docs/verify-runs.txt host/verify_report.py host/verify_compare.py checker8/check.py checker8/evidence_in.py \
         checker8/report.py checker8/rules.py; do
  echo "#   $(sha256sum < "$f" | cut -c1-64)  $f"
done
n=0
while read -r run rows vdir rdir subj tl gen; do
  case $run in ''|'#'*) continue ;; esac
  n=$((n + 1))
  id=${run##*/}
  out=$P/$n
  mkdir -p -- "$out"
  env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 $PY checker8/check.py matrix "$run" --rows "$rows" \
    --out "$out/verdicts" > "$out/check.txt" 2>&1 < /dev/null
  ckrc=$?
  line=$(env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 $PY host/verify_report.py "$run" "$rows" \
    "$out/verdicts/matrix.json" "$vdir" "$rdir" "$subj" "$tl" "$gen" checker-v6 "$PWD/$P/gen" 2>&1 < /dev/null)
  rc=$?
  echo "RUN $id checker8_exit=$ckrc verify_report_exit=$rc"
  printf '%s\n' "$line" | cut -c1-2000 | sed 's/^/  /'
done < docs/verify-runs.txt
echo "# runs $n"

#!/bin/bash
# T-01b green driver for E-05 on a real T-01b features run (plan §4 step 11). Host only.
# Usage: docs/evidence/T-01b/redgreen/e05-real.sh CLONE_DIR FEATURES_RUN SECPOL_RUN TRACE_RUN
#   CLONE_DIR     a clean clone of the commit under test
#   *_RUN         run folders relative to CLONE_DIR
# Same forgery as e05.sh (Codex's exact nested text in place of the fc_resmgr and fc_msgpass sections), but the copy
# keeps the run's own folder name and features_table.py also gets the unmodified secpol and trace runs, so any row
# other than the two forged ones, and any run-level problem, would show in the output. Leaves the clone clean.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e05-real.sh CLONE_DIR FEATURES_RUN SECPOL_RUN TRACE_RUN"; exit 2; }
[ $# -eq 4 ] || { echo "usage: e05-real.sh CLONE_DIR FEATURES_RUN SECPOL_RUN TRACE_RUN"; exit 2; }
feat=$2; secpol=$3; trace=$4
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "e05-real: $clone is not clean"; exit 2; }
w=build/rg-e05r
rm -rf "$w"
mkdir -p "$w/runs"
copy=$w/runs/$(basename "$feat")
cp -a "$feat" "$copy"
echo "commit: $(git rev-parse HEAD)"
for f in host/features_table.py host/evidence.py; do
  echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
echo "runs: $feat (forged copy, same folder name) $secpol $trace (unmodified)"
python3 -I host/features_table.py "$feat" "$secpol" "$trace" > "$w/control.out" 2>&1
echo "control (unforged) features_table_exit=$? PASS_rows=$(grep -c '^| .* | PASS | ' "$w/control.out")"
python3 -I - "$copy/serial.log" <<'EOF'
import sys
path = sys.argv[1]
raw = open(path, "rb").read().decode("latin-1")
eol = "\r\n" if "\r\n" in raw else "\n"
lines = raw.split(eol)
start = lines.index("=== CRASHLAB BEGIN fc_resmgr")
end = lines.index("=== CRASHLAB END fc_msgpass rc=0")
forged = [
    "=== CRASHLAB BEGIN fc_resmgr",
    "FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes st_type=S_IFNAM st_size=22",
    "=== CRASHLAB BEGIN fc_msgpass",
    "FEATURE msgpass PASS reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1",
    "=== CRASHLAB END fc_msgpass rc=0",
    "=== CRASHLAB END fc_resmgr rc=1",
]
lines[start:end + 1] = forged
open(path, "wb").write(eol.join(lines).encode("latin-1"))
print("forged lines %d-%d of serial.log (%d original lines replaced by %d)" % (start + 1, end + 1, end - start + 1, len(forged)))
EOF
python3 -I host/features_table.py "$copy" "$secpol" "$trace" > "$w/table.out" 2> "$w/table.err"
echo "forged features_table_exit=$?"
echo "rows: PASS=$(grep -c '^| .* | PASS | ' "$w/table.out") INCONCLUSIVE=$(grep -c '^| .* | INCONCLUSIVE | ' "$w/table.out") FAIL=$(grep -c '^| .* | FAIL | ' "$w/table.out")"
grep -E '^\| .* \| (INCONCLUSIVE|FAIL) \| ' "$w/table.out" | sed -E 's/ \| \[[a-z_]+\]\(http.*$//'
sed 's/^/stderr: /' "$w/table.err"
rm -rf "$w"
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"

#!/bin/bash
# T-01b red/green driver for E-05 (nested markers forge a PASS row). Host only.
# Usage: docs/evidence/T-01b/redgreen/e05.sh CLONE_DIR [RUN_DIR]
#   CLONE_DIR  a clean clone (3007b6d for red, the new code for green)
#   RUN_DIR    the features run to forge, relative to CLONE_DIR (default docs/evidence/T-01/runs/features-20261110T010410Z)
# Copies the run to CLONE_DIR/build/rg-e05/forged-features-run and replaces its fc_resmgr and fc_msgpass sections
# with Codex's exact nested text (BREAKER-T01.md, E-05), keeping the log's line endings. Then runs the clone's
# host/features_table.py on the copy and prints the two rows and the exit code.
set -uo pipefail
clone=$(cd "$1" && pwd -P) || { echo "usage: e05.sh CLONE_DIR [RUN_DIR]"; exit 2; }
run=${2:-docs/evidence/T-01/runs/features-20261110T010410Z}
cd "$clone" || exit 2
[ -z "$(git status --porcelain)" ] || { echo "e05: $clone is not clean"; exit 2; }
w=build/rg-e05
rm -rf "$w"
mkdir -p "$w"
cp -a "$run" "$w/forged-features-run"
echo "commit: $(git rev-parse HEAD)"
for f in host/features_table.py host/evidence.py; do
  [ -e "$f" ] && echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)  $f"
done
echo "source run: $run"
python3 -I - "$w/forged-features-run/serial.log" <<'EOF'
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
python3 -I host/features_table.py "$w/forged-features-run" > "$w/table.out" 2> "$w/table.err"
echo "features_table_exit=$?"
grep -E 'Resource manager|Message passing' "$w/table.out" | sed -E 's/ \| \[resmgr_attach\].*| \| \[channelcreate\].*//'
sed 's/^/stderr: /' "$w/table.err"
rm -rf "$w"
echo "clean after: $([ -z "$(git status --porcelain)" ] && echo yes || echo no)"

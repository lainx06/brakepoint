#!/bin/bash
# close_record.sh: throwaway (T-12 step 8, the close; NEXT 112 item 3; R385; plan section 8 step 8): A1 and A9's
# paths script (with its seeds and planted copy), both identities (T-15's and T-16's), A2 again on the close's tree,
# the baseline gate at fbc7860, and this session's compactions. Records in docs/evidence/T-12/close/.
#   timeout 3600 bash --norc docs/evidence/T-12/close_record.sh GATE_DIR
# GATE_DIR: an absolute folder outside the repository for the gate's copy (R360); written <gate-dir> in the record.
# Every child runs under env -i with PATH, HOME and TMPDIR (build/t12/close-tmp) only; the repository's absolute path
# is written <repo>, TMPDIR's <tmp> and HOME's <home> in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "close_record: run it from the repository root" >&2; exit 1; }
G=${1:-}
case "$G" in /*) ;; *) echo "close_record: give the gate an absolute folder outside the repository" >&2; exit 1 ;; esac
OUT=docs/evidence/T-12/close
TMPD="$PWD/build/t12/close-tmp"
mkdir -p "$OUT" "$TMPD"
for d in build/t12/paths-seeds build/t12/paths-planted; do
  [ -e "$d" ] && { echo "close_record: $d exists; remove it first" >&2; exit 1; }
done
PY=(env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD" python3 -I -B)
SESSION=fd1d90e2-f711-402f-a45f-0ef708681b67
rec() {   # rec <file> <command>...: the command line, its output and its exit status
  local f="$OUT/$1"
  shift
  printf '# T-12 close (step 8): %s\n' "$*" > "$f"
  "$@" >> "$f" 2>&1
  echo "exit=$?" >> "$f"
}
rec paths-check.txt "${PY[@]}" docs/evidence/T-12/paths_check.py
rec paths-seeds.txt "${PY[@]}" docs/evidence/T-12/paths_check.py --seeds
rec paths-planted.txt "${PY[@]}" docs/evidence/T-12/paths_check.py --planted
rec identity-t15.txt "${PY[@]}" docs/evidence/T-15/identity.py
rec identity-t16.txt "${PY[@]}" docs/evidence/T-16/identity.py
rec a2-rules.txt "${PY[@]}" docs/evidence/T-12/a2_rules.py
rec baseline-gate.txt env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc docs/evidence/T-12/gate.sh "$G"
rec compactions.txt "${PY[@]}" docs/evidence/T-16/compactions.py "$SESSION"

"${PY[@]}" -c '
import os, sys
repo, tmp, home, gate = os.getcwd(), sys.argv[1], sys.argv[2], sys.argv[3]
for f in sys.argv[4:]:
    t = open(f, encoding="utf-8").read()
    t = t.replace(gate, "<gate-dir>").replace(tmp, "<tmp>").replace(repo, "<repo>").replace(home, "<home>")
    open(f, "w", encoding="utf-8").write(t)
' "$TMPD" "$HOME" "$G" "$OUT"/paths-check.txt "$OUT"/paths-seeds.txt "$OUT"/paths-planted.txt \
  "$OUT"/identity-t15.txt "$OUT"/identity-t16.txt "$OUT"/a2-rules.txt "$OUT"/baseline-gate.txt "$OUT"/compactions.txt
for f in paths-check paths-seeds paths-planted identity-t15 identity-t16 a2-rules baseline-gate compactions; do
  echo "== $OUT/$f.txt"
  grep -E '^(paths_check|seeds=|planted=|IDENTITY|A2=|baseline gate|gate copy|compactions=|exit=)|NOT AS WANTED' \
    "$OUT/$f.txt" | cut -c1-220
done

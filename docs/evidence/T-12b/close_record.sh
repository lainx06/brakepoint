#!/bin/bash
# close_record.sh: throwaway (T-12b plan step 17, the close; NEXT 134): A1's paths script with its seeds, both
# identities (T-15's and T-16's), both A2 scripts on the close's tree, T-12's a7_scenario_check.py, the baseline
# gate at fbc7860 (docs/evidence/T-12/gate.sh, R360's form), the swap's identity on the close's HEAD (stop 15b's
# swap_identity.sh: A4 through the swapped checker and block L's 88 cells), and this session's compactions.
# Records in docs/evidence/T-12b/close/.
#   timeout 3600 bash --norc docs/evidence/T-12b/close_record.sh GATE_DIR
# GATE_DIR: an absolute folder outside the repository for the gate's copy (R360); written <gate-dir> in the record.
# Every child runs under env -i with PATH, HOME and TMPDIR (build/t12b/close-tmp) only; the repository's absolute
# path is written <repo>, TMPDIR's <tmp> and HOME's <home> in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "close_record: run it from the repository root" >&2; exit 1; }
G=${1:-}
case "$G" in /*) ;; *) echo "close_record: give the gate an absolute folder outside the repository" >&2; exit 1 ;; esac
OUT=docs/evidence/T-12b/close
TMPD="$PWD/build/t12b/close-tmp"
mkdir -p "$OUT" "$TMPD"
E=(env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPD")
PY=("${E[@]}" python3 -I -B)
SESSION=a230a94c-9956-4e47-817c-4a5ef2905d15
rec() {   # rec <file> <command>...: the command line, its output and its exit status
  local f="$OUT/$1"
  shift
  printf '# T-12b close (step 17): %s\n' "$*" > "$f"
  "$@" >> "$f" 2>&1 < /dev/null
  echo "exit=$?" >> "$f"
}
rec paths-check.txt "${PY[@]}" docs/evidence/T-12b/paths_check.py
rec paths-seeds.txt "${PY[@]}" docs/evidence/T-12b/paths_check.py --seeds
rec identity-t15.txt "${PY[@]}" docs/evidence/T-15/identity.py
rec identity-t16.txt "${PY[@]}" docs/evidence/T-16/identity.py
rec a2-rules.txt "${PY[@]}" docs/evidence/T-12b/a2_rules.py
rec a2-rules-t12.txt "${PY[@]}" docs/evidence/T-12/a2_rules.py
rec a7-scenario.txt "${PY[@]}" docs/evidence/T-12/a7_scenario_check.py
rec baseline-gate.txt "${E[@]}" bash --norc docs/evidence/T-12/gate.sh "$G"
rec swap-identity.txt "${E[@]}" bash --norc docs/evidence/T-12b/stop15b/swap_identity.sh
rec compactions.txt "${PY[@]}" docs/evidence/T-16/compactions.py "$SESSION"

NAMES=(paths-check paths-seeds identity-t15 identity-t16 a2-rules a2-rules-t12 a7-scenario baseline-gate
       swap-identity compactions)
FILES=()
for f in "${NAMES[@]}"; do FILES+=("$OUT/$f.txt"); done
"${PY[@]}" -c '
import os, sys
repo, tmp, home, gate = os.getcwd(), sys.argv[1], sys.argv[2], sys.argv[3]
for f in sys.argv[4:]:
    t = open(f, encoding="utf-8").read()
    t = t.replace(gate, "<gate-dir>").replace(tmp, "<tmp>").replace(repo, "<repo>").replace(home, "<home>")
    open(f, "w", encoding="utf-8").write(t)
' "$TMPD" "$HOME" "$G" "${FILES[@]}"
KEEP='^(paths_check|seeds=|IDENTITY|A2=|R384_ITEM7|baseline gate|gate copy|compactions=|exit=|DIFF|LISTED_TOTAL)'
KEEP="$KEEP|^A4 exit|^L1 |NOT AS WANTED"
for f in "${NAMES[@]}"; do
  echo "== $OUT/$f.txt"
  grep -E "$KEEP" "$OUT/$f.txt" | cut -c1-220
done

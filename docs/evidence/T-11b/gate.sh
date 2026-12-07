#!/bin/bash --norc
# throwaway, not product code: T-11b A8, the baseline gate at fbc7860 (card A8; plan section 10 step 6), as T-11's
# docs/evidence/T-11/close/gate.sh in R360's form (CLAUDE.md lesson T-16): the gate's copy in a fixed folder outside
# the tree, no removal, its sha256 shown beside the committed blob's. Two changes from T-11's: the folder is the one
# argument (T-11b's record.py passes no TMPDIR to the command it runs), and the gate's own temporary folders go in
# DIR/tmp (TMPDIR for its run: without one, Python's tempfile falls back to the working folder, the repository root,
# where `/tmp` is read-only in the builder's sandbox). Usage (repository root, a shell without the SDP):
#   bash --norc docs/evidence/T-11b/gate.sh DIR       (DIR: an absolute folder outside the repository)
set -u
B=fbc7860d4ed33a72640e1a640c97d865e23f1854
[ -f docs/tasks/T-11b.md ] && [ -d .git ] || { echo "gate: run it from the repository root"; exit 2; }
D=${1:-}
case "$D" in /*) ;; *) echo "gate: give an absolute folder outside the repository"; exit 2 ;; esac
case "$(realpath -m -- "$D")/" in "$(pwd -P)/"*) echo "gate: the folder is inside the repository"; exit 2 ;; esac
mkdir -p -- "$D/tmp" || exit 2
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py" || exit 2
C=$(sha256sum < "$D/baseline_gate.py" | cut -c1-64)
G=$(git show "$B:host/baseline_gate.py" | sha256sum | cut -c1-64)
echo "gate copy sha256 $C, blob sha256 $G"
TMPDIR="$D/tmp" python3 -I -B "$D/baseline_gate.py" --repo . --baseline-commit "$B"
rc=$?
echo "exit=$rc"
exit "$rc"

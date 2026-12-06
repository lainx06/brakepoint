#!/bin/bash --norc
# throwaway, not product code: T-11 A8, the baseline gate at fbc7860 (card A8; plan "Steps after the ruling" item 5),
# in R360's form (CLAUDE.md lesson T-16): the gate's copy in a fixed folder under TMPDIR, no removal, its sha256 shown
# beside the committed blob's. Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/close/gate.sh
set -u
B=fbc7860d4ed33a72640e1a640c97d865e23f1854
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "gate: TMPDIR is not a folder"; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "gate: run it from the repository root"; exit 2; }
D="$TMPDIR/t11-baseline-gate"
mkdir -p -- "$D" || exit 2
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py" || exit 2
C=$(sha256sum < "$D/baseline_gate.py" | cut -c1-64)
G=$(git show "$B:host/baseline_gate.py" | sha256sum | cut -c1-64)
echo "gate copy sha256 $C, blob sha256 $G"
python3 -I -B "$D/baseline_gate.py" --repo . --baseline-commit "$B"
rc=$?
echo "exit=$rc"
exit "$rc"

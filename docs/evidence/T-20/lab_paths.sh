#!/bin/bash
# Usage (repository root): bash --norc docs/evidence/T-20/lab_paths.sh BASE   (T-20: BASE a13864e, the card's start)
# T-20 A4's third part: nothing under LAB_PATHS (host/freeze_check.py's tuple, read here) changed since the card's base.
set -u
base=${1:?base commit}
mapfile -t paths < <(python3 -I -c 'import sys; sys.path.insert(0, "host"); import freeze_check; print("\n".join(freeze_check.LAB_PATHS))')
echo "\$ git diff --name-only $base HEAD -- ${paths[*]}"
echo "LAB_PATHS (host/freeze_check.py): ${#paths[@]} paths"
out=$(git diff --name-only "$base" HEAD -- "${paths[@]}"); rc=$?
st=$(git status --porcelain -- "${paths[@]}")
echo "changed since $base: ${out:-none}"
echo "uncommitted under LAB_PATHS: ${st:-none}"
echo "git diff exit=$rc"
[ -z "$out" ] && [ -z "$st" ] && [ $rc -eq 0 ] && echo "LAB_PATHS_UNCHANGED=YES" || echo "LAB_PATHS_UNCHANGED=NO"

#!/bin/bash --norc
# red-green.sh (T-07b M3, NEXT 79 step 2, R346): the red, green and old-tests records of M3's tests.
#   red:       this milestone's tests (the new test_t07b_image.py, test_t07b_policy_part.py, test_t07b_launch_source.py;
#              the changed test_t04b_matrix_source.py, test_matrix_target.py, test_t01g_build_chain.py,
#              test_t01e_build_chain.py, test_t07_runner_hog.py) with the changed scratch repository
#              (tests/host/scratch_repo.py), on HEAD's code: `git archive HEAD` (the whole tree: the build tests copy
#              the Makefile and host/ from it) into build/t07b/m3/red-tree (emptied first), with those files copied in
#              from the working tree. HEAD must be M2's commit (no HAM in the image, no launcher, no policy part).
#   green:     the same modules on the working tree (M3's code).
#   old-tests: HEAD's versions of the five changed test modules, on a copy of the working tree with only those five
#              files put back (build/t07b/m3/old-tests-tree): each fails where its expected value changed, which is
#              the reason for the change (Q-D8; F-M3-1 for test_t07_runner_hog).
# Each module runs alone, under env -i with PATH=/usr/bin:/bin, HOME, LANG and the caller's TMPDIR only if it is set
# (the sandbox's scratch; never a path in the repository), by python3 -B -W ignore::ResourceWarning -m unittest -v,
# with stdin from /dev/null and a timeout. Every build test makes its scratch repository from scratch in a new
# temporary folder, so each run is a clean build. The records go to build/t07b/m3/<side>/ (emptied first):
# <side>-<module>.txt, with the home folder's path written as ~ (replaced as data, python3 -I), and <side>-inputs.txt
# (HEAD, the tree, the sha256 of every input file, gcc's and python3's versions, each exit code).
# Usage (repository root): bash --norc docs/evidence/T-07b/m3/red-green.sh red|green|old-tests
set -u -o pipefail   # pipefail: a failed git archive fails its pipe
[ -f docs/tasks/T-07b.md ] || { echo "red-green: run me from the repository root"; exit 1; }
side=${1:-}
case "$side" in
  red|green|old-tests) ;;
  *) echo "red-green: usage: red-green.sh red|green|old-tests"; exit 1 ;;
esac
NEW=(tests/host/test_t07b_image.py tests/host/test_t07b_policy_part.py tests/host/test_t07b_launch_source.py)
CHANGED=(tests/host/test_t04b_matrix_source.py tests/host/test_matrix_target.py tests/host/test_t01g_build_chain.py
         tests/host/test_t01e_build_chain.py tests/host/test_t07_runner_hog.py)
TDATA=(tests/host/scratch_repo.py)
CODE=(Makefile host/build_tools.py target/runner/ham_launch.c target/secpol/lab-policy.txt
      docs/scenario-format.md docs/trace-format.md docs/device-contract.md)
OUT=build/t07b/m3/$side
mkdir -p -- "$OUT"
rm -f -- "${OUT:?}"/*.txt
for f in "${NEW[@]}" "${CHANGED[@]}" "${TDATA[@]}"; do
  [ -s "$f" ] || { echo "red-green: no $f"; exit 1; }
done
if [ "$side" = old-tests ]; then
  TESTS=("${CHANGED[@]}")
else
  TESTS=("${NEW[@]}" "${CHANGED[@]}")
fi
if [ "$side" = green ]; then
  ROOT=.
else
  T=build/t07b/m3/$side-tree
  rm -rf -- "${T:?}"
  mkdir -p -- "$T"
  if [ "$side" = red ]; then
    git archive HEAD | tar -x -C "$T" || { echo "red-green: archive"; exit 1; }
    for f in "${NEW[@]}" "${CHANGED[@]}" "${TDATA[@]}"; do
      cp -- "$f" "$T/$f" || exit 1
    done
  else
    # the working tree's files that git tracks or would track (M3's new files are not committed yet; ignored ones,
    # build/ among them, stay out), then HEAD's five
    git ls-files -z --cached --others --exclude-standard | tar --null -T - -c | tar -x -C "$T" ||
      { echo "red-green: copy"; exit 1; }
    for f in "${CHANGED[@]}"; do
      git show "HEAD:$f" > "$T/$f" || { echo "red-green: HEAD:$f"; exit 1; }
    done
  fi
  ROOT=$T
fi
envs=(PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8)
[ -n "${TMPDIR:-}" ] && envs+=(TMPDIR="$TMPDIR")
{
  echo "side=$side head=$(git rev-parse HEAD) tree=$([ "$side" = green ] && echo working || echo "$ROOT")"
  echo "gcc: $(env -i "${envs[@]}" gcc --version < /dev/null | head -n 1)"
  echo "python3: $(env -i "${envs[@]}" python3 --version < /dev/null 2>&1)"
  for f in "${NEW[@]}" "${CHANGED[@]}" "${TDATA[@]}" "${CODE[@]}"; do
    [ -s "$ROOT/$f" ] || { echo "MISSING $f"; continue; }
    echo "$(sha256sum < "$ROOT/$f" | cut -d' ' -f1)  $f"
  done
} > "$OUT/$side-inputs.txt"
fail=0
for f in "${TESTS[@]}"; do
  m=$(basename "$f" .py)
  ( cd "$ROOT/tests/host" && env -i "${envs[@]}" timeout --kill-after=10 900 python3 -B -W ignore::ResourceWarning \
      -m unittest -v "$m" < /dev/null ) > "$OUT/raw-$m.txt" 2>&1
  rc=$?
  echo "$m exit=$rc" >> "$OUT/$side-inputs.txt"
  [ "$rc" = 0 ] || fail=1
  python3 -I -c 'import sys
h = sys.argv[1]
t = open(sys.argv[2], encoding="utf-8", errors="surrogateescape").read()
open(sys.argv[3], "w", encoding="utf-8", errors="surrogateescape").write(t.replace(h, "~") if h else t)' \
    "$HOME" "$OUT/raw-$m.txt" "$OUT/$side-$m.txt" < /dev/null || exit 1
  rm -f -- "${OUT:?}/raw-$m.txt"
  echo "red-green: $side $m exit=$rc; $(tail -n 1 "$OUT/$side-$m.txt")"
done
echo "red-green: $side overall=$([ "$fail" = 0 ] && echo all-OK || echo some-FAILED)"

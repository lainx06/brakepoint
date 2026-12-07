#!/bin/bash --norc
# T-11b stop 4 (throwaway): step 4's work as one patch against HEAD (8 changed files, 2 new), and a check that it
# applies to HEAD's files at fuzz 0 and gives the working tree's bytes. Run from the repository root:
#   timeout 300 bash --norc docs/evidence/T-11b/step4/make_wip.sh
# Writes only build/t11b/s4/wip.patch and build/t11b/s4/applycheck/ (a fixed path, emptied first). Last line WIP=SAME
# (exit 0) or WIP=DIFF (exit 1); 2 on a fault.
set -u
[ -f docs/tasks/T-11b.md ] && [ -d .git ] || { echo "make_wip: run it from the repository root" >&2; exit 2; }
B=build/t11b/s4
mkdir -p "$B/ptmp"
export TMPDIR="$PWD/$B/ptmp"   # patch's temporary files (record.py gives no TMPDIR; /tmp is read-only)
CHANGED="target/include/sim_core.h target/sim/simd.c tests/host/sim_model.py tests/host/t11b_host.c"
CHANGED="$CHANGED tests/host/test_t07_form.py tests/host/test_t11_simd_source.py tests/host/test_t11b_allow.py"
CHANGED="$CHANGED tests/host/test_t11b_unchanged.py"
NEW="tests/host/test_t11b_reject.py tests/host/test_t11b_simd_source.py"
G="env -i PATH=/usr/bin:/bin HOME=$HOME git"
$G diff --no-color HEAD -- $CHANGED > "$B/wip.patch" || exit 2
for f in $NEW; do
  $G diff --no-color --no-index /dev/null "$f" >> "$B/wip.patch"
  [ $? = 1 ] || { echo "make_wip: no diff for $f" >&2; exit 2; }
done
A="$B/applycheck"
rm -rf -- "${A:?}"
mkdir -p "$A"
$G archive --format=tar HEAD $CHANGED | tar -x -C "$A" || exit 2
# patch, not git apply: git apply run inside the repository's tree ignores paths outside its folder
( cd "$A" && patch -p1 --fuzz=0 --dry-run -s < ../wip.patch && patch -p1 --fuzz=0 -s < ../wip.patch ) || \
  { echo "make_wip: the patch does not apply" >&2; exit 1; }
bad=0
for f in $CHANGED $NEW; do
  if cmp -s "$f" "$A/$f"; then echo "same  $f"; else echo "DIFF  $f"; bad=1; fi
done
echo "wip.patch sha256 $(sha256sum "$B/wip.patch" | cut -c1-64), $(wc -l < "$B/wip.patch") lines"
[ "$bad" = 0 ] && echo "WIP=SAME" || echo "WIP=DIFF"
exit "$bad"

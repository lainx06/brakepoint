#!/bin/bash
# throwaway evidence script, not product code (T-12b step 14j, NEXT 131; R409 item 1, "A4 again (DIFF=0 LISTED=204
# expected; any other is a stop)"): docs/evidence/T-12b/a4_v8b.py against the committed v8b list, as step 11b's green
# (docs/evidence/T-12b/step11b_record.sh), with --v8-root a fresh clone of HEAD holding the tree's
# checker8/evidence_in.py (R409 item 1's tie) and --v7-root a clone at the tag checker-v7. Run from the repository root:
#   timeout 14400 bash --norc docs/evidence/T-12b/step14j/a4_again.sh > docs/evidence/T-12b/step14j/a4.txt 2>&1
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "a4_again: run it from the repository root" >&2; exit 1; }
SCR=build/t12b/step14j/a4
TMPD="$PWD/$SCR/tmp"
CMP=docs/evidence/T-12b/a4_v8b.py
LIST=docs/evidence/T-12b/v8b-list.txt
HEAD_SHA=$(git rev-parse HEAD)
python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$SCR"
mkdir -p -- "$SCR" "$TMPD"
[ -z "$(git status --porcelain -- checker host "$CMP" "$LIST" docs/evidence/T-12b/v8b-list.sha256)" ] ||
  { echo "a4_again: checker, host or A4's files differ from HEAD" >&2; exit 1; }
[ "$(git status --porcelain -- checker8)" = " M checker8/evidence_in.py" ] ||
  [ "$(git status --porcelain -- checker8)" = "M  checker8/evidence_in.py" ] ||
  { echo "a4_again: checker8 differs from HEAD in more than evidence_in.py" >&2; exit 1; }
clone() {
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$1" &&
    env -i PATH=/usr/bin:/bin git -C "$1" checkout -q --detach "$2"
}
clone "$SCR/v7-clone" checker-v7 || { echo "a4_again: the checker-v7 clone failed" >&2; exit 1; }
clone "$SCR/green-root" "$HEAD_SHA" || { echo "a4_again: the HEAD clone failed" >&2; exit 1; }
cp -- checker8/evidence_in.py "$SCR/green-root/checker8/evidence_in.py"
echo "# a4_again.sh sha256 $(sha256sum < docs/evidence/T-12b/step14j/a4_again.sh | cut -c1-64); HEAD $HEAD_SHA"
for f in "$CMP" "$LIST" docs/evidence/T-12b/v8b-list.sha256 checker8/evidence_in.py; do
  echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
done
echo "# checker-v7 clone at $(env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" rev-parse HEAD)"
echo "# changed in the v8 clone: $(env -i PATH=/usr/bin:/bin git -C "$SCR/green-root" status --porcelain | tr '\n' ' ')"
echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $CMP $SCR/out --v7-root $SCR/v7-clone \\"
echo "#   --v8-root $SCR/green-root"
env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B "$CMP" "$SCR/out" --v7-root "$SCR/v7-clone" \
  --v8-root "$SCR/green-root" 2>&1
echo "# exit $?"

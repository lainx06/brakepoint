#!/bin/bash
# swap_identity.sh: throwaway, not product code (T-12c scope item 1, card A1: "A4 `DIFF=0 LISTED=204`; L1's 88 cells
# the same"). docs/evidence/T-12b/stop15b/swap_identity.sh's two comparisons, with this tree's own checker/ (after
# the swap) in place of a scratch clone's:
#   1. A4 (docs/evidence/T-12b/a4_v8b.py against the committed v8b list) with this tree's checker/ as its v8 side:
#      a folder whose checker8 is a link to this tree's checker/ (check.py resolves its own path, so this tree's
#      host/a6_check.py is the run gate); wanted DIFF=0 LISTED=109, DIFF_V7=0 LISTED_V7=95, LISTED_TOTAL=204 of 204
#      UNSEEN=0, exit 0. checker-v7's side is a clone at the tag checker-v7.
#   2. block L's L1 run (docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z/, remade as step 16 does) judged by
#      this tree's checker/check.py, its cells compared with step 16's committed report (step16/report-l1/*.json);
#      wanted L1 cells=88 same=88.
# It refuses a tree that is not swapped (checker8/ there) or whose checker/ or host/ differs from the index. Writes
# only under build/t12c/identity/ (removed first). Run from the repository root:
#   bash --norc docs/evidence/T-12c/swap_identity.sh
# Last line: IDENTITY=PASS or IDENTITY=FAIL (exit 0 or 1).
set -u
[ -f docs/tasks/T-12c.md ] && [ -d .git ] || { echo "swap_identity: run it from the repository root" >&2; exit 1; }
B=build/t12c/identity
L1=docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
[ ! -e checker8 ] && [ -f checker/check.py ] && [ ! -e host/evidence8.py ] ||
  { echo "swap_identity: this tree is not swapped (checker8/ or host/evidence8.py is there)" >&2; exit 1; }
[ -z "$(g diff --name-only -- checker host docs/evidence/T-12b/a4_v8b.py)" ] &&
  [ -z "$(g ls-files --others --exclude-standard -- checker host)" ] ||
  { echo "swap_identity: checker/, host/ or A4's script differ from the index, or hold an untracked file" >&2; exit 1; }
rm -rf -- "${B:?}"
mkdir -p -- "$B/view" "$B/tmp" "$B/runs"
HEAD_SHA=$(g rev-parse HEAD)
echo "# swap_identity.sh sha256 $(sha256sum < docs/evidence/T-12c/swap_identity.sh | cut -c1-64); HEAD $HEAD_SHA"
echo "# index against HEAD for checker/ and host/: $(g diff --cached --name-only HEAD -- checker host | wc -l)" \
  "path(s) staged (0: the swap is HEAD's or older; more: the staged swap, before its commit)"
echo "# the index's tree: $(g write-tree)"
g clone -q --no-hardlinks . "$B/v7-clone" && g -C "$B/v7-clone" checkout -q --detach checker-v7 ||
  { echo "swap_identity: the checker-v7 clone failed" >&2; exit 1; }
echo "# checker-v7 clone at $(g -C "$B/v7-clone" rev-parse HEAD)"
for f in checker/check.py checker/evidence_in.py checker/report.py host/a6_check.py host/evidence.py; do
  echo "#   this tree $(sha256sum "$f" | cut -c1-64)  $f"
done
ln -s ../../../../checker "$B/view/checker8"
[ "$(readlink -f "$B/view/checker8/check.py")" = "$PWD/checker/check.py" ] ||
  { echo "swap_identity: the view's link does not reach this tree's checker/check.py" >&2; exit 1; }
echo "# 1. A4: env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12b/a4_v8b.py $B/a4 \\"
echo "#      --v7-root $B/v7-clone --v8-root $B/view"
env -i PATH=/usr/bin:/bin TMPDIR="$PWD/$B/tmp" python3 -I -B docs/evidence/T-12b/a4_v8b.py "$B/a4" \
  --v7-root "$B/v7-clone" --v8-root "$B/view" > "$B/a4.txt" 2>&1 < /dev/null
rc=$?
grep -E '^(DIFF|LISTED)|^LISTED_TOTAL' "$B/a4.txt"
echo "A4 exit=$rc"
a4=FAIL
[ $rc = 0 ] && grep -qx 'DIFF=0 LISTED=109' "$B/a4.txt" && grep -qx 'DIFF_V7=0 LISTED_V7=95' "$B/a4.txt" &&
  grep -qx 'LISTED_TOTAL=204 of 204 UNSEEN=0' "$B/a4.txt" && a4=PASS
echo "A4=$a4 (wanted: DIFF=0 LISTED=109, DIFF_V7=0 LISTED_V7=95, LISTED_TOTAL=204 of 204 UNSEEN=0, exit 0)"
echo "# 2. block L's L1 run, judged by this tree's checker"
[ -s "$L1/serial-log.txt" ] || { echo "swap_identity: $L1/serial-log.txt is missing or empty" >&2; exit 1; }
cp -r -- "$L1" "$B/runs/lab-20261212T170149Z"
mv -- "$B/runs/lab-20261212T170149Z/serial-log.txt" "$B/runs/lab-20261212T170149Z/serial.log"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B checker/check.py matrix \
  "$B/runs/lab-20261212T170149Z" --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out "$B/l1" > "$B/l1.txt" 2>&1 < /dev/null
echo "L1 checker exit=$?"
python3 -I -B - "$B/l1" docs/evidence/T-12b/step16/report-l1 > "$B/l1-cells.txt" <<'EOF'
import glob, json, os, sys
new_dir, old_dir = sys.argv[1], sys.argv[2]
cells = same = 0
for path in sorted(glob.glob(os.path.join(old_dir, "*.json"))):
    old = json.load(open(path))
    try:
        new = json.load(open(os.path.join(new_dir, os.path.basename(path))))
    except OSError:
        print("L1 MISSING %s" % os.path.basename(path))
        continue
    o = {r["rule"]: (r["applies"], r["verdict"]) for r in old["rules"]}
    n = {r["rule"]: (r["applies"], r["verdict"]) for r in new["rules"]}
    for k in o:
        cells += 1
        same += o[k] == n.get(k)
        if o[k] != n.get(k):
            print("L1 DIFF %s %s: step 16 %s, this tree %s" % (old["row"], k, o[k], n.get(k)))
    for k in n:
        if k not in o:
            print("L1 EXTRA %s %s: this tree %s, step 16 has no such cell" % (old["row"], k, n[k]))
print("L1 cells=%d same=%d" % (cells, same))
EOF
cat "$B/l1-cells.txt"
if [ $a4 = PASS ] && [ "$(tail -n 1 "$B/l1-cells.txt")" = "L1 cells=88 same=88" ] &&
   [ "$(wc -l < "$B/l1-cells.txt")" = 1 ]; then
  echo "IDENTITY=PASS"; exit 0
fi
echo "IDENTITY=FAIL"; exit 1

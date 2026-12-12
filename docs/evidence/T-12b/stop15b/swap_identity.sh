#!/bin/bash
# T-12b stop 15b (NEXT 132; plan section 6): the swap's parts so far change no verdict. On a `git clone --shared` of
# HEAD, docs/evidence/T-12b/swap/swap.sh moves checker8/ into checker/, merges the run gate into host/evidence.py and
# host/a6_check.py (merge_host.py) and applies the 13 checker patches; then
#   1. A4 (docs/evidence/T-12b/a4_v8b.py, step 11b's comparison against the committed v8b list) with the swapped
#      checker as its v8 side: a folder whose checker8 is a link to the clone's checker/ (check.py resolves its own
#      path, so the clone's host/a6_check.py is the run gate); expected DIFF=0 LISTED=109, DIFF_V7=0 LISTED_V7=95,
#      LISTED_TOTAL=204 of 204 UNSEEN=0, exit 0, as at step 14j;
#   2. block L's L1 run (docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z/, remade as step 16 does) judged by
#      the swapped checker, its cells compared with step 16's committed report (step16/report-l1/*.json).
# checker-v7's side of A4 is a clone at the tag checker-v7. Writes only under build/t12b/stop15b/identity/ (removed
# first). Run from the repository root:
#   bash --norc docs/evidence/T-12b/stop15b/swap_identity.sh > docs/evidence/T-12b/stop15b/swap-identity.txt 2>&1
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "swap_identity: run it from the repository root" >&2; exit 1; }
B=build/t12b/stop15b/identity
python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$B"
mkdir -p -- "$B/view" "$B/tmp" "$B/runs"
[ -z "$(git status --porcelain -- checker checker8 host docs/evidence/T-12b/a4_v8b.py)" ] ||
  { echo "swap_identity: checker, checker8, host or A4's script differ from HEAD" >&2; exit 1; }
git diff --quiet -- docs/evidence/T-12b/swap && [ -z "$(git ls-files --others -- docs/evidence/T-12b/swap)" ] ||
  { echo "swap_identity: docs/evidence/T-12b/swap/ is not what the index holds" >&2; exit 1; }
HEAD_SHA=$(git rev-parse HEAD)
echo "# swap_identity.sh sha256 $(sha256sum < docs/evidence/T-12b/stop15b/swap_identity.sh | cut -c1-64);" \
  "HEAD $HEAD_SHA"
env -i PATH=/usr/bin:/bin git clone -q --shared . "$B/clone" || { echo "swap_identity: clone failed" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$B/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$B/v7-clone" checkout -q --detach checker-v7 ||
  { echo "swap_identity: the checker-v7 clone failed" >&2; exit 1; }
echo "# checker-v7 clone at $(env -i PATH=/usr/bin:/bin git -C "$B/v7-clone" rev-parse HEAD)"
echo "# swap.sh:"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 bash --norc docs/evidence/T-12b/swap/swap.sh "$B/clone" 2>&1 |
  sed 's/^/#   /'
[ "${PIPESTATUS[0]}" = 0 ] || { echo "swap_identity: swap.sh failed" >&2; exit 1; }
for f in checker/check.py checker/evidence_in.py checker/report.py host/a6_check.py host/evidence.py; do
  echo "#   swapped $(sha256sum "$B/clone/$f" | cut -c1-64)  $f"
done
ln -s ../clone/checker "$B/view/checker8"
echo "# 1. A4: env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12b/a4_v8b.py $B/a4 \\"
echo "#      --v7-root $B/v7-clone --v8-root $B/view"
env -i PATH=/usr/bin:/bin TMPDIR="$PWD/$B/tmp" python3 -I -B docs/evidence/T-12b/a4_v8b.py "$B/a4" \
  --v7-root "$B/v7-clone" --v8-root "$B/view" > "$B/a4.txt" 2>&1 < /dev/null
rc=$?
grep -E '^(DIFF|LISTED)|^LISTED_TOTAL' "$B/a4.txt"
echo "A4 exit=$rc"
echo "# 2. block L's L1 run, judged by the swapped checker"
cp -r -- docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z "$B/runs/lab-20261212T170149Z"
mv -- "$B/runs/lab-20261212T170149Z/serial-log.txt" "$B/runs/lab-20261212T170149Z/serial.log"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B "$B/clone/checker/check.py" matrix \
  "$B/runs/lab-20261212T170149Z" --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out "$B/l1" > "$B/l1.txt" 2>&1 < /dev/null
echo "L1 checker exit=$?"
python3 -I -B - "$B/l1" docs/evidence/T-12b/step16/report-l1 <<'EOF'
import glob, json, os, sys
new_dir, old_dir = sys.argv[1], sys.argv[2]
cells = same = 0
for path in sorted(glob.glob(os.path.join(old_dir, "*.json"))):
    old = json.load(open(path))
    new = json.load(open(os.path.join(new_dir, os.path.basename(path))))
    o = {r["rule"]: (r["applies"], r["verdict"]) for r in old["rules"]}
    n = {r["rule"]: (r["applies"], r["verdict"]) for r in new["rules"]}
    for k in o:
        cells += 1
        same += o[k] == n.get(k)
        if o[k] != n.get(k):
            print("L1 DIFF %s %s: step 16 %s, swapped %s" % (old["row"], k, o[k], n.get(k)))
print("L1 cells=%d same=%d" % (cells, same))
EOF

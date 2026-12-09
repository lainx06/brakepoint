#!/bin/bash
# r396_copy_record.sh: throwaway (T-12b, R396 item 3 = Q-S3-2 (a); NEXT 116 item 2): the record of t07_copy.py.
#   timeout 600 bash --norc docs/evidence/T-12b/r396_copy_record.sh
# In order, each child under env -i with PATH and HOME (and LC_ALL=C for A5) only:
#   red    a clone of HEAD in build/t12b/r396-rec/red with t07_copy.py copied in and staged, run with HOME set to a
#          planted home (build/t12b/r396-rec/home: the seven source files copied, one byte of T-07b's build record
#          changed): FAIL expected, naming that file's hash against the committed line;
#   green  the working tree, its copies removed first, HOME the real one: OK expected;
#   a5     the copies staged by path, then host/a5-check.sh (unchanged): its item lines, and per copy the A5 output
#          lines that name it outside the "git status --porcelain is empty" item (none expected). The SDP item needs
#          the SDP loaded; in the builder's session it reports QNX_HOST not set (UNVERIFIED here).
# Writes docs/evidence/T-12b/t07-records/ (the copies) and docs/evidence/T-12b/r396/{copy-red,copy-green,a5}.txt.
# The repository's absolute path is written `<repo>` and the home folder `~` in the records.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "r396_copy_record: run it from the repository root" >&2; exit 1; }
[ -n "${HOME:-}" ] && [ -d "$HOME" ] || { echo "r396_copy_record: HOME is not a folder" >&2; exit 1; }
OUT=docs/evidence/T-12b/r396
SCR=build/t12b/r396-rec
DEST=docs/evidence/T-12b/t07-records
COPY=docs/evidence/T-12b/t07_copy.py
mkdir -p "$OUT" "$SCR"
rm -rf -- "${SCR:?}/red" "${SCR:?}/home"
BASE=$(git rev-parse HEAD)
SRCS=(t07b-scratch/stop3/records/build-t07b.txt t07b-scratch/stop3/records/clone-ref-deploy-manifest.txt
      t07b-scratch/stop3/runs/t07bn-20261203T191251Z/run.txt t07b-scratch/stop3/runs/t07bt-20261203T191421Z/run.txt
      t07-scratch/stop1/records/build-t07.txt t07-scratch/stop1/records/clone-ref-deploy-manifest.txt
      t07-scratch/stop1/runs/t07n-20261202T000504Z/run.txt)
for s in "${SRCS[@]}"; do
  mkdir -p "$SCR/home/$(dirname "$s")"
  cp -- "$HOME/$s" "$SCR/home/$s" || { echo "r396_copy_record: cannot copy ~/$s" >&2; exit 1; }
done
# the planted change: the first byte of T-07b's build record ('b' of "build-t07b:") becomes 'B'
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import sys
p = sys.argv[1]
d = bytearray(open(p, "rb").read())
assert d[:1] == b"b", d[:1]
d[0:1] = b"B"
open(p, "wb").write(bytes(d))
' "$SCR/home/t07b-scratch/stop3/records/build-t07b.txt" || { echo "r396_copy_record: plant failed" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/red" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/red" checkout -q --detach "$BASE" ||
  { echo "r396_copy_record: the red clone failed" >&2; exit 1; }
cp -- "$COPY" "$SCR/red/$COPY"
env -i PATH=/usr/bin:/bin git -C "$SCR/red" add -- "$COPY" ||
  { echo "r396_copy_record: git add in the red clone failed" >&2; exit 1; }
head_lines() {
  echo "# base HEAD $BASE"
  for f in docs/evidence/T-12b/r396_copy_record.sh "$COPY" host/a5-check.sh; do
    echo "#   $(sha256sum "$f" | cut -c1-64)  $f"
  done
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"
}
{
  echo "# T-12b R396 item 3 red: t07_copy.py in a clone of HEAD, HOME a planted home whose T-07b build record has one"
  echo "# byte changed (expected: FAIL naming that file)"
  head_lines
  echo "# (cd $SCR/red && env -i PATH=/usr/bin:/bin HOME=<repo>/$SCR/home python3 -I -B $COPY)"
  (cd "$SCR/red" && env -i PATH=/usr/bin:/bin HOME="$PWD/../home" python3 -I -B "$COPY" 2>&1)
  echo "exit=$?"
} > "$OUT/copy-red.txt"
if [ -d "$DEST" ]; then
  rm -f -- "${DEST:?}"/*.txt
  rmdir -- "$DEST" || { echo "r396_copy_record: $DEST holds other files" >&2; exit 1; }
fi
{
  echo "# T-12b R396 item 3 green: t07_copy.py in the working tree, its copies removed first, HOME the real one"
  head_lines
  echo "# env -i PATH=/usr/bin:/bin HOME=~ python3 -I -B $COPY"
  env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B "$COPY" 2>&1
  echo "exit=$?"
  echo "# the copies (sha256, bytes):"
  for f in "$DEST"/*.txt; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f  $(wc -c < "$f") bytes"; done
} > "$OUT/copy-green.txt"
COPIES=("$DEST"/*.txt)
env -i PATH=/usr/bin:/bin git add -- "${COPIES[@]}" ||
  { echo "r396_copy_record: git add of the copies failed" >&2; exit 1; }
env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C timeout 300 bash --norc host/a5-check.sh > "$SCR/a5.txt" 2>&1
A5RC=$?
{
  echo "# T-12b R396 item 3: A5's searches (host/a5-check.sh, unchanged) with the copies staged"
  head_lines
  echo "# env -i PATH=/usr/bin:/bin HOME=~ LC_ALL=C bash --norc host/a5-check.sh   (exit=$A5RC)"
  echo "# its item lines:"
  grep -E '^(PASS|FAIL) ' "$SCR/a5.txt"
  grep -A1 -E '^FAIL  no tracked file is identical to an SDP file' "$SCR/a5.txt" | tail -n 1
  echo "# per copy, the A5 output lines that name it outside the 'git status --porcelain is empty' item:"
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import sys
lines = open(sys.argv[1], encoding="utf-8", errors="replace").read().split("\n")
item, outside = None, {p: 0 for p in sys.argv[2:]}
for line in lines:
    if line.startswith(("PASS ", "FAIL ")):
        item = line
    for p in outside:
        if p in line and not (item or "").startswith("FAIL  git status --porcelain is empty"):
            outside[p] += 1
for p, n in outside.items():
    print("A5_COPY %s outside_status_item=%d" % (p, n))
print("A5_COPIES=%s" % ("NONE_NAMED" if not any(outside.values()) else "NAMED"))
' "$SCR/a5.txt" "${COPIES[@]}"
} > "$OUT/a5.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo, home = os.getcwd(), sys.argv[1]
for f in sys.argv[2:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>").replace(home, "~"))
' "$HOME" "$OUT/copy-red.txt" "$OUT/copy-green.txt" "$OUT/a5.txt"
for f in copy-red copy-green a5; do
  echo "== $OUT/$f.txt"
  grep -E '^(t07_copy=|exit=|PAIR not|PASS |FAIL |A5_COPIES=|A5_COPY .*=[1-9])' "$OUT/$f.txt"
done

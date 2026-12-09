#!/bin/bash
# r397_a5_record.sh: throwaway (T-12b, NEXT 117 item 2; R392 item 7; R155 (b)): A5's item 4 (no absolute paths, login
# name or e-mail in tracked files) at HEAD and with this commit's exemption line.
#   timeout 600 bash --norc docs/evidence/T-12b/r397_a5_record.sh
#   red    in a clone of HEAD: host/a5-check.sh's item 4 FAILs, naming docs/evidence/T-12b/r396_copy_record.sh (193fc88;
#          its red's scratch folder named home under build/ matches the absolute-path pattern);
#   green  the same clone with the working tree's host/a5-exemptions.txt copied in and staged: item 4 PASS;
#   tree   the working tree with this commit's files staged: item 4 PASS, and no staged file named by any item.
# Only item lines (PASS/FAIL and the indented lines under them) are kept; items 1, 2 and the SDP item fail in any tree
# with staged changes or without the SDP, and are shown as they are. Writes docs/evidence/T-12b/r397/a5.txt.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "r397_a5_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/r397/a5.txt
SCR=build/t12b/r397-a5
CL="$SCR/clone"
mkdir -p "$SCR"
rm -rf -- "${CL:?}"
BASE=$(git rev-parse HEAD)
git clone -q --no-hardlinks . "$CL" || { echo "r397_a5_record: clone failed" >&2; exit 1; }
A5=(env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc host/a5-check.sh)
A5_TEXT='env -i PATH=/usr/bin:/bin HOME=~ bash --norc host/a5-check.sh'   # HOME's value is never written
keep() { grep -E '^(PASS|FAIL)|^      ' | grep -v -E '^      [ AMDR?]{2} ' ; }
{
  echo "# base HEAD $BASE"
  echo "# red: a clone of HEAD; (cd <clone> && $A5_TEXT)"
  (cd "$CL" && "${A5[@]}" 2>&1 | keep; echo "exit=${PIPESTATUS[0]}")
  cp -- host/a5-exemptions.txt "$CL/host/a5-exemptions.txt" && (cd "$CL" && git add -- host/a5-exemptions.txt)
  echo "# green: the same clone with the tree's host/a5-exemptions.txt staged (sha256 $(sha256sum \
host/a5-exemptions.txt | cut -c1-64))"
  (cd "$CL" && "${A5[@]}" 2>&1 | keep; echo "exit=${PIPESTATUS[0]}")
  echo "# tree: the working tree with this commit's files staged; staged files named under any item:"
  "${A5[@]}" > "$SCR/tree.txt" 2>&1
  echo "exit=$?"
  grep -E '^(PASS|FAIL)' "$SCR/tree.txt"
  git diff --cached --name-only > "$SCR/staged.txt"
  echo "staged=$(grep -c . "$SCR/staged.txt") named_by_a_search=$(grep -v -E '^      [ AMDR?]{2} |tracked_blob ' \
"$SCR/tree.txt" | grep -c -F -f "$SCR/staged.txt")"
} > "$OUT" 2>&1
rm -rf -- "${CL:?}"
grep -E '^(# (red|green|tree)|FAIL  no absolute|PASS  no absolute|staged=)' "$OUT"

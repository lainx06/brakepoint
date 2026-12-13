#!/bin/bash
# step15_record.sh: T-12b plan step 15, the swap's remaining patches (NEXT 134; R410, R411; plan section 6).
# Run from the repository root with the step's files staged:
#   timeout 900 bash --norc docs/evidence/T-12b/step15_record.sh
# Writes docs/evidence/T-12b/step15/:
#   patches.txt   every patch of swap/patches/ with its sha256 and hunk count, and the swap's scripts' sha256;
#   reasons.txt   reasons.py check on swap/reasons.txt (wanted REASONS=PASS), then the same check on a copy of
#                 reasons.txt with one hunk's line taken out and on a copy of the patches with one patch added
#                 (wanted REASONS=FAIL both times);
#   apply.txt     swap.sh on a fresh `git clone --shared` of HEAD under build/t12b/step15-rec/ (the patches and
#                 scripts are this tree's staged ones): every patch applies, the clone's status is clean after its
#                 commit, and the clone holds none of the working names' files.
# The suite on the swapped clone and verify.sh there are the dry run's (swap/dryrun.sh), not this script's.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step15_record: run it from the repository root" >&2; exit 1; }
S=docs/evidence/T-12b/swap
OUT=docs/evidence/T-12b/step15
SCR=build/t12b/step15-rec
rm -rf -- "${SCR:?}"
mkdir -p "$OUT" "$SCR"
for f in "$S"/patches/*.diff "$S"/*.py "$S"/*.sh "$S"/reasons.txt "$S"/reasons-table.txt; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step15_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step15_record: $f differs from its staged copy" >&2; exit 1; }
done
{
  echo "# T-12b step 15: the swap's patches (ls $S/patches/*.diff), each with its sha256 and its hunks (lines"
  echo "# starting \"@@ \"), then the swap's scripts and lists"
  n=0; h=0
  for f in "$S"/patches/*.diff; do
    k=$(grep -c '^@@ ' "$f")
    echo "$(sha256sum < "$f" | cut -c1-64)  hunks=$k  ${f##*/}"
    n=$((n + 1)); h=$((h + k))
  done
  echo "PATCHES=$n HUNKS=$h"
  for f in "$S"/*.py "$S"/*.sh "$S"/reasons.txt "$S"/reasons-table.txt; do
    echo "$(sha256sum < "$f" | cut -c1-64)  ${f#"$S"/}"
  done
} > "$OUT/patches.txt" 2>&1
{
  echo "# T-12b step 15: every hunk of every patch has exactly one line of reasons"
  echo "\$ python3 -I -B $S/reasons.py check $S/patches $S/reasons.txt"
  python3 -I -B "$S/reasons.py" check "$S/patches" "$S/reasons.txt"
  echo "exit=$?"
  echo "# red 1: a copy of reasons.txt without its last hunk line"
  sed '$d' "$S/reasons.txt" > "$SCR/reasons-short.txt"
  echo "\$ python3 -I -B $S/reasons.py check $S/patches <copy without the last line>"
  python3 -I -B "$S/reasons.py" check "$S/patches" "$SCR/reasons-short.txt"
  echo "exit=$?"
  echo "# red 2: a copy of the patches with one more patch (a copy of the last, under another name)"
  mkdir -p "$SCR/patches" && cp -- "$S"/patches/*.diff "$SCR/patches/"
  cp -- "$S/patches/70-README.md.diff" "$SCR/patches/90-unlisted.diff"
  echo "\$ python3 -I -B $S/reasons.py check <copy with 90-unlisted.diff> $S/reasons.txt"
  python3 -I -B "$S/reasons.py" check "$SCR/patches" "$S/reasons.txt"
  echo "exit=$?"
} > "$OUT/reasons.txt" 2>&1
{
  echo "# T-12b step 15: swap.sh on a fresh git clone --shared of HEAD ($(git rev-parse HEAD)), with this tree's"
  echo "# staged patches and scripts (swap.sh sha256 $(sha256sum < "$S/swap.sh" | cut -c1-64))"
  env -i PATH=/usr/bin:/bin git clone -q --shared . "$SCR/clone" || echo "clone failed"
  env -i PATH=/usr/bin:/bin HOME="$PWD/$SCR" bash --norc "$S/swap.sh" "$SCR/clone" > "$SCR/swap.txt" 2>&1
  echo "swap.sh exit=$?"
  echo "patches applied: $(grep -c '^swap: applied ' "$SCR/swap.txt") of $(ls "$S"/patches/*.diff | wc -l)"
  tail -n 1 "$SCR/swap.txt" | sed 's/committed [0-9a-f]*/committed <a scratch commit>/'
  g() { env -i PATH=/usr/bin:/bin git -C "$SCR/clone" "$@"; }
  echo "clone status lines after the swap's commit: $(g status --porcelain | wc -l)"
  echo "files changed by the swap commit: $(g diff --name-only HEAD~1 HEAD | wc -l)"
  echo "working names left as paths (checker8/, evidence8.py, a6_forms8.py, checker-rules-v8.md): $(
    g ls-files | grep -c -E '^checker8/|evidence8\.py$|a6_forms8\.py$|checker-rules-v8\.md$')"
  echo "tests/baseline/ changed by the swap commit: $(
    g diff --name-only HEAD~1 HEAD -- tests/baseline | wc -l)"
} > "$OUT/apply.txt" 2>&1
tail -n 1 "$OUT/patches.txt" | head -c 300; grep -h '^REASONS=\|^exit=' "$OUT/reasons.txt" | tr '\n' ' '; echo
cut -c1-200 "$OUT/apply.txt"

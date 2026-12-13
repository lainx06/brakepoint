#!/bin/bash
# guard_facts.sh: throwaway, not product code (T-12c NEXT 137; R419 item 3: "The f2 script's guard may accept commits
# after 013d2b5 that change no file the image is built from ..., checked by script and shown red on a planted change
# to target/"). The planted changes are try-t12c-f.sh's (a trial repository). This script shows, on the real commits:
#   1. the guard's list against this repository: the paths HEAD changes since the built commit (the last commit that
#      changes checker/), counted by the list's entries; the old guard's command (only docs/evidence/T-12c/ allowed)
#      and the new one's, each with its exit (wanted: old 1, the refusal the f2 rerun would meet; new 0);
#   2. the files an image is built from, as the builds' own manifests record them (every src_blob and stage_blob
#      path of the fresh lab run's manifest and of the latest committed reference matrix run's): how many the list
#      allows to change (wanted 0);
#   3. the freeze check `make matrix-ctl` runs (host/freeze_check.py REPO CARD), in a scratch clone at the built
#      commit under build/t12c/guard-facts/ (removed first): as the tags are now (wanted: exit 1, the owner's f2
#      stop: checker_v7_changed_files=16), and with a clone-only annotated tag checker-v8 on the built commit
#      (wanted: exit 0, checker_v8=<the built commit>, checker_v8_changed_files=0). The clone-only tag says nothing
#      about the owner's tag; this repository's tags are compared before and after.
#   bash --norc docs/evidence/T-12c/guard_facts.sh > docs/evidence/T-12c/step3/guard-facts.txt
# Last line GUARD_FACTS=PASS (exit 0) or GUARD_FACTS=FAIL. It refuses once this repository has a tag checker-v8.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "GUARD_FACTS=FAIL run it from the repository root"; exit 1; }
E=docs/evidence/T-12c
W=build/t12c/guard-facts
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@" < /dev/null; }
die() { echo "GUARD_FACTS=FAIL $*"; exit 1; }
bad=0
want() { if [ "$2" = "$3" ]; then echo "   $1: $3 (as wanted)"; else echo "   $1: $3 (WANTED $2)"; bad=1; fi; }
[ -z "$(g tag -l checker-v8)" ] || die "this repository has a tag checker-v8"
tags_before=$(g for-each-ref refs/tags | sha256sum | cut -c1-64)
HEAD_SHA=$(g rev-parse HEAD)
BUILT=$(g log -1 --format=%H -- checker)
echo "# HEAD $HEAD_SHA; the built commit (the last that changes checker/) $BUILT"
for f in build-t12c-f.sh t12c-f-run.sh; do
  echo "# $f sha256 $(sha256sum < "$E/$f" | cut -c1-64); its AFTER_OK list: $(sed -n '/^AFTER_OK=(/,/)$/p' "$E/$f" | tr -d '\\\n' | tr -s ' ')"
done
a=$(sed -n '/^AFTER_OK=(/,/)$/p' "$E/build-t12c-f.sh"); b=$(sed -n '/^AFTER_OK=(/,/)$/p' "$E/t12c-f-run.sh")
want "the two scripts' lists are the same text" yes "$([ -n "$a" ] && [ "$a" = "$b" ] && echo yes || echo no)"
eval "$a"   # the build script's own AFTER_OK=(...) lines: the list used below is the scripts' text itself
want "the list's entries" 5 "${#AFTER_OK[@]}"
echo "== 1. the paths HEAD changes since the built commit"
names=$(g diff --name-only "$BUILT" "$HEAD_SHA") || die "git diff"
echo "   all: $(printf '%s\n' "$names" | grep -c .)"
for p in docs/evidence/ docs/tasks/ docs/verify-v8/ tests/baseline/verdicts.json tests/host/test_t12_readers.py; do
  echo "   $p: $(printf '%s\n' "$names" | grep -c -F -- "$p")"
done
g diff --quiet "$BUILT" "$HEAD_SHA" -- . ':(exclude)docs/evidence/T-12c'; want "the old guard's command (git diff --quiet BUILT HEAD -- . ':(exclude)docs/evidence/T-12c'), exit" 1 "$?"
echo "   the old guard's first path: $(g diff --name-only "$BUILT" "$HEAD_SHA" -- . ':(exclude)docs/evidence/T-12c' | head -n 1)"
g diff --quiet "$BUILT" "$HEAD_SHA" -- . "${AFTER_OK[@]}"; want "the new guard's command (git diff --quiet BUILT HEAD -- . the list), exit" 0 "$?"
echo "== 2. the files an image is built from, by the builds' manifests"
for m in "$E/runs/lab-20261213T210439Z/deploy-manifest.txt" \
         docs/evidence/T-12b/block-l/l2/matrix-reference-20261212T171023Z/deploy-manifest.txt; do
  [ -s "$m" ] || die "no manifest $m"
  paths=$(awk '($1 == "src_blob" || $1 == "stage_blob") && NF >= 4 {print $3}' "$m" | sort -u)
  n=$(printf '%s\n' "$paths" | grep -c .)
  hit=$(printf '%s\n' "$paths" | grep -c -E '^(docs/evidence/|docs/tasks/|docs/verify-v8/|tests/baseline/verdicts\.json$|tests/host/test_t12_readers\.py$)')
  echo "   $m: $n source and staged paths (by top folder: $(printf '%s\n' "$paths" | cut -d/ -f1 | sort | uniq -c | awk '{printf "%s %s; ", $2, $1}'))"
  want "   of them the list allows to change" 0 "$hit"
  [ "$n" -ge 50 ] || { echo "   fewer than 50 paths read from the manifest"; bad=1; }
done
echo "== 3. the freeze check of make matrix-ctl, in a scratch clone at the built commit"
rm -rf -- "${W:?}"
mkdir -p -- "$W/home" || die "mkdir"
HM=$PWD/$W/home
c() { env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 git -C "$W/clone" "$@" < /dev/null; }
g clone -q . "$W/clone" && c checkout -q --detach "$BUILT" || die "clone"
want "the clone's locks/card" T-12c "$(cat "$W/clone/locks/card")"
fc() { ( cd "$W/clone" && env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 python3 -I host/freeze_check.py "$PWD" T-12c ) < /dev/null 2>&1; }
out=$(fc); rc=$?
want "as the tags are now (newest checker-v7): exit" 1 "$rc"
printf '%s\n' "$out" | grep -v '^changed ' | sed 's/^/      /'
want "   its line checker_v7_changed_files" 16 "$(printf '%s\n' "$out" | sed -n 's/^checker_v7_changed_files=//p')"
c -c user.name=guard-facts -c user.email=guard-facts@invalid tag -a checker-v8 -m "clone-only tag (guard_facts.sh): not the owner's" "$BUILT" || die "tag in the clone"
out=$(fc); rc=$?
want "with a clone-only annotated tag checker-v8 on the built commit: exit" 0 "$rc"
printf '%s\n' "$out" | sed 's/^/      /'
want "   its line checker_v8" "$BUILT" "$(printf '%s\n' "$out" | sed -n 's/^checker_v8=//p')"
want "   its line checker_v8_changed_files" 0 "$(printf '%s\n' "$out" | sed -n 's/^checker_v8_changed_files=//p')"
want "this repository's tags before and after" same "$([ "$tags_before" = "$(g for-each-ref refs/tags | sha256sum | cut -c1-64)" ] && [ -z "$(g tag -l checker-v8)" ] && echo same || echo CHANGED)"
rm -rf -- "${W:?}"
[ $bad = 0 ] && { echo "GUARD_FACTS=PASS"; exit 0; }
echo "GUARD_FACTS=FAIL"; exit 1

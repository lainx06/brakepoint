#!/bin/bash
# swap_here_try.sh: throwaway, not product code (T-12c scope item 1): the tries of docs/evidence/T-12c/swap_here.sh's
# refusals, before it is used ("refuses anything but this repository with a clean tree"). Run from the repository
# root; writes only under build/t12c/swap-try/ (removed first) and, through swap_here.sh's rehearsals in each
# clone, under that clone's build/:
#   bash --norc docs/evidence/T-12c/swap_here_try.sh > docs/evidence/T-12c/step1/swap-here-try.txt 2>&1
#   1. a `git clone --shared` of HEAD, this tree's swap_here.sh and locks/card copied in: `apply` wanted exit 1,
#      refused for the alternates, the reflog, the hook and the tree, the clone's status and index tree unchanged;
#   2. a plain clone made to look like this repository (plant-2d checked out, this tree's swap_here.sh and
#      locks/card committed there, the hook installed, a clean tree): `apply` wanted exit 1 with exactly one
#      refusal, the reflog's, and the clone unchanged;
#   3. the same clone with one tracked file changed: two refusals (the reflog, the tree);
#   4. the same clone, clean again, with an untracked file under docs/evidence/reviews/raw/: one refusal (the
#      reflog); the raw file is listed as allowed;
#   4b. the same clone, the raw file gone, with a bytecode cache file in checker/ (ignored by git): two refusals
#      (the reflog, the file git does not track);
#   4c. the red of the fix after the first apply (step1/swap-apply-1.txt): a `git clone --shared` of HEAD given an
#      empty folder inside checker/ (as this tree has one), then T-12b's swap.sh itself, unchanged, whose `git mv
#      checker8 checker` is the line the first swap_here.sh had: wanted exit 1 at patch 10-checker-check.py.diff,
#      with checker8's files moved inside checker/. swap_here.sh's steps on such a clone are part 5's rehearsal B;
#   5. this repository as it is now: `check` (it changes nothing here); its lines are printed, and what is wanted
#      depends on the moment: before the commit that holds swap_here.sh the tree is not clean (CHECK=REFUSED);
#      on a clean tree after it, CHECK=PASS.
# Last line: TRY=PASS (<n> of <n> as wanted) or TRY=FAIL.
set -u
[ -f docs/tasks/T-12c.md ] && [ -d .git ] || { echo "swap_here_try: run it from the repository root" >&2; exit 1; }
[ $# = 0 ] || { echo "swap_here_try: no arguments" >&2; exit 1; }
T=build/t12c/swap-try
SH=docs/evidence/T-12c/swap_here.sh
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
n_ok=0; n_all=0; failed=""
expect() {   # expect NAME WANT_REGEX GOT
  local hit
  n_all=$((n_all + 1))
  if printf '%s\n' "$3" | grep -q -E -- "$2"; then hit=yes; n_ok=$((n_ok + 1)); else hit=no; failed="$failed $1"; fi
  printf '   %s: want /%s/ got [%s] match=%s\n' "$1" "$2" "$3" "$hit"
}
state() { echo "$(g -C "$1" status --porcelain | sha256sum | cut -c1-16) $(g -C "$1" write-tree)"; }
run_in() {   # run_in CLONE MODE OUT: swap_here.sh MODE in CLONE; prints its exit status
  ( cd "$1" && env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 timeout 300 bash --norc "$SH" "$2" ) \
    > "$3" 2>&1 < /dev/null
  echo $?
}
rm -rf -- "${T:?}"
mkdir -p -- "$T"
HEAD_SHA=$(g rev-parse HEAD)
echo "swap_here_try: HEAD=$HEAD_SHA; swap_here.sh sha256 $(sha256sum < "$SH" | cut -c1-64);" \
  "this script $(sha256sum < docs/evidence/T-12c/swap_here_try.sh | cut -c1-64)"

echo "== 1. a git clone --shared of HEAD"
g clone -q --shared . "$T/shared" || { echo "clone failed"; exit 1; }
mkdir -p -- "$T/shared/docs/evidence/T-12c"
cp -- "$SH" "$T/shared/$SH"; echo T-12c > "$T/shared/locks/card"
s0=$(state "$T/shared")
rc=$(run_in "$T/shared" apply "$T/out1.txt")
grep -E '^REFUSED|^REFUSALS|^swap_here: apply refused' "$T/out1.txt" | sed 's/^/      /'
expect shared_rc '^1$' "$rc"
expect shared_alternates_count '^1$' "$(grep -c '^REFUSED: not this repository: a git clone --shared' "$T/out1.txt")"
expect shared_reflog '^1$' "$(grep -c "^REFUSED: not this repository: plant-2d's reflog holds 1 entries" "$T/out1.txt")"
expect shared_hook '^1$' "$(grep -c '^REFUSED: not this repository: .git/hooks/post-commit' "$T/out1.txt")"
expect shared_tree '^1$' "$(grep -c '^REFUSED: the tree is not clean' "$T/out1.txt")"
expect shared_last '^swap_here: apply refused; nothing was changed$' "$(tail -n 1 "$T/out1.txt")"
expect shared_unchanged '^same$' "$([ "$(state "$T/shared")" = "$s0" ] && echo same || echo CHANGED)"
expect shared_no_rehearsal '^absent$' "$([ -e "$T/shared/build/t12c/swap" ] && echo present || echo absent)"

echo "== 2. a plain clone made to look like this repository"
g clone -q --no-hardlinks . "$T/plain" || { echo "clone failed"; exit 1; }
mkdir -p -- "$T/plain/docs/evidence/T-12c"
cp -- "$SH" "$T/plain/$SH"; echo T-12c > "$T/plain/locks/card"
g -C "$T/plain" add -- "$SH" locks/card
g -C "$T/plain" -c user.name=swap-try -c user.email=swap@invalid commit -q --no-verify \
  -m "try: swap_here.sh and locks/card (this clone only)" || { echo "commit failed"; exit 1; }
install -m 755 -- tools/loop/post-commit "$T/plain/.git/hooks/post-commit"
echo "   the clone: branch $(g -C "$T/plain" symbolic-ref -q --short HEAD), status lines" \
  "$(g -C "$T/plain" status --porcelain | wc -l), reflog entries $(g -C "$T/plain" reflog show plant-2d | wc -l)"
s0=$(state "$T/plain")
rc=$(run_in "$T/plain" apply "$T/out2.txt")
grep -E '^REFUSED|^REFUSALS|^swap_here: apply refused' "$T/out2.txt" | sed 's/^/      /'
expect plain_rc '^1$' "$rc"
expect plain_refusals '^REFUSALS=1$' "$(grep '^REFUSALS=' "$T/out2.txt")"
expect plain_reflog "^REFUSED: not this repository: plant-2d's reflog holds 2 entries" "$(grep '^REFUSED' "$T/out2.txt")"
expect plain_unchanged '^same$' "$([ "$(state "$T/plain")" = "$s0" ] && echo same || echo CHANGED)"
expect plain_checker8_there '^yes$' "$([ -f "$T/plain/checker8/check.py" ] && echo yes || echo no)"

echo "== 3. the same clone with one tracked file changed"
echo "# a try's line" >> "$T/plain/README.md"
rc=$(run_in "$T/plain" apply "$T/out3.txt")
grep -E '^REFUSED|^REFUSALS' "$T/out3.txt" | sed 's/^/      /'
expect dirty_rc '^1$' "$rc"
expect dirty_refusals '^REFUSALS=2$' "$(grep '^REFUSALS=' "$T/out3.txt")"
expect dirty_tree '^REFUSED: the tree is not clean: 1 status line\(s\) outside docs/evidence/reviews/raw/:  M README.md;$' "$(grep '^REFUSED: the tree' "$T/out3.txt")"
g -C "$T/plain" checkout -q -- README.md

echo "== 4. the same clone, clean, with an untracked file under docs/evidence/reviews/raw/"
mkdir -p -- "$T/plain/docs/evidence/reviews/raw/try-r1"
echo "a try's file" > "$T/plain/docs/evidence/reviews/raw/try-r1/note.txt"
rc=$(run_in "$T/plain" apply "$T/out4.txt")
grep -E '^REFUSED|^REFUSALS|^untracked|^   \?\?' "$T/out4.txt" | sed 's/^/      /'
expect raw_rc '^1$' "$rc"
expect raw_refusals '^REFUSALS=1$' "$(grep '^REFUSALS=' "$T/out4.txt")"
expect raw_listed '^untracked under docs/evidence/reviews/raw/ \(allowed, not the swap.s\): 1$' "$(grep '^untracked under' "$T/out4.txt")"

echo "== 4b. the same clone with an ignored bytecode cache file in checker/"
rm -rf -- "${T:?}/plain/docs/evidence/reviews/raw/try-r1"
mkdir -p -- "$T/plain/checker/__pycache__"
echo "a try's file" > "$T/plain/checker/__pycache__/check.cpython-312.pyc"
echo "   the clone's status lines with the cache file there: $(g -C "$T/plain" status --porcelain | wc -l)"
rc=$(run_in "$T/plain" apply "$T/out4b.txt")
grep -E '^REFUSED|^REFUSALS' "$T/out4b.txt" | sed 's/^/      /'
expect cache_rc '^1$' "$rc"
expect cache_refusals '^REFUSALS=2$' "$(grep '^REFUSALS=' "$T/out4b.txt")"
expect cache_named '^REFUSED: checker/ or checker8/ holds 1 file\(s\) git does not track: checker/__pycache__/check.cpython-312.pyc;$' "$(grep '^REFUSED: checker/' "$T/out4b.txt")"

echo "== 4c. the red: T-12b's swap.sh on a shared clone with an empty folder inside checker/"
g clone -q --shared . "$T/red" || { echo "clone failed"; exit 1; }
mkdir -p -- "$T/red/checker/.claude/.cc-writes"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 bash --norc docs/evidence/T-12b/swap/swap.sh "$T/red" \
  > "$T/out4c.txt" 2>&1 < /dev/null
rc=$?
tail -n 3 "$T/out4c.txt" | sed 's/^/      /'
expect red_rc '^1$' "$rc"
expect red_where '^swap: patch 10-checker-check.py.diff does not apply$' "$(tail -n 1 "$T/out4c.txt")"
expect red_moved_inside '^yes$' "$([ -f "$T/red/checker/checker8/check.py" ] && echo yes || echo no)"

echo "== 5. this repository as it is now: check"
s0="$(g status --porcelain | sha256sum | cut -c1-16) $(g for-each-ref | sha256sum | cut -c1-16)"
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 timeout 600 bash --norc "$SH" check > "$T/out5.txt" 2>&1 < /dev/null
rc=$?
sed 's/^/      /' "$T/out5.txt"
s1="$(g status --porcelain | sha256sum | cut -c1-16) $(g for-each-ref | sha256sum | cut -c1-16)"
expect here_identity_passes '^0$' "$(grep -c '^REFUSED: not this repository' "$T/out5.txt")"
expect here_rehearsal '^REHEARSAL=PASS \(tree A = tree B\)$' "$(grep '^REHEARSAL=' "$T/out5.txt")"
expect here_empty_folder_rehearsed '^rehearsal B: empty folders .* made in its clone first: checker/[.A-Za-z0-9/_-]+' "$(grep '^rehearsal B: empty folders' "$T/out5.txt")"
expect here_last "^(rc=0 CHECK=PASS \(apply would go on\)|rc=1 CHECK=REFUSED \([0-9]+ refusal\(s\); apply would change nothing\))\$" "rc=$rc $(tail -n 1 "$T/out5.txt")"
expect here_unchanged '^same$' "$([ "$s0" = "$s1" ] && echo same || echo CHANGED)"

if [ "$n_ok" = "$n_all" ]; then echo "TRY=PASS ($n_ok of $n_all as wanted)"; exit 0; fi
echo "TRY=FAIL ($n_ok of $n_all as wanted; not as wanted:$failed)"; exit 1

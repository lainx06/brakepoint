#!/bin/bash
# swap_here.sh: throwaway, not product code (T-12c scope item 1; R414 item 6; T-12b report, freeze checklist items
# 3-4: "swap.sh itself refuses anything but a scratch clone, so its steps are done by ... a ruled variant of it").
# docs/evidence/T-12b/swap/swap.sh's steps on this repository itself, staged and NOT committed (the suite runs on
# the staged tree first; the commit is a separate step). It refuses anything but this repository with a clean tree.
#   bash --norc docs/evidence/T-12c/swap_here.sh check     the checks and both rehearsals; nothing here is changed
#   bash --norc docs/evidence/T-12c/swap_here.sh apply     the same, then the steps here, staged
# The checks (every one is printed; `apply` goes on only when none refuses):
#   this repository, not a clone of it: .git is a folder whose objects/info/alternates names no other repository
#     (this repository holds that file, empty, so T-12b's swap.sh, which asks only whether the file exists, would
#     not have refused it); the branch plant-2d is checked out and its reflog holds at least 100 entries (a clone's
#     starts at one); .git/hooks/post-commit is tools/loop/post-commit (the owner's installed hook; a clone has
#     none); the tag checker-v7 exists, the tag checker-v8 does not;
#   locks/card is T-12c; checker8/, host/evidence8.py, host/a6_forms8.py and docs/checker-rules-v8.md are there (the
#     swap has not been done); checker/ and checker8/ hold no file git does not track, ignored ones included (a
#     bytecode cache left in checker/ would sit beside checker-v8's sources after the moves);
#   a clean tree: `git status --porcelain` prints nothing, but untracked files under docs/evidence/reviews/raw/ (a
#     review round's raw folder, the owner's to commit; each is listed);
#   the swap's parts are the committed ones: docs/evidence/T-12b/swap/ equals HEAD's, swap.sh and merge_host.py have
#     the sha256 pinned below, 66 patches, reasons.py check prints REASONS=PASS.
# The rehearsals, under build/t12c/swap/ (removed first), each on a `git clone --shared` of HEAD:
#   A  T-12b's swap.sh itself, unchanged: its one commit's tree;
#   B  this script's own steps() (the lines `apply` runs here), then a commit in the clone: its tree. Before the
#      steps the clone is given every empty folder this tree holds under checker/ and checker8/ (git lists no empty
#      folder, so a clone has none): this tree's checker/ holds one that is not this card's to remove, and a folder
#      that is still there after `git rm -r checker` is what stopped the first apply (step1/swap-apply-1.txt:
#      `git mv checker8 checker` then moves checker8 inside it). So steps() moves checker8's files one by one.
# Wanted: tree A = tree B. `apply` then runs steps() here and wants `git write-tree` = tree A, no unstaged change
# and the same untracked list as before. Every git runs under env -i with PATH, HOME and LANG only.
# Exit 0: check with no refusal and equal trees; apply with the index's tree equal to tree A. Else 1.
# If `apply` stops after its steps began, the index holds part of the swap: nothing is committed, and the script
# prints the one command that puts the index and tree back to HEAD (the tree was clean, so it discards the steps only).
set -u
MODE=${1:-}
case $MODE in check|apply) ;; *) echo "swap_here: usage: swap_here.sh check|apply" >&2; exit 1 ;; esac
[ $# = 1 ] || { echo "swap_here: usage: swap_here.sh check|apply" >&2; exit 1; }
[ -f docs/tasks/T-12c.md ] && [ -f docs/evidence/T-12c/swap_here.sh ] && [ -e .git ] ||
  { echo "swap_here: run it from the repository root" >&2; exit 1; }
SWAP=docs/evidence/T-12b/swap
B=build/t12c/swap
SWAP_SH_SHA=6f428d1f8e3416ddf80266f7790ba5f3b7849dff55e0ac5bab05f4fd9b06e835
MERGE_SHA=9b1deba247af0c44ddf1ba36866514fa1ce08e896bab059eabc60e085dbb9d47
RAW=docs/evidence/reviews/raw/
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
n_ref=0
refuse() { n_ref=$((n_ref + 1)); echo "REFUSED: $*"; }

steps() {   # steps SWAP_DIR: swap.sh's steps 1-3 in the current folder (a repository root), staged, not committed
  local s=$1 p
  g rm -r -q -- checker || { echo "steps: git rm checker"; return 1; }
  # swap.sh has `git mv checker8 checker` here; file by file gives the same index whether or not a folder checker/
  # is still there (an untracked empty folder inside it keeps it)
  mkdir -p -- checker || { echo "steps: mkdir checker"; return 1; }
  for p in $(g ls-files -- checker8); do
    [[ $p =~ ^checker8/[A-Za-z0-9_.]+$ ]] || { echo "steps: unexpected path $p under checker8/"; return 1; }
    g mv -- "$p" "checker/${p#checker8/}" || { echo "steps: git mv $p"; return 1; }
  done
  if [ -d checker8 ]; then rmdir -- checker8 2> /dev/null; fi
  [ ! -e checker8 ] || { echo "steps: checker8/ is still there (it holds something git does not track)"; return 1; }
  g rm -q -- docs/checker-rules.md || { echo "steps: git rm docs/checker-rules.md"; return 1; }
  g mv -- docs/checker-rules-v8.md docs/checker-rules.md ||
    { echo "steps: git mv docs/checker-rules-v8.md"; return 1; }
  env -i PATH=/usr/bin:/bin LANG=C.UTF-8 python3 -I -B "$s/merge_host.py" . < /dev/null ||
    { echo "steps: merge_host.py"; return 1; }
  g rm -q -- host/evidence8.py host/a6_forms8.py || { echo "steps: git rm the v8 host files"; return 1; }
  g add -- host/evidence.py host/a6_check.py || { echo "steps: git add the merged host files"; return 1; }
  for p in "$s"/patches/*.diff; do
    [ -e "$p" ] || continue
    g apply --index --check -- "$p" || { echo "steps: patch ${p##*/} does not apply"; return 1; }
    g apply --index -- "$p" || { echo "steps: patch ${p##*/} failed"; return 1; }
    echo "steps: applied ${p##*/}"
  done
}

HEAD_SHA=$(g rev-parse HEAD) || { echo "swap_here: no HEAD" >&2; exit 1; }
echo "# swap_here.sh $MODE; sha256 $(sha256sum < docs/evidence/T-12c/swap_here.sh | cut -c1-64); HEAD $HEAD_SHA"

# ---- the checks
[ -d .git ] || refuse "not this repository: .git is not a folder (a worktree or a submodule)"
[ ! -s .git/objects/info/alternates ] ||
  refuse "not this repository: a git clone --shared (objects/info/alternates names another repository)"
br=$(g symbolic-ref -q --short HEAD)
[ "$br" = plant-2d ] ||
  refuse "not this repository's state: the branch checked out is '${br:-none (detached)}', not plant-2d"
rl=$(g reflog show plant-2d 2> /dev/null | wc -l)
[ "$rl" -ge 100 ] || refuse "not this repository: plant-2d's reflog holds $rl entries (a clone's starts at one)"
[ -f .git/hooks/post-commit ] && cmp -s .git/hooks/post-commit tools/loop/post-commit ||
  refuse "not this repository: .git/hooks/post-commit is not tools/loop/post-commit (the owner's installed hook)"
[ -n "$(g tag -l checker-v7)" ] || refuse "no tag checker-v7"
[ -z "$(g tag -l checker-v8)" ] || refuse "a tag checker-v8 exists already"
[ "$(cat locks/card 2> /dev/null)" = T-12c ] || refuse "locks/card is not T-12c"
for f in checker8/check.py host/evidence8.py host/a6_forms8.py docs/checker-rules-v8.md checker/check.py; do
  [ -f "$f" ] || refuse "$f is missing (the swap was done already, or this is another tree)"
done
extra=$(g ls-files --others -- checker checker8)
[ -z "$extra" ] || refuse "checker/ or checker8/ holds $(printf '%s\n' "$extra" | wc -l) file(s) git does not track:" \
  "$(printf '%s\n' "$extra" | head -n 5 | tr '\n' ';')"
status=$(g status --porcelain)
raw=$(printf '%s\n' "$status" | grep -F -- "?? $RAW" || true)
other=$(printf '%s\n' "$status" | grep -v -F -- "?? $RAW" | grep . || true)
[ -z "$other" ] || refuse "the tree is not clean: $(printf '%s\n' "$other" | wc -l) status line(s) outside $RAW:" \
  "$(printf '%s\n' "$other" | head -n 5 | tr '\n' ';')"
echo "untracked under $RAW (allowed, not the swap's): $(printf '%s\n' "$raw" | grep -c . || true)"
printf '%s\n' "$raw" | grep . | sed 's/^/   /'
g diff --quiet HEAD -- "$SWAP" && [ -z "$(g ls-files --others -- "$SWAP")" ] ||
  refuse "$SWAP is not HEAD's (a changed or an untracked file)"
[ "$(sha256sum < "$SWAP/swap.sh" | cut -c1-64)" = "$SWAP_SH_SHA" ] || refuse "swap.sh is not the pinned file"
[ "$(sha256sum < "$SWAP/merge_host.py" | cut -c1-64)" = "$MERGE_SHA" ] || refuse "merge_host.py is not the pinned file"
np=$(ls "$SWAP"/patches/*.diff 2> /dev/null | wc -l)
[ "$np" = 66 ] || refuse "$np patches, not 66"
rs=$(env -i PATH=/usr/bin:/bin LANG=C.UTF-8 python3 -I -B "$SWAP/reasons.py" check "$SWAP/patches" \
  "$SWAP/reasons.txt" < /dev/null 2>&1 | tail -n 1)
case $rs in "REASONS=PASS "*) ;; *) refuse "reasons.py check: $rs" ;; esac
echo "patches=$np; $rs"
echo "REFUSALS=$n_ref"
if [ "$MODE" = apply ] && [ "$n_ref" != 0 ]; then echo "swap_here: apply refused; nothing was changed"; exit 1; fi

# ---- the rehearsals (scratch clones under build/; nothing here is changed)
rm -rf -- "${B:?}"
mkdir -p -- "$B" || { echo "swap_here: cannot make $B"; exit 1; }
before=$(g status --porcelain | sha256sum | cut -c1-64); refs_before=$(g for-each-ref | sha256sum | cut -c1-64)
for k in a b; do
  g clone -q --shared . "$B/clone-$k" && g -C "$B/clone-$k" checkout -q --detach "$HEAD_SHA" ||
    { echo "swap_here: rehearsal $k: clone failed"; exit 1; }
done
env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 bash --norc "$SWAP/swap.sh" "$B/clone-a" \
  > "$B/rehearsal-a.txt" 2>&1 < /dev/null ||
  { tail -n 3 "$B/rehearsal-a.txt"; echo "swap_here: rehearsal A (swap.sh) failed"; exit 1; }
TREE_A=$(g -C "$B/clone-a" rev-parse 'HEAD^{tree}')
na=$(grep -c '^swap: applied ' "$B/rehearsal-a.txt")
echo "rehearsal A (T-12b's swap.sh on a scratch clone): $na patches applied, tree $TREE_A"
SWAP_ABS=$PWD/$SWAP
empties=$(find checker checker8 -mindepth 1 -type d -empty 2> /dev/null | sort)
for d in $empties; do mkdir -p -- "$B/clone-b/$d" || { echo "swap_here: rehearsal B: mkdir $d"; exit 1; }; done
echo "rehearsal B: empty folders of this tree's checker/ and checker8/ made in its clone first: $(echo $empties)"
( cd "$B/clone-b" && steps "$SWAP_ABS" ) > "$B/rehearsal-b.txt" 2>&1 < /dev/null ||
  { tail -n 3 "$B/rehearsal-b.txt"; echo "swap_here: rehearsal B (steps) failed"; exit 1; }
g -C "$B/clone-b" -c user.name=swap-rehearsal -c user.email=swap@invalid commit -q --no-verify \
  -m "rehearsal B: swap_here.sh's steps (scratch clone)" || { echo "swap_here: rehearsal B: commit failed"; exit 1; }
TREE_B=$(g -C "$B/clone-b" rev-parse 'HEAD^{tree}')
nb=$(grep -c '^steps: applied ' "$B/rehearsal-b.txt")
echo "rehearsal B (this script's steps on a scratch clone): $nb patches applied, tree $TREE_B"
echo "rehearsal B's clone after its commit: status lines $(g -C "$B/clone-b" status --porcelain | wc -l)"
after=$(g status --porcelain | sha256sum | cut -c1-64); refs_after=$(g for-each-ref | sha256sum | cut -c1-64)
same=yes; [ "$before" = "$after" ] && [ "$refs_before" = "$refs_after" ] || same=NO
echo "this repository's status and refs before and after the rehearsals: same=$same"
if [ "$TREE_A" != "$TREE_B" ] || [ $same != yes ]; then echo "REHEARSAL=FAIL"; exit 1; fi
echo "REHEARSAL=PASS (tree A = tree B)"
if [ "$MODE" = check ]; then
  [ "$n_ref" = 0 ] && { echo "CHECK=PASS (apply would go on)"; exit 0; }
  echo "CHECK=REFUSED ($n_ref refusal(s); apply would change nothing)"; exit 1
fi

# ---- apply: the steps here, staged, not committed
undo="git reset -q --hard $HEAD_SHA"
steps "$SWAP" > "$B/apply.txt" 2>&1 < /dev/null || {
  tail -n 3 "$B/apply.txt"
  echo "swap_here: APPLY STOPPED part way; nothing is committed; to put the index and tree back: $undo"
  exit 1
}
echo "apply: $(grep -c '^steps: applied ' "$B/apply.txt") patches applied here"
TREE_H=$(g write-tree)
echo "apply: the index's tree $TREE_H"
unstaged=$(g diff --name-only | wc -l)
status2=$(g status --porcelain)
raw2=$(printf '%s\n' "$status2" | grep -F -- "?? $RAW" || true)
other_untracked=$(printf '%s\n' "$status2" | grep '^??' | grep -v -F -- "?? $RAW" | wc -l)
staged=$(g diff --cached --name-only HEAD | wc -l)
echo "apply: staged paths $staged; unstaged changes $unstaged; untracked outside $RAW $other_untracked"
left=$(g ls-files | grep -c -E '^checker8/|evidence8\.py$|a6_forms8\.py$|checker-rules-v8\.md$')
echo "apply: working names left as paths: $left"
echo "apply: tests/baseline/ staged changes: $(g diff --cached --name-only HEAD -- tests/baseline | wc -l)"
if [ "$TREE_H" = "$TREE_A" ] && [ "$unstaged" = 0 ] && [ "$other_untracked" = 0 ] && [ "$raw2" = "$raw" ]; then
  echo "APPLY=PASS (the index's tree = tree A; nothing is committed: the suite comes next)"
  exit 0
fi
echo "APPLY=FAIL (nothing is committed; to put the index and tree back: $undo)"
exit 1

#!/bin/bash
# clone_suite.sh: throwaway, not product code (T-12c; R417 items 1 and 2: "the same commit's suite green in a
# scratch clone with a clone-only tag and records (never in this repository)"). From the swap to the owner's tag
# this repository's suite is red in the named tests, because verify.sh wants the tag checker-v8 and then the
# docs/verify-v8/ records, and both come only with the freeze. This script shows the suite of the same tree with
# both, IN A SCRATCH CLONE ONLY (R411 item 2's form; tag_facts.sh's state 2):
#   1. `git clone --shared .` under build/t12c/clone-NAME/ (refused if it exists), checked out at this repository's
#      HEAD; when the index holds staged changes (a commit about to be made), the clone gets one commit of the
#      index's tree on top of HEAD (git commit-tree in the clone), so the suite runs on what the commit will hold;
#      when the index is HEAD's, the clone is at HEAD itself: the same commit;
#   2. the tag checker-v8, in the clone only, at the clone's last commit that changes checker/ (where the owner's
#      tag will go, R417 item 4);
#   3. docs/verify-v8/<run>/ for every run of docs/verify-runs.txt (checker/check.py matrix in the clone, as
#      docs/evidence/T-12b/swap/dryrun.sh's stand-in makes them), committed in the clone on top;
#      from NEXT 137 on, when the tree itself tracks docs/verify-v8/ (the freeze's records, made by
#      verify_v8_make.sh), no stand-in is made: the tree's own records are what verify.sh compares with;
#   4. the suite in the clone: tools/loop/suite-par.py, or with the second word `close`, `make host-test` (serial);
#      then `make hero-test`; then `./verify.sh --evidence-only`.
#   timeout 3700 bash --norc docs/evidence/T-12c/clone_suite.sh NAME [close]     (NAME: a-z, 0-9 and -)
# It refuses a tree that is not swapped, a tracked file that differs from the index (the clone gets the index's
# tree), a tag checker-v8 in this repository (then the owner's tag exists and the suite runs here) and an SDP or
# make variable name in the shell (R311). Children get env -i with PATH, HOME (a folder made under the clone's
# scratch folder, with a made-up git identity), LANG and TMPDIR. This repository's status of tracked files, refs
# and tags are compared before and after. The whole outputs stay under build/ (they hold this machine's paths);
# this script prints result lines only. Last line: CLONE_SUITE=PASS (exit 0) or CLONE_SUITE=FAIL (exit 1).
# The stand-in tag and records say nothing about the owner's tag or the freeze's records: those are the freeze's.
set -u
N=${1:-}
MODE=${2:-par}
[[ $N =~ ^[a-z0-9][a-z0-9-]{0,20}$ ]] || { echo "clone_suite: give the run NAME (a-z, 0-9, -)" >&2; exit 1; }
case $MODE in par|close) ;; *) echo "clone_suite: the second word is close or nothing" >&2; exit 1 ;; esac
[ -f docs/tasks/T-12c.md ] && [ -f docs/evidence/T-12c/clone_suite.sh ] && [ -e .git ] ||
  { echo "clone_suite: run it from the repository root" >&2; exit 1; }
B=build/t12c/clone-$N
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
# this card's refs: the tags, plant-2d, master and the remote's; the second builder's branch (R416) and a review
# round's checkpoint refs live in the same repository and move while this runs
refs() { g for-each-ref refs/tags refs/heads/plant-2d refs/heads/master refs/remotes; }
die() { echo "clone_suite: $*"; echo "CLONE_SUITE=FAIL"; exit 1; }
[ ! -e "$B" ] || die "exists already: $B"
[ -z "$(g tag -l checker-v8)" ] || die "this repository has a tag checker-v8: the suite runs here, no clone-only tag"
[ ! -e checker8 ] && [ -f checker/check.py ] && [ ! -e host/evidence8.py ] || die "this tree is not swapped"
g diff --quiet || die "a tracked file differs from the index (the clone gets the index's tree)"
q=$(compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)')
[ "$q" = 0 ] || die "$q SDP or make variable name(s) set in this shell (R311): refused"
mkdir -p -- "$B/home" || die "cannot make $B"
BA=$PWD/$B
HM=$BA/home
CL=$BA/clone
before="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(refs | sha256sum | cut -c1-64)"
g config -f "$HM/.gitconfig" user.name clone-suite || die "git identity"
g config -f "$HM/.gitconfig" user.email clone-suite@invalid || die "git identity"
c() { env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 git -C "$CL" "$@"; }
E=(env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 TMPDIR="${TMPDIR:-/tmp}")
HEAD_SHA=$(g rev-parse HEAD) || die "no HEAD"
HEAD_TREE=$(g rev-parse 'HEAD^{tree}')
TREE=$(g write-tree) || die "git write-tree"
echo "# clone_suite.sh $N $MODE; sha256 $(sha256sum < docs/evidence/T-12c/clone_suite.sh | cut -c1-64)"
echo "# this repository: HEAD $HEAD_SHA (tree $HEAD_TREE); the index's tree $TREE; r311 names: $q"
g clone -q --shared . "$CL" && c checkout -q --detach "$HEAD_SHA" || die "clone"
if [ "$TREE" = "$HEAD_TREE" ]; then
  echo "the clone is at this repository's HEAD itself (the index is HEAD's): the same commit"
else
  base=$(c commit-tree "$TREE" -p "$HEAD_SHA" -m "clone_suite: the index's tree (scratch clone)") || die "commit-tree"
  c checkout -q --detach "$base" || die "checkout of the index's tree"
  echo "the clone holds one commit of the index's tree on top of HEAD (staged here, not committed here):" \
    "$(g diff --cached --name-only HEAD | wc -l) staged path(s)"
fi
[ "$(c rev-parse 'HEAD^{tree}')" = "$TREE" ] || die "the clone's tree is not the index's"
[ -z "$(c status --porcelain)" ] || die "the clone is not clean after its checkout"
TAGAT=$(c log -1 --format=%H -- checker)
[ -n "$TAGAT" ] || die "no commit changes checker/ in the clone"
c tag checker-v8 "$TAGAT" || die "tag in the clone"
echo "clone-only tag checker-v8 at the clone's last commit that changes checker/: $(c rev-list --count "$TAGAT..HEAD")" \
  "commit(s) before the clone's HEAD; that commit is this repository's HEAD: $([ "$TAGAT" = "$HEAD_SHA" ] && echo yes || echo no)"
n=0
OWN=no; [ -z "$(c ls-files -- docs/verify-v8 | head -n 1)" ] || OWN=yes   # NEXT 137: the tree's own records, once made
while read -r run rows rest; do
  case $run in ''|'#'*) continue ;; esac
  if [ $OWN = yes ]; then
    [ -n "$(c ls-files -- "docs/verify-v8/${run##*/}/matrix.json")" ] || die "the tree's docs/verify-v8 has no record of $run"
    n=$((n + 1)); continue
  fi
  ( cd "$CL" && "${E[@]}" python3 -I -B checker/check.py matrix "$run" --rows "$rows" \
      --out "docs/verify-v8/${run##*/}" > "$BA/v8-${run##*/}.txt" 2>&1 < /dev/null )
  rc=$?
  [ $rc -eq 0 ] || [ $rc -eq 3 ] || die "check.py matrix on $run: exit $rc"
  n=$((n + 1))
done < "$CL/docs/verify-runs.txt"
if [ $OWN = yes ]; then
  echo "docs/verify-v8 records: the tree's own, tracked in the clone's commit ($n runs; no stand-in made)"
else
  c add -- docs/verify-v8 || die "git add"
  c commit -q --no-verify -m "clone_suite: stand-in docs/verify-v8 records (scratch clone)" || die "commit"
  echo "stand-in docs/verify-v8 records made by the clone's checker: $n runs, committed in the clone on top"
fi
t0=$(date +%s)
if [ "$MODE" = close ]; then
  ( cd "$CL" && "${E[@]}" timeout --kill-after=60 3000 make host-test ) > "$B/host.txt" 2>&1 < /dev/null
  hrc=$?
  echo "host suite in the clone: make host-test (serial): exit=$hrc; seconds=$(($(date +%s) - t0))"
else
  ( cd "$CL" && "${E[@]}" timeout --kill-after=60 1800 python3 -I tools/loop/suite-par.py ) > "$B/host.txt" 2>&1 < /dev/null
  hrc=$?
  echo "host suite in the clone: tools/loop/suite-par.py (parallel): exit=$hrc; seconds=$(($(date +%s) - t0))"
fi
grep -E '^host-test( \(.*\))?: (PASS|FAIL)' "$B/host.txt" | cut -c1-300 | sed 's/^/   /'
nf=$(grep -c -E ' \.\.\. (FAIL|ERROR)$' "$B/host.txt")
echo "   result lines ending FAIL or ERROR: $nf"
grep -E ' \.\.\. (FAIL|ERROR)$' "$B/host.txt" | head -n 60 | cut -c1-200 | sed 's/^/      /'
echo "   tests run in all (the Ran lines added up): $(sed -n 's/^Ran \([0-9][0-9]*\) tests\{0,1\} in .*/\1/p' "$B/host.txt" | paste -sd+ | bc)"
np=$(grep -c -E '^host-test( \(.*\))?: PASS \(' "$B/host.txt")
nx=$(grep -c -E '^host-test( \(.*\))?: FAIL' "$B/host.txt")
( cd "$CL" && "${E[@]}" timeout --kill-after=30 600 make hero-test ) > "$B/hero.txt" 2>&1 < /dev/null
erc=$?
echo "make hero-test in the clone: exit=$erc $(grep -E '^hero-test: (PASS|FAIL)' "$B/hero.txt" | cut -c1-200)"
( cd "$CL" && "${E[@]}" timeout --kill-after=30 1800 bash verify.sh --evidence-only ) > "$B/verify.txt" 2>&1 < /dev/null
vrc=$?
ne=$(grep -c '  verdicts EQUAL  replay SAME$' "$B/verify.txt")
echo "./verify.sh --evidence-only in the clone: exit=$vrc; run lines ending verdicts EQUAL  replay SAME: $ne of $n"
grep '  planted edit \|  planted cut ' "$B/verify.txt" | cut -c1-200 | sed 's/^/   /'
k=$(timeout 10 dmesg 2> /dev/null)
[ -n "$k" ] || echo "r305: dmesg printed nothing (UNVERIFIED: no kernel log read)"
kf=$(printf '%s\n' "$k" | grep -c -i -E 'traps|segfault|general protection|fatal signal|i/o error|hardware error|mce')
[ -z "$k" ] || echo "r305: kernel log lines $(printf '%s\n' "$k" | grep -c ''), lines matching traps|segfault|general protection|fatal signal|i/o error|hardware error|mce: $kf"
after="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(refs | sha256sum | cut -c1-64)"
same=yes; [ "$before" = "$after" ] && [ -z "$(g tag -l checker-v8)" ] || same=NO
echo "this repository's tracked status and its tags, plant-2d, master and remote refs before and after: same=$same; tag checker-v8 here: $(g tag -l checker-v8 | wc -l)"
if [ $hrc = 0 ] && [ "$nf" = 0 ] && [ "$np" -ge 1 ] && [ "$nx" = 0 ] && [ $erc = 0 ] && [ $vrc = 0 ] &&
   [ "$ne" = "$n" ] && [ "$n" -ge 1 ] && [ $same = yes ] && [ -n "$k" ] && [ "$kf" = 0 ]; then
  echo "CLONE_SUITE=PASS"; exit 0
fi
echo "CLONE_SUITE=FAIL"; exit 1

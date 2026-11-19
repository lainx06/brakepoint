#!/bin/bash
# T-04d (R200; freeze-steps.md): the rehearsal of freeze-steps.md's code block in a throwaway clone. Runs in a plain shell
# from the repository root; writes only inside a folder from mktemp -d (printed as <mktemp -d>), deleted at the end.
# Nothing is committed in this repository and no tag is made.
#   docs/evidence/T-04d/freeze-trial.sh COMMIT   (COMMIT: the commit the owner will be on; the block is read from this
#                                                checkout's freeze-steps.md)
# Checks: the clone's tree is clean; the block, as written, prints lab_freeze=<COMMIT>, 0 lab files changed, the
# checker-v7 tag's commit, 0 checker files changed, exit 0, and no "changed" line; the scratch commit holds exactly the
# one record, one line, the 40-hex COMMIT.
set -u
C=${1:?usage: freeze-trial.sh COMMIT}
REPO=$(pwd -P)
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
G() { env $U git "$@"; }
fail=0
check() {   # check WHAT CONDITION-RESULT(0 = held)
  if [ "$2" = 0 ]; then echo "CHECK PASS $1"; else echo "CHECK FAIL $1"; fail=1; fi
}
DOC=docs/evidence/T-04d/freeze-steps.md
V7=$(G -C "$REPO" rev-parse --verify "refs/tags/checker-v7^{commit}") || exit 2
full=$(G -C "$REPO" rev-parse --verify "$C^{commit}") || exit 2
echo "COMMIT $full; checker-v7 $V7; the block from this checkout's $DOC (sha256 $(sha256sum < "$DOC" | cut -c1-16))"
G clone -q --no-hardlinks "$REPO" "$D/c" && G -C "$D/c" checkout -q -b scratch "$full" || exit 2
G -C "$D/c" config user.name scratch && G -C "$D/c" config user.email scratch@invalid || exit 2
[ -z "$(G -C "$D/c" status --porcelain)" ]; check "the clone's tree is clean at COMMIT" $?
awk '/^```/{n++; next} n % 2 == 1 {print > (dir "/block" (n + 1) / 2 ".sh")}' dir="$D" "$DOC"
nb=$(ls "$D"/block*.sh 2>/dev/null | wc -l)
[ "$nb" = 1 ]; check "freeze-steps.md has 1 code block" $?
echo "-- the commands run:"; cat "$D/block1.sh"
( cd "$D/c" && env $U bash "$D/block1.sh" ) > "$D/out.txt" 2>&1
echo "-- their output:"; sed -e "s#$D#<mktemp -d>#g" "$D/out.txt"
for want in "$full" "lab_freeze=$full" "lab_freeze_changed_files=0" "checker_v7=$V7" "checker_v7_changed_files=0" "exit=0"; do
  grep -qx -- "$want" "$D/out.txt"; check "the block prints: $want" $?
done
! grep -q '^changed ' "$D/out.txt"; check "no changed line" $?
[ "$(G -C "$D/c" diff --name-only HEAD~1 HEAD)" = "docs/evidence/T-04d/lab-freeze.txt" ]
check "the scratch commit adds exactly docs/evidence/T-04d/lab-freeze.txt" $?
[ "$(cat "$D/c/docs/evidence/T-04d/lab-freeze.txt")" = "$full" ] && [ "$(wc -l < "$D/c/docs/evidence/T-04d/lab-freeze.txt")" = 1 ]
check "the record is one line, COMMIT's 40-hex id" $?
echo "T-04d LAB_FREEZE 3 rehearsal: $([ "$fail" = 0 ] && echo 'every CHECK passed' || echo 'a CHECK failed')"
exit "$fail"

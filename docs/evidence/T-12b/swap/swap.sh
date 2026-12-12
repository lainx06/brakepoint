#!/bin/bash
# T-12b step 15 (plan section 6; R392 item 4, R410): the swap's moves, run on a scratch clone, never on the tree
# itself. CLONE must be a `git clone --shared` of the step's commit (its .git/objects/info/alternates exists) with
# a clean status. In order:
#   1. checker8/ becomes checker/ (checker-v7's files removed), docs/checker-rules-v8.md becomes docs/checker-rules.md;
#   2. host/evidence.py and host/a6_check.py take host/evidence8.py's and host/a6_forms8.py's code (merge_host.py),
#      and the two v8 files are removed;
#   3. every patch in patches/, in name order, applied with git apply --index (each refused unless it applies exactly);
#   4. one commit in the clone, so the suite's git-reading tests see the swap as the commit they read.
# Nothing is pushed or tagged; the clone is scratch. Exit 0 with its last line "swap: committed <sha>" or 1 with why.
#   bash --norc docs/evidence/T-12b/swap/swap.sh CLONE
set -u
CLONE=${1:?usage: swap.sh CLONE}
SWAP=$(cd -- "$(dirname -- "$0")" && pwd)
die() { echo "swap: $*" >&2; exit 1; }
[ -f "$CLONE/.git/objects/info/alternates" ] || die "$CLONE is not a git clone --shared (no objects/info/alternates)"
cd -- "$CLONE" || die "cannot enter $CLONE"
[ -z "$(git status --porcelain)" ] || die "the clone's status is not clean"
echo "swap: clone at $(git rev-parse HEAD)"
git rm -r -q -- checker || die "git rm checker"
git mv -- checker8 checker || die "git mv checker8 checker"
git rm -q -- docs/checker-rules.md || die "git rm docs/checker-rules.md"
git mv -- docs/checker-rules-v8.md docs/checker-rules.md || die "git mv docs/checker-rules-v8.md"
python3 -I -B "$SWAP/merge_host.py" . || die "merge_host.py"
git rm -q -- host/evidence8.py host/a6_forms8.py || die "git rm the v8 host files"
git add -- host/evidence.py host/a6_check.py || die "git add the merged host files"
for p in "$SWAP"/patches/*.diff; do
  [ -e "$p" ] || continue
  git apply --index --check -- "$p" || die "patch ${p##*/} does not apply"
  git apply --index -- "$p" || die "patch ${p##*/} failed"
  echo "swap: applied ${p##*/}"
done
git -c user.name=swap-dry-run -c user.email=swap@invalid commit -q --no-verify \
  -m "swap: T-12b step 15's parts applied (scratch clone)" || die "commit"
echo "swap: committed $(git rev-parse HEAD)"

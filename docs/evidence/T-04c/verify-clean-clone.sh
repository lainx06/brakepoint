#!/bin/bash
# T-04c card A5 (R152; plan.md section 3): ./verify.sh --evidence-only on a clean clone of COMMIT, with no QNX
# environment. A plain-shell script (it relies on no sandbox variable); the owner can run it again.
#
#   bash docs/evidence/T-04c/verify-clean-clone.sh COMMIT > docs/evidence/T-04c/verify-clean-clone.txt
#
# It clones this repository (tags included) into a folder from mktemp -d, checks out COMMIT, and runs verify.sh there
# under `env -i` (PATH=/usr/bin:/bin, a scratch HOME and TMPDIR; no QNX_HOST, QNX_TARGET or qcc). Then it prints
# verify.sh's exit status, the files left in its TMPDIR and the clone's `git status --porcelain --ignored` lines
# (both 0 when verify.sh wrote nothing outside its own temporary folder). The scratch folder is removed on exit; no
# absolute path is printed. Exit: verify.sh's own status (2 for bad arguments here).
set -u
cd "$(cd -- "$(dirname -- "$0")" && pwd -P)/../../.." || exit 2
if [ $# -ne 1 ]; then
  echo "usage: bash docs/evidence/T-04c/verify-clean-clone.sh COMMIT"
  exit 2
fi
for v in $(compgen -e); do
  case $v in GIT_*) unset "$v" ;; esac
done
c=$(git rev-parse --verify -q "$1^{commit}") || { echo "no such commit: $1"; exit 2; }
S=$(mktemp -d) || exit 2
trap 'rm -rf -- "${S:?}"' EXIT
git clone --quiet --no-local "$PWD" "$S/repo" || exit 2
git -C "$S/repo" checkout --quiet --detach "$c" || exit 2
mkdir -- "$S/home" "$S/tmp" || exit 2
echo "verify.sh on a clean clone of commit $c (git clone --no-local; tag checker-v6 in the clone:" \
  "$(git -C "$S/repo" rev-parse --verify -q 'refs/tags/checker-v6^{commit}' || echo none))"
echo "tools: $(python3 --version 2>&1); $(gcc --version | head -n 1); $(git --version)"
echo "command, in the clone: env -i PATH=/usr/bin:/bin HOME=<scratch>/home TMPDIR=<scratch>/tmp bash ./verify.sh" \
  "--evidence-only"
echo
(cd -- "$S/repo" && env -i PATH=/usr/bin:/bin HOME="$S/home" TMPDIR="$S/tmp" bash ./verify.sh --evidence-only \
  </dev/null 2>&1)
rc=$?
echo
echo "verify.sh exit status: $rc"
echo "files left in its TMPDIR: $(find "$S/tmp" -mindepth 1 | wc -l)"
echo "lines of git status --porcelain --ignored in the clone after the run: $(git -C "$S/repo" status --porcelain \
  --ignored | wc -l)"
exit $rc

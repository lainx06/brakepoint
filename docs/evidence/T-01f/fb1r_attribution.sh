#!/bin/bash
# T-01f plan section 2 (FB1r): the attribution run. In a clean clone of the start commit 214db3d, tools/loop/common.sh
# is replaced by the approved new one (R288: SHA-256 50ead59e..., the plan's draft in build/t01f/draft/tools/loop/),
# so loop_show no longer makes HOME sed program text; review.sh stays 214db3d's. FB1r must still fail with its marker:
# then review.sh 138 alone runs HOME as code. Runs FB1r only, under env -i with named variables (HOME and TMPDIR a
# mktemp -d folder outside the repository). Prints the clone's two tools/loop hashes and the test's result.
#   bash docs/evidence/T-01f/fb1r_attribution.sh > build/t01f/fb1r-attribution.txt 2>&1
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
NEW=build/t01f/draft/tools/loop/common.sh
[ "$(sha256sum < "$NEW" | cut -c1-64)" = 50ead59efc50e09405aab1f72d015eacf68c6d21ae7fe0ebdd0b2358f6609a94 ] \
  || { echo "attribution: $NEW is not the approved common.sh"; exit 2; }
B=build/t01f/attr
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B" || exit 2
T=$(mktemp -d) || exit 2
trap 'rm -rf -- "${T:?}"' EXIT
mkdir -- "$T/home" "$T/tmp" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet 214db3d || exit 2
cp -- "$NEW" "$B/repo/tools/loop/common.sh" || exit 2
mkdir -p -- "$B/repo/docs/evidence/T-01f/tools" || exit 2
cp -- docs/evidence/T-01f/tools/test_t01f_loop.py "$B/repo/docs/evidence/T-01f/tools/" || exit 2
echo "attribution: commit $(git -C "$B/repo" rev-parse HEAD), with the approved common.sh"
(cd -- "$B/repo" && sha256sum tools/loop/common.sh tools/loop/review.sh docs/evidence/T-01f/tools/test_t01f_loop.py)
(cd -- "$B/repo/docs/evidence/T-01f/tools" && env -i PATH=/usr/bin:/bin HOME="$T/home" LC_ALL=C TMPDIR="$T/tmp" timeout 600 \
   python3 -I -B -m unittest discover -v -s . -t . -p test_t01f_loop.py -k fb1r_review 2>&1 </dev/null; echo "unittest exit $?") \
   | python3 -I -c '
import sys
root, top = sys.argv[1:3]
sys.stdout.write(sys.stdin.read().replace(root, "<repo>").replace(top, "<mktemp>"))
' "$ROOT" "$T"
rm -rf -- "${B:?}/repo"

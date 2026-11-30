#!/bin/bash
# T-01g A3 (card A3: the T-01d Makefile test still lists exactly the seven inputs). T-01f's a3.sh
# (docs/evidence/T-01f/a3.sh) with T-01g's paths (build/t01g/a3/) and names; nothing else changed. The Makefile test of
# T-01d scope 7 (tests/host/test_t01d_makefile.py, M) prints the assignments without `override`, and they are the
# seven inputs; one plain `:=` seeded into a copy of the Makefile makes it fail, naming it. Usage, from the repository
# root:  bash docs/evidence/T-01g/a3.sh COMMIT
# In a fresh `git clone --no-local` of COMMIT under the fixed folder build/t01g/a3/ (removed at the end): the M test as
# committed, then the same test after `SEEDED := x` is appended to the clone's Makefile (the clone only; the seeded
# line is printed). The clone's path is written <clone> by a python3 -I step that gets it as data. The tests run under
# env -i with named variables, HOME and TMPDIR a `mktemp -d` folder outside the repository. Exit 0 when the first run
# passed and the seeded run failed naming SEEDED, 1 otherwise, 2 for bad arguments.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
C=$(git rev-parse --verify -q "${1:?usage: a3.sh COMMIT}^{commit}") || { echo "a3: no commit $1"; exit 2; }
B=build/t01g/a3
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B" || exit 2
H=$(mktemp -d) || exit 2   # the test's HOME and TMPDIR: outside the repository (T-04g lesson)
trap 'rm -rf -- "${H:?}"' EXIT
mkdir -- "$H/home" "$H/tmp" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
echo "T-01g A3: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) commit=$C; Makefile sha256 $(sha256sum < "$B/repo/Makefile" | cut -c1-64)"
echo "== 1. the M test on the Makefile as committed"
m1() { (cd -- "$B/repo" && env -i PATH=/usr/bin:/bin HOME="$H/home" LC_ALL=C TMPDIR="$H/tmp" timeout 600 \
           python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p test_t01d_makefile.py \
           -k test_m_only_the_inputs_lack_override 2>&1 </dev/null) \
         | python3 -I -c 'import sys; sys.stdout.write(sys.stdin.read().replace(sys.argv[1], "<clone>"))' "$ROOT/$B/repo"
       return "${PIPESTATUS[0]}"; }
m1; r1=$?
echo "== 1: unittest exit $r1"
printf 'SEEDED := x\n' >> "$B/repo/Makefile"
echo "== 2. the same test with one plain := appended to the clone's Makefile: $(tail -n 1 "$B/repo/Makefile")"
out=$(m1); r2=$?
printf '%s\n' "$out"
echo "== 2: unittest exit $r2"
rm -rf -- "${B:?}"
if [ "$r1" -eq 0 ] && [ "$r2" -ne 0 ] && printf '%s\n' "$out" | grep -q 'not the seven inputs: SEEDED'; then
  echo "A3 PASS: the list is the seven inputs, and the seeded plain := made the test fail naming SEEDED"; exit 0
fi
echo "A3 FAIL"; exit 1

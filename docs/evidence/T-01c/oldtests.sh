#!/bin/bash
# T-01c stop 3 (NEXT 18 step 3): the red commit's form of each existing test that changed after the red run, run on
# the green commit's code, to show which tests the green code made fail and why (stop-3.md section 3). Usage, from
# the repository root:
#   bash docs/evidence/T-01c/oldtests.sh RED GREEN
# A clean clone of GREEN in build/t01c/oldtests/clone (refused if build/t01c/oldtests exists); the RED commit's copies
# of the test files that differ between RED and GREEN are checked out over it (git checkout RED -- <files>), and each
# such file is run. Nothing outside build/t01c/oldtests/ is written. Git runs as /usr/bin/git without GIT_* variables
# or system and global configuration.
set -u
red=${1:?usage: oldtests.sh RED GREEN} green=${2:?usage: oldtests.sh RED GREEN}
self=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
root=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$root" || exit 2
out=build/t01c/oldtests
[ ! -e "$out" ] || { echo "refusing: $out exists"; exit 2; }
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
gitc() { env $U GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null /usr/bin/git "$@"; }
home() { sed -e "s#$HOME#~#g"; }
r=$(gitc rev-parse --verify "$red^{commit}") && g=$(gitc rev-parse --verify "$green^{commit}") || exit 2
mkdir -p "$out" || exit 2
c=$out/clone
{
  echo "# T-01c: the red commit's test files on the green commit's code, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "## red $r, green $g; oldtests.sh sha256 $(sha256sum "$self" | cut -d' ' -f1)"
  echo "## python3: $(python3 --version 2>&1); git: $(/usr/bin/git --version)"
  gitc clone -q --no-local . "$c" && gitc -C "$c" checkout -q --detach "$g" || { echo "clone=FAILED"; exit 2; }
  files=$(gitc diff --name-only "$r" "$g" -- 'tests/host/test_*.py')
  echo "## test files that differ between red and green: $(echo $files)"
  gitc -C "$c" checkout -q "$r" -- $files
  echo "## in the clone: HEAD $(gitc -C "$c" rev-parse HEAD); git status --porcelain: $(gitc -C "$c" status --porcelain | tr '\n' ' ')"
  for f in $files; do
    n=$(basename "$f" .py)
    echo "## command (in the clone): timeout 900 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p $n.py"
    ( cd "$c" && timeout 900 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p "$n.py" ) 2>&1 | home > "$out/$n.txt"
    rc=${PIPESTATUS[0]}
    echo "## $n exit=$rc $(grep -E '^Ran [0-9]+ tests? in' "$out/$n.txt" | tail -n 1) $(tail -n 1 "$out/$n.txt")"
    grep -E '^(FAIL|ERROR): ' "$out/$n.txt" | sed -e 's/^/   /'
  done
} 2>&1 | home > "$out/oldtests.txt"
cat "$out/oldtests.txt"

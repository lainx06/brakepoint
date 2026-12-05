#!/bin/bash --norc
# T-11 step 4 record (NEXT 99 item 2; R366 items 7 and 11, R369 items 1-3; CLAUDE.md: red then green, every claim with
# its command and output). Usage (repository root, a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step4/record.sh NAME
# NAME (a-z only) names the point in step 4 the record is made at; the plan of step 4 (docs/evidence/T-11/step4/
# notes.md) makes it at three: reda (the new tests in the tree, nothing else of step 4), redb (and the policy with
# T-11's part, T-07b's policy test still unchanged: R369 item 2's red) and green (every step 4 file). docs/evidence/
# T-11/step3c/record.sh's form with step 4's files and tests. Writes only build/t11/step4-NAME.txt and .raw (refused if
# either exists). Prints HEAD, the status of the step's files, the sha256 of every input (a missing file says so), the
# compiler's and Python's versions, then runs each test module below (the probe tests build their host programs fresh
# with gcc in a temporary folder), each with its exact command and exit code (unittest discover -v with tests/host as
# the top folder). The repository's absolute path and TMPDIR's value in the output are written <repo> and <tmpdir>,
# replaced as data by Python; the raw output stays in build/t11/step4-NAME.raw.
set -u
N=${1:-}
[[ $N =~ ^[a-z]{1,10}$ ]] || { echo "record: give NAME (reda, redb or green)" >&2; exit 2; }
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "record: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "record: TMPDIR is not a folder" >&2; exit 2; }
OUT=build/t11/step4-$N.txt
[ -e "$OUT" ] && { echo "record: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "record: exists already: $OUT.raw" >&2; exit 2; }
FILES="tests/host/test_t11_probes.py tests/host/t11_probe_shim.h tests/host/t11_probe_host.c
tests/host/test_t11_policy_part.py tests/host/test_t07b_policy_part.py tests/host/test_t11_docs.py
docs/evidence/T-11/probe-expect.txt target/tests/steer_probe.c target/tests/contract_probe.c target/tests/mono_ns.c
target/tests/fixtures-t11/d-long.scn target/tests/fixtures-t11/v5-1d.scn target/secpol/lab-policy.txt
docs/scenario-format.md docs/trace-format.md docs/isolation.md docs/evidence/T-11/stop-4/patch_4b_docs.txt
docs/evidence/T-11/step4/patch_4_docs.py docs/evidence/T-11/step4/patch_4_docs.txt docs/evidence/T-11/step4/record.sh"
{
  echo "T-11 step 4 record $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ git status --porcelain -- (the step's files)"
  git status --porcelain -- $FILES
  echo "\$ sha256sum (each input; a missing file says so)"
  for f in $FILES; do
    if [ -f "$f" ]; then sha256sum "$f"; else echo "missing $f"; fi
  done
  echo "gcc: $(gcc --version | head -1)"
  echo "python3: $(python3 --version 2>&1)"
  echo
  for t in test_t11_probes test_t11_policy_part test_t07b_policy_part test_t11_docs test_t17_grammar test_t03c_docs \
      test_fixtures; do
    U="python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p $t.py"
    echo "\$ $U"
    $U 2>&1
    echo "exit=$?"
    echo
  done
} > "$OUT.raw" 2>&1 < /dev/null
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "record: done; see $OUT"

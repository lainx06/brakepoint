#!/bin/bash
# T-04g A1 (plan.md 2.3, R272): run test files on a clean clone of COMMIT.
#
#   redgreen.sh LABEL COMMIT TESTFILE...     e.g. redgreen.sh red-8b44c09 8b44c09 tests/host/test_t04g_verify.py
#
# A fresh `git clone --no-local` of this repository under build/T-04g/<LABEL>/, checked out (detached) at COMMIT. A test
# file COMMIT holds is run as committed; one it lacks is copied in from this checkout (the red run: the new tests on the
# base code). It runs them there (`python3 -I -B -m unittest discover -v`, one file at a time), prints a header (the
# commit, each test file's SHA-256 and where it came from, the clone's `git status --porcelain`), then one line per
# test: its result and, for a failure, the first line of its message (each message starts with its tag). The full
# output goes to build/T-04g/<LABEL>/run.txt, with this checkout's path written <repo>. The clone is removed at the
# end. Exit: 0 when every test passed, 1 otherwise, 2 for bad arguments.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done   # digits included (R43)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
LABEL=${1:?usage: redgreen.sh LABEL COMMIT TESTFILE...}
case $LABEL in *[!a-z0-9-]*) echo "redgreen: LABEL is [a-z0-9-]"; exit 2 ;; esac
C=$(git rev-parse --verify -q "${2:?usage: redgreen.sh LABEL COMMIT TESTFILE...}^{commit}") || { echo "redgreen: no commit $2"; exit 2; }
shift 2
[ $# -gt 0 ] || { echo "redgreen: no test file"; exit 2; }
B=build/T-04g/$LABEL
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B/tmp" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
echo "T-04g redgreen $LABEL: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) commit=$C"
echo "tools: $(git --version); $(python3 --version 2>&1); $(gcc --version | head -n 1)"
for tf in "$@"; do
  if git cat-file -e "$C:$tf" 2>/dev/null; then
    from="as committed at ${C:0:7}"
  else
    [ -f "$tf" ] || { echo "redgreen: no $tf"; exit 2; }
    cp -- "$tf" "$B/repo/$tf" || exit 2
    from="copied in from this checkout (not in ${C:0:7})"
  fi
  echo "test file $tf: sha256 $(sha256sum < "$B/repo/$tf" | cut -c1-64), $from"
done
echo "the clone's git status --porcelain (only copied-in test files may show):"
git -C "$B/repo" status --porcelain | sed 's/^/  /'
rc=0
: > "$B/run.txt"
for tf in "$@"; do
  echo "== $tf" >> "$B/run.txt"
  (cd -- "$B/repo" && TMPDIR="$ROOT/$B/tmp" timeout 3000 python3 -I -B -m unittest discover -v -s tests/host \
     -p "$(basename -- "$tf")" -t tests/host </dev/null) >> "$B/run.txt" 2>&1
  r=$?
  echo "== $tf: unittest exit $r" >> "$B/run.txt"
  [ $r -eq 0 ] || rc=1
done
sed -i -e "s#$ROOT#<repo>#g" "$B/run.txt"
python3 -I - "$B/run.txt" <<'EOF'
import re, sys
text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
res = {}
for m in re.finditer(r"(?m)^(test_\w+) \([\w.]+\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR|skipped.*)$", text):
    res[m.group(1)] = m.group(2)
msg = {}
for m in re.finditer(r"(?ms)^(FAIL|ERROR): (test_\w+) \(.*?\n-{20,}\n(.*?)(?=^={20,}|^-{20,}\nRan |\Z)", text):
    body = m.group(3).strip().splitlines()
    first = next((l for l in body if l.startswith(("AssertionError: ", "Exception", "RuntimeError", "OSError"))),
                 body[-1] if body else "")
    msg[m.group(2)] = first[:300]
for t in sorted(res):
    print("%-58s %s%s" % (t, res[t], "  | " + msg[t] if t in msg else ""))
for line in re.findall(r"(?m)^(Ran \d+ tests? in .*|OK.*|FAILED.*|== .*: unittest exit \d+)$", text):
    print(line)
EOF
left=$(ls -A -- "$B/tmp" | wc -l)
echo "tmp files left: $left"
rm -rf -- "${B:?}/repo"
exit $rc

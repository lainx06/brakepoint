#!/bin/bash
# T-01f A1/A2 (plan.md section 4, R288): run test files on a clean clone of COMMIT.
#
#   redgreen.sh LABEL COMMIT FILE...    e.g. redgreen.sh red-214db3d 214db3d tests/host/test_t01f_units.py
#
# T-01e's redgreen.sh with T-01f's paths and three changes: (1) a test file outside tests/host (the loop tests in
# docs/evidence/T-01f/tools/) runs from its own folder; (2) the run's record writes this checkout's path as <repo> and
# the tests' scratch folders as <tmp> by a python3 -I step that gets the path as data, never as sed program text (the
# form this card removes); (3) the tests' HOME and TMPDIR are a `mktemp -d` folder outside the repository (T-04g
# lesson), removed at the end. A FILE that COMMIT lacks, or holds with other contents, is copied in from this
# checkout; a FILE COMMIT holds as it is here is used as committed. The tests run under env -i with named variables
# only (PATH, HOME, LC_ALL, TMPDIR), never this shell's environment. The header names each file's SHA-256 and where it
# came from. Only the FILEs named test_*.py are run (`python3 -I -B -m unittest discover -v`, one file at a time), in
# a fresh `git clone --no-local` under build/t01f/<LABEL>/ checked out (detached) at COMMIT. Then one line per test:
# its result and, for a failure, the first line of each failure block (each starts with its tag). The full output goes
# to build/t01f/<LABEL>/run.txt. The clone is removed at the end. Exit: 0 when every test passed, 1 otherwise, 2 for
# bad arguments.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done   # digits included (R43)
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
LABEL=${1:?usage: redgreen.sh LABEL COMMIT FILE...}
case $LABEL in *[!a-z0-9-]*) echo "redgreen: LABEL is [a-z0-9-]"; exit 2 ;; esac
C=$(git rev-parse --verify -q "${2:?usage: redgreen.sh LABEL COMMIT FILE...}^{commit}") || { echo "redgreen: no commit $2"; exit 2; }
shift 2
[ $# -gt 0 ] || { echo "redgreen: no file"; exit 2; }
B=build/t01f/$LABEL
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B" || exit 2
T=$(mktemp -d) || exit 2
trap 'rm -rf -- "${T:?}"' EXIT
mkdir -- "$T/home" "$T/tmp" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
echo "T-01f redgreen $LABEL: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) commit=$C"
echo "tools: $(git --version); $(python3 --version 2>&1); $(make --version | head -n 1); bash $BASH_VERSION"
tests=()
for f in "$@"; do
  [ -f "$f" ] || { echo "redgreen: no $f"; exit 2; }
  here=$(git hash-object -- "$f")
  if [ "$(git rev-parse -q --verify "$C:$f" 2>/dev/null)" = "$here" ]; then
    from="as committed at ${C:0:7}"
  else
    mkdir -p -- "$B/repo/$(dirname -- "$f")" || exit 2
    cp -- "$f" "$B/repo/$f" || exit 2
    from="copied in from this checkout (${C:0:7} $(git cat-file -e "$C:$f" 2>/dev/null && echo 'holds another version' || echo 'lacks it'))"
  fi
  echo "file $f: sha256 $(sha256sum < "$B/repo/$f" | cut -c1-64), $from"
  case $(basename -- "$f") in test_*.py) tests+=("$f") ;; esac
done
echo "the clone's git status --porcelain (only copied-in files may show):"
git -C "$B/repo" status --porcelain | sed 's/^/  /'
rc=0
: > "$B/run.txt"
for tf in "${tests[@]}"; do
  d=$(dirname -- "$tf")
  echo "== $tf" >> "$B/run.txt"
  # -W ignore::ResourceWarning: test_qemu_run's Scratch leaves files open, and the warnings would split the result
  # lines this script and red_check.py read (an earlier card's finding)
  (cd -- "$B/repo" && env -i PATH=/usr/bin:/bin HOME="$T/home" LC_ALL=C TMPDIR="$T/tmp" timeout 3000 python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s "$d" \
     -p "$(basename -- "$tf")" -t "$d" </dev/null) >> "$B/run.txt" 2>&1
  r=$?
  echo "== $tf: unittest exit $r" >> "$B/run.txt"
  [ $r -eq 0 ] || rc=1
done
left=$(ls -A -- "$T/tmp" | wc -l)
# the checkout's path as <repo> and the tests' scratch folders as <tmp>: both given to python3 as data
python3 -I -c '
import re, sys
p, root, tmp, top = sys.argv[1:5]
text = open(p, encoding="utf-8", errors="surrogateescape").read()
text = re.sub(re.escape(tmp) + r"/tmp[A-Za-z0-9_]*", "<tmp>", text.replace(root, "<repo>")).replace(top, "<mktemp>")
open(p, "w", encoding="utf-8", errors="surrogateescape").write(text)
' "$B/run.txt" "$ROOT" "$T/tmp" "$T" || exit 2
python3 -I - "$B/run.txt" <<'EOF'
import re, sys
text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
res = {}
for m in re.finditer(r"(?m)^(test_\w+) \([\w.]+\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR|skipped.*)$", text):
    res[m.group(1)] = m.group(2)
msg = {}
for m in re.finditer(r"(?ms)^(FAIL|ERROR): (test_\w+) \((.*?)\)\n-{20,}\n(.*?)(?=^={20,}|^-{20,}\nRan |\Z)", text):
    body = m.group(4).strip().splitlines()
    first = next((l for l in body if l.startswith(("AssertionError: ", "Exception", "RuntimeError", "OSError",
                                                   "FileNotFoundError", "AttributeError"))), body[-1] if body else "")
    sub = re.search(r"\) (\(.*\))$", "(" + m.group(3) + ")")
    msg.setdefault(m.group(2), []).append(((sub.group(1) + " ") if sub else "") + first[:300])
    res.setdefault(m.group(2), m.group(1))
    if res[m.group(2)] == "ok":   # a failing subTest prints the test as ok in -v mode; the FAIL block decides
        res[m.group(2)] = m.group(1)
for t in sorted(res):
    print("%-58s %s" % (t, res[t]))
    for x in msg.get(t, []):   # every failure block, a subTest's with its parameters
        print("    | " + x)
for line in re.findall(r"(?m)^(Ran \d+ tests? in .*|OK.*|FAILED.*|== .*: unittest exit \d+)$", text):
    print(line)
EOF
echo "tmp files left: $left"
rm -rf -- "${B:?}/repo"
exit $rc

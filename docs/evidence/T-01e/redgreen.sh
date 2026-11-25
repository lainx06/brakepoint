#!/bin/bash
# T-01e A1/A2 (plan.md section 4, R282): run test files on a clean clone of COMMIT.
#
#   redgreen.sh LABEL COMMIT FILE...    e.g. redgreen.sh red-f3b2e38 f3b2e38 tests/host/scratch_repo.py tests/host/test_t01e_units.py
#
# T-01d's redgreen.sh with T-01e's paths (T-04g's, with one change: a FILE that COMMIT lacks, or holds with other contents (the
# scratch helper at the start commit), is copied in from this checkout; a FILE COMMIT holds as it is here is used as
# committed). R282 condition 3: the tests run under env -i with named variables only (PATH, HOME = a
# folder of the run, LC_ALL, TMPDIR), never this shell's environment. The header names each file's SHA-256 and where it came from. Only the FILEs named tests/host/test_*.py are
# run (`python3 -I -B -m unittest discover -v`, one file at a time), in a fresh `git clone --no-local` under
# build/t01e/<LABEL>/ checked out (detached) at COMMIT. Then one line per test: its result and, for a failure, the
# first line of its message (each starts with its tag). The full output goes to build/t01e/<LABEL>/run.txt, with this
# checkout's path written <repo> and the tests' scratch folders <tmp>. The clone is removed at the end. Exit: 0 when every test passed, 1 otherwise, 2 for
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
B=build/t01e/$LABEL
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B/tmp" "$B/home" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
echo "T-01e redgreen $LABEL: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) commit=$C"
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
  case $f in tests/host/test_*.py) tests+=("$f") ;; esac
done
echo "the clone's git status --porcelain (only copied-in files may show):"
git -C "$B/repo" status --porcelain | sed 's/^/  /'
rc=0
: > "$B/run.txt"
for tf in "${tests[@]}"; do
  echo "== $tf" >> "$B/run.txt"
  (cd -- "$B/repo" && env -i PATH=/usr/bin:/bin HOME="$ROOT/$B/home" LC_ALL=C TMPDIR="$ROOT/$B/tmp" timeout 3000 python3 -I -B -m unittest discover -v -s tests/host \
     -p "$(basename -- "$tf")" -t tests/host </dev/null) >> "$B/run.txt" 2>&1
  r=$?
  echo "== $tf: unittest exit $r" >> "$B/run.txt"
  [ $r -eq 0 ] || rc=1
done
sed -i -e "s#$ROOT#<repo>#g" -e 's#/tmp/tmp[A-Za-z0-9_]*#<tmp>#g' "$B/run.txt"   # scratch folders as <tmp>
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
left=$(ls -A -- "$B/tmp" | wc -l)
echo "tmp files left: $left"
rm -rf -- "${B:?}/repo"
exit $rc

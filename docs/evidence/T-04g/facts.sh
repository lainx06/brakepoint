#!/bin/bash
# T-04g plan, facts F6-F10 (measurements only; no product code). Run from the repository root:
#   bash docs/evidence/T-04g/facts.sh > build/T-04g/facts.txt 2>&1
# Scratch files go to build/T-04g/facts/ (made and removed here). Every GIT_* variable is removed first (R43).
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
D=build/T-04g/facts
[ ! -e "$D" ] || rm -rf -- "${D:?}"
mkdir -p -- "$D" || exit 2
echo "T-04g facts: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) HEAD=$(git rev-parse HEAD)"
echo "tools: $(bash --version | head -n 1); $(python3 --version 2>&1); $(git --version)"

echo "== F6 bash read and mapfile on run lists (verify.sh 105-172 reads with while read -r ... done < file)"
printf 'a 1\nb 2\nc 3' > "$D/nofinal.txt"
printf 'a 1\nb\0x 2\n#c\n' > "$D/nul.txt"
n=0; while read -r x y; do n=$((n + 1)); done < "$D/nofinal.txt"
echo "while read, 3 lines, no final newline: $n lines read"
while read -r x y; do printf 'while read, a NUL in line 2: [%s] [%s]\n' "$x" "$y"; done < "$D/nul.txt"
mapfile -t L < "$D/nofinal.txt"; echo "mapfile, 3 lines, no final newline: ${#L[@]} elements"
mapfile -t M < "$D/nul.txt"; echo "mapfile, a NUL in line 2: ${#M[@]} elements; line 2 is [${M[1]}]"
: > "$D/empty.txt"
for f in "$D/nofinal.txt" docs/verify-runs.txt "$D/empty.txt"; do
  echo "tail -c 1 | wc -l on ${f#"$D"/}: $(tail -c 1 -- "$f" | wc -l)"
done
echo "docs/verify-runs.txt: $(wc -l < docs/verify-runs.txt) lines, $(grep -c -v -E '^[[:blank:]]*(#|$)' docs/verify-runs.txt) run lines, $(( $(wc -c < docs/verify-runs.txt) - $(tr -d '\000' < docs/verify-runs.txt | wc -c) )) NUL bytes"
echo "run lines holding a byte other than A-Z a-z 0-9 _ . , / = + - and the space: $(grep -v -E '^[[:blank:]]*(#|$)' docs/verify-runs.txt | grep -c '[^A-Za-z0-9_.,/=+ -]')"
echo "run lines with other than 7 space-separated fields: $(grep -v -E '^[[:blank:]]*(#|$)' docs/verify-runs.txt | awk 'NF != 7' | wc -l)"

echo "== F7 python3 -I -B imports a stale __pycache__ file (same size and mtime as the changed source)"
mkdir -p -- "$D/pyc/pkg"
printf 'X = "source one"\n' > "$D/pyc/pkg/m.py"
python3 -I -c "import py_compile, sys; py_compile.compile(sys.argv[1], doraise=True)" "$D/pyc/pkg/m.py" </dev/null
touch -r "$D/pyc/pkg/m.py" "$D/pyc/ref"
printf 'X = "source two"\n' > "$D/pyc/pkg/m.py"
touch -r "$D/pyc/ref" "$D/pyc/pkg/m.py"
printf 'import sys\nsys.path.insert(0, sys.argv[1])\nimport m\nprint("the source says", open(sys.argv[1] + "/m.py").read().strip(), "; imported X =", m.X)\n' > "$D/pyc/run.py"
python3 -I -B "$D/pyc/run.py" "$ROOT/$D/pyc/pkg" </dev/null

echo "== F8 git clone --shared --no-checkout into a folder made just before (empty)"
mkdir -- "$D/empty-clone"
git clone --quiet --shared --no-checkout -- "$ROOT" "$D/empty-clone"; echo "clone exit $?"
git -C "$D/empty-clone" -c advice.detachedHead=false checkout --quiet --detach 2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e
echo "checkout exit $?; HEAD $(git -C "$D/empty-clone" rev-parse HEAD)"
mkdir -- "$D/full" && : > "$D/full/x"
git clone --quiet --shared --no-checkout -- "$ROOT" "$D/full" 2>&1 | sed "s#$ROOT#<repo>#g"; echo "clone into a non-empty folder: exit ${PIPESTATUS[0]}"

echo "== F9 a fresh generator clone per run: cost, and the content check (3 tries)"
for i in 1 2 3; do
  echo "try $i"
  timeout 600 python3 -I -B docs/evidence/T-04g/measure_clone.py "$ROOT" 2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e \
    "$ROOT/$D/m$i" </dev/null 2>&1 | sed "s#$ROOT#<repo>#g"
done
rm -rf -- "${D:?}"
echo "scratch removed: $([ -e "$D" ] && echo no || echo yes)"

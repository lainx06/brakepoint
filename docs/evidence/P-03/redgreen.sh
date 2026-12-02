#!/bin/bash --norc
# docs/evidence/P-03/redgreen.sh (P-03 plan.md section 6 items 1 and 3): one run of the loop tests
# (docs/evidence/P-01/tools) from a clean scratch folder, and the record of what ran.
#   bash --norc docs/evidence/P-03/redgreen.sh red|green       (from the repository root)
# Writes build/p03/<label>-run.txt (the run's whole output) and build/p03/<label>.txt (the record: UTC date, HEAD,
# tool versions, git status and diff of the scripts and tests, the SHA-256 of every tools/loop file and every test
# file, the command, its exit status and unittest's totals). The builder copies both into docs/evidence/P-03/ with the
# home folder written as ~, and runs red_check.py on the run's output. Nothing else is written.
set -u
label=${1:-}
case $label in red|green) ;; *) echo "usage: redgreen.sh red|green" >&2; exit 2 ;; esac
[ -f docs/tasks/P-03.md ] && [ -d .git ] || { echo "redgreen: run it from the repository root" >&2; exit 2; }
out=build/p03/$label-run.txt
rec=build/p03/$label.txt
for f in "$out" "$rec"; do
  [ ! -e "$f" ] || { echo "redgreen: exists already: $f" >&2; exit 2; }
done
mkdir -p build/p03
rm -rf -- build/p01-tests
cmd="timeout 900 python3 -I -B -W ignore::ResourceWarning tests/host/run.py docs/evidence/P-01/tools \"P-03 $label\""
{
  echo "P-03 $label: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) HEAD=$(git rev-parse HEAD)"
  echo "tools: $(git --version); $(python3 --version 2>&1); bash $BASH_VERSION; $(flock --version 2>&1 | head -n 1)"
  echo "git status --porcelain -- tools/loop docs/evidence/P-01/tools docs/evidence/P-03:"
  git status --porcelain -- tools/loop docs/evidence/P-01/tools docs/evidence/P-03 | sed 's/^/  /'
  echo "git diff --stat HEAD -- tools/loop docs/evidence/P-01/tools:"
  git diff --stat HEAD -- tools/loop docs/evidence/P-01/tools | sed 's/^/  /'
  echo "sha256 of every file the run used (tools/loop and the tests, __pycache__ left out):"
  find tools/loop docs/evidence/P-01/tools -name __pycache__ -prune -o -type f -print | LC_ALL=C sort \
    | xargs -d '\n' sha256sum | sed 's/^/  /'
  echo "command: rm -rf -- build/p01-tests; $cmd > $out 2>&1 < /dev/null"
} > "$rec"
timeout 900 python3 -I -B -W ignore::ResourceWarning tests/host/run.py docs/evidence/P-01/tools "P-03 $label" \
  > "$out" 2>&1 < /dev/null
rc=$?
{
  echo "exit=$rc"
  grep -E "^(Ran [0-9]+ tests? in |OK|FAILED|P-03 $label: )" "$out" | sed 's/^/  /'
} >> "$rec"
echo "redgreen: $label exit=$rc; record $rec, output $out"

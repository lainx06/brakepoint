#!/bin/bash
# SP-01 A1 red/green on the real spec (plan 3.4, R251): the spec as is must PASS spec_check; a copy with one heading
# removed that a traceability row names must FAIL TRACE-HEADING; a copy with one cited path changed to a missing one
# must FAIL PATH. Copies go to the fixed folder build/sp01/redgreen/ (never a sandbox-only variable). Run from the
# repository root in a plain shell: bash docs/evidence/SP-01/redgreen.sh [SPEC]   (default docs/spec-v1.md)
# Prints every command, its exit code and spec_check's output; exits 0 only when all three results are as expected.
set -u
spec=${1:-docs/spec-v1.md}
check=docs/evidence/SP-01/spec_check.py
out=build/sp01/redgreen
heading="### Requirement 1.A Today's aisle replays identically"   # named by row R205-A; not a decision heading
path_from='`docs/evidence/SP-01/plan.md`'
path_to='`docs/evidence/SP-01/plan-none.md`'
fail=0

[ -s "$spec" ] || { echo "redgreen: $spec is missing or empty"; exit 2; }
[ -s "$check" ] || { echo "redgreen: $check is missing or empty"; exit 2; }
mkdir -p -- "${out:?}"
rm -f -- "${out:?}"/red-heading.md "${out:?}"/red-path.md
echo "redgreen: spec=$spec sha256=$(sha256sum < "$spec" | cut -d' ' -f1) bytes=$(wc -c < "$spec")"
echo "redgreen: check=$check sha256=$(sha256sum < "$check" | cut -d' ' -f1)"

# The planted copies: each pattern must occur exactly once in the spec, and each copy must differ from it.
n=$(grep -cxF -- "$heading" "$spec"); [ "$n" = 1 ] || { echo "redgreen: heading found $n times, expected 1"; exit 2; }
n=$(grep -cF -- "$path_from" "$spec"); [ "$n" = 1 ] || { echo "redgreen: path found $n times, expected 1"; exit 2; }
grep -vxF -- "$heading" "$spec" > "$out/red-heading.md"
awk -v a="$path_from" -v b="$path_to" '{i = index($0, a); if (i) $0 = substr($0, 1, i - 1) b substr($0, i + length(a)); print}' \
  "$spec" > "$out/red-path.md"
for f in "$out/red-heading.md" "$out/red-path.md"; do
  [ -s "$f" ] || { echo "redgreen: $f is empty"; exit 2; }
  if cmp -s "$spec" "$f"; then echo "redgreen: $f equals the spec (nothing planted)"; exit 2; fi
done
echo "redgreen: red-heading.md drops 1 line: $(diff "$spec" "$out/red-heading.md" | grep -c '^<') removed, $(diff "$spec" "$out/red-heading.md" | grep -c '^>') added"
echo "redgreen: red-path.md changes 1 line: $(diff "$spec" "$out/red-path.md" | grep -c '^<') removed, $(diff "$spec" "$out/red-path.md" | grep -c '^>') added"

run() {   # run NAME FILE WANT_RC WANT_TAG
  echo
  echo "== $1: python3 -I -B $check $2"
  python3 -I -B "$check" "$2" > "$out/$1.txt" 2>&1
  rc=$?
  cat "$out/$1.txt"
  echo "== $1: exit=$rc (expected $3)"
  if [ "$rc" != "$3" ]; then echo "redgreen: $1 UNEXPECTED exit"; fail=1; fi
  if [ -n "$4" ] && ! grep -q "^CHECK $4 FAIL" "$out/$1.txt"; then echo "redgreen: $1 has no CHECK $4 FAIL"; fail=1; fi
  if [ -n "$4" ]; then
    others=$(grep '^CHECK [A-Z0-9-]* FAIL' "$out/$1.txt" | grep -v "^CHECK $4 FAIL" | wc -l)
    echo "== $1: other checks FAILing: $others"
    [ "$others" = 0 ] || { echo "redgreen: $1 failed for another reason too"; fail=1; }
  fi
}
run green "$spec" 0 ""
run red-heading "$out/red-heading.md" 1 TRACE-HEADING
run red-path "$out/red-path.md" 1 PATH
echo
if [ "$fail" = 0 ]; then echo "redgreen: PASS (green exit 0; both planted copies FAIL on their own check only)"; else echo "redgreen: FAIL"; fi
exit "$fail"

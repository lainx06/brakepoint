#!/bin/bash
# SP-01 stop 3: red/green for scripts/ruling_diff.py on the real spec (R255). Green: the spec as is, against REV, gives
# exit 0. Red 1: a copy with one R255 ruling line changed (D2.1's text) must exit 1. Red 2: a copy with D8.5's
# amendment line changed must exit 1. Copies go to the fixed folder build/sp01/ruling-redgreen/ (never a sandbox-only
# variable). Run from the repository root in a plain shell: bash docs/evidence/SP-01/scripts/ruling_redgreen.sh [REV]
set -u
rev=${1:-HEAD}
spec=docs/spec-v1.md
diffpy=docs/evidence/SP-01/scripts/ruling_diff.py
out=build/sp01/ruling-redgreen
rule_from='Ruling: R255: (a), as proposed.'
rule_to='Ruling: R255: (a) as proposed.'
amend_from='Amended by R255 (D3.4): the REJECT line also carries pid=<n> after the tick.'
amend_to='Amended by R255 (D3.4): the REJECT line carries pid=<n>.'
fail=0

[ -s "$spec" ] || { echo "ruling_redgreen: $spec is missing or empty"; exit 2; }
[ -s "$diffpy" ] || { echo "ruling_redgreen: $diffpy is missing or empty"; exit 2; }
mkdir -p -- "${out:?}"
rm -f -- "${out:?}"/red-ruling.md "${out:?}"/red-amend.md
echo "ruling_redgreen: rev=$rev spec sha256=$(sha256sum < "$spec" | cut -d' ' -f1) script sha256=$(sha256sum < "$diffpy" | cut -d' ' -f1)"
n=$(grep -cxF -- "$amend_from" "$spec"); [ "$n" = 1 ] || { echo "ruling_redgreen: amendment found $n times, expected 1"; exit 2; }
n=$(grep -cxF -- "$rule_from" "$spec"); [ "$n" -ge 1 ] || { echo "ruling_redgreen: '$rule_from' not found"; exit 2; }
# red 1 changes only the first such line (D2.1's); red 2 only the amendment line
awk -v a="$rule_from" -v b="$rule_to" '!d && $0 == a {print b; d = 1; next} {print}' "$spec" > "$out/red-ruling.md"
awk -v a="$amend_from" -v b="$amend_to" '$0 == a {print b; next} {print}' "$spec" > "$out/red-amend.md"
for f in "$out/red-ruling.md" "$out/red-amend.md"; do
  [ -s "$f" ] || { echo "ruling_redgreen: $f is empty"; exit 2; }
  if cmp -s "$spec" "$f"; then echo "ruling_redgreen: $f equals the spec (nothing planted)"; exit 2; fi
  echo "ruling_redgreen: $f differs from the spec in $(diff "$spec" "$f" | grep -c '^<') line(s)"
done

run() {   # run NAME FILE WANT_RC
  echo
  echo "== $1: python3 -I -B $diffpy R255 $rev $2"
  python3 -I -B "$diffpy" R255 "$rev" "$2" > "$out/$1.txt" 2>&1
  rc=$?
  cat "$out/$1.txt"
  echo "== $1: exit=$rc (expected $3)"
  [ "$rc" = "$3" ] || { echo "ruling_redgreen: $1 UNEXPECTED exit"; fail=1; }
}
run green "$spec" 0
run red-ruling "$out/red-ruling.md" 1
run red-amend "$out/red-amend.md" 1
echo
if [ "$fail" = 0 ]; then echo "ruling_redgreen: PASS (green exit 0; both planted copies exit 1)"; else echo "ruling_redgreen: FAIL"; fi
exit "$fail"

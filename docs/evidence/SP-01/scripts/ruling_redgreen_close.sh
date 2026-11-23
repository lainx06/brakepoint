#!/bin/bash
# SP-01 close: red/green for scripts/ruling_diff.py over sections 1-14 (R256). Green: the spec as is, against REV,
# gives exit 0. Red 1: a copy with one R256 ruling line changed (D9.1's text) must exit 1. Red 2: a copy with one
# non-ruling line of section 12 changed must exit 1 ("change nothing else in sections 1-14"). Copies go to the fixed
# folder build/sp01/ruling-close/ (never a sandbox-only variable). Run from the repository root in a plain shell:
#   bash docs/evidence/SP-01/scripts/ruling_redgreen_close.sh [REV]
set -u
rev=${1:-HEAD}
spec=docs/spec-v1.md
diffpy=docs/evidence/SP-01/scripts/ruling_diff.py
out=build/sp01/ruling-close
rule_from='Ruling: R256: (a): G1 adopted as written.'
rule_to='Ruling: R256: (a): G1 adopted.'
text_from='- (a) Out of v1.0. The README names it as future work; revoking a running controller'"'"'s abilities stays out too.'
text_to='- (a) Out of v1.0. The README names it as future work.'
fail=0

[ -s "$spec" ] || { echo "ruling_redgreen_close: $spec is missing or empty"; exit 2; }
[ -s "$diffpy" ] || { echo "ruling_redgreen_close: $diffpy is missing or empty"; exit 2; }
mkdir -p -- "${out:?}"
rm -f -- "${out:?}"/red-ruling.md "${out:?}"/red-text.md
echo "ruling_redgreen_close: rev=$rev spec sha256=$(sha256sum < "$spec" | cut -d' ' -f1) script sha256=$(sha256sum < "$diffpy" | cut -d' ' -f1)"
for pat in "$rule_from" "$text_from"; do
  n=$(grep -cxF -- "$pat" "$spec"); [ "$n" = 1 ] || { echo "ruling_redgreen_close: '$pat' found $n times, expected 1"; exit 2; }
done
awk -v a="$rule_from" -v b="$rule_to" '$0 == a {print b; next} {print}' "$spec" > "$out/red-ruling.md"
awk -v a="$text_from" -v b="$text_to" '$0 == a {print b; next} {print}' "$spec" > "$out/red-text.md"
for f in "$out/red-ruling.md" "$out/red-text.md"; do
  [ -s "$f" ] || { echo "ruling_redgreen_close: $f is empty"; exit 2; }
  if cmp -s "$spec" "$f"; then echo "ruling_redgreen_close: $f equals the spec (nothing planted)"; exit 2; fi
  echo "ruling_redgreen_close: $f differs from the spec in $(diff "$spec" "$f" | grep -c '^<') line(s)"
done

run() {   # run NAME FILE WANT_RC
  echo
  echo "== $1: python3 -I -B $diffpy R256 $rev $2 14"
  python3 -I -B "$diffpy" R256 "$rev" "$2" 14 > "$out/$1.txt" 2>&1
  rc=$?
  cat "$out/$1.txt"
  echo "== $1: exit=$rc (expected $3)"
  [ "$rc" = "$3" ] || { echo "ruling_redgreen_close: $1 UNEXPECTED exit"; fail=1; }
}
run green "$spec" 0
run red-ruling "$out/red-ruling.md" 1
run red-text "$out/red-text.md" 1
echo
if [ "$fail" = 0 ]; then echo "ruling_redgreen_close: PASS (green exit 0; both planted copies exit 1)"; else echo "ruling_redgreen_close: FAIL"; fi
exit "$fail"

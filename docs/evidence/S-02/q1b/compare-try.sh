#!/bin/bash
# compare-try.sh: throwaway, not product code (S-02 NEXT 42, R302). A try of build-q1.sh's new listing comparison on
# two SYNTHETIC listings in the form the first run's dumpifs printed (its table header and rows) with a Checksums line
# as the QNX 8.0 Utilities Reference's dumpifs example prints it. The functions nock() and same() are read from
# docs/evidence/S-02/q1/build-q1.sh itself (one line each), so the try runs the script's own text; the lines after
# them repeat build-q1.sh's t1 step. Case 1: the listings differ only in their Checksums line: want t1=same, no diff.
# Case 2: one row differs too: want t1=differ and the diff kept. Scratch under build/s02/compare-try/ only.
# Usage (repository root): bash docs/evidence/S-02/q1b/compare-try.sh
set -uo pipefail
S=docs/evidence/S-02/q1/build-q1.sh
T=build/s02/compare-try
[ -f "$S" ] || { echo "compare-try: run me from the repository root"; exit 2; }
rm -rf -- "${T:?}"
mkdir -p -- "$T/L" "$T/X"
grep -E '^(nock|same)\(\) \{ .* \}' "$S" | sed 's/   *#.*$//' > "$T/funcs.sh"
[ "$(wc -l < "$T/funcs.sh")" = 2 ] || { echo "compare-try: nock() and same() not found once each in $S"; exit 1; }
echo "compare-try: build-q1.sh sha256 $(sha256sum "$S" | cut -d' ' -f1); its functions:"
cat "$T/funcs.sh"
. "$T/funcs.sh"
printf '  Offset     Size    Entry Name\n 1400000      200        0 *.boot\n 1432000    ef000     ---- proc/boot/procnto-smp-instr\nChecksums: image=0x11111111 startup=0x22222222\n' \
  > "$T/L/dumpifs-list-clone.txt"
sed 's/0x11111111/0x33333333/' "$T/L/dumpifs-list-clone.txt" > "$T/L/dumpifs-list-trial.txt"
fails=0
for k in 1 2; do
  [ "$k" = 1 ] || sed -i 's/ ef000 / ef001 /' "$T/L/dumpifs-list-trial.txt"
  rm -f -- "$T/X/list-diff.txt"
  L=$T/L X=$T/X
  nock "$L/dumpifs-list-clone.txt" "$X/list-clone.txt"
  nock "$L/dumpifs-list-trial.txt" "$X/list-trial.txt"
  [ -s "$X/list-clone.txt" ] && [ -s "$X/list-trial.txt" ] || { echo "case $k: a listing is empty"; fails=1; continue; }
  t1=$(same "$X/list-clone.txt" "$X/list-trial.txt")
  [ "$t1" = same ] || diff -- "$X/list-clone.txt" "$X/list-trial.txt" > "$X/list-diff.txt"
  kept=$([ -s "$X/list-diff.txt" ] && echo kept || echo none)
  want=$([ "$k" = 1 ] && echo "same none" || echo "differ kept")
  echo "case $k: t1=$t1 diff=$kept lines_compared=$(wc -l < "$X/list-clone.txt") (want $want)"
  [ "$t1 $kept" = "$want" ] || fails=1
done
[ "$fails" = 0 ] && echo "compare-try=PASS" || echo "compare-try=FAIL"
[ "$fails" = 0 ]

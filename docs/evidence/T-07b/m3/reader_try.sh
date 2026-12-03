#!/bin/bash --norc
# reader_try.sh (T-07b M3, NEXT 79 step 2: "every reader is tried on its committed inputs"): M3's readers on their real
# inputs, in the builder's sandbox (no SDP licence check is needed: nothing here compiles or runs QNX code).
#   R1  host/build_tools.py sdp-target ham hamctrl libham.so.2 traceprinter on the SDP itself ($HOME/qnx800), under
#       env -i with QNX_HOST and QNX_TARGET only: each file's three lines, each listed by one package descriptor.
#   R2  the Makefile's reader of those lines (`sed -n "s/^${key}_sha256=//p"`, as the image recipe runs it) on R1's
#       output: one sha256 for each of ham, hamctrl and libham, equal to sha256sum of the SDP's file.
#   R3  docs/evidence/T-07b/m3/policy_part.py HEAD (print): its output equals target/secpol/lab-policy.txt after line
#       501, byte for byte (cmp); and `policy_part.py HEAD check target/secpol/lab-policy.txt` prints
#       policy_part_check=ok.
#   R4  the same check on two planted copies (build/t07b/m3/planted, a fixed path, emptied first), each refused (exit
#       1): one byte added in R342's second statement (a copied line), one byte added in a header line.
# Prints each step's result and overall=all-PASS or some-FAIL; the home folder is written as ~.
# Usage (repository root): bash --norc docs/evidence/T-07b/m3/reader_try.sh
set -u
[ -f docs/tasks/T-07b.md ] || { echo "reader_try: run me from the repository root"; exit 1; }
SDP=$HOME/qnx800
QH=$SDP/host/linux/x86_64
QT=$SDP/target/qnx
P=build/t07b/m3/planted
mkdir -p -- "$P"
rm -f -- "${P:?}"/*
fail=0
say() { printf '%s\n' "$1" | python3 -I -c 'import sys, os
h = os.environ.get("HOME", "")
t = sys.stdin.read()
sys.stdout.write(t.replace(h, "~") if h and h != "/" else t)'; }
echo "reader_try: HEAD $(git rev-parse HEAD)"
# R1
env -i HOME="$HOME" PATH=/usr/bin:/bin QNX_HOST="$QH" QNX_TARGET="$QT" \
  python3 -I host/build_tools.py sdp-target ham hamctrl libham.so.2 traceprinter > "$P/sdp-target.txt" 2>&1 < /dev/null
rc=$?
say "reader_try: R1 sdp-target exit=$rc"
say "$(sed 's/^/  /' "$P/sdp-target.txt")"
[ "$rc" = 0 ] && [ "$(grep -c '_package=' "$P/sdp-target.txt")" = 4 ] || { echo "reader_try: R1 FAIL"; fail=1; }
# R2
for spec in "ham sbin/ham" "hamctrl sbin/hamctrl" "libham lib/libham.so.2"; do
  key=${spec%% *}
  rel=${spec#* }
  want=$(sed -n "s/^${key}_sha256=//p" "$P/sdp-target.txt")
  real=$(sha256sum "$QT/x86_64/usr/$rel" | cut -d' ' -f1)
  if [ -n "$want" ] && [ "$want" = "$real" ] && [ "$(printf '%s\n' "$want" | wc -l)" = 1 ]; then
    echo "reader_try: R2 $key sha256=$want PASS"
  else
    echo "reader_try: R2 $key read=[$want] file=$real FAIL"
    fail=1
  fi
done
# R3
python3 -I docs/evidence/T-07b/m3/policy_part.py HEAD > "$P/part.txt" < /dev/null || { echo "reader_try: R3 print FAIL"; fail=1; }
tail -n +502 target/secpol/lab-policy.txt > "$P/tail.txt"
if [ -s "$P/part.txt" ] && [ "$(wc -l < target/secpol/lab-policy.txt)" -gt 501 ] && cmp -s "$P/part.txt" "$P/tail.txt"; then
  echo "reader_try: R3 print: $(wc -l < "$P/part.txt") lines, sha256 $(sha256sum < "$P/part.txt" | cut -d' ' -f1), equal to the file after line 501 PASS"
else
  echo "reader_try: R3 print FAIL"
  fail=1
fi
out=$(python3 -I docs/evidence/T-07b/m3/policy_part.py HEAD check target/secpol/lab-policy.txt 2>&1 < /dev/null)
rc=$?
if [ "$rc" = 0 ] && [ "$out" = policy_part_check=ok ]; then
  echo "reader_try: R3 check: $out PASS"
else
  echo "reader_try: R3 check exit=$rc: $out FAIL"
  fail=1
fi
# R4
copy_line=$(grep -n -F 'allow default__ham__run default:sim_motor { write };' target/secpol/lab-policy.txt | cut -d: -f1)
head_line=$(grep -n -F '# The only rules here that name a plant device' target/secpol/lab-policy.txt | cut -d: -f1)
sed "${copy_line}s/{ write };/{ write } ;/" target/secpol/lab-policy.txt > "$P/copy-byte.txt"
sed "${head_line}s/^# /#  /" target/secpol/lab-policy.txt > "$P/header-byte.txt"
for f in copy-byte header-byte; do
  n=$(cmp "$P/$f.txt" target/secpol/lab-policy.txt | wc -l)
  out=$(python3 -I docs/evidence/T-07b/m3/policy_part.py HEAD check "$P/$f.txt" 2>&1 < /dev/null)
  rc=$?
  if [ "$n" = 1 ] && [ "$rc" = 1 ]; then
    echo "reader_try: R4 $f (line $([ "$f" = copy-byte ] && echo "$copy_line" || echo "$head_line")): refused PASS: ${out:0:200}"
  else
    echo "reader_try: R4 $f: differs=$n exit=$rc FAIL: ${out:0:200}"
    fail=1
  fi
done
echo "reader_try: overall=$([ "$fail" = 0 ] && echo all-PASS || echo some-FAIL)"

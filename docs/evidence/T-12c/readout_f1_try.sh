#!/bin/bash
# readout_f1_try.sh: throwaway, not product code (T-12c NEXT 137). The readout's own check (T-05: a check that
# cannot fail shows nothing): readout_f1.py --root on scratch copies of the fresh lab run's committed copies under
# build/t12c/readout-f1-try/ (removed first), each with one planted change, wanted A2_F1=FAIL naming its reason;
# and once unchanged, wanted A2_F1=PASS.
#   bash --norc docs/evidence/T-12c/readout_f1_try.sh > docs/evidence/T-12c/step3/readout-f1-try.txt
# Last line TRY=PASS (<n> of <n> as wanted) or TRY=FAIL. Writes only under build/t12c/.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "readout_f1_try: run it from the repository root"; exit 1; }
E=docs/evidence/T-12c
T=build/t12c/readout-f1-try
RID=lab-20261213T210439Z
rm -rf -- "${T:?}"
mkdir -p -- "$T" || exit 1
n=0; ok=0
try() {   # try NAME WANTED-LAST-LINE-REGEX: the copy under $T/NAME is ready
  local out last
  out=$(env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B "$E/readout_f1.py" --root "$T/$1" 2>&1 < /dev/null)
  last=$(printf '%s\n' "$out" | tail -n 1 | cut -c1-260)
  n=$((n + 1))
  if printf '%s\n' "$last" | grep -q -E -- "$2"; then ok=$((ok + 1)); echo "$1: as wanted: $last"
  else echo "$1: NOT as wanted (/$2/): $last"; fi
}
copy() { mkdir -p -- "$T/$1" && cp -r -- "$E/runs" "$E/f1" "$T/$1/" && rm -rf -- "${T:?}/$1/runs/".[!.]* 2> /dev/null; ls "$T/$1/runs" | grep -q -x "$RID"; }
copy unchanged || exit 1
try unchanged '^A2_F1=PASS '
copy test-verdict || exit 1   # lab_test's C3 verdict changed in the log: the run gate, and the row beside block L's
python3 -I -B -c 'import sys
p = sys.argv[1]; b = open(p, "rb").read(); i = b.index(b"\nTEST C3 PASS "); open(p, "wb").write(b[:i] + b"\nTEST C3 FAIL " + b[i + 14:])' "$T/test-verdict/runs/$RID/serial.log"
try test-verdict '^A2_F1=FAIL .*run gate a6=FAIL'
copy build-record || exit 1   # one byte of the build record: the run record names another sha256
printf 'x\n' >> "$T/build-record/f1/records/build-t12c-f1.txt"
try build-record '^A2_F1=FAIL records do not tie to the run folder \(build_record\)'
copy console || exit 1        # the console's last line
sed -i 's/^t12c-f: f1 exit=0$/t12c-f: f1 exit=1/' "$T/console/f1/console/f1-console.txt"
try console '^A2_F1=FAIL records do not tie to the run folder \(console\)'
copy clock || exit 1          # the second clock line
python3 -I -B -c 'import sys
p = sys.argv[1]; t = open(p).read(); i = t.rindex("CLOCK=PASS"); open(p, "w").write(t[:i] + "CLOCK=FAIL" + t[i + 10:])' "$T/clock/f1/console/f1-console.txt"
try clock '^A2_F1=FAIL the console has not two CLOCK=PASS lines'
copy decode || exit 1         # the decode record's second pass of C7 (the run record names the changed file's hash too)
sed -i '0,/second_pass=identical/! s/second_pass=identical/second_pass=DIFFERS/' "$T/decode/f1/records/decode-f1.txt"
try decode '^A2_F1=FAIL .*the decode record'
copy kev || exit 1            # one byte of a traced row's .kev
printf 'x' >> "$T/kev/runs/$RID/ktrace/C7.kev"
try kev '^A2_F1=FAIL .*the decode record'
rm -rf -- "${T:?}"
if [ "$ok" = "$n" ]; then echo "TRY=PASS ($ok of $n as wanted)"; exit 0; fi
echo "TRY=FAIL ($ok of $n as wanted)"; exit 1

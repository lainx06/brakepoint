#!/bin/bash
# readout_f2_try.sh: throwaway, not product code (T-12c NEXT 138). readout_f1_try.sh for the matrix run's readout:
# readout_f2.py --root on scratch copies of the fresh matrix run's committed copies under build/t12c/readout-f2-try/
# (removed first), each with one planted change, wanted A2_F2=FAIL naming its reason; and once unchanged, wanted
# A2_F2=PASS. One case more than readout_f1_try.sh's: a freeze line of the run's manifest.
#   bash --norc docs/evidence/T-12c/readout_f2_try.sh > docs/evidence/T-12c/step4/readout-f2-try.txt
# Last line TRY=PASS (<n> of <n> as wanted) or TRY=FAIL. Writes only under build/t12c/.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "readout_f2_try: run it from the repository root"; exit 1; }
E=docs/evidence/T-12c
T=build/t12c/readout-f2-try
RID=matrix-reference-20261213T230949Z
rm -rf -- "${T:?}"
mkdir -p -- "$T" || exit 1
n=0; ok=0
try() {   # try NAME WANTED-LAST-LINE-REGEX: the copy under $T/NAME is ready
  local out last
  out=$(env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B "$E/readout_f2.py" --root "$T/$1" 2>&1 < /dev/null)
  last=$(printf '%s\n' "$out" | tail -n 1 | cut -c1-260)
  n=$((n + 1))
  if printf '%s\n' "$last" | grep -q -E -- "$2"; then ok=$((ok + 1)); echo "$1: as wanted: $last"
  else echo "$1: NOT as wanted (/$2/): $last"; fi
}
copy() { mkdir -p -- "$T/$1" && cp -r -- "$E/runs" "$E/f2" "$T/$1/" && rm -rf -- "${T:?}/$1/runs/".[!.]* 2> /dev/null; ls "$T/$1/runs" | grep -q -x "$RID"; }
copy unchanged || exit 1
try unchanged '^A2_F2=PASS '
copy test-verdict || exit 1   # the matrix runner's M2 verdict changed in the log: the run gate, and the row beside block L's
python3 -I -B -c 'import sys
p = sys.argv[1]; b = open(p, "rb").read(); i = b.index(b"\nTEST M2 PASS "); open(p, "wb").write(b[:i] + b"\nTEST M2 FAIL " + b[i + 14:])' "$T/test-verdict/runs/$RID/serial.log"
try test-verdict '^A2_F2=FAIL .*run gate a6=FAIL'
copy build-record || exit 1   # one byte of the build record: the run record names another sha256
printf 'x\n' >> "$T/build-record/f2/records/build-t12c-f2.txt"
try build-record '^A2_F2=FAIL records do not tie to the run folder \(build_record\)'
copy console || exit 1        # the console's last line
sed -i 's/^t12c-f: f2 exit=0$/t12c-f: f2 exit=1/' "$T/console/f2/console/f2-console.txt"
try console '^A2_F2=FAIL records do not tie to the run folder \(console\)'
copy clock || exit 1          # the second clock line
python3 -I -B -c 'import sys
p = sys.argv[1]; t = open(p).read(); i = t.rindex("CLOCK=PASS"); open(p, "w").write(t[:i] + "CLOCK=FAIL" + t[i + 10:])' "$T/clock/f2/console/f2-console.txt"
try clock '^A2_F2=FAIL the console has not two CLOCK=PASS lines'
copy decode || exit 1         # the decode record's second pass of M5 (the run record names the changed file's hash too)
sed -i 's/second_pass=identical/second_pass=DIFFERS/' "$T/decode/f2/records/decode-f2.txt"
try decode '^A2_F2=FAIL .*the decode record'
copy kev || exit 1            # one byte of the traced row's .kev
printf 'x' >> "$T/kev/runs/$RID/ktrace/M5.kev"
try kev '^A2_F2=FAIL .*the decode record'
copy freeze || exit 1         # a freeze line of the run's manifest (its sha256 then differs from the build record's too)
sed -i 's/^checker_v8_changed_files=0$/checker_v8_changed_files=1/' "$T/freeze/runs/$RID/deploy-manifest.txt"
try freeze '^A2_F2=FAIL .*the manifest.s freeze lines'
rm -rf -- "${T:?}"
if [ "$ok" = "$n" ]; then echo "TRY=PASS ($ok of $n as wanted)"; exit 0; fi
echo "TRY=FAIL ($ok of $n as wanted)"; exit 1

#!/bin/bash
# step13_record.sh: T-12b plan step 13, the host calibration rows (NEXT 123 item 2; plan sections 4, 7 and 8 step 13,
# plan.md:475-476; R392 items 3 and 6; docs/spec-v1.md Requirement 2.A; R255 condition 1; R385 item 6; R398 item 2).
# Run from the repository root with the step's files staged:
# timeout 10800 bash --norc docs/evidence/T-12b/step13_record.sh
# Self-test: step13_cal.py --selftest (its classification, excerpt reading, tie and list checks on planted inputs).
# Red (each a clone of HEAD with step13_cal.py copied in and staged, and one planted change in checker8, not
# committed): red-k1, K1's 1D FAIL return gives a PASS (checker8/rules.py): the readout must name the K1 FAIL rows
# `missed` and end STEP13 STOP; red-doubt, D5.2's apply withholds nothing (checker8/doubts.py): the rows whose PASS an
# open doubt withholds must give PASS (`differs`) and end STEP13 STOP. Green: the working tree. Calibration:
# calibration_list.py remade and its rows compared with the committed list; cal_inputs.py (R398 item 2).
# Writes docs/evidence/T-12b/step13/{selftest,red-k1,red-doubt,readout,calibration}.txt; every child runs under env -i
# with PATH, HOME, LANG and a TMPDIR under build/t12b/step13-rec/ (step13_cal.py gives its own children a TMPDIR under
# its scratch folder there). The repository's path is written `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step13_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step13
SCR=build/t12b/step13-rec
TMPD="$PWD/$SCR/tmp"
rm -rf -- "${SCR:?}/red-k1" "${SCR:?}/red-doubt" "${SCR:?}/out-red-k1" "${SCR:?}/out-red-doubt" "${SCR:?}/out-green" \
  "${SCR:?}/cal" "${SCR:?}/tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
HEAD_SHA=$(git rev-parse HEAD)
CAL=docs/evidence/T-12b/step13_cal.py
EV=("$CAL" docs/evidence/T-12b/step13_record.sh)
for f in "${EV[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step13_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step13_record: $f differs from its staged copy" >&2; exit 1; }
done
PY=(env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 TMPDIR="$TMPD" python3 -I -B)
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone_with() {   # clone_with <folder> <file>...: a clone of HEAD with the files copied in from the tree and staged
  local d=$1 f; shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$d" || return 1
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")" && cp -- "$f" "$d/$f" || return 1; done
  env -i PATH=/usr/bin:/bin git -C "$d" add -- "$@"
}
plant() {   # plant <file> <old> <new>: the one place of <old> in <file> replaced (refused unless exactly one)
  "${PY[@]}" -c '
import sys
path, old, new = sys.argv[1:4]
with open(path, encoding="utf-8") as f:
    text = f.read()
if text.count(old) != 1:
    sys.exit("plant: %d places of the planted text in %s" % (text.count(old), path))
with open(path, "w", encoding="utf-8") as f:
    f.write(text.replace(old, new))
print("# planted in %s: %r -> %r" % (path.split("/", 3)[-1] if path.startswith("build/") else path, old, new))
' "$@"
}

{
  echo "# T-12b step 13 self-test: step13_cal.py on planted inputs"
  hashes "$CAL"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ LANG=C.UTF-8 TMPDIR=<tmp> python3 -I -B $CAL --selftest"
  "${PY[@]}" "$CAL" --selftest 2>&1
  echo "exit=$?"
  echo "# step13_cal.py keeps one parse per serial text for its rows: checker8's reading path must write nothing into"
  echo "# the parsed log; the search for writes (no line printed: none found):"
  echo "# grep -n -E '<pattern>' checker8/evidence_in.py checker8/check.py checker8/compliance.py"
  grep -n -E '\b(log|sections|lines)\b.*\.(pop|append|remove|insert|clear|update|extend|sort)\(|\b(log|sec|section)\[[^]]*\] *=[^=]|del ' \
    checker8/evidence_in.py checker8/check.py checker8/compliance.py
  echo "found=$(grep -c -E '\b(log|sections|lines)\b.*\.(pop|append|remove|insert|clear|update|extend|sort)\(|\b(log|sec|section)\[[^]]*\] *=[^=]|del ' \
    checker8/evidence_in.py checker8/check.py checker8/compliance.py | awk -F: '{s+=$2} END {print s}')"
} > "$OUT/selftest.txt"

K1_OLD='    return failed("K1", {"contact_tick": own, "x_um": trace[own][X]'
K1_NEW='    return passed("K1", {"contact_tick": None}, None) or failed("K1", {"contact_tick": own, "x_um": trace[own][X]'
DB_OLD='    shut = [d for d in ds if d["open"] and d["doubt"] in APPLIED]'
DB_NEW='    shut = []  # planted (step 13 red): no open doubt withholds a PASS'
for red in red-k1 red-doubt; do
  clone_with "$SCR/$red" "$CAL" || { echo "step13_record: the $red clone failed" >&2; exit 1; }
  {
    echo "# T-12b step 13 $red: a clone of HEAD $HEAD_SHA with $CAL copied in and staged, and one planted change"
    echo "# (not committed in the clone); every line but the CAL lines that are as expected or caught (counted below)"
    if [ "$red" = red-k1 ]; then
      plant "$SCR/$red/checker8/rules.py" "$K1_OLD" "$K1_NEW" 2>&1
    else
      plant "$SCR/$red/checker8/doubts.py" "$DB_OLD" "$DB_NEW" 2>&1
    fi
    (cd "$SCR/$red" && hashes "$CAL" checker8/rules.py checker8/doubts.py)
    echo "# (cd <clone> && env -i PATH=/usr/bin:/bin HOME=~ LANG=C.UTF-8 TMPDIR=<tmp> python3 -I -B $CAL <scratch>)"
    (cd "$SCR/$red" && "${PY[@]}" "$CAL" "$PWD/../out-$red") > "$SCR/$red.full.txt" 2>&1
    echo "exit=$?"
    grep -v -E '^CAL \S+ \S+ .* result=(as-expected|caught) ' "$SCR/$red.full.txt"
    echo "# left out: $(grep -c -E '^CAL \S+ \S+ .* result=(as-expected|caught) ' "$SCR/$red.full.txt") CAL lines as" \
         "expected or caught"
  } > "$OUT/$red.txt"
done
{
  echo "# T-12b step 13 green: the working tree at HEAD $HEAD_SHA with the step's files"
  echo "# env -i PATH=/usr/bin:/bin HOME=~ LANG=C.UTF-8 TMPDIR=<tmp> python3 -I -B $CAL <scratch>"
  "${PY[@]}" "$CAL" "$PWD/$SCR/out-green" 2>&1
  echo "exit=$?"
} > "$OUT/readout.txt"
{
  echo "# T-12b step 13 calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
  hashes docs/evidence/T-12b/calibration_list.py docs/evidence/T-12b/calibration.txt
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/cal/calibration.txt"
  mkdir -p "$SCR/cal"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py "$SCR/cal/calibration.txt" 2>&1 |
    tail -3
  echo "exit=${PIPESTATUS[0]}"
  C="$SCR/cal/calibration.txt"
  [ -s "$C" ] && [ -s docs/evidence/T-12b/calibration.txt ] || echo "CAL_ROWS_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$C" | cut -c1-64), $(wc -c < "$C") bytes"
  if cmp -s <(grep -v '^#' "$C") <(grep -v '^#' docs/evidence/T-12b/calibration.txt); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$C") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# R398 item 2: the list's input hashes (the header's, an addendum's in their place) against HEAD; a MOVED line"
  echo "# names an input a commit since the list changed; an INDEX line one this step stages with another blob"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/cal_inputs.py 2>&1 | grep -v '^SAME '
  echo "exit=${PIPESTATUS[0]}"
} > "$OUT/calibration.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    if repo in t:
        with open(f, "w", encoding="utf-8") as h:
            h.write(t.replace(repo, "<repo>"))
' "$OUT"/selftest.txt "$OUT"/red-k1.txt "$OUT"/red-doubt.txt "$OUT"/readout.txt "$OUT"/calibration.txt
tail -2 "$OUT/selftest.txt"
for f in red-k1 red-doubt readout; do
  echo "== $f: $(grep -E '^CAL host|^A_MAX|^STEP13|^exit=' "$OUT/$f.txt" | tr '\n' ' ' | cut -c1-400)"
done
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"

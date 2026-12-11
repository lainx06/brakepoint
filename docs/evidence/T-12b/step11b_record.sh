#!/bin/bash
# step11b_record.sh: T-12b plan step 11b (NEXT 122 item 2; plan section 8 step 11, plan.md:469-473; card A4; R384 item
# 3; R389 item 2; R391 item 5): A4 against the committed v8b list (docs/evidence/T-12b/v8b-list.txt, step 11a) by
# docs/evidence/T-12b/a4_v8b.py. In order: the list remade from the committed inputs and compared byte for byte
# (v8b_list.py --check: SAME asked); the comparer's self-test (planted inputs in memory); red 1, R389's planted change
# (a clone of HEAD, K4 case 4's span starting one tick before R_t in checker8/rules.py); red 2, a planted doubt (a clone
# of HEAD whose inherited-descriptor doubt is open on every row: checker8/doubts.py's inherited() reads the run gate's
# ancestry answer as "no"); each red asked to give DIFF>0 and DIFF_V7>0 (R389 item 2: each comparator shown to change
# a cell); green, a clean clone of HEAD: DIFF=0, DIFF_V7=0, UNSEEN=0, LISTED_TOTAL=204 of 204 asked. checker-v7 from a
# clone at the tag checker-v7. The calibration list remade and cal_inputs.py (R398 item 2).
# Run from the repository root with the step's files staged:
#   timeout 14400 bash --norc docs/evidence/T-12b/step11b_record.sh
# Writes docs/evidence/T-12b/step11b/{list-check,selftest,red-r389,red-doubt,green,reds,calibration}.txt; every child
# runs under env -i with PATH and TMPDIR only (TMPDIR under build/t12b/step11b-rec/). The repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step11b_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step11b
SCR=build/t12b/step11b-rec
TMPD="$PWD/$SCR/tmp"
CMP=docs/evidence/T-12b/a4_v8b.py
MAKER=docs/evidence/T-12b/v8b_list.py
LIST=docs/evidence/T-12b/v8b-list.txt
ME=docs/evidence/T-12b/step11b_record.sh
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/v7-clone" "${SCR:?}/red-r389" "${SCR:?}/red-doubt" "${SCR:?}/green-root" "${SCR:?}/out" \
  "${SCR:?}/check" "${SCR:?}/cal"
HEAD_SHA=$(git rev-parse HEAD)
for f in "$CMP" "$ME"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step11b_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step11b_record: $f differs from its staged copy" >&2; exit 1; }
done
[ -z "$(git status --porcelain -- checker8 checker host "$MAKER" "$LIST" docs/evidence/T-12b/v8b-list.sha256)" ] ||
  { echo "step11b_record: checker8, checker, host or the list's files differ from HEAD" >&2; exit 1; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
clone() {   # clone <folder> <commit-ish>
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$1" || return 1
  env -i PATH=/usr/bin:/bin git -C "$1" checkout -q --detach "$2"
}
plant() {   # plant <clone> <file> <old text> <new text>: exact text, in one place
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import sys
root, rel, old, new = sys.argv[1:5]
p = root + "/" + rel
s = open(p, encoding="utf-8").read()
if s.count(old) != 1:
    sys.exit("plant: the text is not in one place in " + rel)
open(p, "w", encoding="utf-8").write(s.replace(old, new))
' "$@"
}
shown() {   # shown <clone> <file>: the plant, as GNU diff -U0 of the committed blob and the clone's file
  diff -U0 --label "HEAD:$2" --label "<clone>/$2" <(git show "HEAD:$2") "$1/$2"
  echo "# changed in the clone: $(env -i PATH=/usr/bin:/bin git -C "$1" status --porcelain | tr '\n' ' ')"
}
clone "$SCR/v7-clone" checker-v7 || { echo "step11b_record: the checker-v7 clone failed" >&2; exit 1; }
for d in red-r389 red-doubt green-root; do
  clone "$SCR/$d" "$HEAD_SHA" || { echo "step11b_record: the clone $d failed" >&2; exit 1; }
done
plant "$SCR/red-r389" checker8/rules.py \
  $'        held_to = total + 1\n        below = next((k for k in range(r_t, held_to)' \
  $'        held_to = total + 1\n        below = next((k for k in range(r_t - 1, held_to)' || exit 1
plant "$SCR/red-doubt" checker8/doubts.py \
  '    descends = answer(row, answers, "descends_from_d5aceed")' \
  '    descends = "no"   # planted doubt (T-12b step 11b red): the inherited descriptor open on every row' || exit 1
V8B=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B "$MAKER" --v7-root "$SCR/v7-clone")
A4=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B "$CMP")
head_lines() {
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  hashes "$CMP" "$ME" "$MAKER" "$LIST" docs/evidence/T-12b/v8b-list.sha256
  hashes checker8/*.py checker8/*.json host/a6_forms8.py host/a6_check.py host/evidence8.py host/evidence.py
  echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1)"
}
{
  echo "# T-12b step 11b: the list remade from the committed inputs at HEAD $HEAD_SHA and compared byte for byte"
  head_lines
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $MAKER --v7-root $SCR/v7-clone --out $SCR/check"
  echo "#   --check $LIST"
  "${V8B[@]}" --out "$SCR/check" --check "$LIST" 2>&1
  echo "exit=$?"
} > "$OUT/list-check.txt"
{
  echo "# T-12b step 11b: the comparer's self-test (planted inputs in memory; no checker runs)"
  hashes "$CMP"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $CMP --selftest"
  "${A4[@]}" --selftest 2>&1
  echo "exit=$?"
} > "$OUT/selftest.txt"
{
  echo "# T-12b step 11b red 1 (R389 item 2): a clone of HEAD $HEAD_SHA with K4 case 4's span starting one tick before"
  echo "# R_t; DIFF>0 and DIFF_V7>0 asked"
  head_lines
  shown "$SCR/red-r389" checker8/rules.py | sed 's/^/# /'
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $CMP $SCR/out/red-r389 --v7-root $SCR/v7-clone"
  echo "#   --v8-root $SCR/red-r389"
  "${A4[@]}" "$SCR/out/red-r389" --v7-root "$SCR/v7-clone" --v8-root "$SCR/red-r389" 2>&1
  echo "exit=$?"
} > "$OUT/red-r389.txt"
{
  echo "# T-12b step 11b red 2 (a planted doubt): a clone of HEAD $HEAD_SHA whose inherited() reads the ancestry answer"
  echo "# as \"no\", so the inherited-descriptor doubt is open on every row; DIFF>0 and DIFF_V7>0 asked"
  head_lines
  shown "$SCR/red-doubt" checker8/doubts.py | sed 's/^/# /'
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $CMP $SCR/out/red-doubt --v7-root $SCR/v7-clone"
  echo "#   --v8-root $SCR/red-doubt"
  "${A4[@]}" "$SCR/out/red-doubt" --v7-root "$SCR/v7-clone" --v8-root "$SCR/red-doubt" 2>&1
  echo "exit=$?"
} > "$OUT/red-doubt.txt"
{
  echo "# T-12b step 11b green: a clean clone of HEAD $HEAD_SHA (checker8 unchanged); DIFF=0, DIFF_V7=0, UNSEEN=0 and"
  echo "# LISTED_TOTAL=204 of 204 asked"
  head_lines
  echo "# changed in the clone: $(env -i PATH=/usr/bin:/bin git -C "$SCR/green-root" status --porcelain | wc -l) files"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $CMP $SCR/out/green --v7-root $SCR/v7-clone"
  echo "#   --v8-root $SCR/green-root"
  "${A4[@]}" "$SCR/out/green" --v7-root "$SCR/v7-clone" --v8-root "$SCR/green-root" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12b step 11b reds and green, summed from the records by the script below: each red's DIFF and DIFF_V7"
  echo "# lines by rule and by run kind (D5.4's 35 runs, read from the spec's table, or the 13 others)"
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import re, sys
d54 = {m.group(1) for m in (re.match(r"^[|] ((?:lab|matrix)-[A-Za-z0-9-]+) [|] T-", l)
                            for l in open("docs/spec-v1.md", encoding="utf-8").read().split("\n")) if m}
V = r"applies=(?:yes|no|unknown) verdict=([A-Z]+|none)"
def count(path):
    c = {"DIFF": 0, "DIFF_V7": 0}
    by = {}
    final = {}
    for l in open(path, encoding="utf-8"):
        m = re.match(r"^(DIFF|DIFF_V7) (\S+) (\S+) (K[1-8]): (.*)$", l)
        if m:
            c[m.group(1)] += 1
            t = re.match(r"^listed to %s, v8 %s, today %s " % (V, V, V), m.group(5))
            u = re.match(r"^v8 %s, today %s " % (V, V), m.group(5))
            how = ("listed to %s, v8 %s, today %s" % t.group(1, 2, 3) if t else
                   "v8 %s, today %s" % u.group(1, 2) if u else "other: " + m.group(5)[:60])
            k = (m.group(1), m.group(4), "d54" if m.group(2) in d54 else "other", how)
            by[k] = by.get(k, 0) + 1
        m = re.match(r"^(DIFF=\d+ LISTED=\d+|DIFF_V7=\d+ LISTED_V7=\d+|LISTED_TOTAL=\d+ of \d+ UNSEEN=\d+|"
                     r"exit=\d+)$", l)
        if m:
            final[m.group(1).split("=")[0]] = m.group(1)
    return c, by, final
for name, path, red in (("red-r389", sys.argv[1], True), ("red-doubt", sys.argv[2], True),
                        ("green", sys.argv[3], False)):
    c, by, final = count(path)
    print("%s lines DIFF=%d DIFF_V7=%d; %s" % (name, c["DIFF"], c["DIFF_V7"],
                                               " ".join(final[k] for k in sorted(final))))
    for k in sorted(by):
        print("  %s %s %s (%s) %d" % (k + (by[k],)))
    if red:
        ok = c["DIFF"] > 0 and c["DIFF_V7"] > 0
        print("RED %s %s (DIFF>0 and DIFF_V7>0 asked)" % (name, "as expected" if ok else "NOT AS EXPECTED"))
    else:
        ok = (c["DIFF"] == 0 and c["DIFF_V7"] == 0 and final.get("LISTED_TOTAL") == "LISTED_TOTAL=204 of 204 UNSEEN=0"
              and final.get("exit") == "exit=0")
        print("GREEN %s (no DIFF or DIFF_V7 line, LISTED_TOTAL=204 of 204 UNSEEN=0, exit 0 asked)" % (
            "as expected" if ok else "NOT AS EXPECTED"))
' "$OUT/red-r389.txt" "$OUT/red-doubt.txt" "$OUT/green.txt"
  echo "exit=$?"
  echo "# the list's L2 cells (reason holding \"L2 \") in the R389 red: v8's row file's cell and its gate field, from"
  echo "# $SCR/out/red-r389/v8/<run>/<row>.json (a FAIL the timing gate withheld shows verdict FAIL there)"
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import json, os, re, sys
lst, out = sys.argv[1:3]
for l in open(lst, encoding="utf-8"):
    m = re.match(r"^CELL (\S+) (\S+) (K[1-8]) .* reason=(.*)$", l)
    if not m or "L2 " not in m.group(4):
        continue
    run, row, rule = m.group(1, 2, 3)
    d = json.load(open(os.path.join(out, run, row + ".json"), encoding="utf-8"))
    r = next(x for x in d["rules"] if x["rule"] == rule)
    print("L2CELL %s %s %s verdict=%s gate=%s" % (run, row, rule, r["verdict"],
                                                 json.dumps(r.get("gate"), sort_keys=True)))
' "$LIST" "$SCR/out/red-r389/v8"
  echo "exit=$?"
} > "$OUT/reds.txt"
{
  echo "# T-12b step 11b calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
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
' "$OUT"/list-check.txt "$OUT"/selftest.txt "$OUT"/red-r389.txt "$OUT"/red-doubt.txt "$OUT"/green.txt \
  "$OUT"/reds.txt "$OUT"/calibration.txt
grep -E '^(CHECK SAME|CHECK DIFFERS|CHECK REFUSED|exit)' "$OUT/list-check.txt"
tail -2 "$OUT/selftest.txt"
grep -E '^(red|green|RED|GREEN|exit)' "$OUT/reds.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"

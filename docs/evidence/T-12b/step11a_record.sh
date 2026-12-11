#!/bin/bash
# step11a_record.sh: T-12b plan step 11a (NEXT 121 item 2; plan sections 2.5, 2.6 and 8 step 11; R384 item 3's form):
# docs/evidence/T-12b/v8b_list.py makes docs/evidence/T-12b/v8b-list.txt, the committed cells whose verdict
# checker-v8 changes by the spec's rules alone (D5.4 (a) with D5.2 (a); D4.7 (a) with D4.3 (a) and D4.4 (a)), and its
# sha256 goes into docs/evidence/T-12b/v8b-list.sha256, before any checker-v8 code runs on a committed run (A4 is
# step 11b). This script runs no checker8 file.
# Run from the repository root with the two scripts staged:
#   timeout 3600 bash --norc docs/evidence/T-12b/step11a_record.sh
# Red: v8b_list.py --red, nine planted inputs in memory (a planted doubt: one more run in D5.4's table, which adds that
# run's PASS cells; a D5.4 row dropped; a D4.7 measure, row, late cycle or rule changed; a FAIL in a late section; a
# late section D4.7 does not name; a T-05 run outside D5.4), each with its expected refusal or change. Green: the list
# from the committed inputs, then --check on it (SAME) and on a copy without its first CELL line (DIFFERS). checker-v7
# (the cells of the runs no committed record holds) from a clone of this repository at the tag checker-v7. Independence:
# the list maker names no checker8 file and imports only the standard library. Calibration: calibration_list.py remade
# into the scratch folder, its rows compared with the tree's list; cal_inputs.py (R398 item 2). Writes
# docs/evidence/T-12b/step11a/{red,green,check,independence,runs,calibration}.txt, the list and its sha256 file;
# every child runs under env -i with PATH and TMPDIR only (TMPDIR under build/t12b/step11a-rec/). The repository's path is `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "step11a_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/step11a
SCR=build/t12b/step11a-rec
TMPD="$PWD/$SCR/tmp"
LIST=docs/evidence/T-12b/v8b-list.txt
MAKER=docs/evidence/T-12b/v8b_list.py
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/v7-clone" "${SCR:?}/red" "${SCR:?}/green" "${SCR:?}/check" "${SCR:?}/planted" "${SCR:?}/cal"
HEAD_SHA=$(git rev-parse HEAD)
for f in "$MAKER" docs/evidence/T-12b/step11a_record.sh; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "step11a_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "step11a_record: $f differs from its staged copy" >&2; exit 1; }
done
git cat-file -e "HEAD:$LIST" 2>/dev/null && { echo "step11a_record: $LIST is committed already" >&2; exit 1; }
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/v7-clone" &&
  env -i PATH=/usr/bin:/bin git -C "$SCR/v7-clone" checkout -q --detach checker-v7 ||
  { echo "step11a_record: the checker-v7 clone failed" >&2; exit 1; }
V8B=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B "$MAKER" --v7-root "$SCR/v7-clone")
{
  echo "# T-12b step 11a red: v8b_list.py --red at HEAD $HEAD_SHA (nine planted inputs, in memory)"
  echo "# checker-v7 from the clone at checker-v7 ($(git rev-parse 'checker-v7^{commit}'))"
  hashes "$MAKER" docs/evidence/T-12b/step11a_record.sh docs/spec-v1.md
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $MAKER --v7-root $SCR/v7-clone --out $SCR/red --red"
  "${V8B[@]}" --out "$SCR/red" --red 2>&1
  echo "exit=$?"
} > "$OUT/red.txt"
mkdir -p "$SCR/green"
"${V8B[@]}" --out "$SCR/green" > "$SCR/green/v8b-list.txt" 2> "$SCR/green/stderr.txt"
GREEN_RC=$?
{
  echo "# T-12b step 11a green: the list from the committed inputs at HEAD $HEAD_SHA"
  hashes "$MAKER" docs/evidence/T-12b/step11a_record.sh docs/spec-v1.md
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $MAKER --v7-root $SCR/v7-clone --out $SCR/green"
  echo "#   > $LIST"
  echo "exit=$GREEN_RC"
  echo "stderr_bytes=$(wc -c < "$SCR/green/stderr.txt")"
  grep -E '^(RUNS|LISTED|V8B)' "$SCR/green/v8b-list.txt"
  echo "CELL lines by rule: $(grep '^CELL ' "$SCR/green/v8b-list.txt" | cut -d' ' -f4 | sort | uniq -c | tr -s ' ' |
    tr '\n' ';')"
  G="$SCR/green/v8b-list.txt"
  echo "CELL lines by reason: L1 only $(grep '^CELL ' "$G" | grep 'reason=L1 ' | grep -vc '; L2 '),"\
       "L1 and L2 $(grep '^CELL ' "$G" | grep -c 'reason=L1 .*; L2 '), L2 only $(grep -c '^CELL .* reason=L2 ' "$G")"
} > "$OUT/green.txt"
if [ "$GREEN_RC" -ne 0 ] || [ ! -s "$SCR/green/v8b-list.txt" ] || [ -s "$SCR/green/stderr.txt" ]; then
  echo "step11a_record: the green list failed (exit $GREEN_RC); nothing written to $LIST" >&2; exit 1
fi
cp -- "$SCR/green/v8b-list.txt" "$LIST"
sha256sum "$LIST" > docs/evidence/T-12b/v8b-list.sha256
mkdir -p "$SCR/planted"
awk 'BEGIN{d=0} /^CELL /&&!d{d=1; next} {print}' "$LIST" > "$SCR/planted/v8b-list.txt"
{
  echo "# T-12b step 11a check: --check remakes the list and compares it byte for byte"
  hashes "$LIST" "$SCR/planted/v8b-list.txt"
  echo "# the list: $(wc -c < "$LIST") bytes, $(grep -c '^CELL ' "$LIST") CELL lines; the planted copy:"\
       "$(wc -c < "$SCR/planted/v8b-list.txt") bytes, $(grep -c '^CELL ' "$SCR/planted/v8b-list.txt") CELL lines"
  echo "# env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B $MAKER --v7-root $SCR/v7-clone --out $SCR/check"
  echo "#   --check $LIST"
  "${V8B[@]}" --out "$SCR/check" --check "$LIST" 2>&1
  echo "exit=$?"
  echo "# the same on the planted copy (its first CELL line left out): DIFFERS asked"
  "${V8B[@]}" --out "$SCR/check" --check "$SCR/planted/v8b-list.txt" 2>&1 | cut -c1-200
  echo "exit=${PIPESTATUS[0]}"
} > "$OUT/check.txt"
{
  echo "# T-12b step 11a independence: the list maker runs no checker-v8 code"
  hashes "$MAKER"
  echo "# grep -c checker8 $MAKER"
  echo "checker8_mentions=$(grep -c 'checker8' "$MAKER")"
  echo "# its import lines"
  grep -nE '^(import|from) |^ +(import|from) ' "$MAKER"
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import ast, sys
tree = ast.parse(open(sys.argv[1], encoding="utf-8").read())
names = sorted({a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} |
               {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)})
std = set(sys.stdlib_module_names)
print("IMPORTS %s" % " ".join(names))
print("NO_V8=%s" % ("YES" if all(x in std for x in names) else "NO"))
' "$MAKER"
} > "$OUT/independence.txt"
{
  echo "# T-12b step 11a runs (information, not a check): per run of D5.4's table, the list's L1 cells, whether"
  echo "# checker-v7's matrix output (the green run's, under $SCR/green/v7/) refuses every row (every cell INCONCLUSIVE"
  echo "# with applies unknown; a recorded run says recorded), and step 6's withheld count (step6/facts.txt ROW lines)"
  hashes "$LIST" docs/evidence/T-12b/step6/facts.txt
  env -i PATH=/usr/bin:/bin python3 -I -B -c '
import json, os, re, sys
lst, facts, v7 = sys.argv[1:4]
d54 = [m.group(1) for m in (re.match(r"^[|] ((?:lab|matrix)-[A-Za-z0-9-]+) [|] T-", l)
                            for l in open("docs/spec-v1.md", encoding="utf-8").read().split("\n")) if m]
l1 = {}
for l in open(lst, encoding="utf-8"):
    if l.startswith("CELL ") and "reason=L1 " in l:
        l1[l.split(" ")[1]] = l1.get(l.split(" ")[1], 0) + 1
six, run = {}, None
for l in open(facts, encoding="utf-8"):
    if l.startswith("RUN "):
        run = l.split(" ")[1]
    m = re.search(r" withheld=(\S+)", l) if l.startswith("  ROW ") else None
    if m and m.group(1) != "-":
        six[run] = six.get(run, 0) + len(m.group(1).split(","))
counts = {"with_l1": 0, "without_l1": 0, "without_l1_all_refused": 0}
for r in d54:
    p = os.path.join(v7, r, "matrix.json")
    if os.path.exists(p):
        cells = [(c["applies"], c["verdict"]) for row in json.load(open(p))["rows"] for c in row["rules"].values()]
        ref = "yes" if cells and all(c == (None, "INCONCLUSIVE") for c in cells) else "no"
    else:
        ref = "recorded"
    counts["with_l1" if r in l1 else "without_l1"] += 1
    counts["without_l1_all_refused"] += r not in l1 and ref == "yes"
    print("D54RUN %s l1_cells=%d v7_all_rows_refused=%s step6_withheld=%d" % (r, l1.get(r, 0), ref, six.get(r, 0)))
print("D54RUNS runs=%d %s" % (len(d54), " ".join("%s=%d" % kv for kv in counts.items())))
' "$LIST" docs/evidence/T-12b/step6/facts.txt "$SCR/green/v7"
  echo "exit=$?"
} > "$OUT/runs.txt"
{
  echo "# T-12b step 11a calibration list: remade at HEAD $HEAD_SHA (calibration_list.py reads HEAD's blobs)"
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
' "$OUT"/red.txt "$OUT"/green.txt "$OUT"/check.txt "$OUT"/independence.txt "$OUT"/runs.txt "$OUT"/calibration.txt
tail -2 "$OUT/red.txt"
grep -E '^(exit|RUNS|LISTED|CELL lines)' "$OUT/green.txt"
grep -E '^(CHECK SAME|CHECK DIFFERS|CHECK REFUSED|exit)' "$OUT/check.txt"
grep -E '^(checker8_mentions|IMPORTS|NO_V8)' "$OUT/independence.txt"
grep -E '^(D54RUNS|exit)' "$OUT/runs.txt"
grep -E '^CAL_ROWS_SAME|^CAL_INPUTS|^INDEX|^exit=' "$OUT/calibration.txt"
cat docs/evidence/T-12b/v8b-list.sha256

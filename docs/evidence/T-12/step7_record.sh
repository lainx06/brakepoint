#!/bin/bash
# step7_record.sh: throwaway (T-12 step 7, NEXT 112 item 2; R390; plan sections 6 and 8 step 7): A5, A7 and A8, each
# red then green. A4's records are step7/a4-r389-*.txt (a4_r389_record.sh, stop 7b's commit).
#   timeout 5400 bash --norc docs/evidence/T-12/step7_record.sh
# Reds, each in a clone of HEAD (the owner's R390 commit) under build/t12/step7r/, given only the files named:
#   red-a5.txt        the A5 test (tests/host/test_t12_aisle.py) without the six a-f<i>.scn: no pair can be made
#   red-lists.txt     the six files without the two lists naming them (R390 item 2, as R388 item 1): G3-v5's
#                     V5_FILES (tests/host/test_t11b_grammar.py) and T12-R-listed (tests/host/test_t12_rules.py)
#   red-a5-plant.txt  every step-7 test file and the six files, a-f2.scn's person moved 300 mm off the path
#   red-a7.txt        the A7 test (tests/host/test_t12_cross.py) on checker8/evidence_in.py without R384 item 6's
#                     check (the RUN line's scenario_sha256 no longer compared)
#   red-a7-scan.txt   docs/evidence/T-12/a7_scenario_check.py on a copy of its scope with one use of the name
#                     planted in checker8/rules.py
#   red-a8.txt        docs/evidence/T-12/a8_engineering.py with T-11b's excerpt planted (one TRACE x of simd.a-ref2)
# Greens, in the working tree: green-tests.txt (the four tests), a5-counts.txt (the pairs and K4's cases, from the
# test module's own functions), a7.txt, a8.txt. Every child runs under env -i with PATH and TMPDIR only (TMPDIR is
# build/t12/step7-tmp); the repository's absolute path is written <repo> and TMPDIR's <tmp> in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step7_record: run it from the repository root" >&2; exit 1; }
ROOT="$PWD"
OUT=docs/evidence/T-12/step7
SCR=build/t12/step7r
TMPD="$PWD/build/t12/step7-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}"/clone-* "${SCR:?}/scan-plant" "${SCR:?}/a8-plant" "${SCR:?}"/a8-out-*
HEAD_SHA=$(git rev-parse HEAD)
AISLE=(tests/host/fixtures-t12/a-f0.scn tests/host/fixtures-t12/a-f1.scn tests/host/fixtures-t12/a-f2.scn
       tests/host/fixtures-t12/a-f3.scn tests/host/fixtures-t12/a-f4.scn tests/host/fixtures-t12/a-f5.scn)
TESTS=(tests/host/test_t12_aisle.py tests/host/test_t12_cross.py tests/host/test_t12_rules.py
       tests/host/test_t11b_grammar.py)
UT=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -B -W ignore::ResourceWarning -m unittest -v)
PY=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B)

clone() {   # clone <name> <file>...: a clone of HEAD with the named working-tree files copied in and staged
  local c="$SCR/clone-$1" f
  shift
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$c" || return 1
  env -i PATH=/usr/bin:/bin git -C "$c" checkout -q --detach "$HEAD_SHA" || return 1
  for f in "$@"; do
    cp -- "$f" "$c/$f" || return 1
    env -i PATH=/usr/bin:/bin git -C "$c" add -- "$f" || return 1   # staged, as in the tree: listings read the index
  done
  echo "$c"
}
plant() {   # plant <file> <old> <new>: replace the one occurrence of old in file (python, as data)
  "${PY[@]}" -c '
import sys
p, old, new = sys.argv[1:4]
s = open(p, encoding="latin-1").read()
if s.count(old) != 1:
    sys.exit("plant: %r is not in %s once" % (old, p))
open(p, "w", encoding="latin-1").write(s.replace(old, new))
' "$1" "$2" "$3"
}
header() {   # header <file> <text>...
  local f="$1"
  shift
  printf '# %s\n' "$@" > "$f"
}

# --- red: A5 without its files ---------------------------------------------------------------------------------------
C=$(clone a5 tests/host/test_t12_aisle.py) || { echo "step7_record: clone failed" >&2; exit 1; }
header "$OUT/red-a5.txt" "T-12 step 7 red (A5): a clone of HEAD $HEAD_SHA with tests/host/test_t12_aisle.py only" \
  "(cd build/t12/step7r/clone-a5 && ${UT[*]} test_t12_aisle) in tests/host"
(cd "$C/tests/host" && "${UT[@]}" test_t12_aisle >> "$ROOT/$OUT/red-a5.txt" 2>&1)
echo "exit=$?" >> "$OUT/red-a5.txt"

# --- red: the six files without the lists naming them ----------------------------------------------------------------
C=$(clone lists "${AISLE[@]}") || exit 1
header "$OUT/red-lists.txt" "T-12 step 7 red (R390 item 2): a clone of HEAD $HEAD_SHA with the six a-f<i>.scn only" \
  "(cd build/t12/step7r/clone-lists/tests/host && ${UT[*]}" \
  "  test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before" \
  "  test_t12_rules.Fixtures.test_every_fixture_is_listed)"
(cd "$C/tests/host" && "${UT[@]}" test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before \
  test_t12_rules.Fixtures.test_every_fixture_is_listed >> "$ROOT/$OUT/red-lists.txt" 2>&1)
echo "exit=$?" >> "$OUT/red-lists.txt"

# --- red: A5 on a planted 2D file ------------------------------------------------------------------------------------
C=$(clone a5plant "${AISLE[@]}" "${TESTS[@]}") || exit 1
plant "$C/tests/host/fixtures-t12/a-f2.scn" $'\nperson_y_mm=0\n' $'\nperson_y_mm=300\n' || exit 1
header "$OUT/red-a5-plant.txt" "T-12 step 7 red (A5 planted): a clone of HEAD $HEAD_SHA with step 7's test files and" \
  "the six a-f<i>.scn, a-f2.scn's person_y_mm=0 made person_y_mm=300 (the person 300 mm off the path)" \
  "(cd build/t12/step7r/clone-a5plant/tests/host && ${UT[*]} test_t12_aisle)"
(cd "$C/tests/host" && "${UT[@]}" test_t12_aisle >> "$ROOT/$OUT/red-a5-plant.txt" 2>&1)
echo "exit=$?" >> "$OUT/red-a5-plant.txt"

# --- red: A7's r7-hash-edit on a copy without the check --------------------------------------------------------------
C=$(clone a7 tests/host/test_t12_cross.py) || exit 1
plant "$C/checker8/evidence_in.py" ' or run.get("scenario_sha256") != file_sha:' ':' || exit 1
header "$OUT/red-a7.txt" "T-12 step 7 red (A7 r7-hash-edit): a clone of HEAD $HEAD_SHA with" \
  "tests/host/test_t12_cross.py," \
  "checker8/evidence_in.py's RUN check without its scenario_sha256 comparison" \
  "(cd build/t12/step7r/clone-a7/tests/host && ${UT[*]} test_t12_cross)"
(cd "$C/tests/host" && "${UT[@]}" test_t12_cross >> "$ROOT/$OUT/red-a7.txt" 2>&1)
echo "exit=$?" >> "$OUT/red-a7.txt"

# --- red: A7's scan on a planted copy of its scope -------------------------------------------------------------------
P="$SCR/scan-plant"
mkdir -p "$P"
git ls-files -z -- 'checker8/*.py' host/evidence8.py host/a6_forms8.py 'docs/evidence/T-12/*.py' |
  xargs -0 cp --parents -t "$P" -- || exit 1
"${PY[@]}" -c '
import sys
p = sys.argv[1] + "/checker8/rules.py"
with open(p, "a", encoding="utf-8") as f:
    f.write("\n\ndef _planted(text):\n    return sim_model.%s(text)\n" % "_".join(("scenario", "check")))
' "$PWD/$P" || exit 1
header "$OUT/red-a7-scan.txt" "T-12 step 7 red (A7 scan): a copy of the scope with one call planted at the end of" \
  "checker8/rules.py; ${PY[*]} docs/evidence/T-12/a7_scenario_check.py --root build/t12/step7r/scan-plant"
"${PY[@]}" docs/evidence/T-12/a7_scenario_check.py --root "$P" >> "$OUT/red-a7-scan.txt" 2>&1
echo "exit=$?" >> "$OUT/red-a7-scan.txt"

# --- red: A8 on a planted excerpt ------------------------------------------------------------------------------------
E=docs/evidence/T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt
E11=docs/evidence/T-11/runs/t11-2d-20261205T193121Z/serial-excerpt.txt   # as committed (both are read)
for f in "$E" "$E11"; do
  mkdir -p "$SCR/a8-plant/$(dirname "$f")"
  cp -- "$f" "$SCR/a8-plant/$f" || exit 1
done
plant "$SCR/a8-plant/$E" $'\tTRACE 100 10465600 960000 2000 OK ' $'\tTRACE 100 10465601 960000 2000 OK ' || exit 1
header "$OUT/red-a8.txt" "T-12 step 7 red (A8): T-11b's excerpt with simd.a-ref2's TRACE 100 x 10465600 made 10465601" \
  "${PY[*]} docs/evidence/T-12/a8_engineering.py build/t12/step7r/a8-out-red --excerpt-root build/t12/step7r/a8-plant"
"${PY[@]}" docs/evidence/T-12/a8_engineering.py "$SCR/a8-out-red" --excerpt-root "$SCR/a8-plant" \
  >> "$OUT/red-a8.txt" 2>&1
echo "exit=$?" >> "$OUT/red-a8.txt"

# --- greens, in the working tree -------------------------------------------------------------------------------------
header "$OUT/green-tests.txt" "T-12 step 7 green: the working tree at HEAD $HEAD_SHA with step 7's files" \
  "(cd tests/host && ${UT[*]} test_t12_aisle test_t12_cross" \
  "  test_t12_rules.Fixtures.test_every_fixture_is_listed" \
  "  test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before)"
(cd tests/host && "${UT[@]}" test_t12_aisle test_t12_cross test_t12_rules.Fixtures.test_every_fixture_is_listed \
  test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before >> "$ROOT/$OUT/green-tests.txt" 2>&1)
echo "exit=$?" >> "$OUT/green-tests.txt"
header "$OUT/a5-counts.txt" "T-12 step 7 A5: the pairs and K4's cases (fixture, 1D case, 2D case, 1D verdict) from" \
  "tests/host/test_t12_aisle.py's pairs() and k4_counts(), in the working tree"
(cd tests/host && "${PY[@]}" -c '
import sys
sys.path.insert(0, ".")
import test_t12_aisle as t
t.setUpModule()
try:
    rows = t.pairs()
    print("pairs=%d unpaired=%d" % (len(rows), sum(1 for r in rows if r[3] is None)))
    by = {}
    for _, _, _, f in rows:
        by[f["fixture"]] = by.get(f["fixture"], 0) + 1
    print("by fixture: %s" % " ".join("%s=%d" % kv for kv in sorted(by.items())))
    for k, n in t.k4_counts().items():
        print("K4 %s 1d_case=%s 2d_case=%s verdict=%s rows=%d" % (k + (n,)))
    print("case-5 rows: %s" % " ".join("%s:%s" % (r[0], r[1]) for r in rows if r[3]["one"]["K4"][2] == 5))
finally:
    t.tearDownModule()
' >> "$ROOT/$OUT/a5-counts.txt" 2>&1)
echo "exit=$?" >> "$OUT/a5-counts.txt"
header "$OUT/a7.txt" "T-12 step 7 A7 (R384 item 7) green, run after staging (it lists git's index):" \
  "${PY[*]} docs/evidence/T-12/a7_scenario_check.py"
"${PY[@]}" docs/evidence/T-12/a7_scenario_check.py >> "$OUT/a7.txt" 2>&1
echo "exit=$?" >> "$OUT/a7.txt"
header "$OUT/a8.txt" "T-12 step 7 A8 green: ${PY[*]} docs/evidence/T-12/a8_engineering.py build/t12/step7r/a8-out-green"
"${PY[@]}" docs/evidence/T-12/a8_engineering.py "$SCR/a8-out-green" >> "$OUT/a8.txt" 2>&1
echo "exit=$?" >> "$OUT/a8.txt"

"${PY[@]}" -c '
import os, sys
repo, tmp = os.getcwd(), sys.argv[1]
for f in sys.argv[2:]:
    t = open(f, encoding="utf-8").read()
    open(f, "w", encoding="utf-8").write(t.replace(tmp, "<tmp>").replace(repo, "<repo>"))
' "$TMPD" "$OUT"/red-a5.txt "$OUT"/red-lists.txt "$OUT"/red-a5-plant.txt "$OUT"/red-a7.txt "$OUT"/red-a7-scan.txt \
  "$OUT"/red-a8.txt "$OUT"/green-tests.txt "$OUT"/a5-counts.txt "$OUT"/a7.txt "$OUT"/a8.txt
for f in red-a5 red-lists red-a5-plant red-a7 red-a7-scan red-a8 green-tests a5-counts a7 a8; do
  echo "== $OUT/$f.txt"
  grep -E '^(Ran |OK|FAILED|exit=|R384_ITEM7|pairs=|.*\| A8 rows=)' "$OUT/$f.txt" | cut -c1-200
done

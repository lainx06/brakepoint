#!/bin/bash
# r398_record.sh: T-12b, R398 item 2's commit (NEXT 118 item 2): the calibration list's dated addendum
# (docs/evidence/T-12b/r398_addendum.py, already run on the list in the tree) and the check of the list's input hashes
# against HEAD (docs/evidence/T-12b/cal_inputs.py). Run from the repository root with every file of the commit staged:
#   timeout 1800 bash --norc docs/evidence/T-12b/r398_record.sh
# Red: a clone of HEAD (the list without the addendum) with cal_inputs.py copied in: three inputs moved, exit 1.
# Green: the tree: none moved, exit 0. Planted: cal_inputs.py on copies of the tree's list, each with one change it
# must see (an addendum hash changed, an addendum line removed, a malformed hash line, an addendum naming a path the
# header does not, a path named twice, a hash line among the rows, no Inputs line, an empty file), then in a clone a
# staged input (INDEX) and a commit that lacks inputs (MISSING). Remake: calibration_list.py run at HEAD into the
# scratch folder, its rows compared with the list's. Append: HEAD's list is a byte prefix of the tree's.
# Writes docs/evidence/T-12b/r398/{red,green,planted,remake,append}.txt; every child runs under env -i with PATH only
# (and TMPDIR, build/t12b/r398-rec/tmp). The repository's path is written `<repo>`.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "r398_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12b/r398
SCR=build/t12b/r398-rec
TMPD="$PWD/$SCR/tmp"
LIST=docs/evidence/T-12b/calibration.txt
CI=docs/evidence/T-12b/cal_inputs.py
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/red" "${SCR:?}/idx" "${SCR:?}/planted" "${SCR:?}/remake"
mkdir -p "$SCR/planted" "$SCR/remake"
HEAD_SHA=$(git rev-parse HEAD)
STEP=("$LIST" "$CI" docs/evidence/T-12b/r398_addendum.py docs/evidence/T-12b/r398_record.sh)
for f in "${STEP[@]}"; do
  git ls-files --error-unmatch -- "$f" > /dev/null 2>&1 || { echo "r398_record: $f is not staged" >&2; exit 1; }
  [ -z "$(git diff --name-only -- "$f")" ] || { echo "r398_record: $f differs from its staged copy" >&2; exit 1; }
done
grep -q '^# Addendum ' "$LIST" || { echo "r398_record: the list in the tree has no addendum" >&2; exit 1; }
PY=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B)
hashes() { local f; for f in "$@"; do echo "#   $(sha256sum "$f" | cut -c1-64)  $f"; done; }
ver() { echo "# $(env -i PATH=/usr/bin:/bin python3 --version 2>&1); $(env -i PATH=/usr/bin:/bin git --version)"; }

env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/red" &&
  cp -- "$CI" "$SCR/red/$CI" || { echo "r398_record: the red clone failed" >&2; exit 1; }
{
  echo "# T-12b R398 item 2 red: a clone of HEAD $HEAD_SHA (the list as committed, no addendum) with $CI copied in"
  (cd "$SCR/red" && hashes "$LIST" "$CI")
  ver
  echo "# (cd <clone> && env -i PATH=/usr/bin:/bin python3 -I -B $CI)"
  (cd "$SCR/red" && "${PY[@]}" "$CI" 2>&1; echo "exit=$?")
} > "$OUT/red.txt"
{
  echo "# T-12b R398 item 2 green: the working tree at HEAD $HEAD_SHA with the addendum appended"
  hashes "${STEP[@]}"
  ver
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B $CI"
  "${PY[@]}" "$CI" 2>&1; echo "exit=$?"
} > "$OUT/green.txt"

P="$SCR/planted"
# The planted copies, each one change of the tree's list (the cases are fixed text here; no value is pasted into
# the program): the addendum's thresholds hash with its last digit changed; the addendum's spec line removed; the
# header's first hash cut to 63 digits; the addendum's thresholds line naming a path the header lacks; the header's
# f0.scn line repeated first; a hash line put after the first row; the Inputs line renamed; an empty file.
"${PY[@]}" -c '
import sys
src, out = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()
L = t.split("\n")
add = next(i for i, l in enumerate(L) if l.startswith("# Addendum "))
inp = L.index("# Inputs (HEAD\x27s blobs):")
th = next(i for i in range(add, len(L)) if L[i].endswith("  checker8/thresholds.json"))
sp = next(i for i in range(add, len(L)) if L[i].endswith("  docs/spec-v1.md"))
f0 = next(i for i in range(inp, add) if L[i].endswith("  target/tests/fixtures/f0.scn"))
row = next(i for i, l in enumerate(L) if l.startswith("r-m1 K1 "))
def changed(i, new):
    M = list(L); M[i] = new; return "\n".join(M)
cases = {
    "addendum-hash": changed(th, L[th][:67] + ("1" if L[th][67] != "1" else "2") + L[th][68:]),
    "addendum-line-removed": "\n".join(L[:sp] + L[sp + 1:]),
    "malformed": changed(inp + 1, L[inp + 1][:4] + L[inp + 1][5:]),
    "addendum-new-path": changed(th, L[th] + "x"),
    "header-twice": "\n".join(L[:inp + 1] + [L[f0]] + L[inp + 1:]),
    "among-rows": "\n".join(L[:row + 1] + ["#   " + "0" * 64 + "  target/tests/fixtures/f0.scn"] + L[row + 1:]),
    "no-inputs-line": changed(inp, "# Inputs:"),
    "empty": "",
}
for name, text in cases.items():
    assert text != t, name
    open("%s/%s.txt" % (out, name), "w", encoding="utf-8").write(text)
' "$LIST" "$P" || { echo "r398_record: the planted copies failed" >&2; exit 1; }
{
  echo "# T-12b R398 item 2 planted: $CI on copies of the tree's list (sha256 $(sha256sum "$LIST" | cut -c1-64)),"
  echo "# each with one change; then a clone of HEAD with the tree's list and $CI copied in, an input staged changed"
  echo "# (INDEX), and --rev at a commit that lacks four inputs (MISSING). Expected: the named line, then the exit."
  for n in addendum-hash:'MOVED checker8/thresholds.json':1 addendum-line-removed:'MOVED docs/spec-v1.md':1 \
           malformed:'REFUSED (line 5: a malformed hash line)':2 \
           addendum-new-path:'the addendum names checker8/thresholds.jsonx, which the header does not':2 \
           header-twice:'REFUSED (the header names target/tests/fixtures/f0.scn twice)':2 \
           among-rows:'REFUSED (line 74: a hash line outside':2 \
           no-inputs-line:'REFUSED (no line `# Inputs':2 empty:'REFUSED (the list is empty)':2; do
    name=${n%%:*}; rest=${n#*:}; want=${rest%:*}; wrc=${rest##*:}
    echo "## $name: $(sha256sum "$P/$name.txt" | cut -c1-64); expected a line holding '$want', exit $wrc"
    echo "# env -i PATH=/usr/bin:/bin python3 -I -B $CI --list <copy>"
    o=$("${PY[@]}" "$CI" --list "$P/$name.txt" 2>&1); rc=$?
    printf '%s\n' "$o" | grep -E -v '^(SAME|# list) '
    echo "exit=$rc"
    if printf '%s\n' "$o" | grep -q -F -- "$want" && [ "$rc" = "$wrc" ]; then echo "PLANT $name SEEN"
    else echo "PLANT $name NOT_SEEN"; fi
  done
  env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/idx" &&
    cp -- "$LIST" "$SCR/idx/$LIST" && cp -- "$CI" "$SCR/idx/$CI" &&
    printf '\n' >> "$SCR/idx/checker8/thresholds.json" &&
    env -i PATH=/usr/bin:/bin git -C "$SCR/idx" add -- checker8/thresholds.json ||
    { echo "r398_record: the index clone failed" >&2; exit 1; }
  echo "## index: the clone's checker8/thresholds.json with one newline appended, staged; expected 'INDEX"
  echo "## checker8/thresholds.json staged=' and CAL_INPUTS=SAME, exit 0"
  echo "# (cd <clone> && env -i PATH=/usr/bin:/bin python3 -I -B $CI)"
  o=$(cd "$SCR/idx" && "${PY[@]}" "$CI" 2>&1); rc=$?
  printf '%s\n' "$o" | grep -E -v '^(SAME|# list) '
  echo "exit=$rc"
  if printf '%s\n' "$o" | grep -q '^INDEX checker8/thresholds.json staged=' && [ "$rc" = 0 ]; then
    echo "PLANT index SEEN"; else echo "PLANT index NOT_SEEN"; fi
  OLD=$(git rev-parse --short 193fc88^)
  echo "## missing: --rev $OLD (193fc88's parent, before R396 item 3's copies); expected 'MISSING"
  echo "## docs/evidence/T-12b/t07-records/' lines and CAL_INPUTS=MOVED, exit 1"
  echo "# (cd <clone> && env -i PATH=/usr/bin:/bin python3 -I -B $CI --rev $OLD)"
  o=$(cd "$SCR/idx" && "${PY[@]}" "$CI" --rev "$OLD" 2>&1); rc=$?
  printf '%s\n' "$o" | grep -E -v '^(SAME|# list) '
  echo "exit=$rc"
  if printf '%s\n' "$o" | grep -q '^MISSING docs/evidence/T-12b/t07-records/' && [ "$rc" = 1 ]; then
    echo "PLANT missing SEEN"; else echo "PLANT missing NOT_SEEN"; fi
} > "$OUT/planted.txt"
seen=$(grep -c ' SEEN$' "$OUT/planted.txt"); all=$(grep -c '^PLANT ' "$OUT/planted.txt")
echo "PLANTED seen=$seen of $all" >> "$OUT/planted.txt"

{
  echo "# T-12b R398 item 2 remake: calibration_list.py at HEAD $HEAD_SHA into the scratch folder"
  hashes docs/evidence/T-12b/calibration_list.py "$LIST"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12b/calibration_list.py $SCR/remake/calibration.txt"
  "${PY[@]}" docs/evidence/T-12b/calibration_list.py "$SCR/remake/calibration.txt" 2>&1 | tail -3
  echo "exit=${PIPESTATUS[0]}"
  [ -s "$SCR/remake/calibration.txt" ] && [ -s "$LIST" ] || echo "CAL_ROWS_SAME=NO (a file is empty)"
  echo "# remade sha256 $(sha256sum "$SCR/remake/calibration.txt" | cut -c1-64), $(wc -c < "$SCR/remake/calibration.txt") bytes"
  if cmp -s <(grep -v '^#' "$SCR/remake/calibration.txt") <(grep -v '^#' "$LIST"); then
    echo "CAL_ROWS_SAME=YES ($(grep -c -v '^#' "$LIST") lines)"; else echo "CAL_ROWS_SAME=NO"; fi
  echo "# header lines of the remade list that the list (with its addendum) does not hold:"
  grep '^#' "$SCR/remake/calibration.txt" | grep -v -x -F -f <(grep '^#' "$LIST")
  echo "# end"
} > "$OUT/remake.txt"

{
  echo "# T-12b R398 item 2 append: HEAD's list against the tree's"
  echo "# HEAD:$LIST sha256 $(git show "HEAD:$LIST" | sha256sum | cut -c1-64), $(git show "HEAD:$LIST" | wc -c) bytes,"
  echo "#   $(git show "HEAD:$LIST" | wc -l) lines"
  echo "# $LIST sha256 $(sha256sum "$LIST" | cut -c1-64), $(wc -c < "$LIST") bytes, $(wc -l < "$LIST") lines"
  n=$(git show "HEAD:$LIST" | wc -c)
  if cmp -s -n "$n" <(git show "HEAD:$LIST") "$LIST"; then echo "APPEND_ONLY=YES (HEAD's $n bytes are the tree's first)"
  else echo "APPEND_ONLY=NO"; fi
  echo "# the lines appended:"
  tail -n +"$(( $(git show "HEAD:$LIST" | wc -l) + 1 ))" "$LIST"
  echo "# end"
} > "$OUT/append.txt"
"${PY[@]}" -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/planted.txt" "$OUT/remake.txt" "$OUT/append.txt"
for f in red green; do echo "== $f: $(tail -2 "$OUT/$f.txt" | tr '\n' ' ')"; done
tail -1 "$OUT/planted.txt"
grep -E '^(CAL_ROWS_SAME|exit=|CAL=)' "$OUT/remake.txt"
grep -E '^APPEND_ONLY' "$OUT/append.txt"

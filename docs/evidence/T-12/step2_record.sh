#!/bin/bash
# step2_record.sh: throwaway (T-12 step 2, NEXT 108 item 2; R385 item 1; plan section 8 step 2): A3's red and green.
#   timeout 1800 bash --norc docs/evidence/T-12/step2_record.sh
# Red: a clone of HEAD (the commit before step 2) in build/t12/step2-red/clone, with this step's test file copied in
# and today's readers put in the new readers' places by three stand-ins that load them (checker/evidence_in.py as
# checker8/evidence_in.py, host/evidence.py as host/evidence8.py, host/a6_check.py as host/a6_forms8.py); the test file
# runs there. Green: the same test file in the working tree, with the step's readers. Then the counts step2.md cites
# (docs/evidence/T-12/step2_facts.py) and the refusal coverage of the A3 tests (docs/evidence/T-12/step2_cover.py).
# Writes docs/evidence/T-12/step2/{red,green,facts,cover}.txt and prints each one's summary lines. Every child runs
# under env -i with PATH and TMPDIR only (CLAUDE.md T-01e; TMPDIR is build/t12/step2-tmp: without it, where /tmp is
# read-only, Python's tempfile falls back to the current folder); the repository's absolute path is written `<repo>`
# in the records.
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step2_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step2
SCR=build/t12/step2-red
TMPD="$PWD/build/t12/step2-tmp"
mkdir -p "$OUT" "$SCR" "$TMPD"
rm -rf -- "${SCR:?}/clone"
HEAD_SHA=$(git rev-parse HEAD)
env -i PATH=/usr/bin:/bin git clone -q --no-hardlinks . "$SCR/clone"
rc=$?
[ "$rc" -eq 0 ] || { echo "step2_record: git clone failed ($rc)" >&2; exit 1; }
env -i PATH=/usr/bin:/bin git -C "$SCR/clone" checkout -q --detach "$HEAD_SHA"
rc=$?
[ "$rc" -eq 0 ] || { echo "step2_record: checkout failed ($rc)" >&2; exit 1; }
cp -- tests/host/test_t12_readers.py "$SCR/clone/tests/host/test_t12_readers.py"
mkdir -p "$SCR/clone/checker8"
stand_in() {   # stand_in TARGET SOURCE: TARGET loads SOURCE's names (today's reader in the new reader's place)
  cat > "$SCR/clone/$1" <<EOF
"""T-12 step 2's red run only (docs/evidence/T-12/step2_record.sh): today's reader, $2, in $1's place."""
import importlib.util
import os

_P = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), *"$2".split("/"))
_S = importlib.util.spec_from_file_location("t12_red_" + os.path.basename(_P)[:-3], _P)
_M = importlib.util.module_from_spec(_S)
_S.loader.exec_module(_M)
globals().update({k: v for k, v in vars(_M).items() if not k.startswith("__")})
if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
EOF
}
stand_in checker8/evidence_in.py checker/evidence_in.py
stand_in host/evidence8.py host/evidence.py
stand_in host/a6_forms8.py host/a6_check.py
RUN=(env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning -m unittest discover
     -t tests/host -s tests/host -p test_t12_readers.py -v)
{
  echo "# T-12 step 2 red: a clone of HEAD $HEAD_SHA with tests/host/test_t12_readers.py copied in and today's readers"
  echo "# (checker/evidence_in.py, host/evidence.py, host/a6_check.py) loaded by stand-ins in the new readers' places"
  for f in checker8/evidence_in.py host/evidence8.py host/a6_forms8.py; do
    echo "# $f: $(head -1 "$SCR/clone/$f" | cut -c1-110)"
  done
  echo "# (cd build/t12/step2-red/clone && ${RUN[*]})"
  (cd "$SCR/clone" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12 step 2 green: the working tree at HEAD $HEAD_SHA with step 2's files"
  echo "# ${RUN[*]}"
  "${RUN[@]}" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# T-12 step 2 facts: env -i PATH=/usr/bin:/bin TMPDIR=build/t12/step2-tmp python3 -I -B \\"
  echo "#   docs/evidence/T-12/step2_facts.py"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B docs/evidence/T-12/step2_facts.py 2>&1
  echo "exit=$?"
} > "$OUT/facts.txt"
{
  echo "# T-12 step 2 refusal coverage: env -i PATH=/usr/bin:/bin TMPDIR=build/t12/step2-tmp python3 -I -B \\"
  echo "#   -W ignore::ResourceWarning \\"
  echo "#   docs/evidence/T-12/step2_cover.py"
  env -i PATH=/usr/bin:/bin TMPDIR="$TMPD" python3 -I -B -W ignore::ResourceWarning \
    docs/evidence/T-12/step2_cover.py 2>&1
  echo "exit=$?"
} > "$OUT/cover.txt"
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/facts.txt" "$OUT/cover.txt"
for f in red green; do
  echo "== $OUT/$f.txt"
  grep -E '^(test_|Ran |OK|FAILED|exit=)' "$OUT/$f.txt" | grep -vE ' \.\.\. ok$' | tail -n 30
done
for f in facts cover; do
  echo "== $OUT/$f.txt"
  grep -v '^  ' "$OUT/$f.txt"
done

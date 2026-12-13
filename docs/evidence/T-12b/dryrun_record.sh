#!/bin/bash
# dryrun_record.sh: throwaway (T-12b step 15, A7; NEXT 134): copies one dry run's records from build/ into
# docs/evidence/T-12b/dryrun/run<N>/, with the paths of this machine written as names.
#   bash --norc docs/evidence/T-12b/dryrun_record.sh N        (repository root; reads build/t12b/dryrun-N{,.txt})
# Copied: dryrun.txt (swap/dryrun.sh's own output and its exit line), verify.txt (verify.sh's whole output in the
# clone), gate.txt and gate-previous.txt (the baseline gate's), stand-in-baseline.json (what `check.py baseline`
# printed in the clone: a stand-in, never the owner's baseline), swap.txt, and suite-lines.txt: host-test.txt's and
# hero-test.txt's runner lines (every "Ran <n> tests", "OK", "FAILED (...)", "host-test: ..." and "hero-test: ..."
# line, and every FAIL: or ERROR: line), with both logs' sha256 and line counts. The whole logs stay in build/.
# Also written: reasons-check.txt, swap/reasons.py's check of the patches and reasons as they are when this runs.
# In every copy the repository's absolute path is written <repo> (so the clone is <repo>/build/t12b/dryrun-N/clone),
# TMPDIR's <tmp> and HOME's <home>.
set -u
N=${1:-}
[[ $N =~ ^[1-9]$ ]] || { echo "dryrun_record: give the run's number" >&2; exit 1; }
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "dryrun_record: run it from the repository root" >&2; exit 1; }
SRC=build/t12b/dryrun-$N
OUT=docs/evidence/T-12b/dryrun/run$N
[ -s "$SRC.txt" ] && [ -d "$SRC" ] || { echo "dryrun_record: no $SRC.txt or $SRC/" >&2; exit 1; }
grep -q '^dryrun exit=' "$SRC.txt" || { echo "dryrun_record: $SRC.txt has no exit line (still running?)" >&2; exit 1; }
[ ! -e "$OUT" ] || { echo "dryrun_record: $OUT exists already" >&2; exit 1; }
mkdir -p "$OUT"
cp -- "$SRC.txt" "$OUT/dryrun.txt"
for f in verify.txt gate.txt gate-previous.txt swap.txt; do
  [ -f "$SRC/$f" ] && cp -- "$SRC/$f" "$OUT/$f"
done
[ -f "$SRC/verdicts.json" ] && cp -- "$SRC/verdicts.json" "$OUT/stand-in-baseline.json"
{
  for f in host-test.txt hero-test.txt; do
    if [ -f "$SRC/$f" ]; then
      echo "# $f: sha256 $(sha256sum < "$SRC/$f" | cut -c1-64), $(wc -l < "$SRC/$f") lines"
      grep -E '^(Ran [0-9]+ tests|OK|FAILED \(|host-test: |hero-test: |FAIL: |ERROR: )' "$SRC/$f"
    else
      echo "# $f: not made"
    fi
  done
} > "$OUT/suite-lines.txt"
{
  echo "# the swap's reasons at the time of this record (HEAD $(git rev-parse --short HEAD), index):"
  echo "\$ python3 -I -B docs/evidence/T-12b/swap/reasons.py check docs/evidence/T-12b/swap/patches" \
    "docs/evidence/T-12b/swap/reasons.txt"
  python3 -I -B docs/evidence/T-12b/swap/reasons.py check docs/evidence/T-12b/swap/patches \
    docs/evidence/T-12b/swap/reasons.txt
  echo "exit=$?"
} > "$OUT/reasons-check.txt" 2>&1
python3 -I -B -c '
import os, sys
repo, tmp, home = os.getcwd(), os.environ.get("TMPDIR", ""), os.path.expanduser("~")
for f in sys.argv[1:]:
    with open(f, encoding="utf-8", errors="surrogateescape") as h:
        t = h.read()
    for old, new in ((repo, "<repo>"), (tmp, "<tmp>"), (home, "<home>")):
        if old:
            t = t.replace(old, new)
    with open(f, "w", encoding="utf-8", errors="surrogateescape") as h:
        h.write(t)
' "$OUT"/*
ls "$OUT" | tr '\n' ' '; echo
grep -h '^A7\|^dryrun exit' "$OUT/dryrun.txt"

#!/bin/bash --norc
# T-11 step 4's other records (docs/evidence/T-11/step3c/checks.sh's form with step 4's files). Usage (repository root,
# a shell without the SDP):
#   env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step4/checks.sh NAME
# NAME is one of:
#   compile-try  docs/evidence/T-11/compile-try.sh on the three new target/tests programs
#   docs         the doc changes R369 item 3 rules (trial b's blocks): docs/evidence/T-11/step4/patch_4_docs.py, a copy
#                of stop-4/patch_4_docs.py beside step4/patch_4_docs.txt, a copy of stop-4/patch_4b_docs.txt (both
#                copies checked byte for byte first), run on this repository; it changes docs/scenario-format.md,
#                docs/trace-format.md and docs/isolation.md
#   citations    docs/evidence/T-11/stop-4/citations.py with a clean clone of HEAD at build/t11/step4-base (made here,
#                refused if it exists) as its repository and this working tree (the docs changed) as its clone c1
#   try          docs/evidence/T-11/try-t11.sh (it also writes docs/evidence/T-11/step4/try-build-t11.txt)
#   diffs        GNU diff -U0 (not git diff: T-01f) of each script step 4 copied from a model against the model, in
#                the order below, each with its command and exit status (1: they differ; 0: the same)
# Writes only build/t11/step4-NAME.txt and .raw (refused if either exists), and what NAME's program writes as said
# above: the command, HEAD, the status and sha256 of the step's files and of the script run, its output and exit
# code. The repository's absolute path and TMPDIR's value are written <repo> and <tmpdir>, replaced as data by Python.
set -u
N=${1:-}
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "checks: run it from the repository root" >&2; exit 2; }
[ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR" ] || { echo "checks: TMPDIR is not a folder" >&2; exit 2; }
E=docs/evidence/T-11
case "$N" in
  compile-try) S=$E/compile-try.sh ;;
  docs) S=$E/step4/patch_4_docs.py ;;
  citations) S=$E/stop-4/citations.py ;;
  try) S=$E/try-t11.sh ;;
  diffs) S=/usr/bin/diff ;;
  *) echo "checks: give NAME (compile-try, docs, citations, try, diffs)" >&2; exit 2 ;;
esac
OUT=build/t11/step4-$N.txt
[ -e "$OUT" ] && { echo "checks: exists already: $OUT" >&2; exit 2; }
[ -e "$OUT.raw" ] && { echo "checks: exists already: $OUT.raw" >&2; exit 2; }
PROGS="target/tests/steer_probe.c target/tests/contract_probe.c target/tests/mono_ns.c"
DIFFS="docs/evidence/T-07b/t07b-run.sh $E/t11-run.sh
docs/evidence/T-07b/block-t07b.sh $E/block-t11-2d.sh
docs/evidence/T-07b/block-t07b.sh $E/block-t11-6a.sh
docs/evidence/T-07b/build-t07b.sh $E/build-t11.sh
docs/evidence/T-07b/stop3/f8_autorun.sh $E/t11_autorun.sh
target/image/autorun.sh $E/t11_autorun.sh
docs/evidence/T-07b/try-t07b.sh $E/try-t11.sh
docs/evidence/T-07b/stop3/sdp_stand_in.py $E/step4/sdp_stand_in.py
$E/stop-4/patch_4_docs.py $E/step4/patch_4_docs.py
$E/stop-4/patch_4b_docs.txt $E/step4/patch_4_docs.txt
$E/step3c/record.sh $E/step4/record.sh
$E/step3c/checks.sh $E/step4/checks.sh"
FILES="$PROGS docs/scenario-format.md docs/trace-format.md docs/isolation.md $E/stop-4/patch_4_docs.py
$E/stop-4/patch_4b_docs.txt $E/step4/patch_4_docs.py $E/step4/patch_4_docs.txt $E/stop-4/citations.py $E/build-t11.sh
$E/t11_autorun.sh $E/t11-run.sh $E/block-t11-2d.sh $E/block-t11-6a.sh $E/try-t11.sh $E/step4/sdp_stand_in.py $E/step4/guest_stand_in.py
$E/step4/checks.sh $E/compile-try.sh"
{
  case "$N" in
    compile-try) echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S $PROGS" ;;
    docs) echo "\$ env -i PATH=/usr/bin:/bin python3 -I -B $S ." ;;
    citations) echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" git clone -q --no-hardlinks . build/t11/step4-base"
               echo "\$ env -i PATH=/usr/bin:/bin python3 -I -B $S build/t11/step4-base ." ;;
    try) echo "\$ env -i PATH=/usr/bin:/bin HOME=\"\$HOME\" bash --norc $S" ;;
    diffs) echo "\$ /usr/bin/diff -U0 <model> <copy> (each pair below)" ;;
  esac
  echo "T-11 step 4 check $N, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "HEAD $(git rev-parse HEAD) branch $(git branch --show-current)"
  echo "\$ git status --porcelain -- (the step's files)"
  git status --porcelain -- $FILES
  echo "\$ sha256sum (each input; a missing file says so)"
  for f in $FILES; do
    if [ -f "$f" ]; then sha256sum "$f"; else echo "missing $f"; fi
  done
  echo
  case "$N" in
    compile-try)
      # shellcheck disable=SC2086
      env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc "$S" $PROGS 2>&1
      echo "exit=$?" ;;
    docs)
      ok=yes
      for p in "patch_4_docs.py patch_4_docs.py" "patch_4b_docs.txt patch_4_docs.txt"; do
        set -- $p
        if cmp -s -- "$E/stop-4/$1" "$E/step4/$2"; then echo "copy $E/step4/$2 = $E/stop-4/$1 (cmp: same)"
        else echo "copy $E/step4/$2 is not $E/stop-4/$1"; ok=no; fi
      done
      if [ "$ok" = yes ]; then env -i PATH=/usr/bin:/bin python3 -I -B "$S" . 2>&1; echo "exit=$?"
      else echo "exit=not run (a copy differs)"; fi ;;
    citations)
      [ ! -e build/t11/step4-base ] || { echo "build/t11/step4-base exists already"; exit 2; }
      env -i PATH=/usr/bin:/bin HOME="$HOME" git clone -q --no-hardlinks . build/t11/step4-base 2>&1
      echo "clone exit=$? HEAD $(git -C build/t11/step4-base rev-parse HEAD)"
      env -i PATH=/usr/bin:/bin python3 -I -B "$S" build/t11/step4-base . 2>&1
      echo "exit=$?" ;;
    try)
      env -i PATH=/usr/bin:/bin HOME="$HOME" bash --norc "$S" 2>&1
      echo "exit=$?" ;;
    diffs)
      printf '%s\n' "$DIFFS" | while read -r a b; do
        echo "\$ /usr/bin/diff -U0 $a $b"
        /usr/bin/diff -U0 -- "$a" "$b" 2>&1
        echo "exit=$?"
        echo
      done ;;
  esac
} > "$OUT.raw" 2>&1 < /dev/null
R='import os, sys; t = open(sys.argv[1], encoding="utf-8").read()
t = t.replace(os.getcwd() + "/", "<repo>/").replace(os.environ["TMPDIR"], "<tmpdir>")
open(sys.argv[2], "w", encoding="utf-8").write(t)'
python3 -I -B -c "$R" "$OUT.raw" "$OUT"
echo "checks: done; see $OUT"

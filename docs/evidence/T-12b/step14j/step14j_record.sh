#!/usr/bin/env bash
# throwaway evidence script, not product code (T-12b step 14j, NEXT 131; R409 item 1): red, green and mutants of
# checker-v8-pre's run-gate tie (checker8/evidence_in.py gate_run(), RULE9_RE), each in a fresh clone of HEAD under
# build/t12b/step14j/clones/<name> (a fixed folder, removed first) with tests/host/test_t12b_tie.py copied in:
#   red:     HEAD's checker8 (the tie took "  rule 9: replay driver " only): the new-form cases and block L's L1 copy
#            fail;
#   green:   the tree's checker8/evidence_in.py copied in: every case passes;
#   m-old:   green with the old condition restored (R409 item 1's mutant);
#   m-loose: green with the tie taking any line that starts "  rule 9";
#   m-draft: green with the step's first draft of RULE9_RE (labels [A-Za-z0-9_.-]+, none empty), which takes labels
#            the gate cannot print and refuses the empty label of a section named simd alone.
# Each mutant must fail at least one T12B-TIE case. Run from the repository root with the step's files in the tree:
#   bash --norc docs/evidence/T-12b/step14j/step14j_record.sh > docs/evidence/T-12b/step14j/record.txt 2>&1
set -u
E=docs/evidence/T-12b/step14j
C=build/t12b/step14j/clones
head=$(git rev-parse HEAD)
h() { sha256sum < "$1" | cut -c1-64; }
echo "# step14j_record.sh sha256 $(h $E/step14j_record.sh); HEAD $head"
echo "# test_t12b_tie.py sha256 $(h tests/host/test_t12b_tie.py)"
echo "# tree checker8/evidence_in.py sha256 $(h checker8/evidence_in.py)"
mkdir -p -- "$C"
NOW='if not after or not RULE9_RE.match(after[0]):'
DRAFT_RE='RULE9_RE = re.compile(r"  rule 9(?: \([A-Za-z0-9_.-]+(?: [A-Za-z0-9_.-]+)*\))?: replay driver ")'
plant() {   # plant <file> <old text> <new text>: exact text, in one place
  python3 -I -c '
import sys
p, a, b = sys.argv[1:]
s = open(p).read()
if s.count(a) != 1:
    sys.exit("plant: the text is not in one place")
open(p, "w").write(s.replace(a, b))
' "$@"
}
fail=0
for name in red green m-old m-loose m-draft; do
  d=$C/$name
  python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$d"
  env -i PATH=/usr/bin:/bin HOME="$HOME" git clone -q --no-hardlinks . "$d" &&
    (cd "$d" && env -i PATH=/usr/bin:/bin HOME="$HOME" git checkout -q --detach "$head") ||
    { echo "STOP: clone $name"; exit 1; }
  cp -- tests/host/test_t12b_tie.py "$d/tests/host/test_t12b_tie.py"
  [ "$name" = red ] || cp -- checker8/evidence_in.py "$d/checker8/evidence_in.py"
  f=$d/checker8/evidence_in.py
  case $name in
    m-old) plant "$f" "$NOW" 'if not after or not after[0].startswith("  rule 9: replay driver "):' || exit 1 ;;
    m-loose) plant "$f" "$NOW" 'if not after or not after[0].startswith("  rule 9"):' || exit 1 ;;
    m-draft) line=$(grep -m1 '^RULE9_RE = ' "$f"); plant "$f" "$line" "$DRAFT_RE" || exit 1 ;;
  esac
  echo "== $name: checker8/evidence_in.py sha256 $(h "$f")"
  [ "$name" = red ] || [ "$name" = green ] ||
    diff -U0 --label "<tree>/checker8/evidence_in.py" --label "<$name>/checker8/evidence_in.py" \
      checker8/evidence_in.py "$f" | sed 's/^/   | /'
  (cd "$d/tests/host" && timeout 1500 env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 TMPDIR="$TMPDIR" \
     python3 -B -W ignore::ResourceWarning -m unittest -v test_t12b_tie) > "$C/$name.out" 2>&1
  rc=$?
  grep -E ' \.\.\. (ok|FAIL|ERROR)$|^Ran |^OK|^FAILED' "$C/$name.out" | sed 's/^/   /'
  tags=$(grep -oE 'T12B-TIE-[a-z0-9-]+' "$C/$name.out" | sort -u | tr '\n' ' ')
  echo "   failing tags: ${tags:-none}"
  case $name in
    red) want="a failure"
         [ "$rc" != 0 ] && echo "$tags" | grep -q 'T12B-TIE-new' && echo "$tags" | grep -q 'T12B-TIE-l1' && ok=yes ||
           ok=no ;;
    green) want="all pass"; [ "$rc" = 0 ] && ok=yes || ok=no ;;
    *) want="caught"; [ "$rc" != 0 ] && [ -n "$tags" ] && ok=yes || ok=no ;;
  esac
  [ "$ok" = yes ] || fail=$((fail + 1))
  echo "RESULT $name exit=$rc wanted=$want as_wanted=$ok"
done
echo "STEP14J_TIE=$([ "$fail" = 0 ] && echo PASS || echo FAIL) (red, green, 3 mutants; $fail not as wanted)"

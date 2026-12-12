#!/usr/bin/env bash
# throwaway evidence script, not product code (T-12b step 14k, NEXT 131; R409 item 3, "the try plants the refusal"):
# docs/evidence/T-12b/readout_l.py from the tree, run in a fresh clone of HEAD whose checker8/evidence_in.py has the
# refusal planted: gate_run()'s condition before step 14j (R409 item 1), which took "  rule 9: replay driver " only, so
# checker-v8-pre refuses block L's runs; on the committed block L copies with the readout's committed command line.
# Wanted: exit 1, A6=FAIL, the reasons naming "l1 V8_RUN_GATE refused" and "l2 V8_RUN_GATE refused", and
# V8_RUN_GATE l1=refused l2=refused.
# Run from the repository root:
#   bash --norc docs/evidence/T-12b/step14k/readout_red.sh > docs/evidence/T-12b/step14k/readout-red.txt 2>&1
set -u
E=docs/evidence/T-12b/step14k
B=docs/evidence/T-12b/block-l
d=build/t12b/step14k/clones/readout-red
O=build/t12b/step14k/readout-red.out
head=$(git rev-parse HEAD)
h() { sha256sum | cut -c1-64; }
echo "# readout_red.sh sha256 $(h < $E/readout_red.sh); HEAD $head"
echo "# readout_l.py (tree) sha256 $(h < docs/evidence/T-12b/readout_l.py)"
python3 -I -c 'import os,shutil,sys; d=sys.argv[1]; shutil.rmtree(d) if os.path.isdir(d) else None' "$d"
mkdir -p -- build/t12b/step14k/clones
env -i PATH=/usr/bin:/bin HOME="$HOME" git clone -q --no-hardlinks . "$d" &&
  (cd "$d" && env -i PATH=/usr/bin:/bin HOME="$HOME" git checkout -q --detach "$head") ||
  { echo "STOP: clone"; exit 1; }
cp -- docs/evidence/T-12b/readout_l.py "$d/docs/evidence/T-12b/readout_l.py"
python3 -I - "$d/checker8/evidence_in.py" <<'PY' || { echo "STOP: plant"; exit 1; }
import sys
p = sys.argv[1]
a = "if not after or not RULE9_RE.match(after[0]):"
b = 'if not after or not after[0].startswith("  rule 9: replay driver "):'
s = open(p).read()
if s.count(a) != 1:
    sys.exit("plant: the text is not in one place")
open(p, "w").write(s.replace(a, b))
PY
echo "# clone checker8/evidence_in.py sha256 $(h < "$d/checker8/evidence_in.py") (HEAD's:" \
  "$(git show "$head:checker8/evidence_in.py" | h)); the plant:"
diff -U0 --label "HEAD:checker8/evidence_in.py" --label "<clone>/checker8/evidence_in.py" \
  <(git show "$head:checker8/evidence_in.py") "$d/checker8/evidence_in.py" | sed 's/^/#   /'
(cd "$d" && timeout 3000 env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B \
   docs/evidence/T-12b/readout_l.py \
   --l1 $B/l1/lab-20261212T170149Z --l2 $B/l2/matrix-reference-20261212T171023Z \
   --decode-l1 $B/l1/records/decode-l1.txt --decode-l2 $B/l2/records/decode-l2.txt \
   --records-l1 $B/l1/records --records-l2 $B/l2/records) > "$O" 2>&1
rc=$?
grep -E '^(V8 |V8CHECK|A6=|V8_RUN_GATE|  - )' "$O" | cut -c1-300 | sed 's/^/   /'
a6=$(grep -m1 -E '^A6=' "$O" | cut -d' ' -f1)
gate=$(grep -E '^V8_RUN_GATE ' "$O" | cut -d' ' -f1-3)
ok=no
[ "$rc" = 1 ] && [ "$a6" = A6=FAIL ] && grep -q 'l1 V8_RUN_GATE refused' "$O" &&
  grep -q 'l2 V8_RUN_GATE refused' "$O" && [ "$gate" = "V8_RUN_GATE l1=refused l2=refused" ] && ok=yes
echo "RESULT exit=$rc $a6 $gate wanted=exit 1, A6=FAIL, both refusals named as_wanted=$ok"
echo "READOUT_RED=$([ "$ok" = yes ] && echo PASS || echo FAIL)"

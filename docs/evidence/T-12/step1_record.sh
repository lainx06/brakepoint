#!/bin/bash
# step1_record.sh: throwaway (T-12 step 1, NEXT 108 item 2; R385 item 1): the red and green records of step 1.
#   timeout 600 bash --norc docs/evidence/T-12/step1_record.sh
# Red: HEAD (the commit before step 1) exported by `git archive` into build/t12/step1-red/tree, with this step's two
# test files and A2's script copied in, and the two test files run there: the document and the thresholds file do not
# exist, so they fail. Green: the same two test files in the working tree. Then A2 on the document and on its planted
# copies. Writes docs/evidence/T-12/step1/{red,green,a2-rules,a2-red}.txt and build/t12/step1-red/; prints each
# record's last lines. Environment: env -i with PATH only, for every child (CLAUDE.md T-01e).
set -u
[ -f docs/tasks/T-12.md ] && [ -d .git ] || { echo "step1_record: run it from the repository root" >&2; exit 1; }
OUT=docs/evidence/T-12/step1
SCR=build/t12/step1-red
mkdir -p "$OUT" "$SCR"
rm -rf -- "${SCR:?}/tree"
mkdir -p "$SCR/tree"
git archive --format=tar HEAD | tar -x -C "$SCR/tree"
rc=$?
[ "$rc" -eq 0 ] || { echo "step1_record: git archive HEAD failed ($rc)" >&2; exit 1; }
for f in tests/host/test_t12_rules_doc.py tests/host/test_t12_thresholds.py docs/evidence/T-12/a2_rules.py; do
  mkdir -p "$SCR/tree/$(dirname "$f")"
  cp -- "$f" "$SCR/tree/$f"
done
RUN=(env -i PATH=/usr/bin:/bin python3 -I -B -W ignore::ResourceWarning -m unittest discover -t tests/host -s tests/host
     -p 'test_t12_*.py' -v)
{
  echo "# T-12 step 1 red: HEAD $(git rev-parse HEAD) exported, with the step's test files copied in"
  for f in docs/checker-rules-v8.md checker8/thresholds.json; do
    if [ -e "$SCR/tree/$f" ]; then echo "# $f: present"; else echo "# $f: absent"; fi
  done
  echo "# (cd build/t12/step1-red/tree && ${RUN[*]})"
  (cd "$SCR/tree" && "${RUN[@]}" 2>&1)
  echo "exit=$?"
} > "$OUT/red.txt"
{
  echo "# T-12 step 1 green: the working tree at HEAD $(git rev-parse HEAD) with step 1's files"
  echo "# ${RUN[*]}"
  "${RUN[@]}" 2>&1
  echo "exit=$?"
} > "$OUT/green.txt"
{
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py
  echo "exit=$?"
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py --doc build/t12/no-such-document.md"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py --doc build/t12/no-such-document.md
  echo "exit=$?"
} > "$OUT/a2-rules.txt"
{
  echo "# env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py --red"
  env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/a2_rules.py --red
  echo "exit=$?"
} > "$OUT/a2-red.txt"
# the repository's absolute path never goes into a committed record: replaced as data, not as sed program text
# (CLAUDE.md T-01e D1h), by `<repo>`
env -i PATH=/usr/bin:/bin python3 -I -B -c '
import os, sys
repo = os.getcwd()
for f in sys.argv[1:]:
    with open(f, encoding="utf-8") as h:
        t = h.read()
    with open(f, "w", encoding="utf-8") as h:
        h.write(t.replace(repo, "<repo>"))
' "$OUT/red.txt" "$OUT/green.txt" "$OUT/a2-rules.txt" "$OUT/a2-red.txt"
for f in red green a2-rules a2-red; do
  echo "== $OUT/$f.txt"
  tail -n 4 "$OUT/$f.txt"
done

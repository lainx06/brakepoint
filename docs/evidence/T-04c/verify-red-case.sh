#!/bin/bash
# T-04c card A5, the red half (R152; plan.md 12.3): ./verify.sh on a copy of T-05's run with one plant-trace byte
# changed must print DIFFERENT and exit non-zero; the unchanged copy must give SAME and exit 0. A plain-shell script.
#
#   bash docs/evidence/T-04c/verify-red-case.sh > docs/evidence/T-04c/verify-red-case.txt
#
# The copies go to build/verify-red-case/ (ignored by git; removed on exit): runs/<run>/ and report/report.json (the
# committed report with its run folder set to the copy, and its serial.log hash set to the copy's, so that only the
# replay can tell the changed copy apart). The byte: the first digit of C7's velocity on its TRACE line of cycle 400.
# Exit 0 only if both cases give what is expected.
set -u
cd "$(cd -- "$(dirname -- "$0")" && pwd -P)/../../.." || exit 2
for v in $(compgen -e); do
  case $v in GIT_*) unset "$v" ;; esac
done
B=build/verify-red-case
ID=lab-20261114T043339Z
rm -rf -- "${B:?}"
trap 'rm -rf -- "${B:?}"' EXIT
bad=0
for case in unchanged changed; do
  rm -rf -- "${B:?}"
  mkdir -p -- "$B/runs" "$B/report" "$B/tmp" || exit 2
  cp -r -- "docs/evidence/T-05/runs/$ID" "$B/runs/$ID" || exit 2
  python3 -I -B -c '
import hashlib, json, re, sys
case, b, rid = sys.argv[1:]
log = "%s/runs/%s/serial.log" % (b, rid)
if case == "changed":
    text = open(log, "rb").read().decode("latin-1")
    i = re.search(r"=== CRASHLAB BEGIN simd\.C7\r?\n", text).start()
    m = re.compile(r"\nTRACE 400 (-?\d+) (-?\d+) ").search(text, i)
    x = m.start(2)
    assert x < text.index("=== CRASHLAB END simd.C7 ", i)
    new = "1" if text[x] != "1" else "2"
    print("changed: simd.C7 TRACE 400, velocity %s -> %s%s (one byte)" % (m.group(2), new, m.group(2)[1:]))
    open(log, "wb").write((text[:x] + new + text[x + 1:]).encode("latin-1"))
rep = json.load(open("docs/evidence/T-04c/reports/%s/report.json" % rid, encoding="utf-8"))
rep["run"]["folder"] = "%s/runs/%s" % (b, rid)
rep["evidence"]["serial_log_sha256"] = hashlib.sha256(open(log, "rb").read()).hexdigest()
json.dump(rep, open("%s/report/report.json" % b, "w", encoding="utf-8"))
' "$case" "$B" "$ID" || exit 2
  printf '%s C6,C7 docs/evidence/T-04c/verdicts/%s %s/report\n' "$B/runs/$ID" "$ID" "$B" > "$B/runs.txt"
  echo "== the $case copy: env -i PATH=/usr/bin:/bin HOME=<scratch> TMPDIR=<scratch> bash ./verify.sh" \
    "--evidence-only --runs $B/runs.txt"
  env -i PATH=/usr/bin:/bin HOME="$PWD/$B/tmp" TMPDIR="$PWD/$B/tmp" bash ./verify.sh --evidence-only \
    --runs "$B/runs.txt" </dev/null 2>&1 | sed "s|$PWD/||g"
  rc=${PIPESTATUS[0]}
  echo "verify.sh exit status: $rc"
  if [ "$case" = unchanged ]; then [ "$rc" -eq 0 ] || bad=1; else [ "$rc" -ne 0 ] || bad=1; fi
  echo
done
echo "red case: $([ $bad -eq 0 ] && echo 'the unchanged copy exit 0, the changed copy exit non-zero, as expected' ||
  echo 'NOT as expected')"
exit $bad

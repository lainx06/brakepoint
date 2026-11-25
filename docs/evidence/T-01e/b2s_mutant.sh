#!/bin/bash
# T-01e R283 Q1's condition: test_b2s_staged_counts_a_changed_copy (tests/host/test_t01e_units.py) is a control: it
# passes while host/src_stamp.py's staged check works. This shows it fails when that check is broken (CLAUDE.md, T-01 M5:
# show the condition failing once). In a fresh `git clone --no-local` of COMMIT under the fixed folder
# build/t01e/b2s-mutant/ (removed at the end), the test runs on src_stamp.py as committed, then on two mutants of the
# clone's copy (never this checkout's; src_stamp.py is baseline-guarded):
#   m1  cmd_staged no longer sees a changed copy (its DIFF branch never taken: the copy is called ok)
#   m2  cmd_staged sees it but does not count it (stage_blob_mismatches leaves DIFF out)
# Each mutant changes exactly one line of cmd_staged (checked); its diff is printed. Every run is under env -i with
# named variables (R282 condition 3). Usage, from the repository root:  bash docs/evidence/T-01e/b2s_mutant.sh COMMIT
# Exit 0 when the test passed as committed and failed, with its tag and the test run, on both mutants; 1 otherwise.
set -u
export LC_ALL=C
for v in $(compgen -e); do case $v in GIT_*) unset "$v" ;; esac; done
ROOT=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel) || exit 2
cd -- "$ROOT" || exit 2
C=$(git rev-parse --verify -q "${1:?usage: b2s_mutant.sh COMMIT}^{commit}") || { echo "b2s_mutant: no commit $1"; exit 2; }
B=build/t01e/b2s-mutant
[ ! -e "$B" ] || rm -rf -- "${B:?}"
mkdir -p -- "$B/home" "$B/tmp" || exit 2
git clone --quiet --no-local -- "$ROOT" "$B/repo" || exit 2
git -C "$B/repo" -c advice.detachedHead=false checkout --quiet "$C" || exit 2
S=$B/repo/host/src_stamp.py
echo "T-01e B2s mutants: date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) commit=$C"
echo "host/src_stamp.py as committed: sha256 $(sha256sum < "$S" | cut -c1-64)"
echo "tests/host/test_t01e_units.py as committed: sha256 $(sha256sum < "$B/repo/tests/host/test_t01e_units.py" | cut -c1-64)"
cp -- "$S" "$B/src_stamp.orig.py" || exit 2
b2s() {   # run the one test in the clone; print unittest's result lines and the failure's first line
  (cd -- "$B/repo" && env -i PATH=/usr/bin:/bin HOME="$ROOT/$B/home" LC_ALL=C TMPDIR="$ROOT/$B/tmp" timeout 600 \
     python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p test_t01e_units.py \
     -k test_b2s_staged_counts_a_changed_copy < /dev/null) > "$B/run.txt" 2>&1
  local r=$?
  grep -E '^(test_b2s_\S+ .*\.\.\. |Ran [0-9]+ test|OK|FAILED|AssertionError: B2s)' "$B/run.txt" | sed "s#$ROOT#<repo>#g" | cut -c1-240
  echo "unittest exit $r"
  return $r
}
mutate() {   # mutate NAME OLD NEW: replace the one occurrence of OLD inside cmd_staged (refuse 0 or 2+)
  env -i PATH=/usr/bin:/bin python3 -I -B - "$B/src_stamp.orig.py" "$S" "$2" "$3" <<'EOF'
import sys
src, dst, old, new = sys.argv[1:]
text = open(src, encoding="utf-8").read()
start = text.index("def cmd_staged(")
end = text.index("\ndef ", start + 1)
body = text[start:end]
if body.count(old) != 1:
    sys.exit("mutate: %r occurs %d times in cmd_staged" % (old, body.count(old)))
open(dst, "w", encoding="utf-8").write(text[:start] + body.replace(old, new) + text[end:])
EOF
}
rc=0
echo "== as committed"
b2s; r0=$?
[ $r0 -eq 0 ] || rc=1
for m in m1 m2; do
  case $m in
    m1) mutate m1 'elif entry[1] != sha:' 'elif False:' || exit 2 ;;
    m2) mutate m2 'bad += verdict != "ok"' 'bad += verdict not in ("ok", "DIFF")' || exit 2 ;;
  esac
  echo "== mutant $m: host/src_stamp.py sha256 $(sha256sum < "$S" | cut -c1-64); the diff:"
  diff -U0 "$B/src_stamp.orig.py" "$S" | sed -n '3,$p' | grep -v '^@@'
  out=$(b2s); r=$?
  printf '%s\n' "$out"
  if [ $r -eq 0 ] || ! printf '%s\n' "$out" | grep -q '^AssertionError: B2s: ' || ! printf '%s\n' "$out" | grep -q '^Ran 1 test'; then
    echo "mutant $m: NOT caught"; rc=1
  else
    echo "mutant $m: caught (the test ran and failed with its tag)"
  fi
  cp -- "$B/src_stamp.orig.py" "$S" || exit 2
done
left=$(ls -A -- "$B/tmp" | wc -l)
echo "tmp files left: $left"
rm -rf -- "${B:?}"
[ $rc -eq 0 ] && echo "B2s mutants: PASS (passes as committed, fails on m1 and m2)" || echo "B2s mutants: FAIL"
exit $rc

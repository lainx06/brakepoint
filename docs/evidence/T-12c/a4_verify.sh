#!/bin/bash
# a4_verify.sh: throwaway, not product code (T-12c A4; NEXT 138). Runs ./verify.sh --evidence-only in this
# repository with the owner's real tag checker-v8, as the card's A4 asks ("exit 0, eight runs `verdicts EQUAL  replay
# SAME`, the planted `edit` and `cut` rows EXPECTED"), and keeps what it prints, with what it ran on:
#   bash --norc docs/evidence/T-12c/a4_verify.sh > docs/evidence/T-12c/step4/a4-verify.txt 2>&1
# It refuses unless: the working tree is clean against HEAD (no tracked file changed between this record's lines and
# the run), the tag checker-v8 is an annotated tag on a commit, and the run list and planted list exist and are not
# empty. It prints the clock check (40 s) before and after, then verify.sh's output whole, its exit, and the counts
# read from that output: run lines with `verdicts EQUAL` and `replay SAME`, planted rows EXPECTED, and the summary's
# "stricter on N" line. verify.sh runs under env -i with PATH, HOME and LANG, and TMPDIR at a fixed scratch folder
# build/t12c/a4/ (emptied first; verify.sh's own mktemp -d folder goes inside it and verify.sh removes it). It writes
# nothing else; no network; no QEMU.
set -u
[ -f docs/tasks/T-12c.md ] || { echo "a4_verify: run it from the repository root"; exit 2; }
S=build/t12c/a4
die() { echo "a4_verify: $*"; exit 2; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || die "the working tree differs from HEAD"
[ "$(git cat-file -t checker-v8 2>/dev/null)" = tag ] || die "checker-v8 is not an annotated tag"
tagc=$(git rev-parse --verify -q 'checker-v8^{commit}') || die "checker-v8 names no commit"
for f in docs/verify-runs.txt docs/verify-planted.txt verify.sh; do [ -s "$f" ] || die "$f is missing or empty"; done
mkdir -p -- "$S" && rm -rf -- "${S:?}"/* && mkdir -p -- "$S/tmp" "$S/home" || die "scratch folder"
echo "# a4_verify.sh sha256 $(sha256sum < "$0" | cut -c1-64)"
echo "# HEAD $(git rev-parse HEAD); tag checker-v8 (annotated) on $tagc"
for f in verify.sh docs/verify-runs.txt docs/verify-planted.txt; do
  echo "# input $f sha256 $(sha256sum < "$f" | cut -c1-64)"
done
echo "# git $(git --version | cut -d' ' -f3); python3 $(python3 -c 'import platform; print(platform.python_version())')"
echo "# command: env -i PATH=/usr/bin:/bin HOME=<scratch>/home LANG=C.UTF-8 TMPDIR=<scratch>/tmp timeout 1800 bash verify.sh --evidence-only"
echo "# clock before: $(python3 -I -B docs/evidence/T-12c/clock_check.py 40 | tail -n 1)"
BA=$PWD/$S
env -i PATH=/usr/bin:/bin HOME="$BA/home" LANG=C.UTF-8 TMPDIR="$BA/tmp" \
  timeout --kill-after=30 1800 bash verify.sh --evidence-only > "$S/verify.txt" 2>&1 < /dev/null
v=$?
echo "# clock after: $(python3 -I -B docs/evidence/T-12c/clock_check.py 40 | tail -n 1)"
echo "# verify.sh's output, whole:"
cat -- "$S/verify.txt"
echo "# verify.sh exit=$v"
runs=$(grep -cE '^(lab|matrix)-.*  verdicts EQUAL  replay SAME$' "$S/verify.txt")   # run 1 wanted text between the two
reps=$(grep -c '^  report verdicts EQUAL  report text EQUAL ' "$S/verify.txt")
planted=$(grep -cE '  planted (edit|cut) EXPECTED  ' "$S/verify.txt")
lines=$(grep -cvE '^(#|$)' docs/verify-runs.txt)   # run lines: verify.sh skips lines starting with # and empty ones
echo "A4_COUNTS runs_verdicts_EQUAL_replay_SAME=$runs of $lines run-list lines; reports_EQUAL=$reps; planted_EXPECTED=$planted"
grep -o 'is stricter on [0-9]* of them' "$S/verify.txt" | sed 's/^/A4_STRICTER /'
leftover=$(find "$S/tmp" -mindepth 1 -maxdepth 1 | wc -l)
echo "A4_TMP_LEFT=$leftover (verify.sh's temporary folders left in $S/tmp)"
if [ "$v" = 0 ] && [ "$runs" = 8 ] && [ "$lines" = 8 ] && [ "$reps" = 8 ] && [ "$planted" = 2 ]; then
  echo "A4=PASS (verify.sh exit 0; 8 of 8 runs verdicts EQUAL replay SAME; 8 reports EQUAL; edit and cut EXPECTED)"
  exit 0
fi
echo "A4=FAIL (exit $v, runs $runs of $lines, reports $reps, planted $planted)"
exit 1

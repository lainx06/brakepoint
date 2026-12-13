#!/bin/bash
# baseline_rehearsal.sh: throwaway, not product code (T-12c scope item 4; NEXT 137: "the hand-off gives the owner,
# in order, the baseline command (with what its record should show), the tag command, ..."). The builder's
# rehearsal of the owner's commands 1 to 4 of docs/evidence/T-12c/step3.md, IN A SCRATCH CLONE ONLY (T-04d's
# gate-trial-v7.sh's form): the blocks are taken from step3.md as they are written there (each fenced block whose
# first line is "# owner-<n>: ..."), each run by `bash --norc <file>` in the clone, in order, with what it prints:
#   owner-1  the proposal made again and compared (SAME), and its summary
#   owner-2  the proposal committed as tests/baseline/verdicts.json (the clone's commit, a made-up identity)
#   owner-3  the baseline gate from that commit, alone and with --previous fbc7860:tests/baseline/verdicts.json
#   owner-4  git fsck --full and the tag checker-v8 on the last commit that changes checker/ (a clone-only tag)
# Then, in the clone as the owner's repository will stand after command 4: f2's guard command (wanted exit 0), the
# suite (tools/loop/suite-par.py), make hero-test and ./verify.sh --evidence-only (wanted: all PASS, no red test,
# 8 of 8 runs verdicts EQUAL replay SAME). owner-5 (the f2 rerun) is not rehearsed here: it needs the SDP and QEMU
# (try-t12c-f.sh tries its scripts with stand-ins; guard_facts.sh its freeze check).
#   timeout 3000 bash --norc docs/evidence/T-12c/baseline_rehearsal.sh > docs/evidence/T-12c/step3/baseline-rehearsal.txt
# The clone is build/t12c/rehearsal/clone (removed first), `git clone --shared .` with one commit of the index's
# tree on top of HEAD when the index holds staged changes (clone_suite.sh's way). It refuses a tag checker-v8 in
# this repository and a tracked file that differs from the index; this repository's tags and tracked status are
# compared before and after. Printed paths: <scratch> for build/t12c/rehearsal, <tmp> for the temporary folder,
# ~ for the home folder. Last line REHEARSAL=PASS (exit 0) or REHEARSAL=FAIL. Nothing here is the owner's baseline
# or tag: those are made by the owner's own commands.
set -u
[ -f docs/tasks/T-12c.md ] && [ -e .git ] || { echo "REHEARSAL=FAIL run it from the repository root"; exit 1; }
E=docs/evidence/T-12c
W=build/t12c/rehearsal
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@" < /dev/null; }
die() { echo "rehearsal: $*"; echo "REHEARSAL=FAIL"; exit 1; }
bad=0
want() { if printf '%s\n' "$3" | grep -q -E -- "$2"; then echo "   WANT $1: /$2/: yes"; else echo "   WANT $1: /$2/: NO, got [$(printf '%s' "$3" | head -c 300)]"; bad=1; fi; }
[ -z "$(g tag -l checker-v8)" ] || die "this repository has a tag checker-v8"
g diff --quiet || die "a tracked file differs from the index"
[ "$(compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)')" = 0 ] || die "an SDP or make variable is set (R311)"
rm -rf -- "${W:?}"
mkdir -p -- "$W/home" "$W/tmp" "$W/blocks" || die "mkdir"
BA=$PWD/$W; HM=$BA/home; CL=$BA/clone
scrub() { sed -e "s#$BA/tmp#<tmp>#g" -e "s#$BA#<scratch>#g" -e "s#$HOME#~#g"; }
before="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(g for-each-ref refs/tags refs/heads/plant-2d refs/heads/master | sha256sum | cut -c1-64)"
g config -f "$HM/.gitconfig" user.name rehearsal || die "git identity"
g config -f "$HM/.gitconfig" user.email rehearsal@invalid || die "git identity"
X=(env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 TMPDIR="$BA/tmp")
c() { "${X[@]}" git -C "$CL" "$@" < /dev/null; }
HEAD_SHA=$(g rev-parse HEAD); TREE=$(g write-tree) || die "write-tree"
echo "# baseline_rehearsal.sh sha256 $(sha256sum < "$E/baseline_rehearsal.sh" | cut -c1-64)"
echo "# this repository: HEAD $HEAD_SHA; the index's tree $TREE (HEAD's: $(g rev-parse 'HEAD^{tree}'))"
g clone -q --shared . "$CL" && c checkout -q --detach "$HEAD_SHA" || die "clone"
if [ "$TREE" != "$(g rev-parse 'HEAD^{tree}')" ]; then
  base=$(c commit-tree "$TREE" -p "$HEAD_SHA" -m "rehearsal: the index's tree (scratch clone)") && c checkout -q --detach "$base" || die "the index's tree"
  echo "# the clone holds one commit of the index's tree on top of HEAD ($(g diff --cached --name-only HEAD | wc -l) staged paths)"
fi
[ "$(c rev-parse 'HEAD^{tree}')" = "$TREE" ] && [ -z "$(c status --porcelain)" ] || die "the clone is not the index's tree, clean"
START=$(c rev-parse HEAD)
python3 -I -B - "$CL/$E/step3.md" "$W/blocks" <<'PY' || die "step3.md's blocks"
import hashlib, re, sys
text = open(sys.argv[1], encoding="utf-8").read()
blocks = re.findall(r"(?ms)^```\n(# owner-([1-9]): [^\n]*\n.*?)^```\n", text)
assert [n for _, n in blocks] == ["1", "2", "3", "4", "5"], [n for _, n in blocks]
for body, n in blocks:
    open("%s/owner-%s.sh" % (sys.argv[2], n), "w", encoding="utf-8").write(body)
    print("# step3.md block owner-%s: %d lines, sha256 %s" % (n, body.count("\n"), hashlib.sha256(body.encode()).hexdigest()))
PY
run() {   # run N: block owner-N in the clone; output to $W/out-N.txt and printed, scrubbed
  ( cd "$CL" && "${X[@]}" timeout 900 bash --norc "$BA/blocks/owner-$1.sh" ) > "$W/out-$1.txt" 2>&1 < /dev/null
  echo "== owner-$1: exit $?"
  scrub < "$W/out-$1.txt" | cut -c1-400 | awk '/^dangling (tree|blob|commit|tag) [0-9a-f]+$/ {d[$2]++; next} {print}
    END {for (k in d) printf "(%d lines of git fsck: dangling %s <id>; not printed)\n", d[k], k}' | sed 's/^/   | /'
}
run 1
want "owner-1 SAME" '^SAME$' "$(grep -x SAME "$W/out-1.txt")"
want "owner-1 the summary's cells" '^rows_judged=11 \(C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2\) cells=88: FAIL=6 PASS=36 does_not_apply=46$' "$(grep '^rows_judged=' "$W/out-1.txt")"
want "owner-1 the summary's file" "^baseline $E/proposed-baseline-v8.json: sha256 $(sha256sum < "$E/proposed-baseline-v8.json" | cut -c1-64) bytes [0-9]+\$" "$(grep '^baseline ' "$W/out-1.txt")"
run 2
B=$(c log -1 --format=%H -- tests/baseline/verdicts.json)
want "owner-2 the commit is the clone's HEAD, on the start" "^$START\$" "$(c rev-parse "$B^" 2> /dev/null)"
want "owner-2 the commit printed" "^$B\$" "$(tail -n 1 "$W/out-2.txt")"
want "owner-2 the commit changes one path" '^tests/baseline/verdicts.json$' "$(c diff --name-only "$START" "$B" | paste -sd' ')"
want "owner-2 the committed file is the proposal" '^same$' "$(cmp -s "$CL/tests/baseline/verdicts.json" "$E/proposed-baseline-v8.json" && echo same || echo different)"
want "owner-2 the clone is clean" '^0$' "$(c status --porcelain | wc -l)"
run 3
want "owner-3 the gate alone" '^exit=0$' "$(grep '^exit=' "$W/out-3.txt" | sed -n 1p)"
want "owner-3 the gate alone, its line" '^baseline gate: PASS \(' "$(grep -B1 '^exit=' "$W/out-3.txt" | grep '^baseline gate: ' | sed -n 1p)"
want "owner-3 the gate with --previous fbc7860" '^exit=3$' "$(grep '^exit=' "$W/out-3.txt" | sed -n 2p)"
want "owner-3 the gate with --previous, its line" '^baseline gate: DIFFERS \([0-9]+ difference\(s\), none toward PASS\)$' "$(grep -B1 '^exit=' "$W/out-3.txt" | grep '^baseline gate: ' | sed -n 2p)"
run 4
SWAP=$(c log -1 --format=%H -- checker)
want "owner-3 with --previous: the differences, each PASS -> INCONCLUSIVE (away from PASS)" '^25 25$' "$(grep -c '^GATE DIFF: ' "$W/out-3.txt") $(grep -c '^GATE DIFF: .*: PASS -> INCONCLUSIVE (away from PASS)$' "$W/out-3.txt")"
want "owner-3 with --previous: the rules listed as new" '^K6 K7 K8$' "$(sed -n 's/^baseline gate: previous .*: rule \(K[0-9]\) is new .*/\1/p' "$W/out-3.txt" | paste -sd' ')"
want "owner-4 fsck" '^fsck exit=0$' "$(grep '^fsck exit=' "$W/out-4.txt")"
want "owner-4 the tag: annotated, on the last commit that changes checker/" "^checker-v8 tag $SWAP\$" "$(c for-each-ref refs/tags/checker-v8 --format='%(refname:short) %(objecttype) %(*objectname)')"
want "owner-4 that commit" '^013d2b5ac24f06fd2b87d14c13d227d9190701ea$' "$SWAP"
want "owner-4 the tag's message names the baseline commit" "baseline $B\$" "$(c for-each-ref refs/tags/checker-v8 --format='%(contents:subject)')"
echo "== the clone after owner-4: $(c rev-list --count "$SWAP..HEAD") commits after the tag's commit; HEAD $(c rev-parse HEAD) (the stand-in baseline commit)"
eval "$(sed -n '/^AFTER_OK=(/,/)$/p' "$E/build-t12c-f.sh")"
c diff --quiet "$SWAP" HEAD -- . "${AFTER_OK[@]}"; want "f2's guard command on the clone (build-t12c-f.sh's list), exit" '^0$' "$?"
( cd "$CL" && "${X[@]}" python3 -I host/freeze_check.py "$CL" T-12c ) > "$W/freeze.txt" 2>&1 < /dev/null
want "host/freeze_check.py at the clone's HEAD, exit" '^0$' "$?"
scrub < "$W/freeze.txt" | sed 's/^/   | /'
t0=$(date +%s)
( cd "$CL" && "${X[@]}" timeout --kill-after=60 1800 python3 -I tools/loop/suite-par.py ) > "$W/host.txt" 2>&1 < /dev/null
hrc=$?
echo "== the suite in the clone: tools/loop/suite-par.py: exit=$hrc; seconds=$(($(date +%s) - t0))"
grep -E '^host-test( \(.*\))?: (PASS|FAIL)' "$W/host.txt" | cut -c1-300 | sed 's/^/   | /'
nf=$(grep -c -E ' \.\.\. (FAIL|ERROR)$' "$W/host.txt")
grep -E ' \.\.\. (FAIL|ERROR)$' "$W/host.txt" | head -n 60 | cut -c1-200 | sed 's/^/   | /'
want "the suite's exit" '^0$' "$hrc"
want "result lines ending FAIL or ERROR" '^0$' "$nf"
want "the suite's last PASS line" '^host-test: PASS \([0-9]+ tests, 0 skipped\)$' "$(grep -E '^host-test: (PASS|FAIL)' "$W/host.txt" | tail -n 1)"
( cd "$CL" && "${X[@]}" timeout --kill-after=30 600 make hero-test ) > "$W/hero.txt" 2>&1 < /dev/null
want "make hero-test, exit" '^0$' "$?"
want "make hero-test, its line" '^hero-test: PASS \(56 tests, 0 skipped\)$' "$(grep -E '^hero-test: (PASS|FAIL)' "$W/hero.txt")"
( cd "$CL" && "${X[@]}" timeout --kill-after=30 1800 bash verify.sh --evidence-only ) > "$W/verify.txt" 2>&1 < /dev/null
want "./verify.sh --evidence-only, exit" '^0$' "$?"
want "its run lines ending verdicts EQUAL  replay SAME" '^8$' "$(grep -c '  verdicts EQUAL  replay SAME$' "$W/verify.txt")"
grep '  planted edit \|  planted cut ' "$W/verify.txt" | cut -c1-160 | sed 's/^/   | /'
tail -n 1 "$W/verify.txt" | scrub | cut -c1-200 | sed 's/^/   | /'
after="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(g for-each-ref refs/tags refs/heads/plant-2d refs/heads/master | sha256sum | cut -c1-64)"
want "this repository's tracked status, tags, plant-2d and master before and after" '^same$' "$([ "$before" = "$after" ] && [ -z "$(g tag -l checker-v8)" ] && echo same || echo CHANGED)"
[ $bad = 0 ] && { echo "REHEARSAL=PASS"; exit 0; }
echo "REHEARSAL=FAIL"; exit 1

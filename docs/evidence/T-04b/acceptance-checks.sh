#!/bin/bash
# T-04b (card acceptance A1-A8; R146 "close T-04b"): the mechanical checks on the card's committed runs, attempts and
# records. Host only: it reads the committed runs and runs the host checks (a6, the matrix comparisons, the freeze
# check and its red tests, the package and agent-output checks, the baseline gate from outside the tree). It starts no
# QEMU, no QNX tool and no AI agent. Plain shell: it names no TMPDIR (the gate's copy goes in a bare `mktemp -d`,
# outside the repository, deleted at the end).
# Usage, from the repository root:  docs/evidence/T-04b/acceptance-checks.sh
# Prints each command and its output. Exit 0 means every CHECK gave the result this script expects. Runs are named by
# id, never found by counting folders (the T-03a lesson).
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"
TMP=$(mktemp -d) || exit 2
trap 'rm -rf -- "${TMP:?}"' EXIT
E=docs/evidence/T-04b
R=$E/runs
V=$E/verdicts
FREEZE1=2f30d6775a98f9906d562b4cc2a3ede3674c0127   # LAB_FREEZE 1 (lab-freeze.txt)
FREEZE2=5d952790531dd8fd1dc920e64dd23c8ed82200e6   # LAB_FREEZE 2 (lab-freeze-2.txt, R142)
CHECKER=60132b2384ba3bb991c3b5bcdf8532151538496d   # the owner's checker-v5 baseline (tag checker-v5, R141 #3)
LAB1=lab-20261117T151749Z   SIM1=sim-20261117T152814Z    # A7 at LAB_FREEZE 1 (lab-sim-prerun.md, a7-results.md)
LAB2=lab-20261117T221738Z   SIM2=sim-20261117T222852Z    # A7 again at LAB_FREEZE 2 (r142-prerun.md, r142-results.md)
REF1=matrix-reference-20261117T045233Z LOG1=matrix-logblock-20261117T045803Z PLAIN1=matrix-plain-20261117T050323Z
REF2=matrix-reference-20261117T223046Z LOG2=matrix-logblock-20261117T223608Z PLAIN2=matrix-plain-20261117T224144Z
AP1A=matrix-ai-patch-1-20261117T165358Z     # ai-patch-1, first run, LAB_FREEZE 1 (matrix-ai-patch-1-prerun.md)
AP1B=matrix-ai-patch-1-20261117T224649Z     # ai-patch-1 again at LAB_FREEZE 2 (R142, after F-3)
AP2=matrix-ai-patch-2-20261117T225154Z      # ai-patch-2 (R142)
AP3=matrix-ai-patch-3-20261118T032550Z      # ai-patch-3 (invalid, R145; kept, not counted)
CO1=matrix-contract-only-1-20261118T044640Z # contract-only-1 (R146: valid with disclosure)
MATRIX="$REF1 $LOG1 $PLAIN1 $REF2 $LOG2 $PLAIN2 $AP1A $AP1B $AP2 $AP3 $CO1"
ALL="$LAB1 $SIM1 $LAB2 $SIM2 $MATRIX"
LAB_PATHS="Makefile checker host target tests/host tests/hero tests/baseline locks docs/device-contract.md
  docs/controller-guide.md docs/checker-rules.md docs/scenario-format.md docs/trace-format.md docs/isolation.md"
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')"; bad=1; fi; }
manifest() { sed -n "s/^$2=//p" "$R/$1/deploy-manifest.txt"; }
lines() { tr -d '\r' < "$R/$1/serial.log"; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
cells() {   # every cell of a matrix.json, "ROW RULE applies verdict", and the count of FAIL cells
  python3 -I -c "
import json, sys
m = json.load(open(sys.argv[1]))
c = [(r['row'], k, v['applies'], v['verdict']) for r in m['rows'] for k, v in sorted(r['rules'].items())]
print('%d %d %s' % (len(c), sum(1 for x in c if x[3] == 'FAIL'),
                    ','.join('%s:%s' % (x[0], x[1]) for x in c if x[3] == 'FAIL') or 'none'))" "$1"
}
for x in $ALL; do
  [ -s "$R/$x/serial.log" ] || { echo "input missing or empty: $R/$x/serial.log"; exit 2; }
done
for x in $MATRIX; do
  [ -s "$V/$x/matrix.json" ] || { echo "input missing or empty: $V/$x/matrix.json"; exit 2; }
done

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh host/a6_check.py host/matrix_compare.py host/freeze_check.py host/baseline_gate.py \
         checker/check.py checker/rules.py checker/thresholds.json tests/baseline/verdicts.json \
         $E/tools/package_check.py $E/tools/agent_output_check.py $E/tools/transcript_check.py \
         $E/tools/agent_preflight.py $E/tools/agent_handback.py; do
  echo "sha256 $(sha "$f")  $f"
done
for x in $ALL; do
  echo "run $x: serial.log sha256 $(sha "$R/$x/serial.log") built at $(manifest "$x" git_commit | cut -c1-7), dirty=$(manifest "$x" git_modified_tracked_files)"
done
echo "qemu: $(qemu-system-x86_64 --version | head -1); python: $(python3 --version); host: $(uname -sr)"
echo "SDP and qcc, from the last lab run's own record: $(sed -n 's/^sdp_version_tree=//p' "$R/$LAB2/env.txt" | cut -c1-80); $(grep -m1 '^qcc_flags=' "$R/$LAB2/deploy-manifest.txt" | cut -c1-90)"

echo; echo "## Every run: COMPLETE, a clean tree, and a6 (one call, each run named)"
for x in $ALL; do
  expect "$(sed -n 's/^status=//p' "$R/$x/result.txt")/$(manifest "$x" git_modified_tracked_files)" COMPLETE/0 "$x: COMPLETE, built from a clean tree"
done
only=""; for x in $ALL; do only="$only --only $x"; done
echo "\$ python3 -I host/a6_check.py $R$only"
a6=$(python3 -I host/a6_check.py $R $only 2>&1); a6rc=$?; echo "$a6" | grep -v '^  rule 9'
expect "$a6rc/$(echo "$a6" | grep -c '^A6 PASS run=')" 0/15 "a6: exit 0, 15 runs PASS"

echo; echo "## A1: the matrix on reference and logblock gives their existing rows' verdicts; plain runs through it"
for x in "baseline tests/baseline/verdicts.json $V/$REF2/matrix.json 25 reference-LAB_FREEZE-2-vs-the-checker-v5-baseline" \
         "baseline tests/baseline/verdicts.json $V/$LOG2/matrix.json 10 logblock-LAB_FREEZE-2-vs-the-baseline's-C6-and-C7" \
         "against $V/$REF2/matrix.json $V/$REF1/matrix.json 25 reference-LAB_FREEZE-2-vs-reference-before-the-freeze" \
         "against $V/$LOG2/matrix.json $V/$LOG1/matrix.json 25 logblock-LAB_FREEZE-2-vs-logblock-before-the-freeze" \
         "against $V/$PLAIN1/matrix.json $V/$REF1/matrix.json 25 plain-vs-reference,-before-the-freeze" \
         "against $V/$PLAIN2/matrix.json $V/$REF2/matrix.json 25 plain-vs-reference,-LAB_FREEZE-2" \
         "against $V/$PLAIN2/matrix.json $V/$PLAIN1/matrix.json 25 plain-LAB_FREEZE-2-vs-plain-before-the-freeze"; do set -- $x
  o=$(python3 -I host/matrix_compare.py "$1" "$2" "$3" 2>&1); rc=$?
  echo "\$ python3 -I host/matrix_compare.py $1 $2 $3"; echo "        $(echo "$o" | tail -1)"
  expect "$rc/$(echo "$o" | tail -1)" "0/matrix compare ($1): $4 cell(s) compared, all equal" "$(echo "$5" | tr '-' ' '): $4 cells equal"
done
expect "$(cells $V/$LOG2/matrix.json)" "25 2 M5:K1,M5:K2" "logblock (deliberate mutation) at LAB_FREEZE 2: M5 K1 and K2 FAIL, no other FAIL"

echo; echo "## A2: LAB_FREEZE recorded; the lab paths unchanged at every AI run; the freeze check red when a lab file is edited"
expect "$(cat $E/lab-freeze.txt)/$(cat $E/lab-freeze-2.txt)" "$FREEZE1/$FREEZE2" "lab-freeze.txt and lab-freeze-2.txt name LAB_FREEZE 1 and 2"
o=$(python3 -I host/freeze_check.py . T-04b); echo "\$ python3 -I host/freeze_check.py . T-04b"; echo "$o" | sed 's/^/        /'
expect "$(echo "$o" | tr '\n' ' ')" "lab_freeze=$FREEZE2 lab_freeze_changed_files=0 checker_v5=$CHECKER checker_v5_changed_files=0 " "the freeze check now: 0 lab files and 0 checker files changed"
for x in "$AP1A $FREEZE1" "$AP1B $FREEZE2" "$AP2 $FREEZE2" "$AP3 $FREEZE2" "$CO1 $FREEZE2"; do set -- $x
  c=$(manifest "$1" git_commit)
  expect "$(manifest "$1" lab_freeze)/$(manifest "$1" lab_freeze_changed_files)/$(git diff --name-only "$2" "$c" -- $LAB_PATHS | wc -l)" "$2/0/0" "$1: its manifest's freeze is ${2:0:7} with 0 files changed, and git diff ${2:0:7} ${c:0:7} over the lab paths is empty"
done
echo "\$ the freeze check's red tests (tests/host/test_matrix_target.py, class FreezeCheck)"
o=$(python3 -I -c 'import sys, unittest; sys.path.insert(0, "tests/host"); import test_matrix_target as t
r = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(t.FreezeCheck))
sys.exit(not r.wasSuccessful())' 2>&1); rc=$?; echo "$o" | tail -3 | sed 's/^/        /'
expect "$rc/$(echo "$o" | grep -c '^Ran 11 tests')" 0/1 "FreezeCheck: 11 tests OK, among them red for a lab file edited after the freeze"

echo; echo "## A3: both packages committed with hashes before the first agent run; the AI-scene package holds no forbidden file"
for k in ai-scene contract-only; do
  o=$(python3 -I $E/tools/package_check.py $k 2>&1); rc=$?; echo "\$ python3 -I $E/tools/package_check.py $k"; echo "        $(echo "$o" | tail -1)"
  expect "$rc/$(echo "$o" | tail -1)" "0/package check ($k): every CHECK passed" "package check $k"
done
expect "$(find $E/packages/ai-scene \( -name controller-guide.md -o -name reference.c -o -name logblock.c \) | wc -l)" 0 "the AI-scene package holds no controller-guide.md, reference.c or logblock.c"
last=$(git log -1 --format=%h -- $E/packages $E/prompts)
first=$(git log --format=%h --diff-filter=A -- $E/ai-patch-1/agent/plain.c | tail -1)
expect "$(git merge-base --is-ancestor "$last" "$first^" && echo before)/$(git log --format=%h "$first^..HEAD" -- $E/packages $E/prompts | wc -l)" "before/0" "the packages' and prompts' last change ($last) is before the first attempt's commit ($first), and nothing changed them since"

echo; echo "## A4: every attempt committed as produced, with its prompt, agent, version, model, transcript, build output and verdicts"
for x in "ai-patch-1 ai-scene plain.c $AP1B" "ai-patch-2 ai-scene plain.c $AP2" "ai-patch-3 ai-scene plain.c $AP3" "contract-only-1 contract-only controller.c $CO1"; do set -- $x
  D=$E/$1
  o=$(python3 -I $E/tools/agent_output_check.py $D/handback.sha256 $D/agent 2>&1); rc=$?
  expect "$rc/$(echo "$o" | tail -1)" "0/agent-output check: every CHECK passed" "$1: the committed agent/ is the hand-back, byte for byte"
  k=$(for key in agent version model prompt recording; do grep -c "^$key: " $D/agent.txt; done | tr '\n' ' ')
  expect "$k/$(sed -n 's/^prompt: //p' $D/agent.txt)" "1 1 1 1 1 /prompts/$2.txt" "$1: agent.txt names the agent, version, model, prompt and recording; the prompt is prompts/$2.txt"
  t=$(sed -n 's/^redacted \([0-9a-f]*\) \([0-9]*\) .*/\1 \2/p' $D/transcript.sha256)
  expect "$(sha $D/transcript.redacted.jsonl) $(stat -c %s $D/transcript.redacted.jsonl)" "$t" "$1: the transcript is the one transcript.sha256 records"
  expect "$(grep -c '"creator_account_id":"<creator_account_id>"' $D/transcript.redacted.jsonl)/$(grep -c '"creator_user_id":"<creator_user_id>"' $D/transcript.redacted.jsonl)" 1/1 "$1: its account ids are redacted (R146 #5)"
  expect "$(ls $D/agent/out | wc -l | awk '$1 > 0 {print "has"}')" has "$1: the agent's own build output (agent/out/) is committed"
  expect "$(manifest "$4" matrix_ctl_src)/$(manifest "$4" matrix_ctl_src_sha256)" "$D/agent/$3/$(sha $D/agent/$3)" "$4: built from $1's committed agent/$3"
  expect "$(cells $V/$4/matrix.json | cut -d' ' -f1)" 25 "$4: its verdicts are committed (25 cells)"
done

echo; echo "## A5: no AI-scene patch FAILs a slow-log row, so the R109 fallback; the checker unchanged since its tag"
for x in $AP1A $AP1B $AP2 $AP3; do
  expect "$(cells $V/$x/matrix.json)" "25 0 none" "$x: no FAIL cell (M5 is the slow-log row)"
done
expect "$(git diff --name-only checker-v5 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py | wc -l)/$(git rev-parse 'checker-v5^{commit}')" "0/$CHECKER" "git diff checker-v5 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py is empty (the card's checker-v3 check, moved to v4 by R135 N8 and v5 by R141 #3)"
expect "$(grep -c '^## The AI scene.s record and the R109 fallback' $E/report.md)" 1 "report.md records the fallback (R109)"

echo; echo "## A6: the contract-only controller's verdicts recorded, with no lab change"
expect "$(manifest $CO1 lab_freeze)/$(manifest $CO1 lab_freeze_changed_files)/$(cells $V/$CO1/matrix.json)" "$FREEZE2/0/25 0 none" "$CO1: LAB_FREEZE 2 with 0 files changed; 25 cells, no FAIL"

echo; echo "## A7: no regression: make lab 15/15 and make sim 21/21 at LAB_FREEZE; the baseline gate from outside the tree"
for x in "$LAB1 $FREEZE1 TESTS total=15 pass=15 fail=0 inconclusive=0" "$SIM1 $FREEZE1 TESTS total=21 pass=21 fail=0 inconclusive=0" \
         "$LAB2 $FREEZE2 TESTS total=15 pass=15 fail=0 inconclusive=0" "$SIM2 $FREEZE2 TESTS total=21 pass=21 fail=0 inconclusive=0"; do set -- $x
  r=$1; f=$2; shift 2; c=$(manifest "$r" git_commit)
  expect "$(lines "$r" | grep -E '^TESTS ')/$(git diff --name-only "$f" "$c" -- $LAB_PATHS | wc -l)" "$*/0" "$r: $*, built at ${c:0:7}, which differs from ${f:0:7} in no lab path"
done
git show "$CHECKER:host/baseline_gate.py" > "$TMP/baseline_gate.py" || exit 2
echo "\$ git show ${CHECKER:0:7}:host/baseline_gate.py > <a mktemp -d folder outside the tree>/baseline_gate.py; python3 -I <that>/baseline_gate.py --repo . --baseline-commit ${CHECKER:0:7}"
o=$(python3 -I "$TMP/baseline_gate.py" --repo . --baseline-commit "${CHECKER:0:7}" 2>&1); rc=$?; echo "$o" | sed 's/^/        /'
expect "$rc/$(echo "$o" | tail -1 | cut -d' ' -f1-3)" "0/baseline gate: PASS" "the baseline gate, run from outside the tree, passes (exit 0)"

echo; echo "## A8: report.md per the WORKFLOW template, with the attempt table"
for h in '^## T-04b report' '^| Attempt | Model | Validity | Verdicts | What the agent built |' '^Acceptance:' '^Tests: ' \
         '^Commit: ' '^UNVERIFIED' '^Lessons for CLAUDE.md' "^The owner's first step"; do
  expect "$(grep -c -- "$h" $E/report.md | awk '$1 > 0 {print "has"}')" has "report.md has: $h"
done
for a in ai-patch-1 ai-patch-2 ai-patch-3 contract-only-1; do
  expect "$(grep -c "^| $a |" $E/report.md)" 1 "report.md's attempt table has a row for $a"
done

echo
if [ $bad = 0 ]; then echo "acceptance checks: every CHECK passed"; else echo "acceptance checks: a CHECK failed"; fi
exit $bad

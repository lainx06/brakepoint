#!/bin/bash
# THROWAWAY, NOT PRODUCT CODE. S-01 part 1b: the builder's sandbox trial of s01-1b.py, s01-verdicts.py and
# s01-rr-1b.sh before the owner runs anything ("try an acceptance script once before committing it"). Reads the
# committed matrix runs and part 1's scratch runs (~/s01-scratch/runs, read only); writes only under build/s01-1b/trial.
# Starts no QEMU: the non-dry chain runs in a fake HOME that has no image, so every QEMU step refuses before QEMU.
# Usage, from the repository root:  bash docs/evidence/S-01/scratch-copies/s01-1b-trial.sh > docs/evidence/S-01/trial-1b.txt
set -uo pipefail
C=docs/evidence/S-01/scratch-copies
H=$C/s01-1b.py
V=$C/s01-verdicts.py
PY=/usr/bin/python3
REAL=$HOME/s01-scratch/runs
TB=$PWD/build/s01-1b/trial
[ -f "$H" ] && [ -d "$REAL" ] || { echo "run from the repository root, with part 1's ~/s01-scratch/runs"; exit 1; }
rm -rf -- "${TB:?}"
mkdir -p "$TB"
run() { echo "\$ $*" | sed -e "s#${HOME}#~#g; s#${PWD}/##g"; "$@" 2>&1 | sed -e "s#${HOME}#~#g; s#${PWD}/##g"; echo "(exit ${PIPESTATUS[0]})"; }

echo "# S-01 part 1b sandbox trial"
echo "git HEAD: $(git rev-parse --short HEAD) (+ the uncommitted part-1b files)"
sha256sum "$C/s01-rr-1b.sh" "$H" "$V" "$C/s01-1b-trial.sh"
echo "s01-rr-1b.sh names TOOL_SHA=$(sed -n 's/^TOOL_SHA=//p' "$C/s01-rr-1b.sh")"

echo; echo "## 1. Health (H0-H3, frozen limits) on the committed matrix runs (expected: one H1 FAIL, ai-patch-1 224649Z M1)"
echo "\$ git ls-files 'docs/evidence/*/runs/matrix-*/serial.log' | wc -l"; git ls-files 'docs/evidence/*/runs/matrix-*/serial.log' | wc -l
for d in $(git ls-files 'docs/evidence/*/runs/matrix-*/serial.log' | xargs -n1 dirname); do
  "$PY" -I -B "$H" health "$d" | grep -E '^H[0-3]|^health_' | sed "s#^#$(basename "$d"): #"
done

echo; echo "## 2. Health on part 1's scratch runs (expected: N passes; N1 fails H1, H2; R1, R2, P1, P2 fail H1-H3; G fails H0)"
for s in N N1 R1 P1 R2 P2 G; do run "$PY" -I -B "$H" health "$REAL/$s"; done

echo; echo "## 3. Baseline limits (R214 Q1 (b)); part 1's N1 alone, N alone, and G (refused)"
run "$PY" -I -B "$H" baseline "$REAL/N1"
run "$PY" -I -B "$H" baseline "$REAL/N"
run "$PY" -I -B "$H" baseline "$REAL/N1" "$REAL/G"

echo; echo "## 4. Reverse-step result on part 1's G (expected FAIL: the count stayed at hit 2's), a missing log, a synthetic PASS"
run "$PY" -I -B "$H" gdb "$REAL/G/gdb.log" 0x5b8947d880
run "$PY" -I -B "$H" gdb "$TB/none.log" 0x5b8947d880
sed -e '/== after reverse-continue/,$ s/instruction count = 2904780626/instruction count = 2903530747/' "$REAL/G/gdb.log" > "$TB/pass.log"
run "$PY" -I -B "$H" gdb "$TB/pass.log" 0x5b8947d880
run "$PY" -I -B "$H" gdb "$TB/pass.log" 0x5b8947d888

echo; echo "## 5. The candidate rule on synthetic inputs (part 1's runs and compare summaries standing in)"
mkdir -p "$TB/cmp-same" "$TB/cmp-diff"
echo "compare=IDENTICAL a b" > "$TB/cmp-same/summary.txt"; echo "compare=DIFFERENT a b" > "$TB/cmp-diff/summary.txt"
L=lateness_ns=30515204,window_ns=131193874,stall_count=1,stall_gap_us=40515,reaction_ticks=1
run "$PY" -I -B "$H" select "$L" "0:$REAL/R1:$TB/cmp-same/summary.txt" "1:$REAL/N1:$TB/cmp-same/summary.txt" "2:$REAL/N:$TB/cmp-diff/summary.txt"
run "$PY" -I -B "$H" select "$L" "0:$REAL/N:$TB/cmp-same/summary.txt" "1:$REAL/N1:$TB/missing.txt" "2:$REAL/G:$TB/cmp-same/summary.txt"
run "$PY" -I -B "$H" select lateness_ns=4000000,window_ns=105000000,stall_count=0,stall_gap_us=0,reaction_ticks=1 "0:$REAL/N:x"
run "$PY" -I -B "$H" select "$L" "auto:$REAL/N:x"

echo; echo "## 6. The R212 verdict driver over an unchanged git archive of checker-v7"
A=$TB/checker-v7; mkdir -p "$A"; git archive checker-v7 | tar -x -C "$A"
(cd "$A" && sha256sum checker/check.py checker/evidence_in.py checker/rules.py checker/report.py host/evidence.py checker/thresholds.json)
run "$PY" -I -B "$V" reproduce "$A" docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z
echo "(seeded: the logblock run against the reference run's committed verdicts; expected FAIL)"
run "$PY" -I -B "$V" reproduce "$A" docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z
run "$PY" -I -B "$V" judge "$A" "$REAL/N" "$REAL/N1" "$REAL/R1" "$REAL/P1" "$REAL/R2" "$REAL/P2"
echo "bytecode written into the archive: $(find "$A" -name __pycache__ | wc -l)"

echo; echo "## 7. s01-rr-1b.sh: syntax, dry runs of every step kind, part 1's lines against the new ones"
B=$TB/bin; mkdir -p "$B"; cp "$C/s01-rr-1b.sh" "$H" "$B/"
run bash -n "$C/s01-rr-1b.sh"
for s in N1b N1c Rs0 Ps0 Rs1 Ps1 Rs2 Ps2 Rs2b Ps2b Rs2c Ps2c Ss2 Qs2 Ssauto Qsauto; do run env S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" "$s"; done
run env S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" G Ss2
for bad in "G Rs2" "Rs3" "Ps9b" "Psauto2"; do run env S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" $bad; done
echo "N1b's line against part 1's N1 (folder names aside):"
diff <(sed 's#/N1/#/X/#g' "$REAL/N1/command.txt") <(S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" N1b | sed -n 's#/N1b/#/X/#g; /^qemu:/p') && echo "identical"
echo "Rs1 and Ps1 against part 1's R1 and P1 (folder names aside; the only expected difference is shift=auto -> shift=1,sleep=off):"
diff <(sed 's#/R1/#/X/#g' "$REAL/R1/command.txt") <(S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" Rs1 | sed -n 's#/Rs1/#/X/#g; /^qemu:/p') | sed -e "s#${HOME}#~#g"
diff <(sed 's#/R1/#/X/#g; s#/P1/#/Y/#g' "$REAL/P1/command.txt") <(S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" Ps1 2>/dev/null | sed -n 's#/Rs1/#/X/#g; s#/Ps1/#/Y/#g; /^qemu:/p') | sed -e "s#${HOME}#~#g"
echo "chain, dry run, no candidate:"
run env S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" chain
echo "chain, dry run, candidate 2:"
S01_DRYRUN_CANDIDATE=2 S01_DRYRUN=1 S01_BIN="$B" bash "$B/s01-rr-1b.sh" chain 2>&1 | sed -n '/==== chain/,$p'

echo; echo "## 8. Non-dry steps in a fake HOME with no image (no QEMU can start), the limits line replaced in that copy only"
TH=$TB/home; mkdir -p "$TH/s01-scratch/bin" "$TH/s01-scratch/runs" "$TB/fakeqnx/usr/bin"
cp "$H" "$TH/s01-scratch/bin/"
"$PY" -I - "$C/s01-rr-1b.sh" "$TH/s01-scratch/bin/s01-rr-1b.sh" <<'EOF'
import sys
s = open(sys.argv[1]).read()
i = s.index('committed_limits() {'); j = s.index('\n}\n', i) + 3
s = s[:i] + ('committed_limits() {   # TRIAL COPY ONLY: the frozen limits stand in for the committed line\n'
             '  echo lateness_ns=5000000,window_ns=105000000,stall_count=0,stall_gap_us=0,reaction_ticks=1\n}\n') + s[j:]
open(sys.argv[2], "w").write(s)
EOF
echo "the trial copy differs from the committed script only here:"
diff "$C/s01-rr-1b.sh" "$TH/s01-scratch/bin/s01-rr-1b.sh"
printf '#!/bin/sh\nexit 1\n' > "$TB/fakeqnx/usr/bin/traceprinter"; chmod +x "$TB/fakeqnx/usr/bin/traceprinter"
for s in R1 P1 R2 N1; do ln -s "$REAL/$s" "$TH/s01-scratch/runs/$s"; done
ln -s "$REAL/N" "$TH/s01-scratch/runs/N1b"; ln -s "$REAL/N1" "$TH/s01-scratch/runs/N1c"
X=(env HOME="$TH" QNX_HOST="$TB/fakeqnx" bash "$TH/s01-scratch/bin/s01-rr-1b.sh")
run "${X[@]}" compare R1 P1
run "${X[@]}" compare R1 R2
run "${X[@]}" compare R1 Zz
run "${X[@]}" compare R1 P1
run "${X[@]}" health R1
run "${X[@]}" baseline
run "${X[@]}" Rs0
run timeout 300 "${X[@]}" chain
echo "folders the chain left:"; (cd "$TH/s01-scratch/runs" && ls -d */ | tr '\n' ' '); echo
run "${X[@]}" chain
echo; echo "trial done"

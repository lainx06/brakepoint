#!/bin/bash
# R220 (2026-11-22): every <trial-home> in this file stands for the trial HOME `<trial>/home` (A5 item 4 counted a folder named home as an absolute path), except on line(s) 64,69,76,86: `$W/home`; 48: `$PWD/build/s01/qtrial/t1/home`; 37: `build/s01/qtrial/t1/home`. Nothing else changed. This copy no longer runs as written.
# THROWAWAY, NOT PRODUCT CODE. S-01 part 1c (R216): the builder's sandbox trial of scratch-copies/s01-rr-1c.sh.
# No QEMU boots here: the sandbox refuses AF_UNIX sockets, so every QEMU step fails at once on its -monitor socket.
# Run from the repository root:  bash docs/evidence/S-01/scratch-copies/s01-1c-trial.sh
set -uo pipefail
C=docs/evidence/S-01/scratch-copies
S=$C/s01-rr-1c.sh
W=$PWD/build/s01/1c/trial          # scratch for this trial only; must not exist
[ -f "$S" ] || { echo "run me from the repository root"; exit 1; }
[ ! -e "$W" ] || { echo "$W exists: rename it first"; exit 1; }
mkdir -p "$W"
REAL=$HOME
hide() { sed -e "s#$W#<trial>#g" -e "s#$REAL#~#g"; }
n=0
sec() { n=$((n + 1)); echo; echo "## $n. $*"; }
run() { echo "\$ $*" | hide; bash -c "$*" </dev/null 2>&1 | hide; echo "(rc=${PIPESTATUS[0]})"; }
noqit() { env -u GIT_CONFIG_COUNT -u GIT_CONFIG_PARAMETERS $(env | grep -o '^GIT_[^=]*' | sed 's/^/-u /') "$@"; }

echo "# s01-1c trial, $(date -u +%Y-%m-%dT%H:%MZ), HEAD $(git log -1 --format=%h)"
sec "hashes"
run "sha256sum $S $C/s01-rr-1b-q.sh $C/s01-rr-1b.sh $C/s01-1b.py"
sec "the diff from s01-rr-1b-q.sh, counted (the full diff is in the write-up)"
run "diff $C/s01-rr-1b-q.sh $S | grep -c '^[<>]'"
sec "no sleep option left in any QEMU line (code lines only)"
run "grep -n 'sleep=' $S | grep -v '^[0-9]*: *#'"

sec "dry runs of every new step (real HOME, read only)"
for a in qsetup Snautoq "health Snautoq" Qnautoq "compare Snautoq Qnautoq" "decode Snautoq" "G Snautoq" Rn0 Pn0 Rn1 Pn1 Rn2 Rn1b Pn1c; do
  run "S01_DRYRUN=1 bash $S $a"
done
sec "refused: the sleep=off names, chain, auto without snapshot, G on anything but Snautoq"
for a in Rs0 Ps1 Ssauto Ssautoq Qsautoq Rnauto chain "G Ssautoq" "G Rn1"; do run "S01_DRYRUN=1 bash $S $a"; done

sec "QEMU lines against their references (words that differ; folder names mapped)"
echo "# Snautoq vs the owner's T1 trial (Ssautoq, no sleep option, build/s01/qtrial/t1): expect no difference"
diff <(sed 's#/runs/Ssautoq/#/runs/Snautoq/#g' <trial-home>/s01-scratch/runs/Ssautoq/command.txt | tr ' ,' '\n\n' | sed 's/\\$//') \
     <(S01_DRYRUN=1 bash $S Snautoq </dev/null | sed -n "s#$REAL#~#g; /^qemu: /p" | tr ' ,' '\n\n' | sed 's/\\$//'); echo "(diff rc=$?)"
for p in "Rn1 R1 shift=auto shift=1" "Pn1 P1 shift=auto shift=1" "Rn2 R2 shift=auto shift=2" "Pn2 P2 shift=auto shift=2"; do
  set -- $p
  echo "# $1 vs part 1's $2 (docs/evidence/S-01/part1/$2/command.txt): expect only $3 -> $4"
  diff <(sed "s#/runs/$2/#/runs/$1/#g; s#/runs/R${2#P}/#/runs/R${1#P}/#g" docs/evidence/S-01/part1/$2/command.txt | tr ' ,' '\n\n' | sed 's/\\$//') \
       <(S01_DRYRUN=1 bash $S $1 </dev/null 2>/dev/null | sed -n "s#$REAL#~#g; /^qemu: /p" | tr ' ,' '\n\n' | sed 's/\\$//'); echo "(diff rc=$?)"
done

sec "completed on real folders (read only)"
for r in N1 N1b R1 R2 P1 Rs1 Rs0 G; do run "bash $S completed $r"; done
run "HOME=<trial-home> bash $S completed Ssautoq"
run "bash $S completed nosuchstep"

sec "completed on seeded copies of N1 (each copy changes one thing)"
F=$W/seed/s01-scratch; mkdir -p "$F/bin" "$F/runs"; cp $C/s01-1b.py "$F/bin/"
mk() { mkdir -p "$F/runs/$1"; cp ~/s01-scratch/runs/N1/summary.txt "$F/runs/$1/"; tr -d '\r' < ~/s01-scratch/runs/N1/serial.raw.log > "$F/runs/$1/serial.raw.log"; }
mk ok
mk dupM3;   sed -i '/^TEST M4 /s/^TEST M4 /TEST M3 /' "$F/runs/dupM3/serial.raw.log"
mk noM5;    sed -i '/^TEST M5 /d' "$F/runs/noM5/serial.raw.log"
mk twoTESTS; sed -i '/^TESTS /p' "$F/runs/twoTESTS/serial.raw.log"
mk total4;  sed -i 's/^TESTS total=5 /TESTS total=4 /' "$F/runs/total4/serial.raw.log"
mk nomarker; sed -i 's/^end_marker_lines=1 /end_marker_lines=0 /' "$F/runs/nomarker/summary.txt"
mk crlf;    sed -i 's/$/\r/' "$F/runs/crlf/serial.raw.log"
for r in ok dupM3 noM5 twoTESTS total4 nomarker crlf; do run "HOME=$W/seed bash $S completed $r"; done

sec "the sweep end to end in a fake HOME (image copies; every QEMU step fails at once on the socket)"
H=<trial-home>/s01-scratch; mkdir -p "$H/bin" "$H/image" "$H/runs"
cp ~/s01-scratch/image/ifs.bin ~/s01-scratch/image/disk-qemu.vmdk ~/s01-scratch/image/disk-qemu "$H/image/"
cp $C/s01-1b.py $S "$H/bin/"
run "sha256sum $H/bin/s01-rr-1c.sh $H/bin/s01-1b.py"
echo "\$ HOME=<trial-home> <no GIT_* variables> timeout 600 bash <trial-home>/s01-scratch/bin/s01-rr-1c.sh sweep"
HOME=<trial-home> noqit timeout 600 bash "$H/bin/s01-rr-1c.sh" sweep </dev/null 2>&1 | hide; echo "(rc=${PIPESTATUS[0]})"
run "ls $H/runs"
run "ls $H/runs/sweep"
run "head -3 $H/runs/Rn0/summary.txt; head -2 $H/runs/health-Rn0/summary.txt; cat $H/runs/select-1c/summary.txt"
run "grep -o -- '-icount [^ ]*' $H/runs/Rn0/command.txt $H/runs/Rn1/command.txt $H/runs/Rn2/command.txt; grep -h '^step=' $H/runs/Rn*/env.txt"
echo "# a second sweep must refuse (folders exist)"
echo "\$ HOME=<trial-home> <no GIT_* variables> bash <trial-home>/s01-scratch/bin/s01-rr-1c.sh sweep"
HOME=<trial-home> noqit timeout 60 bash "$H/bin/s01-rr-1c.sh" sweep </dev/null 2>&1 | hide; echo "(rc=${PIPESTATUS[0]})"
echo "# the sweep with a GIT_* variable set must refuse"
echo "\$ HOME=<trial>/home2 GIT_TRIAL=1 bash ... sweep"
mkdir -p "$W/home2/s01-scratch/bin"; cp $C/s01-1b.py $S "$W/home2/s01-scratch/bin/"
HOME=$W/home2 noqit env GIT_TRIAL=1 timeout 60 bash "$W/home2/s01-scratch/bin/s01-rr-1c.sh" sweep </dev/null 2>&1 | hide; echo "(rc=${PIPESTATUS[0]})"
run "ls $W/home2/s01-scratch"

sec "the sweep's dry run (fake HOME, no GIT_* variables): no candidate, then candidate 1"
for c in none 1; do
  echo "\$ HOME=<trial-home> <no GIT_* variables> S01_DRYRUN=1 S01_DRYRUN_CANDIDATE=$c bash <trial-home>/s01-scratch/bin/s01-rr-1c.sh sweep | grep -v '^qemu: '"
  HOME=<trial-home> noqit env S01_DRYRUN=1 S01_DRYRUN_CANDIDATE=$c timeout 120 bash "$H/bin/s01-rr-1c.sh" sweep </dev/null 2>&1 | grep -v '^qemu: ' | hide
  echo "(rc=${PIPESTATUS[0]})"
done
echo
echo "# end of trial"

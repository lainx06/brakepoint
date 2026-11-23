#!/bin/bash
# block: P-01c trial T1 (R258 Q3; plan section 3): S-01 part 1d's six steps again, with the pinned QEMU traced by
# tools/loop/execguard.py (P-01c scope 3, option (a)). Run by the owner from the repository root, outside the sandbox
# (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), with the QNX environment loaded in that
# shell first (R237 Q3: decode needs traceprinter), under execguard.py directly: run-block.sh refuses any block that
# declares s01-1b.py (finding P01c-F7, R258 Q6). It first renames part 1d's six run folders to <name>-1d (nothing is
# deleted), then runs the same s01-rr-1d.sh (b990699c) steps as block-1d.sh, each even if the one before failed.
# PASS (plan section 3): compare=IDENTICAL Sn2q Qn2q; tests=TESTS total=5 pass=4 fail=1 inconclusive=0 for Sn2q and
# Qn2q; decode result=ok; reverse_step=PASS; and the guard's verdict PASS. Health lines are recorded, not compared.
# Anything else is INCONCLUSIVE or FAIL, and the lead rules between options (a) and (b); nothing is retried.
# timeout: 5400
# uses: docs/evidence/S-01/part1d/s01-rr-1d.sh b990699cd364979aee8f374864a286a45f3387b8c2f6ca46d45cc85280661f25
# uses: docs/evidence/S-01/scratch-copies/s01-1b.py 2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef
# uses: host/serial_dump.py 8f19ed367a6609ed3679ac0e8962e00eaf0ee7bef6e32b3ee22ceae2d048df6b
# icount-ref: shift=$shift_v,rr=record,rrfile=$D/replay.bin,rrsnapshot=$snap
# icount-ref: shift=$shift_v,rr=replay,rrfile=$rec/replay.bin,rrsnapshot=$snap
# icount-var: shift
set -u
S=$HOME/s01-scratch/bin/s01-rr-1d.sh
C=$HOME/s01-scratch
SHA_1D=b990699cd364979aee8f374864a286a45f3387b8c2f6ca46d45cc85280661f25
SHA_1B=2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef
STEPS="Sn2q health-Sn2q Qn2q compare-Sn2q-Qn2q decode-Sn2q G-Sn2q"
say() { echo "block-t1: $*"; }
stop() { echo "block-t1: STOPPED: $*"; exit 1; }

# ---- checks before anything runs ----
[ -f docs/evidence/P-01c/trial/block-t1.sh ] || stop "run me from the repository root"
! env | grep -q '^GIT_' || stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
[ -n "${QNX_HOST:-}" ] && [ -x "$QNX_HOST/usr/bin/traceprinter" ] || stop "load the QNX environment in this shell first (R237 Q3)"
grep -q '^TracerPid:[[:space:]]*[1-9]' /proc/$$/status || stop "not traced: run me under tools/loop/execguard.py (the trial's point)"
grep -qx 'qsetup=OK' "$C/image-q/setup.txt" || stop "no qsetup=OK in ~/s01-scratch/image-q/setup.txt"
[ "$(sha256sum "$C/bin/s01-1b.py" | cut -d' ' -f1)" = "$SHA_1B" ] || stop "~/s01-scratch/bin/s01-1b.py is not the committed copy"
[ "$(sha256sum "$S" | cut -d' ' -f1)" = "$SHA_1D" ] || stop "~/s01-scratch/bin/s01-rr-1d.sh is not the committed copy"
for d in $STEPS; do
  [ ! -e "$C/runs/$d-1d" ] || stop "$C/runs/$d-1d exists already (the trial ran before?)"
done
say "HEAD $(git log -1 --format=%h); $(df -h --output=avail "$C" | tail -1) free; $(free -g | awk 'NR==2 {print $7}') GB memory available"
for d in $STEPS; do
  if [ -e "$C/runs/$d" ]; then mv -- "$C/runs/$d" "$C/runs/$d-1d" && say "kept part 1d's $d as $d-1d"; fi
done

# ---- the steps (as block-1d.sh 41-46) ----
bash "$S" Sn2q 2>&1 | tee "$C/console-t1-Sn2q.txt"
bash "$S" health Sn2q 2>&1 | tee "$C/console-t1-health-Sn2q.txt"
bash "$S" Qn2q 2>&1 | tee "$C/console-t1-Qn2q.txt"
bash "$S" compare Sn2q Qn2q 2>&1 | tee "$C/console-t1-compare-Sn2q-Qn2q.txt"
bash "$S" decode Sn2q 2>&1 | tee "$C/console-t1-decode-Sn2q.txt"
bash "$S" G Sn2q 2>&1 | tee "$C/console-t1-G-Sn2q.txt"

# ---- the verdict lines (R220: never a grep's first match of a free search) ----
echo "== block-t1 summary"
for d in Sn2q Qn2q; do
  printf '%s tests: ' "$d"; grep -o 'tests=TESTS total=[0-9]* pass=[0-9]* fail=[0-9]* inconclusive=[0-9]*' "$C/runs/$d/summary.txt" 2>/dev/null || echo "none"
done
printf 'compare: '; grep '^compare=' "$C/runs/compare-Sn2q-Qn2q/summary.txt" 2>/dev/null || echo "no compare line"
printf 'decode: '; grep '^result=' "$C/runs/decode-Sn2q/summary.txt" 2>/dev/null || echo "no result line"
printf 'G: '; grep '^reverse_step=' "$C/runs/G-Sn2q/summary.txt" 2>/dev/null || echo "no reverse_step line"
printf 'health: '; grep -E '^health_(frozen|select)=' "$C/runs/health-Sn2q/summary.txt" 2>/dev/null | tr '\n' ' '; echo
echo "== block-t1 end"

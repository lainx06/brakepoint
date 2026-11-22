#!/bin/bash
# block: S-01 part 1d, the R217 carry-over (P-01 item 5). Run from the repository root, outside the sandbox (QEMU's
# monitor socket), in the Ubuntu terminal app (no GIT_* variables), either by run-block.sh once the lead lists this
# file's SHA-256 in _lead/APPROVED.txt, or with plain bash. One shift-2 snapshot recording on the qcow2 copy, its
# health, replay, compare, decode and G (reverse step). Each step runs even if the one before failed; the scripts
# refuse what they can't do (a missing recording, decode or snapshot). Nothing is deleted.
# timeout: 10800
# uses: docs/evidence/S-01/part1d/s01-rr-1d.sh b990699cd364979aee8f374864a286a45f3387b8c2f6ca46d45cc85280661f25
# (s01-1b.py starts no QEMU, so it is not a `uses` file; its hash is checked below and by s01-rr-1d.sh's TOOL_SHA)
# icount-ref: shift=$shift_v,rr=record,rrfile=$D/replay.bin$rr_opts
# icount-ref: shift=$shift_v,rr=replay,rrfile=$rec/replay.bin$rr_opts
# icount-var: shift
set -u
S=$HOME/s01-scratch/bin/s01-rr-1d.sh
C=$HOME/s01-scratch
SHA_1D=b990699cd364979aee8f374864a286a45f3387b8c2f6ca46d45cc85280661f25
SHA_1B=2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef
say() { echo "block-1d: $*"; }
stop() { echo "block-1d: STOPPED: $*"; exit 1; }

# ---- checks before anything runs ----
[ -f docs/evidence/S-01/part1d/block-1d.sh ] || stop "run me from the repository root"
! env | grep -q '^GIT_' || stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
for d in Sn2q Qn2q G-Sn2q compare-Sn2q-Qn2q decode-Sn2q health-Sn2q; do
  [ ! -e "$C/runs/$d" ] || stop "$C/runs/$d exists already (rename it to repeat)"
done
grep -qx 'qsetup=OK' "$C/image-q/setup.txt" || stop "no qsetup=OK in ~/s01-scratch/image-q/setup.txt"
[ "$(sha256sum "$C/bin/s01-1b.py" | cut -d' ' -f1)" = "$SHA_1B" ] || stop "~/s01-scratch/bin/s01-1b.py is not the committed copy"
if [ -e "$S" ]; then
  [ "$(sha256sum "$S" | cut -d' ' -f1)" = "$SHA_1D" ] || stop "$S exists and is not the committed copy"
else
  cp docs/evidence/S-01/part1d/s01-rr-1d.sh "$S"
fi
[ "$(sha256sum "$S" | cut -d' ' -f1)" = "$SHA_1D" ] || stop "the copy of s01-rr-1d.sh has another hash"
say "HEAD $(git log -1 --format=%h); $(df -h --output=avail "$C" | tail -1) free; $(free -g | awk 'NR==2 {print $7}') GB memory available"
# shellcheck disable=SC1090
. "$HOME/qnx800/qnxsdp-env.sh" > /dev/null || stop "the QNX environment did not load (decode needs traceprinter)"

# ---- the steps (as part 1c's F3, with the shift-2 names) ----
bash "$S" Sn2q 2>&1 | tee "$C/console-Sn2q.txt"
bash "$S" health Sn2q 2>&1 | tee "$C/console-health-Sn2q.txt"
bash "$S" Qn2q 2>&1 | tee "$C/console-Qn2q.txt"
bash "$S" compare Sn2q Qn2q 2>&1 | tee "$C/console-compare-Sn2q-Qn2q.txt"
bash "$S" decode Sn2q 2>&1 | tee "$C/console-decode-Sn2q.txt"
bash "$S" G Sn2q 2>&1 | tee "$C/console-G-Sn2q.txt"

# ---- one line per step ----
echo "== block-1d summary"
for d in Sn2q Qn2q G-Sn2q; do
  printf '%s: ' "$d"; head -n 1 "$C/runs/$d/summary.txt" 2>/dev/null || echo "no summary"
done
printf 'health: '; grep -m1 -E 'H[0-3]|PASS|FAIL' "$C/runs/health-Sn2q/summary.txt" 2>/dev/null || echo "no summary"
printf 'compare: '; grep '^compare=' "$C/runs/compare-Sn2q-Qn2q/summary.txt" 2>/dev/null || echo "no summary"
printf 'decode: '; grep '^result=' "$C/runs/decode-Sn2q/summary.txt" 2>/dev/null || echo "no summary"
printf 'G: '; grep '^reverse_step=' "$C/runs/G-Sn2q/summary.txt" 2>/dev/null || echo "no reverse_step line"
echo "== block-1d end"

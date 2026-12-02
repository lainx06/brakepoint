#!/bin/bash
# tools/loop/run-block.sh (P-01 item 5; P-01b items 1, 2): runs a QEMU block file only if the lead listed its SHA-256
# in the mirror's _lead/APPROVED.txt (the owner's "go" approves it) and it passes tools/loop/blockcheck.py (no sleep
# option; every -icount value equal to the block's declared reference except the declared variable, R216; every file
# it runs declared, P-01b). Anything else is refused.
#
# Usage: tools/loop/run-block.sh [--mirror DIR] [--check-only] <block-file>
# The block is first copied to build/run-block/<sha256>.sh; the copy is checked and the copy is run, so the file
# can't change between the check and the run. It runs from the repository root with stdin from /dev/null, under
# `timeout --kill-after=60 <the block's timeout>`, its output also in build/run-block/<sha256>-<UTC time>.log.
# P-01b (R237 Q1): it runs under tools/loop/execguard.py, which checks every program the block starts, at its exec and
# before it runs (the final QEMU argv; each script's SHA-256), and fails closed. Its verdict, in
# build/run-block/<sha256>-<UTC time>-guard.txt, decides: no verdict is a refusal. There is no switch to skip it.
# --check-only runs the text check only (nothing starts, so nothing is checked at run time).
# Hard stop (R218; 23:50 by R336, P-03, 23:40 before it): a block runs only between 06:00 and 23:50 America/New_York,
# and only if its timeout (plus the 60 s kill grace) ends by 23:50; the timeout it runs under is the smaller of its own
# and the seconds left to 23:50 less the grace. Test-only clock: CRASHLAB_LOOP_NOW (epoch seconds), used only with
# CRASHLAB_LOOP_TEST=1.
# Exit: 1 refused or the block's own failure (the block's exit status is printed); 2 usage/mirror; 0 the block
# exited 0 (or --check-only passed).
set -euo pipefail
LOOP_NAME=run-block
. "$(dirname "$0")/common.sh"

arg_mirror= only=no blk=
while [ $# -gt 0 ]; do
  case $1 in
    --mirror) arg_mirror=${2:?--mirror needs a folder}; shift 2 ;;
    --check-only) only=yes; shift ;;
    -*) loop_die "unknown option $1" ;;
    *) [ -z "$blk" ] || loop_die "one block file only"; blk=$1; shift ;;
  esac
done
[ -n "$blk" ] || loop_die "usage: tools/loop/run-block.sh [--mirror DIR] [--check-only] <block-file>"
[ -f "$blk" ] && [ ! -L "$blk" ] || loop_die "$blk is not a regular file"
M=$(loop_mirror "$arg_mirror")
approved=$M/_lead/APPROVED.txt

work=$LOOP_ROOT/build/run-block
mkdir -p -- "$work"
tmp=$work/.incoming.$$
cp -- "$blk" "$tmp"
sha=$(sha256sum -- "$tmp" | cut -d' ' -f1)
copy=$work/$sha.sh
mv -f -- "$tmp" "$copy"
echo "run-block: block $(loop_show "$(realpath -- "$blk")") sha256 $sha"
if ! python3 -I "$LOOP_ROOT/tools/loop/blockcheck.py" "$copy" "$approved" "$LOOP_ROOT"; then
  echo "run-block: REFUSED, nothing was run"
  exit 1
fi
[ "$only" = no ] || { echo "run-block: check only, nothing was run"; exit 0; }
tmo=$(sed -n 's/^#[[:space:]]*timeout:[[:space:]]*\([0-9]*\)[[:space:]]*$/\1/p' "$copy")
now=$(date +%s)
[ "${CRASHLAB_LOOP_TEST:-}" != 1 ] || now=${CRASHLAB_LOOP_NOW:-$now}
[[ $now =~ ^[0-9]+$ ]] || loop_die "the clock override is not a whole number of seconds"
hm=$(TZ=America/New_York date -d "@$now" +%H%M)
if [ "$hm" -ge 2350 ] || [ "$hm" -lt 0600 ]; then
  echo "run-block: REFUSED, hard stop 23:50 ET (owner rule): no block starts before 06:00 New York time"; exit 1
fi
stop_at=$(TZ=America/New_York date -d "$(TZ=America/New_York date -d "@$now" +%F) 23:50" +%s)
left=$(( stop_at - now - 60 ))
if [ "$tmo" -gt "$left" ]; then
  echo "run-block: REFUSED, the block's timeout ${tmo} s (+60 s grace) would pass 23:50 ET ($left s left): owner rule (R218, R336)"
  exit 1
fi
stamp=$(date -u +%Y%m%dT%H%M%SZ)
log=$work/$sha-$stamp.log
verdict=$work/$sha-$stamp-guard.txt
rm -f -- "${verdict:?}"
echo "run-block: running under timeout $tmo s (ends by $(TZ=America/New_York date -d "@$((now + tmo + 60))" +%H:%M) New York time) from the repository root, under tools/loop/execguard.py; log build/run-block/$(basename "$log")"
set +e
( cd "$LOOP_ROOT" && timeout --kill-after=60 "$tmo" python3 -I "$LOOP_ROOT/tools/loop/execguard.py" --block "$copy" \
    --verdict "$verdict" -- bash "$copy" </dev/null ) 2>&1 | tee "$log"
rc=${PIPESTATUS[0]}
set -e
echo "run-block: block exit=$rc" | tee -a "$log"
# The guard's verdict file decides, not an exit status the block could also produce. No verdict: refused (fail closed).
g=$(head -n 1 -- "$verdict" 2>/dev/null || true)
case $g in
  "execguard: PASS "*)
    echo "run-block: run-time check: ${g#execguard: }" | tee -a "$log" ;;
  "execguard: REFUSED"*)
    echo "run-block: REFUSED at run time; the guard's verdict: ${g#execguard: }" | tee -a "$log"; exit 1 ;;
  *)
    echo "run-block: REFUSED at run time: execguard left no verdict (it was killed or did not finish)" | tee -a "$log"
    exit 1 ;;
esac
[ "$rc" = 0 ] || exit 1

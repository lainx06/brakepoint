#!/bin/bash
# tools/loop/run-block.sh (P-01 item 5): runs a QEMU block file only if the lead listed its SHA-256 in the mirror's
# _lead/APPROVED.txt (the owner's "go" approves it) and it passes tools/loop/blockcheck.py (no sleep option; every
# -icount value equal to the block's declared reference except the declared variable, R216). Anything else is refused.
#
# Usage: tools/loop/run-block.sh [--mirror DIR] [--check-only] <block-file>
# The block is first copied to build/run-block/<sha256>.sh; the copy is checked and the copy is run, so the file
# can't change between the check and the run. It runs from the repository root with stdin from /dev/null, under
# `timeout --kill-after=60 <the block's timeout>`, its output also in build/run-block/<sha256>-<UTC time>.log.
# Hard stop (R218): a block runs only between 06:00 and 23:40 America/New_York, and only if its timeout (plus the 60 s
# kill grace) ends by 23:40; the timeout it runs under is the smaller of its own and the seconds left to 23:40 less
# the grace. Test-only clock: CRASHLAB_LOOP_NOW (epoch seconds), used only with CRASHLAB_LOOP_TEST=1.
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
if [ "$hm" -ge 2340 ] || [ "$hm" -lt 0600 ]; then
  echo "run-block: REFUSED, hard stop 23:40 ET (owner rule): no block starts before 06:00 New York time"; exit 1
fi
stop_at=$(TZ=America/New_York date -d "$(TZ=America/New_York date -d "@$now" +%F) 23:40" +%s)
left=$(( stop_at - now - 60 ))
if [ "$tmo" -gt "$left" ]; then
  echo "run-block: REFUSED, the block's timeout ${tmo} s (+60 s grace) would pass 23:40 ET ($left s left): owner rule (R218)"
  exit 1
fi
log=$work/$sha-$(date -u +%Y%m%dT%H%M%SZ).log
echo "run-block: running under timeout $tmo s (ends by $(TZ=America/New_York date -d "@$((now + tmo + 60))" +%H:%M) New York time) from the repository root; log build/run-block/$(basename "$log")"
set +e
( cd "$LOOP_ROOT" && timeout --kill-after=60 "$tmo" bash "$copy" </dev/null ) 2>&1 | tee "$log"
rc=${PIPESTATUS[0]}
set -e
echo "run-block: block exit=$rc" | tee -a "$log"
[ "$rc" = 0 ] || exit 1

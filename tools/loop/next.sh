#!/bin/bash
# tools/loop/next.sh (P-01 item 3): prints the lead's next instruction, `_lead/NEXT.md` in the mirror, once.
#
# NEXT.md starts with two header lines, then the instruction:
#   number: <N>          a positive whole number, no leading zero, greater than every number printed before
#   date: <YYYY-MM-DD>
# The last number printed is kept in ~/.crashlab-loop-state (`next_last=<N>`); it is recorded before the file is
# printed, so a NEXT.md can never be printed twice. The owner's "go" means: run this and do what it says.
# Daily round cap (R218): at most NEXT_DAILY_CAP (12) prints per New York calendar day; each print is logged in the
# state file as `next_print=<New York date> <N> <UTC time>`. Test-only clock: CRASHLAB_LOOP_NOW (epoch seconds), used
# only with CRASHLAB_LOOP_TEST=1.
# One at a time (P-01b item 3, B03): the read of NEXT.md, the number check, the daily cap, the state write and the
# print all run under one lock, `flock -w 30` on <state>.lock (by default ~/.crashlab-loop-state.lock). The lock is a
# file of its own because the state file is replaced with mv, and a lock on a replaced file protects nothing. A
# second call waits, then refuses the number already printed; after 30 s it refuses. Nothing is printed either way.
# The clock (P-01c scope 6, C1, R247): a print whose time is earlier than the latest recorded print is refused,
# naming both; every next_print record must have its fixed form. So records are added in time order, and the last
# 200 kept always hold every record of any day that can still be accepted (at most 12 a day): the state file stays
# under 203 lines, about 13 KB.
#
# Usage: tools/loop/next.sh [--mirror DIR] [--state FILE]
# Exit: 0 printed; 1 refused (missing or malformed header, a number not greater than the last, state not writable,
# the lock not taken within 30 s, a clock earlier than the latest print, a malformed print record).
set -euo pipefail
LOOP_NAME=next
LOOP_RC=1
. "$(dirname "$0")/common.sh"

arg_mirror=
state=$HOME/.crashlab-loop-state
while [ $# -gt 0 ]; do
  case $1 in
    --mirror) arg_mirror=${2:?--mirror needs a folder}; shift 2 ;;
    --state) state=${2:?--state needs a file}; shift 2 ;;
    *) loop_die "usage: tools/loop/next.sh [--mirror DIR] [--state FILE]" ;;
  esac
done
lock=$state.lock
[ ! -L "$lock" ] || loop_die "$(loop_show "$lock") is a symlink: refused (nothing printed)"
if ! { exec 9>>"$lock"; } 2>/dev/null; then
  loop_die "cannot open the lock $(loop_show "$lock"): refused (nothing printed)"
fi
flock -w 30 9 || loop_die "another next.sh holds $(loop_show "$lock") (waited 30 s): refused (nothing printed)"
M=$(loop_mirror "$arg_mirror")
f=$M/_lead/NEXT.md
[ -f "$f" ] && [ ! -L "$f" ] || loop_die "no _lead/NEXT.md in the mirror (a regular file)"

l1=$(sed -n '1{s/\r$//;p;}' "$f")
l2=$(sed -n '2{s/\r$//;p;}' "$f")
[[ $l1 =~ ^number:\ ([1-9][0-9]{0,8})$ ]] || loop_die "NEXT.md line 1 is not 'number: <N>' (N a whole number from 1): refused"
n=${BASH_REMATCH[1]}
[[ $l2 =~ ^date:\ [0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || loop_die "NEXT.md line 2 is not 'date: YYYY-MM-DD': refused"
[ "$(wc -l < "$f")" -ge 3 ] || loop_die "NEXT.md has no instruction after its two header lines: refused"

last=0
if [ -e "$state" ]; then
  last=$(sed -n 's/^next_last=\([0-9][0-9]*\)$/\1/p' "$state" | tail -n 1)
  [ -n "$last" ] || loop_die "$(loop_show "$state") exists but holds no next_last=<N> line: refused"
fi
[ "$n" -gt "$last" ] || loop_die "NEXT.md number $n is not greater than the last one printed ($last): refused"

NEXT_DAILY_CAP=12
now=$(date +%s)
[ "${CRASHLAB_LOOP_TEST:-}" != 1 ] || now=${CRASHLAB_LOOP_NOW:-$now}
[[ $now =~ ^[0-9]+$ ]] || loop_die "the clock override is not a whole number of seconds"
day=$(TZ=America/New_York date -d "@$now" +%F)
utc=$(date -u -d "@$now" +%Y-%m-%dT%H:%M:%SZ)
# P-01c scope 6 (C1, R247): a print whose time is earlier than the latest recorded print is refused, so records are
# added in time order and the last 200 always hold every record of any day that can still be accepted (12 at most).
if [ -e "$state" ]; then
  rec='^next_print=[0-9]{4}-[0-9]{2}-[0-9]{2} [1-9][0-9]{0,8} [0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'
  bad=$( { grep '^next_print=' "$state" || true; } | { grep -cvE "$rec" || true; } )
  [ "${bad:-0}" = 0 ] || loop_die "$(loop_show "$state") holds $bad next_print line(s) not of the form '<day> <N> <UTC time>': refused (nothing printed)"
  latest=$(sed -n 's/^next_print=[^ ]* \([^ ]*\) \(.*\)$/\2 \1/p' "$state" | LC_ALL=C sort | tail -n 1)
  if [ -n "$latest" ]; then
    latest_s=$(date -u -d "${latest%% *}" +%s) || loop_die "the latest print's time ${latest%% *} can't be read: refused (nothing printed)"
    [ "$now" -ge "$latest_s" ] \
      || loop_die "the clock ($utc) is earlier than the latest print (${latest%% *}, number ${latest#* }): refused (nothing printed)"
  fi
fi
prints=$( { grep -c "^next_print=$day " "$state" 2>/dev/null || true; } | head -n 1)
[ "${prints:-0}" -lt "$NEXT_DAILY_CAP" ] \
  || loop_die "$prints NEXT instructions were printed on $day (New York): the daily cap is $NEXT_DAILY_CAP (R218): refused"

sha=$(sha256sum "$f" | cut -d' ' -f1)
tmp=$state.tmp.$$
{ printf 'next_last=%s\n' "$n"; printf 'next_sha256=%s\n' "$sha"
  [ ! -e "$state" ] || grep '^next_print=' "$state" | tail -n 200
  printf 'next_print=%s %s %s\n' "$day" "$n" "$utc"; } > "$tmp" 2>/dev/null \
  && mv -f -- "$tmp" "$state" 2>/dev/null \
  || { rm -f -- "${tmp:?}" 2>/dev/null; loop_die "cannot write $(loop_show "$state"): refused (nothing printed)"; }
echo "next.sh: NEXT.md number $n (previous $last), sha256 $sha; print $((${prints:-0} + 1)) of $NEXT_DAILY_CAP on $day (New York)"
echo "----"
cat -- "$f"

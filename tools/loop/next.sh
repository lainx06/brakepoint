#!/bin/bash
# tools/loop/next.sh (P-01 item 3): prints the lead's next instruction, `_lead/NEXT.md` in the mirror, once.
#
# NEXT.md starts with two header lines, then the instruction:
#   number: <N>          a positive whole number, no leading zero, greater than every number printed before
#   date: <YYYY-MM-DD>
# The last number printed is kept in ~/.crashlab-loop-state (`next_last=<N>`); it is recorded before the file is
# printed, so a NEXT.md can never be printed twice. The owner's "go" means: run this and do what it says.
#
# Usage: tools/loop/next.sh [--mirror DIR] [--state FILE]
# Exit: 0 printed; 1 refused (missing or malformed header, a number not greater than the last, state not writable).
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

sha=$(sha256sum "$f" | cut -d' ' -f1)
tmp=$state.tmp.$$
{ printf 'next_last=%s\n' "$n"; printf 'next_sha256=%s\n' "$sha"; } > "$tmp" 2>/dev/null \
  && mv -f -- "$tmp" "$state" 2>/dev/null \
  || { rm -f -- "${tmp:?}" 2>/dev/null; loop_die "cannot write $(loop_show "$state"): refused (nothing printed)"; }
echo "next.sh: NEXT.md number $n (previous $last), sha256 $sha"
echo "----"
cat -- "$f"

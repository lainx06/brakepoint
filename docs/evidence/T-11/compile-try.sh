#!/bin/bash --norc
# compile-try.sh (T-11 step 2: docs/evidence/T-17/compile-try.sh, copied with T-11's card file and scratch folder
# and this header rewrapped; T-17's was T-16's, a copy of docs/evidence/T-07/compile-try.sh; R329: "the compile try
# runs only in a subshell under env -i with the SDP's variables"): a compile-only try of the lab's target sources
# this card changes, never a record of the QNX build (the owner's `make target` is). The sandbox has no SDP licence,
# so qcc cannot run; the SDP's own compiler driver ntox86_64-gcc can (it does no licence check). Each compile runs
# in a subshell under env -i with only QNX_HOST, QNX_TARGET and a PATH of the SDP's
# host tools and /usr/bin:/bin, never in the suite's shell, with the lab's qcc warning flags (the manifests'
# qcc_flags: -std=gnu11 -O2 -g -Wall -Wextra -Werror; -V and the path map are qcc's own) and -c (no link: the lab
# links with qcc's libraries). Writes only under build/t11/ctry (a fixed path; emptied first). With no FILE it
# compiles simd.c; T-11's records name every target source that includes a header T-11 changes (sim_motor.h,
# sim_scan.h, sim_core.h, sim_scenario.h; listed by grep in the record).
# Usage (repository root): bash --norc docs/evidence/T-11/compile-try.sh [FILE.c ...]
set -u
[ -f docs/tasks/T-11.md ] || { echo "compile-try: run me from the repository root"; exit 1; }
SDP=$HOME/qnx800
QH=$SDP/host/linux/x86_64
QT=$SDP/target/qnx
CC=$QH/usr/bin/ntox86_64-gcc
[ -x "$CC" ] || { echo "compile-try: no $CC"; exit 1; }
T=build/t11/ctry
mkdir -p -- "$T"
rm -f -- "${T:?}"/*.o
files=("$@")
[ "${#files[@]}" -gt 0 ] || files=(target/sim/simd.c)
echo "compile-try: $(env -i QNX_HOST="$QH" QNX_TARGET="$QT" PATH="$QH/usr/bin:/usr/bin:/bin" "$CC" --version \
  < /dev/null | head -n 1)"
fail=0
for f in "${files[@]}"; do
  [ -f "$f" ] || { echo "compile-try: no $f"; fail=1; continue; }
  o=$T/$(basename "$f" .c).o
  echo "compile-try: $f sha256 $(sha256sum "$f" | cut -d' ' -f1)"
  ( env -i QNX_HOST="$QH" QNX_TARGET="$QT" PATH="$QH/usr/bin:/usr/bin:/bin" \
      "$CC" -std=gnu11 -O2 -g -Wall -Wextra -Werror -I target/include -c -o "$o" "$f" < /dev/null )
  rc=$?
  echo "compile-try: $f exit=$rc"
  [ "$rc" = 0 ] || fail=1
done
echo "compile-try: overall=$([ "$fail" = 0 ] && echo OK || echo FAIL)"
[ "$fail" = 0 ]

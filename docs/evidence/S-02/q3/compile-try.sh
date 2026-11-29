#!/bin/bash --norc
# compile-try.sh: throwaway, not product code (S-02 E8, R186). Stop Q3: a compile and link of E8's two scratch
# programs with the SDP's gcc in the builder's sandbox (qcc and every licensed SDP tool fail the licence check there),
# with E8's flags as the owner's build will give them to qcc (the clone manifest's qcc_flags, R307's E1 record line 27:
# -std=gnu11 -O2 -g -Wall -Wextra -Werror), without qcc's -Vgcc_ntox86_64 and the path map:
#   e8_monitor.c with -lsecpolev; e8_lab_test.c with -I target/include, as the Makefile builds lab_test.c
#   (Makefile:349, -I"$src/include"); and, as the control, lab_test.c as committed at HEAD, the same way.
# Not qcc, not the build, not a run. Outputs go to build/s02/q3/compile-try/ (made new each time).
# Usage (repository root): bash --norc docs/evidence/S-02/q3/compile-try.sh > docs/evidence/S-02/q3/compile-try.txt
set -u
[ -f docs/evidence/S-02/q3/compile-try.sh ] || { echo "compile-try: run me from the repository root"; exit 1; }
QH=$HOME/qnx800/host/linux/x86_64
QT=$HOME/qnx800/target/qnx
G=$QH/usr/bin/ntox86_64-gcc
RE=$QH/usr/bin/ntox86_64-readelf
O=build/s02/q3/compile-try
rm -rf -- "${O:?}"
mkdir -p -- "$O"
cc() { env -i PATH=/usr/bin:/bin QNX_HOST="$QH" QNX_TARGET="$QT" "$G" "$@" < /dev/null; }
echo "compile-try: script sha256=$(sha256sum docs/evidence/S-02/q3/compile-try.sh | cut -d' ' -f1)"
echo "compile-try: gcc ~/qnx800/host/linux/x86_64/usr/bin/ntox86_64-gcc sha256=$(sha256sum "$G" | cut -d' ' -f1)"
echo "compile-try: $(cc --version 2>&1 | head -1)"
echo "compile-try: libsecpolev ~/qnx800/target/qnx/x86_64/lib/libsecpolev.so.1 sha256=$(sha256sum "$QT/x86_64/lib/libsecpolev.so.1" | cut -d' ' -f1)"
env -i PATH=/usr/bin:/bin /usr/bin/git --no-pager cat-file blob HEAD:target/tests/lab_test.c > "$O/lab_test-HEAD.c" < /dev/null
[ -s "$O/lab_test-HEAD.c" ] || { echo "compile-try: STOPPED: no lab_test.c blob at HEAD"; exit 1; }
fail=0
try() {   # try NAME SOURCE EXTRA...: compile and link SOURCE into $O/NAME with E8's flags and EXTRA
  local n=$1 src=$2 out rc
  shift 2
  echo "source $src sha256=$(sha256sum "$src" | cut -d' ' -f1)"
  echo "\$ ntox86_64-gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror $* -o $O/$n $src"
  out=$(cc -std=gnu11 -O2 -g -Wall -Wextra -Werror "$@" -o "$O/$n" "$src" 2>&1)
  rc=$?
  [ -z "$out" ] || printf '%s\n' "$out" | sed 's/^/  /'
  echo "  (exit $rc)"
  [ "$rc" = 0 ] || fail=1
  if [ -f "$O/$n" ]; then
    echo "  output: $(file -b "$O/$n" | cut -d, -f1-2), interpreter $(file -b "$O/$n" | grep -o 'interpreter [^,]*' | cut -d' ' -f2)"
    env -i PATH=/usr/bin:/bin "$RE" -d "$O/$n" < /dev/null | grep NEEDED | sed 's/^ */  needs: /'
  fi
}
# the monitor's -lsecpolev goes after its source, as the linker reads libraries in order
echo "source docs/evidence/S-02/scratch/e8_monitor.c sha256=$(sha256sum docs/evidence/S-02/scratch/e8_monitor.c | cut -d' ' -f1)"
echo "\$ ntox86_64-gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -o $O/e8_monitor docs/evidence/S-02/scratch/e8_monitor.c -lsecpolev"
out=$(cc -std=gnu11 -O2 -g -Wall -Wextra -Werror -o "$O/e8_monitor" docs/evidence/S-02/scratch/e8_monitor.c -lsecpolev 2>&1)
rc=$?
[ -z "$out" ] || printf '%s\n' "$out" | sed 's/^/  /'
echo "  (exit $rc)"
[ "$rc" = 0 ] || fail=1
if [ -f "$O/e8_monitor" ]; then
  echo "  output: $(file -b "$O/e8_monitor" | cut -d, -f1-2), interpreter $(file -b "$O/e8_monitor" | grep -o 'interpreter [^,]*' | cut -d' ' -f2)"
  env -i PATH=/usr/bin:/bin "$RE" -d "$O/e8_monitor" < /dev/null | grep NEEDED | sed 's/^ */  needs: /'
fi
try lab_test docs/evidence/S-02/scratch/e8_lab_test.c -Itarget/include
try lab_test-HEAD "$O/lab_test-HEAD.c" -Itarget/include
echo "compile-try=$([ "$fail" = 0 ] && echo PASS || echo FAIL) (a compile and link with these flags only; not the build, not a run)"

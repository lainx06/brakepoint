#!/bin/bash --norc
# compile-try.sh: throwaway, not product code (S-02 E2q, R186). A TRY, not the build: compiles and links
# docs/evidence/S-02/scratch/e2_hang.c and e2_crash.c with the SDP's ntox86_64-gcc (it runs in the builder's sandbox;
# qcc does not: its licence check) and the lab's flags (Makefile:124's QCCFLAGS without qcc's -Vgcc_ntox86_64, and the
# include folder of the matrix-ctl recipe, -Itarget/include), into build/s02/q2/compile-try/ (made again each time).
# The owner's build compiles them with the lab's own qcc command (make matrix-ctl, Makefile:640-679); this try shows
# only that the code compiles and links with these warnings as errors. It runs nothing on QNX.
# Run from the repository root: bash --norc docs/evidence/S-02/q2/compile-try.sh
set -u
[ -f docs/evidence/S-02/q2/compile-try.sh ] || { echo "compile-try: run me from the repository root"; exit 1; }
QH=$HOME/qnx800/host/linux/x86_64
QT=$HOME/qnx800/target/qnx
G=$QH/usr/bin/ntox86_64-gcc
O=build/s02/q2/compile-try
rm -rf -- "${O:?}"
mkdir -p -- "$O"
cc() { env -i PATH=/usr/bin:/bin QNX_HOST="$QH" QNX_TARGET="$QT" "$G" "$@" < /dev/null; }
echo "compile-try: script sha256=$(sha256sum docs/evidence/S-02/q2/compile-try.sh | cut -d' ' -f1)"
echo "compile-try: gcc ~/qnx800/host/linux/x86_64/usr/bin/ntox86_64-gcc sha256=$(sha256sum "$G" | cut -d' ' -f1)"
echo "compile-try: $(cc --version 2>&1 | head -1)"
fail=0
for n in e2_hang e2_crash; do
  src=docs/evidence/S-02/scratch/$n.c
  echo "source $src sha256=$(sha256sum "$src" | cut -d' ' -f1)"
  echo "\$ ntox86_64-gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -Itarget/include -o $O/$n $src"
  out=$(cc -std=gnu11 -O2 -g -Wall -Wextra -Werror -Itarget/include -o "$O/$n" "$src" 2>&1)
  rc=$?
  [ -z "$out" ] || printf '%s\n' "$out" | sed 's/^/  /'
  echo "  (exit $rc)"
  [ "$rc" = 0 ] || fail=1
  if [ -f "$O/$n" ]; then
    echo "  output: $(file -b "$O/$n" | cut -d, -f1-2), interpreter $(file -b "$O/$n" | grep -o 'interpreter [^,]*' | cut -d' ' -f2)"
  fi
done
echo "compile-try=$([ "$fail" = 0 ] && echo PASS || echo FAIL) (a compile and link with these flags only; not the build, not a run)"

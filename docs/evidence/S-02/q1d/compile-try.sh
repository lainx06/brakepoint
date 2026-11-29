#!/bin/bash --norc
# compile-try.sh: throwaway, not product code (S-02 E1, R186; stop Q1d). A TRY, not the build: compiles and links
# docs/evidence/S-02/scratch/e1_srv.c (the fix), e1_cli.c (unchanged) and, as data, e1_srv.c as committed at 88fa041
# (E1's first run's source, taken from its blob), with the SDP's ntox86_64-gcc (it runs in the builder's sandbox; qcc
# does not: its licence check) and E1's build flags: the manifest's qcc_flags as build-q1.sh passes them
# (docs/evidence/S-02/e1/records/build-q1.txt line 27) without qcc's -Vgcc_ntox86_64 and the path map, and no -I (E1's
# build has none). Into build/s02/q1d/compile-try/ (made again each time). As data: in each e1_srv binary, the order of
# main()'s calls to resmgr_attach and dispatch_context_alloc (the SDP's ntox86_64-objdump --disassemble=main, the call
# lines that name either one through the PLT). The owner's build compiles them with the clone's qcc (build-q1.sh step
# 4); this try shows only that the code compiles and links with these warnings as errors. It runs nothing on QNX.
# Run from the repository root: bash --norc docs/evidence/S-02/q1d/compile-try.sh
set -u
[ -f docs/evidence/S-02/q1d/compile-try.sh ] || { echo "compile-try: run me from the repository root"; exit 1; }
QH=$HOME/qnx800/host/linux/x86_64
QT=$HOME/qnx800/target/qnx
G=$QH/usr/bin/ntox86_64-gcc
OD=$QH/usr/bin/ntox86_64-objdump
O=build/s02/q1d/compile-try
rm -rf -- "${O:?}"
mkdir -p -- "$O"
cc() { env -i PATH=/usr/bin:/bin QNX_HOST="$QH" QNX_TARGET="$QT" "$G" "$@" < /dev/null; }
echo "compile-try: script sha256=$(sha256sum docs/evidence/S-02/q1d/compile-try.sh | cut -d' ' -f1)"
echo "compile-try: gcc ~/qnx800/host/linux/x86_64/usr/bin/ntox86_64-gcc sha256=$(sha256sum "$G" | cut -d' ' -f1)"
echo "compile-try: $(cc --version 2>&1 | head -1)"
echo "compile-try: objdump ~/qnx800/host/linux/x86_64/usr/bin/ntox86_64-objdump sha256=$(sha256sum "$OD" | cut -d' ' -f1)"
env -i PATH=/usr/bin:/bin /usr/bin/git --no-pager cat-file blob 88fa041:docs/evidence/S-02/scratch/e1_srv.c \
  > "$O/e1_srv-88fa041.c" < /dev/null
[ -s "$O/e1_srv-88fa041.c" ] || { echo "compile-try: STOPPED: no e1_srv.c blob at 88fa041"; exit 1; }
fail=0
for pair in "e1_srv:docs/evidence/S-02/scratch/e1_srv.c" "e1_cli:docs/evidence/S-02/scratch/e1_cli.c" \
            "e1_srv-88fa041:$O/e1_srv-88fa041.c"; do
  n=${pair%%:*}
  src=${pair#*:}
  echo "source $src sha256=$(sha256sum "$src" | cut -d' ' -f1)"
  echo "\$ ntox86_64-gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -o $O/$n $src"
  out=$(cc -std=gnu11 -O2 -g -Wall -Wextra -Werror -o "$O/$n" "$src" 2>&1)
  rc=$?
  [ -z "$out" ] || printf '%s\n' "$out" | sed 's/^/  /'
  echo "  (exit $rc)"
  [ "$rc" = 0 ] || fail=1
  if [ -f "$O/$n" ]; then
    echo "  output: $(file -b "$O/$n" | cut -d, -f1-2), interpreter $(file -b "$O/$n" | grep -o 'interpreter [^,]*' | cut -d' ' -f2)"
  fi
done
for n in e1_srv e1_srv-88fa041; do
  echo "data: main()'s calls to resmgr_attach and dispatch_context_alloc in $O/$n, in address order:"
  env -i PATH=/usr/bin:/bin "$OD" -d --no-show-raw-insn --disassemble=main "$O/$n" < /dev/null 2>&1 \
    | grep -E 'call.*<(resmgr_attach|dispatch_context_alloc)@plt>' | sed 's/^/  /'
done
echo "compile-try=$([ "$fail" = 0 ] && echo PASS || echo FAIL) (a compile and link with these flags only; not the build, not a run)"

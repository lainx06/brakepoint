#!/bin/bash --norc
# compile-try.sh: throwaway, not product code (S-02 E5, stop Q4b). A host try of docs/evidence/S-02/scratch/e5_hog.c,
# never a record of the QNX build: the sandbox has no working qcc (no SDP licence), so the hog is compiled with the
# host's gcc and the lab's qcc warning flags (-std=gnu11 -O2 -g -Wall -Wextra -Werror, the clone manifest's qcc_flags
# but -V and the path map) against a stub <sys/neutrino.h> (ThreadCtl returns 0 and does nothing), then run four ways
# under timeout, each stopped by SIGTERM:
#   1. usage errors (exit 2, one ERROR line each);
#   2. the real SCHED_FIFO request at priority 50 with --pin: the sandbox gives no right to it, so pthread_create
#      fails and READY says status=fail (the path the readout calls INCONCLUSIVE);
#   3. the same with a preloaded shim that leaves glibc's default (inherit) so the threads run at SCHED_OTHER: READY
#      says status=fail (policy and prio are not the asked ones), and the bursts' times can be read: one per period,
#      each lasting burst_ms;
#   4. --after-file with the shim: the trigger file made 0.5 s after the start; 2 bursts 300 ms after it; and a
#      SIGTERM before the file exists (TRIGGER ... not_found).
# What QNX does with the priority and the runmask is UNVERIFIED here. Writes only under build/s02/q4b/ctry (a fixed
# path; refused if it exists). Usage (repository root): bash --norc docs/evidence/S-02/q4b/compile-try.sh
set -u
[ -f docs/evidence/S-02/scratch/e5_hog.c ] || { echo "compile-try: run me from the repository root"; exit 1; }
T=build/s02/q4b/ctry
[ ! -e "$T" ] || { echo "compile-try: $T exists"; exit 1; }
mkdir -p -- "$T/stub/sys"
printf '%s\n' '/* host stub for a syntax and logic try only (not QNX): ThreadCtl succeeds and does nothing */' \
  '#define _NTO_TCTL_RUNMASK 4' 'static inline int ThreadCtl(int cmd, void *data) { (void)cmd; (void)data; return 0; }' \
  > "$T/stub/sys/neutrino.h"
printf '%s\n' '/* host try shim: leaves the default (inherit) so threads can be created without SCHED_FIFO rights */' \
  '#include <pthread.h>' 'int pthread_attr_setinheritsched(pthread_attr_t *a, int i) { (void)a; (void)i; return 0; }' \
  > "$T/shim.c"
echo "compile-try: e5_hog.c sha256 $(sha256sum docs/evidence/S-02/scratch/e5_hog.c | cut -d' ' -f1); $(/usr/bin/gcc --version | head -n 1)"
echo "\$ gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -pthread -I$T/stub -o $T/e5_hog docs/evidence/S-02/scratch/e5_hog.c"
/usr/bin/gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror -pthread -I"$T/stub" -o "$T/e5_hog" docs/evidence/S-02/scratch/e5_hog.c
rc=$?
echo "  (exit $rc)"
[ "$rc" = 0 ] || exit 1
/usr/bin/gcc -shared -fPIC -O2 -o "$T/shim.so" "$T/shim.c" || exit 1
H=$T/e5_hog
term_after() {   # term_after SECONDS OUTFILE [ENV...] -- ARGS: run the hog, SIGTERM after SECONDS, print its output
  local s=$1 out=$2; shift 2
  local envs=()
  while [ "$1" != -- ]; do envs+=("$1"); shift; done
  shift
  env -i PATH=/usr/bin:/bin "${envs[@]}" timeout 20 "$H" "$@" > "$out" 2>&1 < /dev/null &
  local p=$!
  sleep "$s"
  kill -TERM "$p" 2> /dev/null
  wait "$p"
  local r=$?
  echo "  (exit $r)"
  sed 's/^/  | /' "$out"
}
echo "== 1. usage errors"
for a in "" "--threads 9 --prio 50 --burst-ms 30 --period-ms 1000" "--threads 2 --prio 64 --burst-ms 30 --period-ms 1000" \
         "--threads 2 --prio 50 --burst-ms 30 --period-ms 30" "--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --after-file x" \
         "--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --bogus 1"; do
  echo "\$ e5_hog $a"
  # shellcheck disable=SC2086
  env -i PATH=/usr/bin:/bin timeout 5 "$H" $a < /dev/null 2>&1 | sed 's/^/  | /'
  echo "  (exit ${PIPESTATUS[0]})"
done
echo "== 2. the real request (no SCHED_FIFO right in the sandbox): e5_hog --threads 2 --prio 50 --burst-ms 30 --period-ms 200 --pin, SIGTERM after 1 s"
term_after 1 "$T/out2.txt" -- --threads 2 --prio 50 --burst-ms 30 --period-ms 200 --pin
echo "== 3. with the shim (threads at SCHED_OTHER): the same, SIGTERM after 1.05 s"
term_after 1.05 "$T/out3.txt" LD_PRELOAD="$PWD/$T/shim.so" -- --threads 2 --prio 50 --burst-ms 30 --period-ms 200 --pin
python3 -I - "$T/out3.txt" <<'EOF'
import re, sys
b = [tuple(map(int, m.groups())) for m in re.finditer(r"E5HOG BURST i=\d+ k=\d+ start_ns=(\d+) end_ns=(\d+)", open(sys.argv[1]).read())]
go = int(re.search(r"E5HOG GO first_burst_ns=(\d+)", open(sys.argv[1]).read()).group(1))
print("  data: %d bursts; ends after GO (ms): %s; lengths (ms): %s" % (
    len(b), " ".join("%.1f" % ((e - go) / 1e6) for s, e in b), " ".join("%.1f" % ((e - s) / 1e6) for s, e in b)))
EOF
echo "== 4. --after-file with the shim: the file made 0.5 s after the start, SIGTERM after 1.7 s"
rm -f -- "${T:?}/trig"
env -i PATH=/usr/bin:/bin LD_PRELOAD="$PWD/$T/shim.so" timeout 20 "$H" --threads 2 --prio 50 --burst-ms 30 --period-ms 200 --pin \
  --after-file "$T/trig" --delay-ms 300 --count 2 > "$T/out4.txt" 2>&1 < /dev/null &
p=$!
sleep 0.5
: > "$T/trig"
sleep 1.2
kill -TERM "$p" 2> /dev/null
wait "$p"
echo "  (exit $?)"
sed 's/^/  | /' "$T/out4.txt"
echo "== 4b. SIGTERM before the file exists, after 0.3 s"
term_after 0.3 "$T/out4b.txt" LD_PRELOAD="$PWD/$T/shim.so" -- --threads 1 --prio 50 --burst-ms 30 --period-ms 200 \
  --after-file "$T/never" --delay-ms 300 --count 2
echo "compile-try: done (a try, not a record; QNX's behaviour is UNVERIFIED)"

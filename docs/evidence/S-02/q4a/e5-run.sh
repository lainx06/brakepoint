#!/bin/bash
# e5-run.sh: throwaway, not product code (S-02 E5, R186; D4.9 (a) as ruled by R255). The `uses` file of
# docs/evidence/S-02/q4a/block-q4a.sh: `bash docs/evidence/S-02/q4a/e5-run.sh e5u|e5t` boots that scratch image
# (~/s02-scratch/q4a/image-<x>, made by docs/evidence/S-02/q4a/build-q4a.sh) once, with the matrix's QEMU command line
# (host/qemu-run.sh's headless form, as the committed run
# docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt line 3 records it), changing only the image's,
# pidfile's, serial log's and monitor socket's paths to this run's folder. Before QEMU starts it prints the word diff of
# the two command lines (R223). It is docs/evidence/S-02/q3/e8-run.sh with e5u|e5t for e8a|e8b, the q4a build record and
# folders, the matrix run's command line as the reference, and the readout's command line printed after each boot.
# Run folder ~/s02-scratch/q4a/runs/<x>-<UTC> (refused if it exists): image/ (copies of the three image files, checked
# against the build record), serial.log, qemu.stdout, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt, run.txt.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under `timeout`; stopped by the guest's
# power-off after DONE, then the monitor's quit, then a kill of the pid in its own pidfile, never pkill; no sleep
# option, no -icount; no GIT_* variable (names checked with compgen -e, no value printed); no other QEMU running;
# free disk and memory checked; the home folder written as ~ (as data).
set -uo pipefail
S=$HOME/s02-scratch/q4a
B=$S/records/build-q4a.txt
QEMU=/usr/bin/qemu-system-x86_64
REF=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt
TMO=1200   # the matrix run's own QEMU timeout (REF line 3)
END_MARKER='=== CRASHLAB DONE'
die() { echo "e5-run: STOPPED: $*"; exit 1; }
say() { echo "e5-run: $*"; }
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
recline() {   # recline ROLE: "<path> <sha256> <bytes>" of the build record's "file ROLE ..." line
  sed -n "s/^file $1 \(\S*\) sha256=\([0-9a-f]\{64\}\) bytes=\([0-9]*\)$/\1 \2 \3/p" "$B"
}

# ---- checks before anything runs
[ $# = 1 ] && { [ "$1" = e5u ] || [ "$1" = e5t ]; } || die "usage: bash docs/evidence/S-02/q4a/e5-run.sh e5u|e5t"
N=$1
[ -f docs/evidence/S-02/q4a/e5-run.sh ] && [ -f "$REF" ] || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
[ -s "$B" ] || die "no build record ~/s02-scratch/q4a/records/build-q4a.txt (run build-q4a.sh first)"
grep -qx 'build_q4a=OK' "$B" || die "the build record does not end with build_q4a=OK"
[ "$(tail -n 1 "$B")" = build_q4a=OK ] || die "build_q4a=OK is not the build record's last line"
[ "$(grep -c -x "${N}_ktrace_rows=$([ "$N" = e5t ] && echo 'M1 M2 M3 M4 M5' || echo none)" "$B")" = 1 ] || die "the build record does not name $N's ktrace rows"
[ "$(grep -c "^${N}_ktrace_rows=" "$B")" = 1 ] || die "the build record has more than one ${N}_ktrace_rows line"
grep -qx 'trial=SAME' "$B" || die "the build record's unchanged-image trial did not give trial=SAME: the scratch image is not trusted (plan section 2.2)"
[ "$(grep -c '^trial=' "$B")" = 1 ] || die "the build record has more than one trial= line"
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
[ "$(cat locks/accel)" = tcg ] || die "locks/accel is not tcg"
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "$N: free disk under ~/s02-scratch/q4a: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/s02-scratch/q4a"
[ "$mem_kb" -ge $((3 * 1024 * 1024)) ] || die "less than 3 GiB of memory available (QEMU takes 1 GiB)"
for role in "${N}_ifs" "${N}_vmdk" "${N}_disk"; do
  set -- $(recline "$role")
  [ $# = 3 ] || die "the build record has no single file line for $role"
  [ -f "$S/$1" ] && [ "$(sha256sum "$S/$1" | cut -d' ' -f1)" = "$2" ] || die "$(tilde "$S/$1") is not the file the build record names"
done

# ---- the run folder and the image copies
mkdir -p -- "$S/runs"
RUN=$S/runs/$N-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -- "$RUN" || die "$(tilde "$RUN") exists already"
mkdir -p -- "$RUN/image/output" "$RUN/tmp"
{
  echo "e5-run: S-02 E5 run record"
  echo "run=${RUN##*/}"
  echo "image=$N"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$(git rev-parse HEAD)"
  echo "e5_run_sh_sha256=$(sha256sum docs/evidence/S-02/q4a/e5-run.sh | cut -d' ' -f1)"
  echo "build_record_sha256=$(sha256sum "$B" | cut -d' ' -f1)"
  echo "qemu=$QEMU sha256=$lock_sha version=$("$QEMU" --version < /dev/null | head -1)"
  echo "accel=tcg"
  echo "host_os=$(uname -srm)"
} > "$RUN/run.txt"
for role in "${N}_ifs" "${N}_vmdk" "${N}_disk"; do
  set -- $(recline "$role")
  cp -- "$S/$1" "$RUN/image/output/${1##*/}"
  got=$(sha256sum "$RUN/image/output/${1##*/}" | cut -d' ' -f1)
  [ "$got" = "$2" ] || die "the copy of $1 has another hash"
  echo "file $role ${RUN#"$S"/}/image/output/${1##*/} sha256=$got bytes=$(stat -c %s "$RUN/image/output/${1##*/}")" >> "$RUN/run.txt"
done

# ---- the QEMU command line: host/qemu-run.sh's (lines 255-263, headless), the image paths this run's
qemu_cmd=("$QEMU" -smp 2 -m 1G -accel tcg -cpu max
  -drive "file=$RUN/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on"
  -kernel "$RUN/image/output/ifs.bin"
  -nic none
  -no-reboot
  -pidfile "$RUN/qemu.pid"
  -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0
  -display none -serial "file:$RUN/serial.log" -monitor "unix:$RUN/mon.sock,server,nowait")
line=$( { printf 'qemu: timeout --kill-after=10 %q' "$TMO"; printf ' %q' "${qemu_cmd[@]}"; echo; } )
tilde "$line" > "$RUN/qemu-line.txt"
sed -n 3p "$REF" > "$RUN/ref-qemu.txt"
[ -s "$RUN/ref-qemu.txt" ] && [ -s "$RUN/qemu-line.txt" ] || die "a command line to compare is empty"
say "$N: the matrix run's QEMU line ($REF line 3) against this run's, word diff (R223):"
( cd "$RUN" && env -i PATH=/usr/bin:/bin /usr/bin/git --no-pager diff --no-index --word-diff=plain --no-color \
    ref-qemu.txt qemu-line.txt < /dev/null ) > "$RUN/qemu-word-diff.txt" 2>&1
cat "$RUN/qemu-word-diff.txt"
echo "qemu_line=$(cat "$RUN/qemu-line.txt")" >> "$RUN/run.txt"

# ---- the run
say "$N: running QEMU (timeout $TMO s); run folder $(tilde "$RUN")"
TMPDIR=$RUN/tmp timeout --kill-after=10 "$TMO" "${qemu_cmd[@]}" < /dev/null > "$RUN/qemu.stdout" 2>&1 &
tpid=$!
alive() { kill -0 "$tpid" 2> /dev/null; }
while alive && ! grep -q "^$END_MARKER" "$RUN/serial.log" 2> /dev/null; do sleep 1; done
for _ in $(seq 60); do alive || break; sleep 1; done
if ! alive; then
  stop_how=guest
else
  python3 -I -c '
import socket, sys
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(5); s.connect(sys.argv[1]); s.sendall(b"quit\n"); s.close()
' "$RUN/mon.sock" < /dev/null 2> /dev/null && stop_how=monitor-quit || stop_how=monitor-quit-failed
  for _ in $(seq 15); do alive || break; sleep 1; done
  if alive; then
    qp=$(cat "$RUN/qemu.pid" 2> /dev/null || true)
    [[ "$qp" =~ ^[0-9]+$ ]] && kill "$qp" 2> /dev/null || true
    stop_how="$stop_how; killed-by-pidfile"
  fi
fi
wait "$tpid"
qrc=$?
{
  echo "end_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "qemu_rc=$qrc"
  echo "stop_how=$stop_how"
  if [ -s "$RUN/serial.log" ]; then
    echo "serial_sha256=$(sha256sum "$RUN/serial.log" | cut -d' ' -f1)"
    echo "serial_bytes=$(stat -c %s "$RUN/serial.log")"
    echo "done_lines=$(grep -c "^$END_MARKER" "$RUN/serial.log")"
  else
    echo "serial_sha256=none"
  fi
} >> "$RUN/run.txt"
say "$N: $(grep -E '^(qemu_rc|stop_how|serial_sha256|serial_bytes|done_lines)=' "$RUN/run.txt" | tr '\n' ' ')"
say "$N: run folder $(tilde "$RUN")"
runs=""
for r in "$S"/runs/e5u-* "$S"/runs/e5t-*; do
  [ -d "$r" ] && runs="$runs --run $(tilde "$r")"
done
say "$N: the readout of the run folders so far (the builder, in the sandbox, after the block): python3 -I -B docs/evidence/S-02/scratch/e5_gate.py --rev <commit> --work build/s02/e5/<new folder>$runs"
[ "$(grep -c "^$END_MARKER" "$RUN/serial.log" 2> /dev/null)" = 1 ] || exit 1
exit 0

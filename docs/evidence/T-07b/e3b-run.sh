#!/bin/bash
# e3b-run.sh: throwaway, not product code (T-07b stop 1b; plan Q-P6 with R332, R340, R342). The `uses` file of
# docs/evidence/T-07b/block-e3b.sh: `bash docs/evidence/T-07b/e3b-run.sh e3` boots E3's image, which enforces the policy
# (~/t07b-scratch/e3b/image-e3, made by docs/evidence/T-07b/build-e3b.sh) once, with the matrix's QEMU command line
# (host/qemu-run.sh's headless form, as the committed T-04d run records it in its commands.txt line 3:
# matrix-reference-20261119T175128Z), changing only the image's, pidfile's, serial log's and monitor socket's paths to
# this run's folder; before QEMU starts it prints the word diff of the two command lines (R223). It is block A's
# docs/evidence/T-07b/e3a-run.sh with block B's image, build record and folders, and a check that the build record
# names R340's P1 and R342's two statements; like it, T-07's docs/evidence/T-07/t07-run.sh lines 20-153 without its
# kernel trace step (no row of block B is traced), so it needs no SDP program and no QNX_HOST.
# Run folder ~/t07b-scratch/e3b/runs/e3-<UTC> (refused if it exists): image/ (copies of the three image files, checked
# against the build record), serial.log, qemu.stdout, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt, run.txt.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under `timeout`; QEMU stopped by the
# guest's power-off after DONE, then the monitor's quit, then a kill of the pid in its own pidfile, never pkill; no
# sleep option, no -icount; no GIT_* variable; no other QEMU running; free disk and memory checked; the home folder
# written as ~ (as data).
set -uo pipefail
S=$HOME/t07b-scratch/e3b
B=$S/records/build-e3b.txt
QEMU=/usr/bin/qemu-system-x86_64
REF=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt
CTL=reference
TMO=1200   # the matrix runs' own QEMU timeout (line 3 of both)
END_MARKER='=== CRASHLAB DONE'
die() { echo "e3b-run: STOPPED: $*"; exit 1; }
say() { echo "e3b-run: $*"; }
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
[ $# = 1 ] && [ "$1" = e3 ] || die "usage: bash docs/evidence/T-07b/e3b-run.sh e3"
N=$1
[ -f docs/evidence/T-07b/e3b-run.sh ] && [ -f "$REF" ] || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
[ -s "$B" ] || die "no build record ~/t07b-scratch/e3b/records/build-e3b.txt (run build-e3b.sh first)"
grep -qx 'build_e3b=OK' "$B" || die "the build record does not end with build_e3b=OK"
[ "$(tail -n 1 "$B")" = build_e3b=OK ] || die "build_e3b=OK is not the build record's last line"
[ "$(grep -c -x "${N}_secpol=secure" "$B")" = 1 ] && [ "$(grep -c "^${N}_secpol=" "$B")" = 1 ] \
  || die "the build record does not name $N's policy mode (secure) in one line"
grep -qx 'a2_sdp=PASS' "$B" || die "the build record has no a2_sdp=PASS line"
p1="^e3_part=R340's P1 and R342's two statements: docs/evidence/T-07b/e3/e3-type-b.txt lines 8-45 = "
p1="${p1}docs/evidence/T-07b/read-stop.md lines 159-196, lines 46-47 = R342's; statements: [0-9]* lines\$"
[ "$(grep -c -e "$p1" "$B")" = 1 ] && [ "$(grep -c '^e3_part_checks=' "$B")" = 1 ] && [ "$(grep -c '^e3_part' "$B")" = 2 ] \
  || die "the build record does not name R340's P1 and R342's two statements (one e3_part= line, one e3_part_checks=)"
[ "$(grep -c -x "${N}_controller=$CTL" "$B")" = 1 ] && [ "$(grep -c "^${N}_controller=" "$B")" = 1 ] \
  || die "the build record does not name $N's controller $CTL in one line"
grep -qx 'trial=SAME' "$B" || die "the build record's unchanged-image trial did not give trial=SAME: the scratch images are not trusted"
[ "$(grep -c '^trial=' "$B")" = 1 ] || die "the build record has more than one trial= line"
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
[ "$(cat locks/accel)" = tcg ] || die "locks/accel is not tcg"
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "$N: free disk under ~/t07b-scratch/e3b: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/t07b-scratch/e3b"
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
  echo "e3b-run: T-07b stop 1b run record (block B, E3)"
  echo "run=${RUN##*/}"
  echo "image=$N"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$(git rev-parse HEAD)"
  echo "e3b_run_sh_sha256=$(sha256sum docs/evidence/T-07b/e3b-run.sh | cut -d' ' -f1)"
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
say "$N: the $CTL matrix run's QEMU line ($REF line 3) against this run's, word diff (R223):"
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
say "$N: the readout (the builder, in the sandbox, after the block): python3 -I -B docs/evidence/T-07b/e3/readout.py --rev <commit> --run $(tilde "$RUN")"
[ "$(grep -c "^$END_MARKER" "$RUN/serial.log" 2> /dev/null)" = 1 ] || exit 1
exit 0

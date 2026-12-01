#!/bin/bash
# e5-run-q4c.sh: throwaway, not product code (S-02 E5, R186; D4.9 (a) as ruled by R255: "2 one-CPU normal and 2
# shift-2 recordings (for D4.5's data)"; plan.md section 2.2). The `uses` file of docs/evidence/S-02/q4c/block-q4c.sh:
# `bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o|e5r` boots the scratch image ~/s02-scratch/q4c/image-e5c (made by
# docs/evidence/S-02/q4c/build-q4c.sh: the lab's matrix image with stage/ktrace-rows `none`, as stop Q4a's e5u) once:
#   e5o (one-CPU normal): the matrix's QEMU command line (host/qemu-run.sh's headless form, as the committed run
#       docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt line 3 records it) with `-smp 1` in
#       place of `-smp 2`, the image's, pidfile's, serial log's and monitor socket's paths this run's folder's;
#   e5r (shift-2 recording): S-01's committed shift-2 recording line (docs/evidence/S-01/part1c/Rn2b/command.txt, its
#       one line) word for word, its two folders `~/s01-scratch/image/` and `~/s01-scratch/runs/Rn2b/` replaced by this
#       run's image/output/ and run folder (plan.md section 2.2: "copy S-01's shift-2 line byte for byte"). Its serial
#       file keeps S-01's name serial.raw.log; serial.log is made a second name of it (ln, one inode) after QEMU ends.
#       The recording replay.bin stays in the run folder; its SHA-256 and size go into run.txt. No replay is run.
# Both under `timeout --kill-after=10 1200` (the matrix run's own). Before QEMU starts it prints the word diff of this
# run's command line against its reference (R223): e5o's qemu-line.txt in the reference's form (the timeout words
# first); e5r's in S-01's command.txt form (`qemu: ` and the QEMU words, the timeout written to run.txt instead).
# It is docs/evidence/S-02/q4a/e5-run.sh (e44425a3, R314) with e5o|e5r for e5u|e5t, the q4c build record and folders,
# both modes booting the one e5c image, the two command lines above, and the readout's command line printed after
# each boot.
# Run folder ~/s02-scratch/q4c/runs/<x>-<UTC> (refused if it exists): image/ (copies of the three image files, checked
# against the build record), serial.log (e5r: serial.raw.log and serial.log, one file), qemu.stdout, qemu-line.txt,
# ref-qemu.txt, qemu-word-diff.txt, run.txt; e5r also replay.bin.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under `timeout`; stopped by the guest's
# power-off after DONE, then the monitor's quit, then a kill of the pid in its own pidfile, never pkill; no sleep
# option; -icount only in e5r, S-01's value with this run's rrfile (the block declares it, R216); no GIT_* variable
# (names checked with compgen -e, no value printed); no other QEMU running; free disk and memory checked; the home
# folder written as ~ (as data).
set -uo pipefail
S=$HOME/s02-scratch/q4c
B=$S/records/build-q4c.txt
QEMU=/usr/bin/qemu-system-x86_64
REF_O=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt   # e5o's reference: line 3
REF_R=docs/evidence/S-01/part1c/Rn2b/command.txt   # e5r's reference: its one line (S-01's shift-2 recording)
TMO=1200   # the matrix run's own QEMU timeout (REF_O line 3), for both modes
END_MARKER='=== CRASHLAB DONE'
die() { echo "e5-run-q4c: STOPPED: $*"; exit 1; }
say() { echo "e5-run-q4c: $*"; }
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
[ $# = 1 ] && { [ "$1" = e5o ] || [ "$1" = e5r ]; } || die "usage: bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o|e5r"
N=$1
[ -f docs/evidence/S-02/q4c/e5-run-q4c.sh ] && [ -f "$REF_O" ] && [ -f "$REF_R" ] || die "run me from the repository root"
[ "$(wc -l < "$REF_R")" = 1 ] || die "$REF_R is not one line"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
[ -s "$B" ] || die "no build record ~/s02-scratch/q4c/records/build-q4c.txt (run build-q4c.sh first)"
grep -qx 'build_q4c=OK' "$B" || die "the build record does not end with build_q4c=OK"
[ "$(tail -n 1 "$B")" = build_q4c=OK ] || die "build_q4c=OK is not the build record's last line"
[ "$(grep -c -x 'e5c_ktrace_rows=none' "$B")" = 1 ] || die "the build record does not name e5c's ktrace rows as none"
[ "$(grep -c '^e5c_ktrace_rows=' "$B")" = 1 ] || die "the build record has more than one e5c_ktrace_rows line"
grep -qx 'trial=SAME' "$B" || die "the build record's unchanged-image trial did not give trial=SAME: the scratch image is not trusted (plan section 2.2)"
[ "$(grep -c '^trial=' "$B")" = 1 ] || die "the build record has more than one trial= line"
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
[ "$(cat locks/accel)" = tcg ] || die "locks/accel is not tcg"
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "$N: free disk under ~/s02-scratch/q4c: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/s02-scratch/q4c"
[ "$mem_kb" -ge $((3 * 1024 * 1024)) ] || die "less than 3 GiB of memory available (QEMU takes 1 GiB)"
for role in e5c_ifs e5c_vmdk e5c_disk; do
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
  echo "e5-run-q4c: S-02 E5 run record (stop Q4c)"
  echo "run=${RUN##*/}"
  echo "image=$N"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$(git rev-parse HEAD)"
  echo "e5_run_q4c_sh_sha256=$(sha256sum docs/evidence/S-02/q4c/e5-run-q4c.sh | cut -d' ' -f1)"
  echo "build_record_sha256=$(sha256sum "$B" | cut -d' ' -f1)"
  echo "qemu=$QEMU sha256=$lock_sha version=$("$QEMU" --version < /dev/null | head -1)"
  echo "accel=tcg"
  echo "host_os=$(uname -srm)"
} > "$RUN/run.txt"
for role in e5c_ifs e5c_vmdk e5c_disk; do
  set -- $(recline "$role")
  cp -- "$S/$1" "$RUN/image/output/${1##*/}"
  got=$(sha256sum "$RUN/image/output/${1##*/}" | cut -d' ' -f1)
  [ "$got" = "$2" ] || die "the copy of $1 has another hash"
  echo "file $role ${RUN#"$S"/}/image/output/${1##*/} sha256=$got bytes=$(stat -c %s "$RUN/image/output/${1##*/}")" >> "$RUN/run.txt"
done

# ---- the QEMU command line: e5o host/qemu-run.sh's (lines 255-263, headless) with -smp 1; e5r S-01's Rn2b line
if [ "$N" = e5o ]; then
  qemu_cmd=("$QEMU" -smp 1 -m 1G -accel tcg -cpu max
    -drive "file=$RUN/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on"
    -kernel "$RUN/image/output/ifs.bin"
    -nic none
    -no-reboot
    -pidfile "$RUN/qemu.pid"
    -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0
    -display none -serial "file:$RUN/serial.log" -monitor "unix:$RUN/mon.sock,server,nowait")
  SER=$RUN/serial.log
  line=$( { printf 'qemu: timeout --kill-after=10 %q' "$TMO"; printf ' %q' "${qemu_cmd[@]}"; echo; } )
  REF=$REF_O
  sed -n 3p "$REF" > "$RUN/ref-qemu.txt"
else
  qemu_cmd=("$QEMU" -smp 1 -m 1G -accel tcg -cpu max
    -icount "shift=2,rr=record,rrfile=$RUN/replay.bin"
    -drive "file=$RUN/image/output/disk-qemu.vmdk,format=vmdk,if=none,snapshot=on,id=img-direct"
    -drive driver=blkreplay,if=none,image=img-direct,id=img-blkreplay
    -device ide-hd,drive=img-blkreplay
    -kernel "$RUN/image/output/ifs.bin"
    -nic none
    -no-reboot
    -pidfile "$RUN/qemu.pid"
    -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0
    -display none -serial "file:$RUN/serial.raw.log" -monitor "unix:$RUN/mon.sock,server,nowait")
  SER=$RUN/serial.raw.log
  line=$( { printf 'qemu:'; printf ' %q' "${qemu_cmd[@]}"; echo; } )
  REF=$REF_R
  sed -n 1p "$REF" > "$RUN/ref-qemu.txt"
  echo "timeout=--kill-after=10 $TMO" >> "$RUN/run.txt"
fi
tilde "$line" > "$RUN/qemu-line.txt"
[ -s "$RUN/ref-qemu.txt" ] && [ -s "$RUN/qemu-line.txt" ] || die "a command line to compare is empty"
say "$N: the reference QEMU line ($REF) against this run's, word diff (R223):"
( cd "$RUN" && env -i PATH=/usr/bin:/bin /usr/bin/git --no-pager diff --no-index --word-diff=plain --no-color \
    ref-qemu.txt qemu-line.txt < /dev/null ) > "$RUN/qemu-word-diff.txt" 2>&1
cat "$RUN/qemu-word-diff.txt"
echo "qemu_line=$(cat "$RUN/qemu-line.txt")" >> "$RUN/run.txt"

# ---- the run
say "$N: running QEMU (timeout $TMO s); run folder $(tilde "$RUN")"
TMPDIR=$RUN/tmp timeout --kill-after=10 "$TMO" "${qemu_cmd[@]}" < /dev/null > "$RUN/qemu.stdout" 2>&1 &
tpid=$!
alive() { kill -0 "$tpid" 2> /dev/null; }
while alive && ! grep -q "^$END_MARKER" "$SER" 2> /dev/null; do sleep 1; done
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
# e5r: S-01's serial file name kept in the QEMU line; serial.log is a second name of the same file (one inode)
if [ "$N" = e5r ] && [ -e "$RUN/serial.raw.log" ]; then ( cd "$RUN" && ln -- serial.raw.log serial.log ); fi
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
  if [ "$N" = e5r ]; then
    if [ -s "$RUN/replay.bin" ]; then
      echo "replay_bin_sha256=$(sha256sum "$RUN/replay.bin" | cut -d' ' -f1)"
      echo "replay_bin_bytes=$(stat -c %s "$RUN/replay.bin")"
    else
      echo "replay_bin=none"
    fi
  fi
} >> "$RUN/run.txt"
say "$N: $(grep -E '^(qemu_rc|stop_how|serial_sha256|serial_bytes|done_lines|replay_bin_sha256|replay_bin_bytes|replay_bin)=' "$RUN/run.txt" | tr '\n' ' ')"
say "$N: run folder $(tilde "$RUN")"
runs=""
for r in "$S"/runs/e5o-* "$S"/runs/e5r-*; do
  [ -d "$r" ] && runs="$runs --run $(tilde "$r")"
done
say "$N: the readout of the run folders so far (the builder, in the sandbox, after the block): python3 -I -B docs/evidence/S-02/scratch/e5c_gate.py --rev <commit> --work build/s02/e5c/<new folder>$runs"
[ "$(grep -c "^$END_MARKER" "$RUN/serial.log" 2> /dev/null)" = 1 ] || exit 1
exit 0

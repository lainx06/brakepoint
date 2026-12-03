#!/bin/bash
# t07b-run.sh: throwaway, not product code (T-07b stop 3b; card scope 4; stop-3-design.md section (g) with R346). The
# `uses` file of docs/evidence/T-07b/block-t07b.sh: `bash docs/evidence/T-07b/t07b-run.sh t07bn|t07bt` boots that
# scratch image (~/t07b-scratch/stop3/image-<x>, made by docs/evidence/T-07b/build-t07b.sh) once, with the matrix's
# QEMU command line
# (host/qemu-run.sh's headless form, as the committed T-04d run records it in its commands.txt line 3:
# matrix-reference-20261119T175128Z), changing only the image's, pidfile's, serial log's and monitor socket's paths to
# this run's folder; before QEMU starts it prints the word diff of the two command lines (R223). It is T-07's
# docs/evidence/T-07/t07-run.sh with stop 3b's images, build record and folders, and three more checks of the build
# record (A2's a2_manifest=PASS line, the HAM configuration equal to the committed file's, and the image's staged
# configuration that one: R346's A5); like it, after the boot of the traced image (t07bt): each "=== CRASHLAB KDUMP"
# section of the serial log is cut into <run>/ktrace/<row>.kev (checked against its KTRACE line's size and SHA-256), and
# each .kev is decoded twice with the SDP's host traceprinter (`traceprinter -f <kev> -o <txt>`, as `make
# ktrace-decode` does), both passes required equal; that step needs QNX_HOST (the owner's shell with the SDP loaded,
# R237 Q3) and is recorded in <run>/ktrace/decode.txt.
# Run folder ~/t07b-scratch/stop3/runs/<x>-<UTC> (refused if it exists): image/ (copies of the three image files,
# checked against the build record), serial.log, qemu.stdout, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt, run.txt,
# ktrace/ (traced images).
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU and traceprinter under `timeout`; QEMU
# stopped by the guest's power-off after DONE, then the monitor's quit, then a kill of the pid in its own pidfile, never
# pkill; no sleep option, no -icount; no GIT_* variable; no other QEMU running; free disk and memory checked; the home
# folder written as ~ (as data).
set -uo pipefail
S=$HOME/t07b-scratch/stop3
B=$S/records/build-t07b.txt
QEMU=/usr/bin/qemu-system-x86_64
REF=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt
CTL=reference
TMO=1200   # the matrix runs' own QEMU timeout (line 3 of both)
END_MARKER='=== CRASHLAB DONE'
die() { echo "t07b-run: STOPPED: $*"; exit 1; }
say() { echo "t07b-run: $*"; }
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
[ $# = 1 ] && case $1 in t07bn|t07bt) true ;; *) false ;; esac \
  || die "usage: bash docs/evidence/T-07b/t07b-run.sh t07bn|t07bt"
N=$1
[ -f docs/evidence/T-07b/t07b-run.sh ] && [ -f "$REF" ] || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
[ -n "${QNX_HOST:-}" ] && [ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "QNX_HOST is not set or has no traceprinter: load the SDP first (R237 Q3)"
TP=$QNX_HOST/usr/bin/traceprinter
[ -s "$B" ] || die "no build record ~/t07b-scratch/stop3/records/build-t07b.txt (run build-t07b.sh first)"
grep -qx 'build_t07b=OK' "$B" || die "the build record does not end with build_t07b=OK"
[ "$(tail -n 1 "$B")" = build_t07b=OK ] || die "build_t07b=OK is not the build record's last line"
[ "$(grep -c -x "${N}_ktrace_rows=none" "$B")" = 1 ] && [ "$(grep -c "^${N}_ktrace_rows=" "$B")" = 1 ] \
  || die "the build record does not name $N's lab_test ktrace rows (none) in one line"
[ "$(grep -c -x "${N}_controller=$CTL" "$B")" = 1 ] && [ "$(grep -c "^${N}_controller=" "$B")" = 1 ] \
  || die "the build record does not name $N's controller $CTL in one line"
grep -qx 'trial=SAME' "$B" || die "the build record's unchanged-image trial did not give trial=SAME: the scratch images are not trusted"
[ "$(grep -c '^trial=' "$B")" = 1 ] || die "the build record has more than one trial= line"
[ "$(grep -c -x 'a2_manifest=PASS' "$B")" = 1 ] && [ "$(grep -c '^a2_manifest=' "$B")" = 1 ] \
  || die "the build record has not one a2_manifest=PASS line (A2)"
cm=$(sed -n 's/^conf_manifest_sha256=\([0-9a-f]\{64\}\)$/\1/p' "$B")
[ "$(grep -c '^conf_' "$B")" = 2 ] && [ "$(printf '%s\n' "$cm" | grep -c -x '[0-9a-f]\{64\}')" = 1 ] \
  && [ "$(grep -c -x "conf_committed_sha256=$cm (target/image/ham.conf, the blob at the commit) conf_staged_sha256=$cm conf_equal=yes" "$B")" = 1 ] \
  || die "the build record does not show the HAM configuration equal to the committed file (R346's A5)"
[ "$(grep -c -x "${N}_conf_sha256=$cm" "$B")" = 1 ] && [ "$(grep -c "^${N}_conf_sha256=" "$B")" = 1 ] \
  || die "the build record does not show $N's staged HAM configuration as the committed one in one line"
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
[ "$(cat locks/accel)" = tcg ] || die "locks/accel is not tcg"
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "$N: free disk under ~/t07b-scratch/stop3: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/t07b-scratch/stop3"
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
  echo "t07b-run: T-07b stop 3b run record"
  echo "run=${RUN##*/}"
  echo "image=$N"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$(git rev-parse HEAD)"
  echo "t07b_run_sh_sha256=$(sha256sum docs/evidence/T-07b/t07b-run.sh | cut -d' ' -f1)"
  echo "traceprinter=$(tilde "$TP") sha256=$(sha256sum "$TP" | cut -d' ' -f1)"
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
# ---- the kernel traces: cut each KDUMP section into ktrace/<row>.kev, check it against its KTRACE line, decode twice
if [ "$N" = t07bt ]; then
  mkdir -- "$RUN/ktrace"
  python3 -I -c 'import hashlib, os, re, sys
log, out = sys.argv[1], sys.argv[2]
text = open(log, "rb").read().decode("latin-1").replace("\r", "")
want = {m.group(1): (int(m.group(3)), m.group(4)) for m in re.finditer(
    r"(?m)^KTRACE row=(\S+) state=(\S+) tracelogger_exit=\S+ kev_bytes=(-?\d+) kev_sha256=(\S+) ", text)}
ok = True
for m in re.finditer(r"(?ms)^=== CRASHLAB KDUMP BEGIN (\S+) (\d+)\n(.*?)^=== CRASHLAB KDUMP END (\S+)\n", text):
    row, n, body, end = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    data = bytes.fromhex("".join(body.split()))
    h = hashlib.sha256(data).hexdigest()
    good = end == row and re.fullmatch(r"[A-Za-z0-9-]{1,24}", row) and len(data) == n and want.get(row) == (n, h)
    ok = ok and bool(good)
    if re.fullmatch(r"[A-Za-z0-9-]{1,24}", row):
        with open(os.path.join(out, row + ".kev"), "wb") as f:
            f.write(data)
    print("kev row=%s bytes=%d sha256=%s ktrace_line=%s match=%s" % (row, len(data), h, want.get(row), "yes" if good else "no"))
print("extract=%s" % ("OK" if ok else "PROBLEM"))
' "$RUN/serial.log" "$RUN/ktrace" > "$RUN/ktrace/extract.txt" 2>&1 < /dev/null
  {
    echo "traceprinter=$(tilde "$TP") sha256=$(sha256sum "$TP" | cut -d' ' -f1)"
    for kev in "$RUN"/ktrace/*.kev; do
      [ -f "$kev" ] || continue
      r=${kev##*/}
      r=${r%.kev}
      for pass in 1 2; do
        timeout 300 "$TP" -f "$kev" -o "$RUN/ktrace/$r.pass$pass.txt" < /dev/null > "$RUN/ktrace/$r.pass$pass.console" 2>&1
        echo "decode row=$r pass=$pass rc=$? bytes=$(stat -c %s "$RUN/ktrace/$r.pass$pass.txt" 2> /dev/null || echo 0)"
      done
      if [ -s "$RUN/ktrace/$r.pass1.txt" ] && cmp -s "$RUN/ktrace/$r.pass1.txt" "$RUN/ktrace/$r.pass2.txt"; then
        cp -- "$RUN/ktrace/$r.pass1.txt" "$RUN/ktrace/$r.txt"
        echo "decode row=$r same=yes sha256=$(sha256sum "$RUN/ktrace/$r.txt" | cut -d' ' -f1)"
      else
        echo "decode row=$r same=no"
      fi
    done
  } > "$RUN/ktrace/decode.txt" 2>&1
  say "$N: $(tail -n 1 "$RUN/ktrace/extract.txt"); decoded: $(grep -c 'same=yes' "$RUN/ktrace/decode.txt") same=yes, $(grep -c 'same=no' "$RUN/ktrace/decode.txt") same=no"
fi
say "$N: the readout (the builder, in the sandbox, after the block): python3 -I -B docs/evidence/T-07b/stop3/readout.py --rev <commit> --run $(tilde "$RUN") --run <the other boot's run folder>"
[ "$(grep -c "^$END_MARKER" "$RUN/serial.log" 2> /dev/null)" = 1 ] || exit 1
exit 0

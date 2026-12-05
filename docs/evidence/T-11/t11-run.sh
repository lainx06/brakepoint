#!/bin/bash
# t11-run.sh: throwaway, not product code (T-11 step 4; docs/evidence/T-11/plan.md Q-P7, with R370). The `uses` file of
# docs/evidence/T-11/block-t11-2d.sh and docs/evidence/T-11/block-t11-6a.sh. `bash docs/evidence/T-11/t11-run.sh X`
# boots one scratch image made by docs/evidence/T-11/build-t11.sh once: X is t11-2d (~/t11-scratch/step4/image-t11-2d,
# the lab image with T-11's autorun and fixtures) or m-<name> for Requirement 6.A's five matrix images (the lab's own
# `make matrix` build of one controller, ~/t11-scratch/step4/clone-m-<name>/build/image; R370). Each boot uses the
# matrix's QEMU command line (host/qemu-run.sh's headless form, as a committed run records it in its commands.txt
# line 3: for t11-2d the T-04d run matrix-reference-20261119T175128Z, for m-<name> that controller's committed T-04b
# run, the one build-t11.sh names), changing only the image's, pidfile's, serial log's and monitor socket's paths to
# this run's folder, and for t11-2d the QEMU timeout to the plan's 3600 s (m-<name>: 1200 s, the matrix's own); before
# QEMU starts it prints the word diff of the two command lines (R223). It is T-07b's docs/evidence/T-07b/t07b-run.sh
# with T-11's images, build record and folders. Of its build-record checks it keeps build_t11=OK last and one
# trial=SAME line, and adds that the record is of HEAD's commit; for t11-2d, that the image's staged autorun is
# docs/evidence/T-11/t11_autorun.sh at HEAD, in one line (the 2D image runs no lab_test, starts no HAM and is not
# traced); for m-<name>, that the record names the image's controller, its source as its committed run's blob and
# locks/ktrace-matrix's rows, each in one line. After an m-<name> boot it cuts each KDUMP section into ktrace/<row>.kev
# and decodes it twice with the SDP's traceprinter, as t07b-run.sh does (the SDP must be loaded; t11-2d needs none).
# Run folder ~/t11-scratch/runs/<X>-<UTC> (R370; refused if it exists): image/ (copies of the three image files,
# checked against the build record), serial.log, qemu.stdout, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt, run.txt,
# and for m-<name> ktrace/.
# Rules kept (CLAUDE.md): no stdin read (every child gets </dev/null); QEMU under `timeout`; QEMU stopped by the guest's
# power-off after DONE, then the monitor's quit, then a kill of the pid in its own pidfile, never pkill; no sleep
# option, no -icount; no GIT_* variable; no other QEMU running; free disk and memory checked; the home folder written
# as ~ (as data).
set -uo pipefail
S=$HOME/t11-scratch/step4
B=$S/records/build-t11.txt
QEMU=/usr/bin/qemu-system-x86_64
RUNS=$HOME/t11-scratch/runs
REF=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt
AUTORUN=docs/evidence/T-11/t11_autorun.sh
END_MARKER='=== CRASHLAB DONE'
die() { echo "t11-run: STOPPED: $*"; exit 1; }
say() { echo "t11-run: $*"; }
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
[ $# = 1 ] && case $1 in t11-2d|m-reference|m-logblock|m-contract-only-1|m-ai-patch-1|m-ai-patch-2) true ;;
  *) false ;; esac \
  || die "usage: bash docs/evidence/T-11/t11-run.sh t11-2d|m-reference|m-logblock|m-contract-only-1|m-ai-patch-1|m-ai-patch-2"
N=$1
if [ "$N" = t11-2d ]; then
  TMO=3600   # the plan's QEMU timeout for the 2D block's one boot (Q-P7)
else
  CTL=${N#m-}
  TMO=1200   # the matrix runs' own QEMU timeout (line 3 of each committed run's commands.txt)
  case $CTL in   # the controller's committed T-04b run (build-t11.sh's committed_run; the later one where two exist)
    reference) REF=docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z/commands.txt ;;
    logblock) REF=docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z/commands.txt ;;
    contract-only-1) REF=docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z/commands.txt ;;
    ai-patch-1) REF=docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z/commands.txt ;;
    ai-patch-2) REF=docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z/commands.txt ;;
  esac
fi
[ -f docs/evidence/T-11/t11-run.sh ] && [ -f "$REF" ] && [ -f "$AUTORUN" ] || die "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then die "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || die "a QEMU is already running (pgrep -x qemu-system-x86); stop it first"
if [ "$N" != t11-2d ]; then
  [ -n "${QNX_HOST:-}" ] && [ -x "$QNX_HOST/usr/bin/traceprinter" ] || die "QNX_HOST is not set or has no traceprinter: load the SDP first (R237 Q3)"
  TP=$QNX_HOST/usr/bin/traceprinter
fi
[ -s "$B" ] || die "no build record ~/t11-scratch/step4/records/build-t11.txt (run build-t11.sh first)"
grep -qx 'build_t11=OK' "$B" || die "the build record does not end with build_t11=OK"
[ "$(tail -n 1 "$B")" = build_t11=OK ] || die "build_t11=OK is not the build record's last line"
grep -qx 'trial=SAME' "$B" || die "the build record's unchanged-image trial did not give trial=SAME: the scratch images are not trusted"
[ "$(grep -c '^trial=' "$B")" = 1 ] || die "the build record has more than one trial= line"
[ "$(grep -c -x "commit=$(git rev-parse HEAD)" "$B")" = 1 ] || die "the build record is not of HEAD's commit"
if [ "$N" = t11-2d ]; then
  ha=$(git show "HEAD:$AUTORUN" | sha256sum | cut -d' ' -f1)
  [ "$(grep -c -x "${N}_staged_autorun_sha256=$ha" "$B")" = 1 ] && [ "$(grep -c "^${N}_staged_autorun_sha256=" "$B")" = 1 ] \
    || die "the build record does not show $N's staged autorun as $AUTORUN at HEAD in one line"
else
  kr=$(git show HEAD:locks/ktrace-matrix)
  [ "$(grep -c -x "${N}_ktrace_rows=$kr" "$B")" = 1 ] && [ "$(grep -c "^${N}_ktrace_rows=" "$B")" = 1 ] \
    || die "the build record does not name $N's ktrace rows (locks/ktrace-matrix's) in one line"
  [ "$(grep -c -x "${N}_controller=$CTL" "$B")" = 1 ] && [ "$(grep -c "^${N}_controller=" "$B")" = 1 ] \
    || die "the build record does not name $N's controller $CTL in one line"
  [ "$(grep -c -E "^${N}_src_blob=[0-9a-f]{40} .* equal=yes\$" "$B")" = 1 ] && [ "$(grep -c "^${N}_src_blob=" "$B")" = 1 ] \
    || die "the build record does not show $N's controller source as its committed run's blob in one line"
fi
lock_sha=$(sed -n 's/^qemu-system-x86_64 sha256=\([0-9a-f]\{64\}\) .*/\1/p' locks/host-tools.lock)
[ -n "$lock_sha" ] && [ "$(sha256sum "$QEMU" | cut -d' ' -f1)" = "$lock_sha" ] || die "$QEMU differs from locks/host-tools.lock"
[ "$(cat locks/accel)" = tcg ] || die "locks/accel is not tcg"
avail_kb=$(df -Pk "$S" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
say "$N: free disk under ~/t11-scratch/step4: $((avail_kb / 1024 / 1024)) GiB; memory available: $((mem_kb / 1024 / 1024)) GiB"
[ "$avail_kb" -ge $((5 * 1024 * 1024)) ] || die "less than 5 GiB free under ~/t11-scratch/step4"
[ "$mem_kb" -ge $((3 * 1024 * 1024)) ] || die "less than 3 GiB of memory available (QEMU takes 1 GiB)"
for role in "${N}_ifs" "${N}_vmdk" "${N}_disk"; do
  set -- $(recline "$role")
  [ $# = 3 ] || die "the build record has no single file line for $role"
  [ -f "$S/$1" ] && [ "$(sha256sum "$S/$1" | cut -d' ' -f1)" = "$2" ] || die "$(tilde "$S/$1") is not the file the build record names"
done

# ---- the run folder and the image copies
mkdir -p -- "$RUNS"
RUN=$RUNS/$N-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -- "$RUN" || die "$(tilde "$RUN") exists already"
mkdir -p -- "$RUN/image/output" "$RUN/tmp"
{
  echo "t11-run: T-11 step 4 block run record"
  echo "run=${RUN##*/}"
  echo "image=$N"
  echo "start_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_head=$(git rev-parse HEAD)"
  echo "t11_run_sh_sha256=$(sha256sum docs/evidence/T-11/t11-run.sh | cut -d' ' -f1)"
  [ "$N" = t11-2d ] || echo "traceprinter=$(tilde "$TP") sha256=$(sha256sum "$TP" | cut -d' ' -f1)"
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
  echo "file $role $(tilde "$RUN")/image/output/${1##*/} sha256=$got bytes=$(stat -c %s "$RUN/image/output/${1##*/}")" >> "$RUN/run.txt"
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
say "$N: the reference matrix run's QEMU line ($REF line 3) against this run's, word diff (R223):"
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
if [ "$N" != t11-2d ]; then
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
say "$N: the readout comes after the block, in the builder's sandbox, from this run folder's serial.log and run.txt"
[ "$(grep -c "^$END_MARKER" "$RUN/serial.log" 2> /dev/null)" = 1 ] || exit 1
exit 0

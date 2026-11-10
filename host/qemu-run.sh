#!/usr/bin/env bash
# host/qemu-run.sh: boot the T-01 QNX image in QEMU with no network device and collect the run's evidence.
#
# Usage (from make; see the Makefile):
#   host/qemu-run.sh --mode headless|interactive --accel kvm|tcg --suite NAME --timeout SECONDS
#
# Inputs:  build/image/output/ifs.bin, build/image/output/disk-qemu.vmdk, build/deploy-manifest.txt
# Outputs: build/run/<run-id>/ (scratch) and docs/evidence/T-01/runs/<run-id>/ (evidence, committed later)
#
# Rules this script enforces (rulings R1, R2):
#   - QEMU always runs with -nic none. No network command is run.
#   - The accelerator must equal the card's lock file docs/evidence/T-01/accel (kvm). No fallback to TCG.
#   - QEMU always runs under `timeout`. It is stopped by guest shutdown, then the monitor's `quit`, then
#     `kill <pid>` from QEMU's own pidfile. Never pkill -f.
#   - The disk image is opened with snapshot=on: a run never changes it, so its manifest hash stays valid.
#   - Nothing reads ~/.qnx. $HOME is replaced by ~ in every recorded file.
#
# Exit codes: 0 = COMPLETE (end marker seen and the guest shut QEMU down by itself)
#             2 = INCONCLUSIVE (timeout, no end marker, empty log, or QEMU had to be quit or killed)
#             1 = refused to start (bad arguments or a failed precondition)
# COMPLETE says only that the run finished cleanly. Test verdicts are read from serial.log afterwards.

set -euo pipefail
cd "$(dirname "$0")/.."

CARD_EVIDENCE=docs/evidence/T-01
ACCEL_LOCK=$CARD_EVIDENCE/accel
IMAGE_OUT=build/image/output
MANIFEST=build/deploy-manifest.txt
ACTIVE=build/run/active.pid
END_MARKER='=== CRASHLAB DONE'

die() { echo "qemu-run: $*" >&2; exit 1; }
scrub() { sed -e "s#${HOME}#~#g"; }

mode='' accel='' suite='' timeout_s=''
while [ $# -gt 0 ]; do
  [ $# -ge 2 ] || die "missing value for $1"
  case "$1" in
    --mode)    mode=$2 ;;
    --accel)   accel=$2 ;;
    --suite)   suite=$2 ;;
    --timeout) timeout_s=$2 ;;
    *)         die "unknown argument: $1" ;;
  esac
  shift 2
done

case "$mode" in headless|interactive) ;; *) die "--mode must be headless or interactive" ;; esac
case "$accel" in kvm|tcg) ;; *) die "--accel must be kvm or tcg" ;; esac
[[ "$suite" =~ ^[a-z0-9-]{1,40}$ ]] || die "--suite must match [a-z0-9-]{1,40}"
[[ "$timeout_s" =~ ^[0-9]+$ ]] && [ "$timeout_s" -ge 30 ] && [ "$timeout_s" -le 3600 ] \
  || die "--timeout must be 30..3600 seconds"

# --- R2: one accelerator for the whole card, never mixed --------------------------------------------------
[ -s "$ACCEL_LOCK" ] || die "missing $ACCEL_LOCK (the card's accelerator lock, R2)"
locked=$(tr -d '[:space:]' < "$ACCEL_LOCK")
[ "$accel" = "$locked" ] || die "accelerator '$accel' differs from the card's lock '$locked' (R2: never mix)"
if [ "$accel" = kvm ]; then
  [ -r /dev/kvm ] && [ -w /dev/kvm ] \
    || die "no read/write access to /dev/kvm (inside the sandbox it is not visible: run outside, R1/R2)"
  accel_args=(-enable-kvm -cpu host)
else
  accel_args=(-accel tcg -cpu max)
fi

# --- inputs exist, are non-empty, and match the manifest ---------------------------------------------------
for f in "$IMAGE_OUT/ifs.bin" "$IMAGE_OUT/disk-qemu.vmdk" "$MANIFEST"; do
  [ -s "$f" ] || die "missing or empty input: $f (run make deploy first)"
done
image_lines=$(grep -E '  output/(ifs\.bin|disk-qemu\.vmdk)$' "$MANIFEST" || true)
[ "$(printf '%s\n' "$image_lines" | grep -c .)" -eq 2 ] \
  || die "manifest does not list exactly ifs.bin and disk-qemu.vmdk"
( cd build/image && printf '%s\n' "$image_lines" | sha256sum --check --quiet --strict - ) \
  || die "image files differ from $MANIFEST (rebuild with make deploy)"
profile=$(sed -n 's/^profile=//p' "$MANIFEST")
case "$suite" in
  boot-test)     want=hello ;;
  features)      want=features ;;
  target-test*)  want=tests ;;
  trace)         want=trace ;;
  secpol)        want=secpol ;;
  *)             want=$profile ;;   # interactive `make qemu` boots whatever was deployed
esac
[ "$profile" = "$want" ] || die "suite $suite needs an image built with PROFILE=$want, found '$profile'"

# --- one run at a time; resources ---------------------------------------------------------------------------
mkdir -p build/run
if [ -s "$ACTIVE" ] && kill -0 "$(cat "$ACTIVE")" 2>/dev/null; then
  die "another run is active (pid $(cat "$ACTIVE"))"
fi
mem_avail_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$mem_avail_kb" -ge $((2 * 1024 * 1024)) ] || die "less than 2 GiB of memory available"
disk_avail_kb=$(df -Pk build | awk 'NR == 2 {print $4}')
[ "$disk_avail_kb" -ge $((2 * 1024 * 1024)) ] || die "less than 2 GiB of disk free under build/"

# --- run directory and evidence directory ------------------------------------------------------------------
run_id="$suite-$(date -u +%Y%m%dT%H%M%SZ)"
run_dir=build/run/$run_id
ev_dir=$CARD_EVIDENCE/runs/$run_id
[ ! -e "$run_dir" ] && [ ! -e "$ev_dir" ] || die "run id $run_id already exists"
mkdir -p "$run_dir/tmp"
serial_log=$run_dir/serial.log
mon_sock=$run_dir/mon.sock
qemu_pidfile=$run_dir/qemu.pid

# QEMU's snapshot overlay goes in TMPDIR: keep it inside this run's scratch dir.
export TMPDIR
TMPDIR="$(pwd)/$run_dir/tmp"

qemu_cmd=(qemu-system-x86_64 -smp 2 -m 1G "${accel_args[@]}"
  -drive "file=$IMAGE_OUT/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on"
  -kernel "$IMAGE_OUT/ifs.bin"
  -nic none
  -no-reboot
  -pidfile "$qemu_pidfile"
  -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0)
if [ "$mode" = headless ]; then
  qemu_cmd+=(-display none -serial "file:$serial_log" -monitor "unix:$mon_sock,server,nowait")
else
  qemu_cmd+=(-display none
    -chardev "stdio,id=con0,mux=on,signal=off,logfile=$serial_log"
    -serial chardev:con0 -mon chardev=con0)
fi

# --- environment record (R9: both SDP version sources, as found) ------------------------------------------
sdp_tree_version() {
  local d
  # QNX_HOST is <sdp>/host/linux/x86_64, so the SDP install folder is three levels up.
  d=$(ls -d "${QNX_HOST:-/nonexistent}"/../../../.packages/metadata/com.qnx.qnx800/*/ 2>/dev/null | head -1 || true)
  [ -n "$d" ] && [ -s "$d/ResourceDescriptor.afd" ] || { echo "NOT FOUND"; return; }
  python3 -I -c '
import json, sys
def find(o, key):
    if isinstance(o, dict):
        if key in o:
            return o[key]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r is not None:
                return r
    return None
d = json.load(open(sys.argv[1], encoding="utf-8"))
print("name=%s; version=%s; marketingVersion=%s" % (d.get("name", "?"), d.get("version", "?"),
      find(d, "com.qnx.marketingVersion") or "?"))
' "$d/ResourceDescriptor.afd" 2>/dev/null || echo "UNREADABLE"
}
tool_hash() {
  local p
  p=$(command -v "$1" 2>/dev/null) || { echo "$1: MISSING"; return; }
  echo "$1: $(sha256sum "$p" | cut -d' ' -f1)"
}
{
  echo "run_id=$run_id"
  echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "suite=$suite"
  echo "mode=$mode"
  echo "profile=$profile"
  echo "accelerator=$accel"
  echo "kvm_device=$(ls -l /dev/kvm 2>&1)"
  echo "host_os=$(. /etc/os-release 2>/dev/null && echo "${PRETTY_NAME:-unknown}")"
  echo "host_kernel=$(uname -srm)"
  echo "qemu_version=$(qemu-system-x86_64 --version | head -1)"
  echo "sdp_version_owner=8.0.5 (read by the owner from the installed SDP 8.0 entry in QNX Software Center; R9)"
  echo "sdp_version_tree=$(sdp_tree_version) (from .packages/metadata/com.qnx.qnx800 in the SDP install folder)"
  echo "manifest_sha256=$(sha256sum "$MANIFEST" | cut -d' ' -f1)"
  echo "tool_sha256:"
  for t in qcc ntox86_64-gcc mkqnximage mkifs qemu-system-x86_64; do echo "  $(tool_hash "$t")"; done
  echo "qcc_V:"
  (qcc -V 2>&1 || true) | head -20 | sed 's/^/  /'
} | scrub > "$run_dir/env.txt"
{
  echo "make: ${CRASHLAB_MAKE_CMD:-direct call}"
  printf 'qemu-run:'; printf ' %q' "$0" --mode "$mode" --accel "$accel" --suite "$suite" --timeout "$timeout_s"; echo
  printf 'qemu: timeout --kill-after=10 %q' "$timeout_s"; printf ' %q' "${qemu_cmd[@]}"; echo
} | scrub > "$run_dir/commands.txt"
cp "$MANIFEST" "$run_dir/deploy-manifest.txt"

# --- stopping QEMU --------------------------------------------------------------------------------------------
tpid=''
qemu_alive() {   # the timeout wrapper exists and is not a zombie
  [ -n "$tpid" ] && kill -0 "$tpid" 2>/dev/null \
    && [ "$(awk '{print $3}' "/proc/$tpid/stat" 2>/dev/null || echo Z)" != Z ]
}
wait_gone() {   # wait_gone SECONDS
  local i
  for ((i = 0; i < $1; i++)); do qemu_alive || return 0; sleep 1; done
  ! qemu_alive
}
monitor_quit() {
  [ -S "$mon_sock" ] || return 1
  python3 -I -c '
import socket, sys
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(5)
s.connect(sys.argv[1])
s.sendall(b"quit\n")
s.close()
' "$mon_sock"
}
kill_by_pidfile() {
  local qp
  qp=$(cat "$qemu_pidfile" 2>/dev/null || true)
  [[ "$qp" =~ ^[0-9]+$ ]] && kill "$qp" 2>/dev/null || true
}
cleanup() {
  if qemu_alive; then
    monitor_quit || true
    wait_gone 15 || { kill_by_pidfile; wait_gone 10 || kill "$tpid" 2>/dev/null || true; }
  fi
  rm -f "$ACTIVE"
  rm -rf "$run_dir/tmp"
}
trap cleanup EXIT
trap 'exit 2' INT TERM

# --- run ----------------------------------------------------------------------------------------------------
how='' qrc=0
if [ "$mode" = interactive ]; then
  echo "$$" > "$ACTIVE"
  echo "qemu-run: interactive console; leave with Ctrl-a x (timeout ${timeout_s}s)"
  timeout --foreground --kill-after=10 "$timeout_s" "${qemu_cmd[@]}" || qrc=$?
  how=interactive
else
  timeout --kill-after=10 "$timeout_s" "${qemu_cmd[@]}" </dev/null >"$run_dir/qemu.stdout" 2>&1 &
  tpid=$!
  echo "$tpid" > "$ACTIVE"
  marker=0
  while qemu_alive; do
    if grep -q "^$END_MARKER" "$serial_log" 2>/dev/null; then marker=1; break; fi
    sleep 1
  done
  if [ "$marker" = 1 ]; then
    if wait_gone 30; then
      how=guest
    elif monitor_quit && wait_gone 15; then
      how=monitor-quit
    else
      kill_by_pidfile
      wait_gone 10 || kill "$tpid" 2>/dev/null || true
      how=killed
    fi
  fi
  wait "$tpid" || qrc=$?
  tpid=''
  # "guest" means the guest stopped QEMU. If `timeout` fired during the post-marker wait, say so instead.
  if [ "$how" = guest ] && [ "$qrc" != 0 ]; then
    if [ "$qrc" = 124 ] || [ "$qrc" = 137 ]; then how=timeout-after-end-marker; else how="qemu-exit-$qrc-after-end-marker"; fi
  fi
  if [ -z "$how" ]; then
    # QEMU exited before the poll saw the marker (e.g. the guest powered off within one poll interval).
    if grep -q "^$END_MARKER" "$serial_log" 2>/dev/null; then
      if [ "$qrc" = 0 ]; then how=guest; else how="qemu-exit-$qrc-after-end-marker"; fi
    elif [ "$qrc" = 124 ] || [ "$qrc" = 137 ]; then
      how=timeout
    else
      how=exited-without-end-marker
    fi
  fi
fi

# --- result and evidence ------------------------------------------------------------------------------------
status=INCONCLUSIVE reason=''
if [ ! -s "$serial_log" ]; then
  reason='empty serial log'
elif [ "$mode" = interactive ]; then
  status=INTERACTIVE reason='interactive session; not test evidence'
elif [ "$how" = guest ] && [ "$qrc" = 0 ] && grep -q "^$END_MARKER" "$serial_log"; then
  status=COMPLETE reason='end marker seen; guest shut QEMU down'
else
  reason="stopped by: $how"
fi
{
  echo "status=$status"
  echo "reason=$reason"
  echo "stopped_by=$how"
  echo "qemu_exit=$qrc"
} > "$run_dir/result.txt"

mkdir -p "$ev_dir"
for f in serial.log env.txt commands.txt result.txt deploy-manifest.txt qemu.stdout; do
  [ -e "$run_dir/$f" ] && scrub < "$run_dir/$f" > "$ev_dir/$f"
done
sha256sum "$run_dir/deploy-manifest.txt" | cut -d' ' -f1 > "$ev_dir/deploy-manifest.sha256"

echo "qemu-run: $status ($reason); evidence in $ev_dir"
case "$status" in COMPLETE|INTERACTIVE) exit 0 ;; *) exit 2 ;; esac

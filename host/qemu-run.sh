#!/bin/bash
# host/qemu-run.sh: boot the lab's QNX image in QEMU with no network device and collect the run's evidence.
#
# Usage (from make; see the Makefile):
#   host/qemu-run.sh --mode headless|interactive --accel kvm|tcg --runs-dir docs/evidence/<card>/runs --suite NAME
#                    --timeout SECONDS
#
# Inputs:  build/image/output/ifs.bin, build/image/output/disk-qemu.vmdk, build/deploy-manifest.txt
# Outputs: build/run/<run-id>/ (scratch, keeps the raw serial log) and <runs-dir>/<run-id>/ (evidence). The runs
#          folder must be docs/evidence/<card>/runs for the card named in locks/card, and that card's folder must
#          exist (T-02 scope 9: the locks live in locks/, independent of any card; ruling R32 Q8, Q9).
#
# Rules this script enforces:
#   - R1:  QEMU always runs with -nic none. No network command is run.
#   - R2:  the accelerator must equal the lock file locks/accel (tcg since R24). No fallback.
#   - QEMU always runs under `timeout`. It is stopped by guest shutdown, then the monitor's `quit`, then
#     `kill <pid>` from QEMU's own pidfile. Never pkill -f.
#   - The disk image is opened with snapshot=on: a run never changes it, so its manifest hash stays valid.
#   - R20: the manifest's mutant id must fit the suite (sim-mN and lab-mN need mN; every other suite needs none).
#   - T-02: the suite must be one of boot-test, features, sim, sim-m1 .. sim-m15, trace, secpol (headless) or qemu
#     (interactive only); anything else is refused (target-test was retired with sim_motor, R32 Q7). T-03a adds
#     lab, lab-m1 and lab-m16 .. lab-m21 (profile lab). T-04b (R135) adds matrix-<NAME> (profile matrix): NAME is
#     [a-z][a-z0-9-]{0,23} and must be the manifest's matrix_ctl_name (from the build stamp, as R20's mutant id).
#   - R22: the committed serial.log has each od dump replaced by one summary line; the raw log stays in build/
#     and its SHA-256 is recorded. A missing, truncated or mismatched dump makes the run INCONCLUSIVE.
#   - R17: env.txt records the three SDP version records.
#   - Fix a: the manifest must hash ifs.bin, the .vmdk descriptor and every disk data file the descriptor names.
#   - Fix b: --accel kvm is refused unless /proc/misc has a kvm entry and /proc/cpuinfo an svm or vmx flag.
#   - Fix c: dump_check_rc=skipped when there is no serial log.
#   - R24: the card runs on TCG (lock file says tcg); the kvm branch is kept and tested.
#   - T-01b scope 3 (R28 Q4): COMPLETE needs exactly one "=== CRASHLAB DONE" line in the raw log, so a program that
#     prints an early or extra DONE can't produce a COMPLETE run.
#   - T-01b scope 4 (finding E-01, ruling R28): QEMU must be the binary pinned in locks/host-tools.lock.
#     It is resolved on PATH once, hashed before it is ever run, its --version line compared, then run by that
#     absolute path, and hashed again after it exits (a change makes the run INCONCLUSIVE). env.txt records
#     qemu_identity=PINNED sha256=... version=.... There is no switch to skip this (R28 Q1).
#   - T-01b scope 4 (R28 Q4): every other external command used after the argument checks must be a plain file
#     (not a shell function) that, together with its folder, the invoking user neither owns nor can write. The
#     shebang is /bin/bash, so PATH doesn't choose the interpreter either. qcc and the SDP tools are run only to
#     record their versions in env.txt.
#   - T-01b scope 5 (finding E-04): QEMU boots copies of exactly the files that were checked. After env.txt and
#     commands.txt are written (the last step that runs a non-system tool, `qcc -V`), the image files are copied into
#     the run's scratch folder, the copied descriptor must name the same extents, and the copies must match the
#     manifest; only then does QEMU start, with -kernel and -drive on the copies. After QEMU exits the copies are
#     hashed again. A mismatch before launch (QEMU not started) or after the run makes the run INCONCLUSIVE.
#     image-check.txt records both sets of hashes; the copies are deleted when the script exits.
#   - T-05 (rulings R66, R70): the kernel traces of a lab run. For the rows the manifest's ktrace_rows= line names,
#     host/serial_dump.py also condenses each "=== CRASHLAB KDUMP" section to one summary line, checks it against
#     lab_test's own KTRACE line (size and SHA-256 taken in the guest), writes the bytes to ktrace/<row>.kev and
#     the report ktrace.txt; both go into the evidence folder (the .kev files copied as they are). Any kernel-trace
#     problem is a dump problem: dump_check_rc=3, the run INCONCLUSIVE. A run whose manifest names no row gets
#     neither file.
#   - Nothing reads ~/.qnx. $HOME is replaced by ~ in every recorded file.
#
# Test hooks (R19):
#   CRASHLAB_POST_MARKER_WAIT_S (1..30, default 30) shortens how long the script waits for the guest to power off
#     after the end marker. It can only make a run give up sooner (more INCONCLUSIVE), never later.
#   CRASHLAB_PROC_DIR (default /proc) is where fix b reads misc and cpuinfo, so tests can drive both branches.
#     Faking a kvm entry gains nothing: QEMU itself then fails to start KVM and the run is INCONCLUSIVE.
#
# Exit codes: 0 = COMPLETE (end marker seen, the guest shut QEMU down, QEMU exit 0, every dump matched)
#             2 = INCONCLUSIVE (anything else after QEMU started)
#             1 = refused to start (bad arguments or a failed precondition)
# COMPLETE says only that the run finished cleanly. Test verdicts are read from serial.log afterwards.

set -euo pipefail
here=${0%/*}
[ "$here" != "$0" ] || here=.
cd "$here/.."

LOCK_DIR=locks                 # the lab's lock files, independent of any card (T-02 scope 9)
ACCEL_LOCK=$LOCK_DIR/accel
HOST_TOOLS_LOCK=$LOCK_DIR/host-tools.lock
CARD_LOCK=$LOCK_DIR/card       # the current card: runs go to docs/evidence/<card>/runs
# Every external command used after the argument checks (QEMU is pinned by hash instead; qcc and the SDP tools are
# only run for the env.txt record).
TOOLS=(awk cat cp cut date df grep head ls mkdir python3 rm sed sha256sum sleep timeout tr uname)
IMAGE_OUT=build/image/output
MANIFEST=build/deploy-manifest.txt
ACTIVE=build/run/active.pid
END_MARKER='=== CRASHLAB DONE'

die() { echo "qemu-run: $*" >&2; exit 1; }
# T-01f (scope 3, R286 B1): the home folder becomes ~ as data: python3 reads HOME from its environment (without a final
# /, only when absolute) and replaces it in the bytes; HOME is never sed program text
scrub() {
  python3 -I -c '
import os, sys
home = os.environ.get("HOME", "").rstrip("/")
data = sys.stdin.buffer.read()
sys.stdout.buffer.write(data.replace(os.fsencode(home), b"~") if home.startswith("/") else data)
'
}
tilde() { local p=$1; [ -n "${HOME:-}" ] && p=${p/#"$HOME"/\~}; printf '%s' "$p"; }   # bash only, no sed

mode='' accel='' suite='' timeout_s='' runs_dir=''
while [ $# -gt 0 ]; do
  [ $# -ge 2 ] || die "missing value for $1"
  case "$1" in
    --mode)    mode=$2 ;;
    --accel)   accel=$2 ;;
    --suite)   suite=$2 ;;
    --timeout) timeout_s=$2 ;;
    --runs-dir) runs_dir=$2 ;;
    *)         die "unknown argument: $1" ;;
  esac
  shift 2
done

case "$mode" in headless|interactive) ;; *) die "--mode must be headless or interactive" ;; esac
case "$accel" in kvm|tcg) ;; *) die "--accel must be kvm or tcg" ;; esac
[[ "$suite" =~ ^[a-z0-9-]{1,40}$ ]] || die "--suite must match [a-z0-9-]{1,40}"
[[ "$runs_dir" =~ ^docs/evidence/T-[0-9]{2}[a-z]?/runs$ ]] || die "--runs-dir must be docs/evidence/T-<NN>[x]/runs"
[ -d "${runs_dir%/runs}" ] || die "--runs-dir: card folder ${runs_dir%/runs} does not exist"
# T-02 scope 9: the runs folder must be the current card's. Read with bash builtins only (before the tool checks).
[ -s "$CARD_LOCK" ] || die "missing $CARD_LOCK (the current card)"
card=$(< "$CARD_LOCK")
[[ "$card" =~ ^T-[0-9]{2}[a-z]?$ ]] || die "$CARD_LOCK must hold exactly one card id like T-02"
[ "$runs_dir" = "docs/evidence/$card/runs" ] \
  || die "--runs-dir $runs_dir is not the current card's (docs/evidence/$card/runs, from $CARD_LOCK)"
[[ "$timeout_s" =~ ^[0-9]+$ ]] && [ "$timeout_s" -ge 10 ] && [ "$timeout_s" -le 3600 ] \
  || die "--timeout must be 10..3600 seconds"
post_wait=${CRASHLAB_POST_MARKER_WAIT_S:-30}
[[ "$post_wait" =~ ^[0-9]+$ ]] && [ "$post_wait" -ge 1 ] && [ "$post_wait" -le 30 ] \
  || die "CRASHLAB_POST_MARKER_WAIT_S must be 1..30"

# --- T-01b scope 4 (R28 Q4): tool provenance, checked with bash builtins only ------------------------------------
for t in "${TOOLS[@]}"; do
  kind=$(type -t "$t" || true)
  [ "$kind" = file ] || die "tool $t is not a plain command on PATH (type: ${kind:-not found})"
  tp=$(type -P "$t")
  td=${tp%/*}
  [ ! -O "$tp" ] || die "tool $t ($(tilde "$tp")) is owned by the invoking user"
  [ ! -w "$tp" ] || die "tool $t ($(tilde "$tp")) is writable by the invoking user"
  [ ! -O "$td" ] || die "tool $t: its folder $(tilde "$td") is owned by the invoking user"
  [ ! -w "$td" ] || die "tool $t: its folder $(tilde "$td") is writable by the invoking user"
done

# --- T-01b scope 4 (E-01): QEMU must be the binary pinned in the lock, checked before it is ever run -------------
kind=$(type -t qemu-system-x86_64 || true)
[ "$kind" = file ] || die "qemu-system-x86_64 is not a plain command on PATH (type: ${kind:-not found})"
qemu_bin=$(type -P qemu-system-x86_64)
[[ "$qemu_bin" = /* ]] && [ -f "$qemu_bin" ] || die "qemu-system-x86_64 does not resolve to a file"
[ -s "$HOST_TOOLS_LOCK" ] || die "missing $HOST_TOOLS_LOCK (the pinned host tools, T-01b scope 4)"
[ "$(grep -c '^qemu-system-x86_64 ' "$HOST_TOOLS_LOCK" || true)" = 1 ] \
  || die "$HOST_TOOLS_LOCK needs exactly one qemu-system-x86_64 line"
lock_line=$(grep '^qemu-system-x86_64 ' "$HOST_TOOLS_LOCK")
[[ "$lock_line" =~ ^qemu-system-x86_64\ sha256=([0-9a-f]{64})\ version=(.+)$ ]] \
  || die "$HOST_TOOLS_LOCK: malformed qemu-system-x86_64 line"
lock_sha=${BASH_REMATCH[1]}
lock_ver=${BASH_REMATCH[2]}
qemu_sha=$(sha256sum "$qemu_bin" | cut -d' ' -f1)
[ "$qemu_sha" = "$lock_sha" ] \
  || die "qemu-system-x86_64 ($(tilde "$qemu_bin")) sha256 $qemu_sha does not match $HOST_TOOLS_LOCK ($lock_sha)"
qemu_ver=$("$qemu_bin" --version 2>/dev/null | head -1 || true)
[ "$qemu_ver" = "$lock_ver" ] \
  || die "qemu-system-x86_64 version '$qemu_ver' differs from $HOST_TOOLS_LOCK ('$lock_ver')"

# --- R2: one accelerator for the whole card, never mixed --------------------------------------------------
[ -s "$ACCEL_LOCK" ] || die "missing $ACCEL_LOCK (the card's accelerator lock, R2)"
locked=$(tr -d '[:space:]' < "$ACCEL_LOCK")
[ "$accel" = "$locked" ] || die "accelerator '$accel' differs from the card's lock '$locked' (R2: never mix)"
if [ "$accel" = kvm ]; then
  # Fix b (T-01 M1): KVM must be usable, not just its device file present.
  proc_dir=${CRASHLAB_PROC_DIR:-/proc}
  grep -qw kvm "$proc_dir/misc" 2>/dev/null \
    || die "KVM not usable: no kvm entry in $proc_dir/misc (kernel module not loaded)"
  grep -qwE 'svm|vmx' "$proc_dir/cpuinfo" 2>/dev/null \
    || die "KVM not usable: no svm/vmx flag in $proc_dir/cpuinfo (virtualization not exposed to this kernel)"
  [ -r /dev/kvm ] && [ -w /dev/kvm ] \
    || die "no read/write access to /dev/kvm (inside the sandbox it is not visible: run outside, R1/R2)"
  accel_args=(-enable-kvm -cpu host)
else
  accel_args=(-accel tcg -cpu max)
fi

# --- inputs exist, are non-empty, and match the manifest ---------------------------------------------------
for f in "$IMAGE_OUT/ifs.bin" "$IMAGE_OUT/disk-qemu.vmdk" "$MANIFEST" host/serial_dump.py host/vmdk_extents.py \
         host/evidence.py; do
  [ -s "$f" ] || die "missing or empty input: $f (run make deploy first)"
done
# Fix a (T-01 M1): the .vmdk is a descriptor; the disk data lives in the file(s) it names. Check all of them.
extents=$(cd build/image && python3 -I ../../host/vmdk_extents.py output/disk-qemu.vmdk) \
  || die "disk descriptor check failed (see vmdk_extents message above)"
image_files=(output/ifs.bin output/disk-qemu.vmdk)
while IFS= read -r e; do [ -n "$e" ] && image_files+=("$e"); done <<< "$extents"
[ "${#image_files[@]}" -ge 3 ] || die "disk descriptor lists no extent file"
image_lines=''
for f in "${image_files[@]}"; do
  line=$(awk -v f="$f" 'NF == 2 && $2 == f && $1 ~ /^[0-9a-f]+$/ && length($1) == 64' "$MANIFEST")
  [ "$(printf '%s\n' "$line" | grep -c .)" -eq 1 ] || die "manifest needs exactly one sha256 line for $f"
  image_lines+="$line"$'\n'
done
( cd build/image && printf '%s' "$image_lines" | sha256sum --check --quiet --strict - ) \
  || die "image files differ from $MANIFEST (rebuild with make deploy)"

profile=$(sed -n 's/^profile=//p' "$MANIFEST")
case "$suite" in
  boot-test)     want=hello ;;
  features)      want=features ;;
  sim|sim-*)     want=sim ;;
  lab|lab-*)     want=lab ;;
  trace)         want=trace ;;
  secpol)        want=secpol ;;
  matrix-*)      [[ "$suite" =~ ^matrix-[a-z][a-z0-9-]{0,23}$ ]] || die "suite $suite: NAME must be [a-z][a-z0-9-]{0,23}"
                 [ "$(grep -c '^matrix_ctl_name=' "$MANIFEST")" -eq 1 ] \
                   && [ "$(sed -n 's/^matrix_ctl_name=//p' "$MANIFEST")" = "${suite#matrix-}" ] \
                   || die "suite $suite needs the manifest's one matrix_ctl_name=${suite#matrix-} (T-04b)"
                 want=matrix ;;
  qemu)          [ "$mode" = interactive ] || die "suite qemu is for --mode interactive only"
                 want=$profile ;;   # interactive `make qemu` boots whatever was deployed
  *)             die "unknown suite $suite (boot-test features sim sim-m1..sim-m15 lab lab-m1 lab-m16..lab-m24 trace secpol matrix-<NAME>; qemu interactive)" ;;
esac
[ "$mode" = headless ] || [ "$suite" = qemu ] || die "--mode interactive is only for suite qemu"
[ "$profile" = "$want" ] || die "suite $suite needs an image built with PROFILE=$want, found '$profile'"

# R20: the mutant id comes from the build stamp copied into the manifest, never from the command line.
[ "$(grep -c '^mutant=' "$MANIFEST")" -eq 1 ] || die "manifest must have exactly one mutant= line (R20)"
mutant=$(sed -n 's/^mutant=//p' "$MANIFEST")
case "$suite" in
  sim-m[1-9]|sim-m1[0-5]) want_mutant=${suite#sim-} ;;   # T-02 scope 8: m1-m10, m11-m13 (R32 Q10), m14 (R36), m15 (R39)
  sim-*)                  die "unknown mutant suite $suite (m1..m15)" ;;
  lab-m1|lab-m1[6-9]|lab-m2[0-4]) want_mutant=${suite#lab-} ;;   # T-03a: m1 (R35), m16-m21; T-03b: m22-m24 (R85-R87)
  lab-*)                  die "unknown mutant suite $suite (m1, m16..m24)" ;;
  *)                      want_mutant=none ;;
esac
[ "$mutant" = "$want_mutant" ] || die "suite $suite needs manifest mutant=$want_mutant, found '$mutant' (R20)"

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
ev_dir=$runs_dir/$run_id
[ ! -e "$run_dir" ] && [ ! -e "$ev_dir" ] || die "run id $run_id already exists"
mkdir -p "$run_dir/tmp"
serial_log=$run_dir/serial.log
mon_sock=$run_dir/mon.sock
qemu_pidfile=$run_dir/qemu.pid
img_copy=$run_dir/image          # T-01b scope 5: QEMU boots these copies, never build/image/output itself
repo_root=$(pwd)

# QEMU's snapshot overlay goes in TMPDIR: keep it inside this run's scratch dir.
export TMPDIR
TMPDIR="$(pwd)/$run_dir/tmp"

qemu_cmd=("$qemu_bin" -smp 2 -m 1G "${accel_args[@]}"
  -drive "file=$img_copy/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on"
  -kernel "$img_copy/output/ifs.bin"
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

# --- environment record (R17: three SDP version records) --------------------------------------------------
# QNX_HOST is <sdp>/host/linux/x86_64, so the SDP install folder is three levels up.
sdp_root=''
if [ -n "${QNX_HOST:-}" ] && [ -d "$QNX_HOST" ]; then
  sdp_root=$(cd "$QNX_HOST/../../.." && pwd -P)
fi
sdp_tree_version() {   # the base package's own version record
  local d
  d=$(ls -d "$sdp_root"/.packages/metadata/com.qnx.qnx800/*/ 2>/dev/null | head -1 || true)
  [ -n "$sdp_root" ] && [ -n "$d" ] && [ -s "$d/ResourceDescriptor.afd" ] || { echo "NOT FOUND"; return; }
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
  echo " (from ${d}ResourceDescriptor.afd)"
}
sdp_packages_version() {   # R17 source (2): the gcc host package's buildversion
  local f
  f=$(ls "$sdp_root"/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd \
        2>/dev/null | head -1 || true)
  [ -n "$sdp_root" ] && [ -n "$f" ] || { echo "NOT FOUND"; return; }
  printf '%s (from %s)' "$(grep -o 'buildversion: [^"]*' "$f" | head -1 || echo 'NO buildversion LINE')" "$f"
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
  echo "mutant=$mutant"
  echo "accelerator=$accel"
  echo "kvm_device=$(ls -l /dev/kvm 2>&1)"
  echo "host_os=$(. /etc/os-release 2>/dev/null && echo "${PRETTY_NAME:-unknown}")"
  echo "host_kernel=$(uname -srm)"
  echo "qemu_version=$qemu_ver"
  echo "qemu_identity=PINNED sha256=$qemu_sha version=$qemu_ver"
  echo "sdp_version_owner=8.0.5 (the owner's reading of the installed entry in QNX Software Center; R17)"
  echo "sdp_version_packages=$(sdp_packages_version)"
  echo "sdp_version_tree=$(sdp_tree_version | tr -d '\n')"
  echo "manifest_sha256=$(sha256sum "$MANIFEST" | cut -d' ' -f1)"
  echo "tool_sha256:"
  for t in qcc ntox86_64-gcc mkqnximage mkifs qemu-system-x86_64; do echo "  $(tool_hash "$t")"; done
  echo "qcc_V:"
  (qcc -V 2>&1 || true) | head -20 | sed 's/^/  /'
  echo "target_uname: see the 'env' section of serial.log (printed by autorun.sh on every boot)"
} | scrub > "$run_dir/env.txt"
{
  echo "make: ${CRASHLAB_MAKE_CMD:-direct call}"
  printf 'qemu-run:'; printf ' %q' "$0" --mode "$mode" --accel "$accel" --runs-dir "$runs_dir" --suite "$suite" \
    --timeout "$timeout_s"; echo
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
  rm -rf "$run_dir/tmp" "$img_copy"
}
trap cleanup EXIT
trap 'exit 2' INT TERM

# --- T-01b scope 5 (E-04): copy the checked files, check the copies, boot only the copies ----------------------
check_copies() {   # 0 if every copied image file matches its manifest line
  ( cd "$img_copy" && printf '%s' "$image_lines" | sha256sum --check --quiet --strict - ) >/dev/null 2>&1
}
list_copies() {
  ( cd "$img_copy" && for f in "${image_files[@]}"; do
      if [ -f "$f" ]; then sha256sum "$f"; else echo "missing  $f"; fi
    done )
}
image_check_before=MISMATCH image_check_after=skipped image_problem=''
mkdir -p "$img_copy/output"
for f in "${image_files[@]}"; do
  cp --sparse=always "build/image/$f" "$img_copy/$f" || image_problem="could not copy build/image/$f"
done
if [ -z "$image_problem" ]; then
  copy_extents=$(cd "$img_copy" && python3 -I "$repo_root/host/vmdk_extents.py" output/disk-qemu.vmdk 2>&1) \
    || copy_extents="(descriptor check failed: $copy_extents)"
  if [ "$copy_extents" != "$extents" ]; then
    image_problem="the copied disk descriptor names other files ($(printf '%s' "$copy_extents" | tr '\n' ' '))"
  elif check_copies; then
    image_check_before=OK
  else
    image_problem="image copy differs from the manifest before launch"
  fi
fi
{ echo "before launch:"; list_copies; } > "$run_dir/image-check.txt"

# --- run ----------------------------------------------------------------------------------------------------
how='' qrc=0
if [ "$image_check_before" != OK ]; then
  how=not-started qrc=not-run
elif [ "$mode" = interactive ]; then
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
    if wait_gone "$post_wait"; then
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

# --- T-01b scope 5: the copies QEMU booted must still be the checked files -------------------------------------
if [ "$image_check_before" = OK ]; then
  if check_copies; then image_check_after=OK; else image_check_after=CHANGED; fi
  { echo "after the run:"; list_copies; } >> "$run_dir/image-check.txt"
fi

# --- T-01b scope 4: the QEMU binary that ran must still be the pinned one -------------------------------------
qemu_binary_after=CHANGED
[ "$(sha256sum "$qemu_bin" 2>/dev/null | cut -d' ' -f1)" = "$qemu_sha" ] && qemu_binary_after=OK

# --- R22: condense the log and check the deployed binaries --------------------------------------------------
dump_rc=skipped   # fix c: no serial log means the check did not run
if [ -s "$serial_log" ]; then
  dump_rc=0
  python3 -I host/serial_dump.py --raw "$serial_log" --manifest "$run_dir/deploy-manifest.txt" \
    --out "$run_dir/serial.condensed.log" --report "$run_dir/dumps.txt" \
    --kev-dir "$run_dir/ktrace" --ktrace-report "$run_dir/ktrace.txt" || dump_rc=$?
fi

# --- result and evidence ------------------------------------------------------------------------------------
status=INCONCLUSIVE reason=''
if [ "$image_check_before" != OK ]; then
  reason="$image_problem; QEMU not started"
elif [ ! -s "$serial_log" ]; then
  reason='empty serial log'
elif [ "$mode" = interactive ]; then
  status=INTERACTIVE reason='interactive session; not test evidence'
elif [ "$how" != guest ] || [ "$qrc" != 0 ] || ! grep -q "^$END_MARKER" "$serial_log"; then
  reason="stopped by: $how"
elif [ "$(grep -c "^$END_MARKER" "$serial_log")" != 1 ]; then
  reason="$(grep -c "^$END_MARKER" "$serial_log") '$END_MARKER' lines in the serial log (exactly 1 expected)"
elif [ "$dump_rc" != 0 ]; then
  reason="deployed-binary dump check failed (rc=$dump_rc, see dumps.txt)"
elif [ "$qemu_binary_after" != OK ]; then
  reason="the QEMU binary changed during the run (its sha256 is no longer the pinned $qemu_sha)"
elif [ "$image_check_after" != OK ]; then
  reason="image copy changed during the run (see image-check.txt)"
else
  status=COMPLETE reason='end marker seen; guest shut QEMU down; all dumps match the manifest'
fi
{
  echo "status=$status"
  echo "reason=$reason"
  echo "stopped_by=$how"
  echo "qemu_exit=$qrc"
  echo "dump_check_rc=$dump_rc"
  echo "qemu_binary_after=$qemu_binary_after"
  echo "image_check_before=$image_check_before"
  echo "image_check_after=$image_check_after"
} > "$run_dir/result.txt"

mkdir -p "$ev_dir"
for f in env.txt commands.txt result.txt deploy-manifest.txt qemu.stdout dumps.txt image-check.txt; do
  [ -e "$run_dir/$f" ] && scrub < "$run_dir/$f" > "$ev_dir/$f"
done
# T-05: the kernel-trace report, and the traces serial_dump.py extracted (binary files, copied as they are)
if [ -e "$run_dir/ktrace.txt" ]; then scrub < "$run_dir/ktrace.txt" > "$ev_dir/ktrace.txt"; fi
if [ -d "$run_dir/ktrace" ]; then
  mkdir -p "$ev_dir/ktrace"
  for f in "$run_dir"/ktrace/*.kev; do
    if [ -f "$f" ]; then cp "$f" "$ev_dir/ktrace/${f##*/}"; fi
  done
fi
# R22: commit the condensed log only; the raw log stays in build/ and its hash is recorded.
if [ -e "$run_dir/serial.condensed.log" ]; then
  scrub < "$run_dir/serial.condensed.log" > "$ev_dir/serial.log"
fi
if [ -e "$serial_log" ]; then
  echo "$(sha256sum "$serial_log" | cut -d' ' -f1)  raw serial log, kept at $run_dir/serial.log" > "$ev_dir/serial-raw.sha256"
fi
sha256sum "$run_dir/deploy-manifest.txt" | cut -d' ' -f1 > "$ev_dir/deploy-manifest.sha256"

echo "qemu-run: $status ($reason); evidence in $ev_dir"
case "$status" in COMPLETE|INTERACTIVE) exit 0 ;; *) exit 2 ;; esac

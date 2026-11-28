#!/bin/bash
# build-q2.sh: throwaway, not product code (S-02 E2q, R186; R299 Q2: builds are owner steps with no QEMU, in a scratch
# clone; R299 Q5: E2q's two scratch controllers; docs/evidence/S-02/plan.md section 3, "E2").
#
# Run by the owner, once, in the Ubuntu terminal app (not VS Code's: R43), from the repository root, with the SDP
# loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`: qnxsdp-env.sh sets it, R301) and the
# repository clean at the stop's commit:
#   bash docs/evidence/S-02/q2/build-q2.sh <that commit>
# It never changes the repository and starts no QEMU. Everything goes under ~/s02-scratch/q2/ (refused if it exists;
# E1's folders under ~/s02-scratch/ are not touched):
#   hang/clone/, crash/clone/   one git clone of this repository at <commit> per controller
#   records/build-q2.txt        the record: every command line (with its environment's name, never a value), every
#                               input's and output's SHA-256 and size ("file <role> <path under ~/s02-scratch/q2>
#                               sha256=<hex> bytes=<n>"), the tool versions, and build_q2=OK last
#   records/build-q2-logs/<step>.txt  each step's output
#   records/e2-<n>-deploy-manifest.txt  a copy of each clone's build/deploy-manifest.txt
# For each controller n (hang, then crash), in its own clone, the lab's own targets, unchanged, with the SDP's make by
# its full path (R270) under env -i plus the SDP's variables (CLAUDE.md, T-01e), never with -n:
#   make target; make matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_<n>.c NAME=e2-<n>; make image PROFILE=matrix
# the three steps `make matrix` runs before its QEMU run (Makefile:622-638). `make matrix-ctl` is a step of
# `make matrix` (Makefile:640-679), run here outside it: UNVERIFIED until the owner's run (plan section 3, E2). Its
# recipe repeats make matrix's input and freeze checks (host/matrix_input.py, host/freeze_check.py), so the
# controller must be HEAD's blob and no lab file may differ from the freeze. Then the record checks, per clone: the
# manifest is profile=matrix and names e2-<n> built from docs/evidence/S-02/scratch/e2_<n>.c, whose SHA-256 there
# is the clone's file's and HEAD's blob's in this repository; the stamp's matrix_ctl_bin_sha256, the built binary
# and the manifest's stage/bin/e2-<n> line agree; ifs.bin, disk-qemu.vmdk and the one data file the descriptor names
# (host/vmdk_extents.py, as the Makefile's image recipe reads it) are the files the manifest hashes.
# There is no unchanged-image trial: these images are the lab's own `make image` output, not a scratch image made by
# a second mkqnximage run (plan section 2.2's trial is for those; build-q1.sh made one for E1).
# Steps stop at the first failure ("build_q2=STOPPED ..." in the record).
set -uo pipefail
Q=$HOME/s02-scratch/q2
R=$Q/records
REC=$R/build-q2.txt
L=$R/build-q2-logs
GITB=/usr/bin/git
CTRLS="hang crash"
say() { echo "build-q2: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-q2: STOPPED: $*"
  if [ -f "$REC" ]; then rec "build_q2=STOPPED $*"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/s02-scratch/q2)
  local h n
  [ -f "$2" ] && [ ! -L "$2" ] || stop "$(tilde "$2") is missing or not a plain file"
  h=$(sha256sum -- "$2" | cut -d' ' -f1)
  n=$(stat -c %s -- "$2")
  rec "file $1 ${2#"$Q"/} sha256=$h bytes=$n"
}
run_in() {   # run_in DIR STEP ENV COMMAND...: ENV is none or sdp (the env -i array below); the record gets the command
  # line with the environment's name only (no value of it is written: T-01e), the step's log its output
  local dir=$1 step=$2 kind=$3 rc
  local -a pre=()
  shift 3
  case $kind in
    none) ;;
    sdp) pre=("${sdpenv[@]}") ;;
    *) stop "run_in: unknown environment $kind" ;;
  esac
  rec "cmd $step: (cd $(tilde "$dir") && [env:$kind]$(tilde "$(printf ' %q' "$@")"))"
  ( cd "$dir" && "${pre[@]}" "$@" ) > "$L/$step.txt" 2>&1 < /dev/null
  rc=$?
  rec "rc $step=$rc"
  [ "$rc" = 0 ] || stop "$step failed (rc $rc; see $(tilde "$L/$step.txt"))"
}
manline() {   # manline MANIFEST KEY: the value of the manifest's one KEY= line, or status 1 (none, or more than one)
  [ "$(grep -c "^$2=" -- "$1")" = 1 ] || return 1
  sed -n "s/^$2=//p" -- "$1"
}
manhash() {   # manhash MANIFEST PATH: the SHA-256 of the manifest's one "<sha256>  PATH" line, or status 1
  local h
  h=$(awk -v p="$2" 'NF == 2 && $2 == p && $1 ~ /^[0-9a-f]+$/ && length($1) == 64 {print $1}' "$1")
  [ -n "$h" ] && [ "$(printf '%s\n' "$h" | wc -l)" = 1 ] || return 1
  printf '%s\n' "$h"
}

# ---- checks before anything is made
[ -f docs/evidence/S-02/q2/build-q2.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/S-02/q2/build-q2.sh <commit>"
full=$("$GITB" rev-parse --verify "$1^{commit}" 2>/dev/null) || stop "$1 is not a commit"
[ "$full" = "$("$GITB" rev-parse HEAD)" ] || stop "the commit must be HEAD (the stop's commit)"
[ -z "$("$GITB" status --porcelain)" ] || stop "the repository has changes: commit or remove them first"
# no make variable reaches the lab's makes (each runs under env -i); one set in this shell is refused, so it can't be
# mistaken for part of the build (T-01d: the SDP's make 4.4.1 reads a MAKEFLAGS -f file from the environment)
for v in MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL MAKEFILES; do
  [ -z "${!v+x}" ] || stop "$v is set in this shell: unset it first (no make variable is passed to the build)"
done
for v in QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE; do
  [ -n "${!v:-}" ] || stop "$v is not set: load the SDP first (. ~/qnx800/qnxsdp-env.sh)"
done
MAKE_SDP=$QNX_HOST/usr/bin/make
QCC=$QNX_HOST/usr/bin/qcc
GCC=$QNX_HOST/usr/bin/ntox86_64-gcc
MKQNXIMAGE=$QNX_HOST/../../common/bin/mkqnximage
for t in "$MAKE_SDP" "$QCC" "$GCC" "$MKQNXIMAGE"; do
  [ -f "$t" ] && [ -x "$t" ] || stop "$(tilde "$t") is missing"
done
for n in $CTRLS; do
  src=docs/evidence/S-02/scratch/e2_$n.c
  [ "$("$GITB" ls-files -- "$src")" = "$src" ] || stop "$src is not tracked at HEAD"
done
[ ! -e "$Q" ] || stop "$(tilde "$Q") exists already (rename it to repeat)"
# disk and memory, read before anything is written (the folder's parent: ~/s02-scratch if it is there, else ~)
dparent=$HOME/s02-scratch
[ -d "$dparent" ] || dparent=$HOME
avail_kb=$(df -Pk "$dparent" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || stop "less than 10 GiB free under $(tilde "$dparent")"
[ "$mem_kb" -ge $((2 * 1024 * 1024)) ] || stop "less than 2 GiB of memory available"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)

mkdir -p -- "$R" "$L"
: > "$REC"
rec "build-q2: S-02 stop Q2 owner build (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "script_sha256=$(sha256sum docs/evidence/S-02/q2/build-q2.sh | cut -d' ' -f1)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"

step=0
for n in $CTRLS; do
  C=$Q/$n/clone
  src=docs/evidence/S-02/scratch/e2_$n.c
  name=e2-$n
  # ---- the scratch clone
  step=$((step + 1)); say "$step. $n: clone at ${full:0:12}"
  mkdir -p -- "$Q/$n"
  run_in "$PWD" "clone-$n" none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
  run_in "$C" "checkout-$n" none "$GITB" checkout -q --detach "$full"
  [ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "the $n clone is not at $full"
  [ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "the $n clone is not clean"
  rec "${n}_clone_head=$full ${n}_clone_clean=yes"

  # ---- the lab's own build of the matrix image, unchanged (make matrix's three build steps)
  step=$((step + 1)); say "$step. $n: make target, make matrix-ctl CTRL=$src NAME=$name, make image PROFILE=matrix"
  run_in "$C" "make-target-$n" sdp "$MAKE_SDP" target
  run_in "$C" "make-matrix-ctl-$n" sdp "$MAKE_SDP" matrix-ctl "CTRL=$src" "NAME=$name"
  run_in "$C" "make-image-$n" sdp "$MAKE_SDP" image PROFILE=matrix

  # ---- the record and its checks
  M=$C/build/deploy-manifest.txt
  ST=$C/build/target/build-stamp.txt
  [ -s "$M" ] || stop "the $n clone's build wrote no deploy manifest"
  filerec "e2_${n}_manifest" "$M"
  filerec "e2_${n}_stamp" "$ST"
  cp -- "$M" "$R/e2-$n-deploy-manifest.txt"
  [ "$(grep -c '^profile=matrix$' "$M")" = 1 ] || stop "the $n manifest is not profile=matrix"
  v=$(manline "$M" matrix_ctl_name) && [ "$v" = "$name" ] || stop "the $n manifest does not name the controller $name"
  v=$(manline "$M" matrix_ctl_src) && [ "$v" = "$src" ] || stop "the $n manifest's controller source is not $src"
  msrc=$(manline "$M" matrix_ctl_src_sha256) || stop "the $n manifest has no single matrix_ctl_src_sha256 line"
  csrc=$(sha256sum -- "$C/$src" | cut -d' ' -f1)
  hsrc=$("$GITB" show "HEAD:$src" | sha256sum | cut -d' ' -f1)
  rec "e2_${n}_src $src manifest=$msrc clone=$csrc head_blob=$hsrc"
  [ "$msrc" = "$csrc" ] && [ "$msrc" = "$hsrc" ] || stop "the $n controller's source hashes differ (manifest, clone, HEAD)"
  sbin=$(manline "$ST" matrix_ctl_bin_sha256) || stop "the $n stamp has no single matrix_ctl_bin_sha256 line"
  mbin=$(manhash "$M" "stage/bin/$name") || stop "the $n manifest has no single stage/bin/$name line"
  filerec "e2_${n}_bin" "$C/build/target/x86_64/$name"
  fbin=$(sha256sum -- "$C/build/target/x86_64/$name" | cut -d' ' -f1)
  rec "e2_${n}_bin_sha256 stamp=$sbin manifest=$mbin file=$fbin"
  [ "$sbin" = "$mbin" ] && [ "$sbin" = "$fbin" ] || stop "the $n controller binary's hashes differ (stamp, manifest, file)"
  kt=$(manline "$M" ktrace_rows) || stop "the $n manifest has no single ktrace_rows line"
  rec "e2_${n}_ktrace_rows=$kt"
  ext=$(cd "$C/build/image" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "vmdk_extents.py failed ($n)"
  [ "$ext" = output/disk-qemu ] || stop "the $n vmdk names data file(s) other than output/disk-qemu: $ext"
  rec "e2_${n}_vmdk_extents=$ext"
  for pair in ifs:ifs.bin vmdk:disk-qemu.vmdk disk:disk-qemu; do
    role=${pair%%:*} f=${pair#*:}
    filerec "e2_${n}_$role" "$C/build/image/output/$f"
    want=$(manhash "$M" "output/$f") || stop "the $n manifest has no single output/$f line"
    [ "$want" = "$(sha256sum -- "$C/build/image/output/$f" | cut -d' ' -f1)" ] \
      || stop "the $n clone's output/$f is not the file its manifest records"
  done
done
rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_q2=OK"
say "done: build_q2=OK; record $(tilde "$REC") sha256 $(sha256sum "$REC" | cut -d' ' -f1)"

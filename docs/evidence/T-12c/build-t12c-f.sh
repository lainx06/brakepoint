#!/bin/bash
# build-t12c-f.sh: throwaway, not product code (T-12c scope item 2; R414 item 4; R408's form). T-12b's
# docs/evidence/T-12b/build-t12b-l.sh (block L's build, 57cbd7d3) with T-12c's names and one change, the commit
# rule below; every other check, helper and step is that script's. The owner's build of one fresh run's image, run
# by docs/evidence/T-12c/t12c-f.sh (the owner's one command per run), in the Ubuntu terminal app (not VS Code's:
# R43), from the repository root, with the SDP loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset
# MAKEFLAGS`: qnxsdp-env.sh sets it, R301), Docker Desktop quit, the builder stopped and no review round running
# (R318), and the repository clean:
#   bash docs/evidence/T-12c/build-t12c-f.sh f1|f2 <the swap commit>
# The commit rule (the card: "two fresh runs built from the swap commit"; plan.md P-6): <commit> must be the swap
# commit, which this script recognises as the last commit that changes checker/ (where the owner's tag checker-v8
# will go); it must be HEAD or an ancestor of HEAD, and HEAD must differ from it only in files no image is built from
# (R419 item 3; NEXT 137): docs/evidence/, docs/tasks/, docs/verify-v8/, tests/baseline/verdicts.json (the owner's
# baseline) and tests/host/test_t12_readers.py (29c8025's host test, plan-137.md N-1); a change of any other path
# refuses, the path named (before R419: only docs/evidence/T-12c/). The clone is checked out at that commit, so the
# build stamp's git_commit is the swap commit. (Block L's script wanted "the commit must be HEAD".)
#   f1  the lab image: in a git clone of this repository at <commit>, the two steps of `make lab`'s `make deploy
#       PROFILE=lab` (Makefile, lab and deploy): make target, make image PROFILE=lab. Its autorun is lab_test's standard
#       one (target/image/autorun.sh): rows C1-C9, L1-L3, D1, I1, I2, with C6 and C7 traced (locks/ktrace).
#   f2  the reference matrix image: in a clone of its own, `make matrix`'s three build steps (Makefile, matrix): make
#       target, make matrix-ctl CTRL=target/controllers/reference.c NAME=reference (which runs host/matrix_input.py and
#       host/freeze_check.py itself), make image PROFILE=matrix. Rows M1-M5, M5 traced (locks/ktrace-matrix). The
#       controller's source must be the blob the latest committed reference matrix run built (its manifest's
#       matrix_ctl_src_blob), so its M rows compare with that run's.
# Everything goes under ~/t12c-scratch/run-<mode>/ (refused if it exists):
#   clone/                      the clone, built as above, unchanged; the run boots its build/image/output
#   records/build-t12c-<mode>.txt  the record: every command line, every input's and output's SHA-256 and size
#                               ("file <role> <path under ~/t12c-scratch/run-<mode>> sha256=<hex> bytes=<n>"), the
#                               tool versions, the manifest's lines the run reads, and build_t12c_<mode>=OK last
#   records/clone-deploy-manifest.txt  a copy of the clone's manifest (the readout reads it)
#   records/build-t12c-<mode>-logs/  each step's output
# Steps stop at the first failure ("build_t12c_<mode>=STOPPED ..." in the record). Each make runs with an environment
# built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full path (R270); no make
# is run with -n. It never changes the repository and starts no QEMU.
set -uo pipefail
die0() { echo "build-t12c-f: STOPPED: $*"; exit 1; }
[ $# = 2 ] || die0 "usage: bash docs/evidence/T-12c/build-t12c-f.sh f1|f2 <commit>"
MODE=$1
case $MODE in f1|f2) ;; *) die0 "usage: bash docs/evidence/T-12c/build-t12c-f.sh f1|f2 <commit>" ;; esac
S=$HOME/t12c-scratch/run-$MODE
R=$S/records
REC=$R/build-t12c-$MODE.txt
L=$R/build-t12c-$MODE-logs
C=$S/clone
GITB=/usr/bin/git
CTRL=target/controllers/reference.c
REFRUN=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z
say() { echo "build-t12c-f: $MODE: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-t12c-f: $MODE: STOPPED: $*"
  if [ -f "$REC" ]; then printf '%s\n' "build_t12c_$MODE=STOPPED $*" >> "$REC"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/t12c-scratch/run-<mode>)
  local h n
  [ -f "$2" ] && [ ! -L "$2" ] || stop "$(tilde "$2") is missing or not a plain file"
  h=$(sha256sum -- "$2" | cut -d' ' -f1)
  n=$(stat -c %s -- "$2")
  rec "file $1 ${2#"$S"/} sha256=$h bytes=$n"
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
[ -f docs/evidence/T-12c/build-t12c-f.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
full=$("$GITB" rev-parse --verify "$2^{commit}" 2>/dev/null) || stop "$2 is not a commit"
head_full=$("$GITB" rev-parse HEAD) || stop "no HEAD"
"$GITB" merge-base --is-ancestor "$full" "$head_full" || stop "the commit is not HEAD or an ancestor of HEAD"
last_checker=$("$GITB" log -1 --format=%H "$head_full" -- checker)
[ "$last_checker" = "$full" ] \
  || stop "the commit is not the swap commit: the last commit that changes checker/ is ${last_checker:0:12}"
# R419 item 3: the paths a commit after the swap commit may change (t12c-f-run.sh has the same list)
AFTER_OK=(':(exclude)docs/evidence' ':(exclude)docs/tasks' ':(exclude)docs/verify-v8' \
  ':(exclude)tests/baseline/verdicts.json' ':(exclude)tests/host/test_t12_readers.py')
"$GITB" diff --quiet "$full" "$head_full" -- . "${AFTER_OK[@]}" \
  || stop "HEAD differs from the commit in $("$GITB" diff --name-only "$full" "$head_full" -- . "${AFTER_OK[@]}" | head -n 1) (after the swap commit only docs/evidence/, docs/tasks/, docs/verify-v8/, tests/baseline/verdicts.json and tests/host/test_t12_readers.py may change: R419 item 3)"
[ ! -e checker8 ] && [ ! -e host/evidence8.py ] && [ -f checker/check.py ] \
  || stop "this tree is not swapped (checker8/ or host/evidence8.py is there)"
[ -z "$("$GITB" status --porcelain)" ] || stop "the repository has changes: commit or remove them first"
for v in MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL MAKEFILES; do
  [ -z "${!v+x}" ] || stop "$v is set in this shell: unset it first (no make variable is passed to the build)"
done
for v in QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE; do
  [ -n "${!v:-}" ] || stop "$v is not set: load the SDP first (. ~/qnx800/qnxsdp-env.sh)"
done
MAKE_SDP=$QNX_HOST/usr/bin/make
QCC=$QNX_HOST/usr/bin/qcc
GCC=$QNX_HOST/usr/bin/ntox86_64-gcc
DUMPIFS=$QNX_HOST/usr/bin/dumpifs
MKQNXIMAGE=$QNX_HOST/../../common/bin/mkqnximage
for t in "$MAKE_SDP" "$QCC" "$GCC" "$DUMPIFS" "$MKQNXIMAGE"; do
  [ -f "$t" ] && [ -x "$t" ] || stop "$(tilde "$t") is missing"
done
[ "$(cat locks/card)" = T-12c ] || stop "locks/card is not T-12c"
case $MODE in
  f1) want_rows=$(cat locks/ktrace); profile=lab ;;
  f2) want_rows=$(cat locks/ktrace-matrix); profile=matrix
      [ "$("$GITB" ls-files -- "$CTRL")" = "$CTRL" ] && [ -s "$CTRL" ] || stop "$CTRL is not tracked at HEAD (or is empty)"
      ref_blob=$(sed -n 's/^matrix_ctl_src_blob=\([0-9a-f]\{40\}\)$/\1/p' "$REFRUN/deploy-manifest.txt")
      [ -n "$ref_blob" ] || stop "$REFRUN/deploy-manifest.txt has no matrix_ctl_src_blob line"
      [ "$("$GITB" rev-parse "HEAD:$CTRL")" = "$ref_blob" ] \
        || stop "$CTRL at HEAD is not the blob the committed reference matrix run built ($ref_blob)" ;;
esac
[ -n "$want_rows" ] || stop "the lock file of the traced rows is empty"
[ ! -e "$S" ] || stop "$(tilde "$S") exists already (rename it to repeat)"
mkdir -p -- "$HOME/t12c-scratch"
avail_kb=$(df -Pk "$HOME/t12c-scratch" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || stop "less than 10 GiB free under ~/t12c-scratch"
[ "$mem_kb" -ge $((2 * 1024 * 1024)) ] || stop "less than 2 GiB of memory available"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)

mkdir -p -- "$S" "$R" "$L"
: > "$REC"
rec "build-t12c-f: T-12c owner build, fresh run $MODE's image, the lab's own make, unchanged (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "mode=$MODE profile=$profile"
rec "commit=$full"
rec "head=$head_full (the commit is the last that changes checker/; HEAD differs from it only under docs/evidence/T-12c/)"
rec "script_sha256=$(sha256sum docs/evidence/T-12c/build-t12c-f.sh | cut -d' ' -f1)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"
rec "traced_rows_lock=$want_rows"

# ---- 1. the scratch clone
say "1. clone at ${full:0:12}"
run_in "$PWD" clone none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
run_in "$C" checkout none "$GITB" checkout -q --detach "$full"
[ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "the clone is not at $full"
[ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "the clone is not clean"
rec "clone_head=$full clone_clean=yes"

# ---- 2. the lab's own build steps, unchanged
case $MODE in
  f1) say "2. make target, make image PROFILE=lab (make deploy PROFILE=lab's two steps)"
      run_in "$C" make-target sdp "$MAKE_SDP" target
      run_in "$C" make-image sdp "$MAKE_SDP" image PROFILE=lab ;;
  f2) say "2. make target, make matrix-ctl CTRL=$CTRL NAME=reference, make image PROFILE=matrix"
      run_in "$C" make-target sdp "$MAKE_SDP" target
      run_in "$C" make-matrix-ctl sdp "$MAKE_SDP" matrix-ctl "CTRL=$CTRL" NAME=reference
      run_in "$C" make-image sdp "$MAKE_SDP" image PROFILE=matrix ;;
esac
M=$C/build/deploy-manifest.txt
ST=$C/build/target/build-stamp.txt
[ -s "$M" ] || stop "the clone's build wrote no deploy manifest"
filerec clone_manifest "$M"
filerec clone_stamp "$ST"
cp -- "$M" "$R/clone-deploy-manifest.txt"
cmp -s -- "$M" "$R/clone-deploy-manifest.txt" || stop "the copy of the clone's manifest differs from it"
for want in "git_commit=$full" mutant=none git_modified_tracked_files=0 git_untracked_target_files=0 \
            src_blob_mismatches=0; do
  [ "$(grep -c -x -F -- "$want" "$ST")" = 1 ] || stop "the clone's build stamp has not exactly one line '$want'"
done
rec "clone_stamp_lines=git_commit=$full mutant=none git_modified_tracked_files=0 git_untracked_target_files=0 src_blob_mismatches=0"
for f in ifs.bin disk-qemu.vmdk disk-qemu; do
  filerec "clone_$f" "$C/build/image/output/$f"
  want=$(manhash "$M" "output/$f") || stop "the clone's manifest has no single output/$f line"
  [ "$want" = "$(sha256sum -- "$C/build/image/output/$f" | cut -d' ' -f1)" ] \
    || stop "the clone's output/$f is not the file its manifest records"
done
ext=$(cd "$C/build/image" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "vmdk_extents.py failed"
[ "$ext" = output/disk-qemu ] || stop "the clone's vmdk names data file(s) other than output/disk-qemu: $ext"
rec "clone_vmdk_extents=$ext"
v=$(manline "$M" profile) && [ "$v" = "$profile" ] || stop "the clone's manifest is not profile=$profile"
v=$(manline "$M" ktrace_rows) && [ "$v" = "$want_rows" ] \
  || stop "the clone's manifest's ktrace_rows is not the lock's ($want_rows)"
rec "manifest_profile=$profile manifest_ktrace_rows=$want_rows"
pre='mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage '
[ "$(grep -c '^mkqnximage_cmd=' "$M")" = 1 ] || stop "the clone's manifest has no single mkqnximage_cmd line"
mline=$(grep '^mkqnximage_cmd=' "$M")
[[ "$mline" == "$pre"* ]] || stop "the clone's manifest's mkqnximage_cmd is not in the Makefile's form"
printf '%s\n' ${mline#"$pre"} | grep -qx -- '--secpol=secure' \
  || stop "the clone's mkqnximage_cmd does not enforce the policy (--secpol=secure)"
rec "mkqnximage_args=${mline#"$pre"}"
if [ "$MODE" = f2 ]; then
  for k in matrix_ctl_name matrix_ctl_src matrix_ctl_src_blob; do
    v=$(manline "$M" "$k") || stop "the clone's manifest has no single $k line"
    rec "manifest_$k=$v"
  done
  [ "$(manline "$M" matrix_ctl_name)" = reference ] && [ "$(manline "$M" matrix_ctl_src)" = "$CTRL" ] \
    && [ "$(manline "$M" matrix_ctl_src_blob)" = "$ref_blob" ] \
    || stop "the clone's manifest does not name $CTRL as reference with the committed run's blob $ref_blob"
fi

rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_t12c_$MODE=OK"
say "done: record $(tilde "$REC") sha256 $(sha256sum "$REC" | cut -d' ' -f1)"

#!/bin/bash
# build-q4b.sh: throwaway, not product code (S-02 E5, R186; R299 Q2: builds are owner steps with no QEMU, in a scratch
# clone; the unchanged-image trial comes before a scratch image is trusted; docs/evidence/S-02/plan.md section 3, "E5",
# with R299 Q7's bursts and Q8's two runs; stop-q4b.md for this stop's design).
#
# Run by the owner, once, in the Ubuntu terminal app (not VS Code's: R43), from the repository root, with the SDP
# loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`: qnxsdp-env.sh sets it, R301) and the
# repository clean at the stop's commit, as the first half of the owner's one command (R317 item 2):
#   bash docs/evidence/S-02/q4b/build-q4b.sh HEAD && tools/loop/run-block.sh docs/evidence/S-02/q4b/block-q4b.sh
# It never changes the repository and starts no QEMU. Everything goes under ~/s02-scratch/q4b/ (refused if it exists;
# the other folders under ~/s02-scratch/ are not touched):
#   clone-ref/, clone-lb/  two git clones of this repository at <commit>, each built as `make matrix` builds before its
#                 QEMU run (Makefile:622-638): make target, make matrix-ctl, make image PROFILE=matrix, unchanged;
#                 clone-ref for target/controllers/reference.c NAME=reference (D4.9 (a)'s hog runs), clone-lb for
#                 target/controllers/logblock.c NAME=logblock (R299 Q8's two runs, as T-04d's committed
#                 matrix-logblock run was built)
#   image-trial-ref/, image-trial-lb/, trial-cmp-ref/, trial-cmp-lb/  the unchanged-image trial of each clone
#                 (build-q4a.sh's step 3, byte for byte); records/trial-ref.txt and records/trial-lb.txt hold each
#                 trial's own lines, copied into the record with the prefix "ref: " or "lb: "
#   hog/e5_hog    docs/evidence/S-02/scratch/e5_hog.c built by clone-ref's qcc command line for lab programs (the
#                 manifest's qcc_flags, as build-q3.sh built e8_monitor)
#   image-e5ha/, image-e5hb/  (from clone-ref) and image-e5qb/, image-e5qa/ (from clone-lb): each a copy of its clone's
#                 image folder with output/ removed and exactly five changes: stage/ktrace-rows = none (its mode kept);
#                 stage/autorun.sh = docs/evidence/S-02/scratch/e5_autorun.sh (its mode kept); stage/bin/e5_hog added
#                 (the mode of stage/bin/simd); stage/e5-hog added, one line, the hog's arguments (the mode of
#                 stage/matrix-ctl); local/snippets/data_files.custom gaining the two lines that put them on the disk;
#                 then mkqnximage with the clone manifest's own command line. e5ha and e5hb differ only in stage/e5-hog,
#                 and so do e5qb and e5qa (one variable between each pair); all of it is checked and recorded.
#   records/build-q4b.txt  the record: every command line, every input's and output's SHA-256 and size
#                 ("file <role> <path under ~/s02-scratch/q4b> sha256=<hex> bytes=<n>"), the tool versions,
#                 trial_ref=, trial_lb= and one trial=SAME (both trials SAME) or trial=DIFFERS, and build_q4b=OK last;
#                 records/clone-ref-deploy-manifest.txt and clone-lb-deploy-manifest.txt, the clones' manifests byte
#                 for byte; records/build-q4b-logs/<step>.txt each step's output (the trials' under ref/ and lb/).
# Steps stop at the first failure ("build_q4b=STOPPED ..." in the record). Each make, qcc, mkqnximage and dumpifs runs
# with an environment built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full
# path (R270); no make is run with -n.
# The trial is build-q4a.sh's step 3 (e9c2a873, read by R314): its lines, from `say "3. the unchanged-image trial"` to
# `say "trial=$trial ...`, are build-q4a.sh's byte for byte (R304's and R312's guards included), run once per clone
# inside the function trial_of with that clone's folders.
set -uo pipefail
S=$HOME/s02-scratch/q4b
R=$S/records
MREC=$R/build-q4b.txt
REC=$MREC
LM=$R/build-q4b-logs
L=$LM
O=$S/hog
GITB=/usr/bin/git
HOG_SRC=docs/evidence/S-02/scratch/e5_hog.c
AUTORUN_SRC=docs/evidence/S-02/scratch/e5_autorun.sh
IMAGES="e5ha e5hb e5qb e5qa"
say() { echo "build-q4b: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-q4b: STOPPED: $*"
  if [ -f "$REC" ] && [ "$REC" != "$MREC" ]; then rec "build_q4b=STOPPED $*"; fi
  if [ -f "$MREC" ]; then printf '%s\n' "build_q4b=STOPPED $*" >> "$MREC"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/s02-scratch/q4b)
  local h n
  [ -f "$2" ] && [ ! -L "$2" ] || stop "$(tilde "$2") is missing or not a plain file"
  h=$(sha256sum -- "$2" | cut -d' ' -f1)
  n=$(stat -c %s -- "$2")
  rec "file $1 ${2#"$S"/} sha256=$h bytes=$n"
}
run_in() {   # run_in DIR STEP ENV COMMAND...: ENV is none, sdp or mki (the env -i arrays below); the record gets the
  # command line with the environment's name only (no value of it is written: T-01e), the step's log its output
  local dir=$1 step=$2 kind=$3 rc
  local -a pre=()
  shift 3
  case $kind in
    none) ;;
    sdp) pre=("${sdpenv[@]}") ;;
    mki) pre=("${mkienv[@]}") ;;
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
treediff() {   # treediff A B: the relative paths whose type, content, link target or file mode differ between the two
  # trees (one per line, sorted), or a path in only one of them; nothing when they are the same
  python3 -I -c 'import os, stat, sys
def walk(top):
    out = {}
    for dp, dns, fns in os.walk(top):
        for n in dns + fns:
            p = os.path.join(dp, n)
            r = os.path.relpath(p, top)
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode):
                out[r] = ("link", os.readlink(p))
            elif stat.S_ISDIR(st.st_mode):
                out[r] = ("dir", stat.S_IMODE(st.st_mode))
            elif stat.S_ISREG(st.st_mode):
                with open(p, "rb") as f:
                    out[r] = ("file", stat.S_IMODE(st.st_mode), f.read())
            else:
                out[r] = ("other", st.st_mode)
    return out
a, b = walk(sys.argv[1]), walk(sys.argv[2])
for r in sorted(set(a) | set(b)):
    if a.get(r) != b.get(r):
        print(r)' "$1" "$2"
}
hogargs() {   # hogargs IMAGE: the hog's arguments for that image, fixed here (stop-q4b.md; R299 Q7's bursts, Q8)
  case $1 in
    e5ha) echo '--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin' ;;
    e5hb) echo '--threads 1 --prio 33 --burst-ms 300 --period-ms 2000' ;;
    e5qb) echo '--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 2500 --count 2' ;;
    e5qa) echo '--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 6400 --count 1' ;;
    *) return 1 ;;
  esac
}
cloneof() { case $1 in e5ha|e5hb) echo ref ;; e5qb|e5qa) echo lb ;; *) return 1 ;; esac; }
ctrlname() { case $1 in ref) echo reference ;; lb) echo logblock ;; *) return 1 ;; esac; }

# ---- checks before anything is made
[ -f docs/evidence/S-02/q4b/build-q4b.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/S-02/q4b/build-q4b.sh <commit>"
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
DUMPIFS=$QNX_HOST/usr/bin/dumpifs
MKQNXIMAGE=$QNX_HOST/../../common/bin/mkqnximage
for t in "$MAKE_SDP" "$QCC" "$GCC" "$DUMPIFS" "$MKQNXIMAGE"; do
  [ -f "$t" ] && [ -x "$t" ] || stop "$(tilde "$t") is missing"
done
for f in target/controllers/reference.c target/controllers/logblock.c "$HOG_SRC" "$AUTORUN_SRC"; do
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
[ ! -e "$S" ] || stop "$(tilde "$S") exists already (rename it to repeat)"
mkdir -p -- "$HOME/s02-scratch"
avail_kb=$(df -Pk "$HOME/s02-scratch" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || stop "less than 10 GiB free under ~/s02-scratch"
[ "$mem_kb" -ge $((2 * 1024 * 1024)) ] || stop "less than 2 GiB of memory available"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)
mkpath=$QNX_HOST/usr/bin:/usr/bin:/bin   # the Makefile's MKQNXIMAGE_PATH (Makefile:122)
mkienv=(env -i "HOME=$HOME" "PATH=$mkpath" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C)

mkdir -p -- "$S" "$R" "$LM" "$LM/ref" "$LM/lb"
: > "$MREC"
rec "build-q4b: S-02 stop Q4b owner build (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "script_sha256=$(sha256sum docs/evidence/S-02/q4b/build-q4b.sh | cut -d' ' -f1)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"

# ---- 1. the two scratch clones
for k in ref lb; do
  C=$S/clone-$k
  say "1. clone-$k at ${full:0:12}"
  run_in "$PWD" "clone-$k" none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
  run_in "$C" "checkout-$k" none "$GITB" checkout -q --detach "$full"
  [ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "clone-$k is not at $full"
  [ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "clone-$k is not clean"
  rec "clone_${k}_head=$full clone_${k}_clean=yes"
done

# ---- 2. the lab's own build of each clone's matrix image, unchanged (make matrix's three build steps)
for k in ref lb; do
  C=$S/clone-$k
  NAME=$(ctrlname "$k")
  CTRL=target/controllers/$NAME.c
  say "2. make target, make matrix-ctl CTRL=$CTRL NAME=$NAME, make image PROFILE=matrix (clone-$k)"
  run_in "$C" "make-target-$k" sdp "$MAKE_SDP" target
  run_in "$C" "make-matrix-ctl-$k" sdp "$MAKE_SDP" matrix-ctl "CTRL=$CTRL" "NAME=$NAME"
  run_in "$C" "make-image-$k" sdp "$MAKE_SDP" image PROFILE=matrix
  M=$C/build/deploy-manifest.txt
  ST=$C/build/target/build-stamp.txt
  [ -s "$M" ] || stop "clone-$k's build wrote no deploy manifest"
  filerec "clone_${k}_manifest" "$M"
  filerec "clone_${k}_stamp" "$ST"
  cp -- "$M" "$R/clone-$k-deploy-manifest.txt"
  cmp -s -- "$M" "$R/clone-$k-deploy-manifest.txt" || stop "the copy of clone-$k's manifest differs from it"
  for f in ifs.bin disk-qemu.vmdk disk-qemu; do
    filerec "clone_${k}_$f" "$C/build/image/output/$f"
    want=$(manhash "$M" "output/$f") || stop "clone-$k's manifest has no single output/$f line"
    [ "$want" = "$(sha256sum -- "$C/build/image/output/$f" | cut -d' ' -f1)" ] \
      || stop "clone-$k's output/$f is not the file its manifest records"
  done
  [ "$(grep -c '^profile=matrix$' "$M")" = 1 ] || stop "clone-$k's manifest is not profile=matrix"
  v=$(manline "$M" matrix_ctl_name) && [ "$v" = "$NAME" ] || stop "clone-$k's manifest does not name the controller $NAME"
  v=$(manline "$M" matrix_ctl_src) && [ "$v" = "$CTRL" ] || stop "clone-$k's manifest's controller source is not $CTRL"
  msrc=$(manline "$M" matrix_ctl_src_sha256) || stop "clone-$k's manifest has no single matrix_ctl_src_sha256 line"
  csrc=$(sha256sum -- "$C/$CTRL" | cut -d' ' -f1)
  hsrc=$("$GITB" show "HEAD:$CTRL" | sha256sum | cut -d' ' -f1)
  rec "ctrl_src_$k $CTRL manifest=$msrc clone=$csrc head_blob=$hsrc"
  [ "$msrc" = "$csrc" ] && [ "$msrc" = "$hsrc" ] || stop "$NAME's source hashes differ (manifest, clone, HEAD)"
  sbin=$(manline "$ST" matrix_ctl_bin_sha256) || stop "clone-$k's stamp has no single matrix_ctl_bin_sha256 line"
  mbin=$(manhash "$M" "stage/bin/$NAME") || stop "clone-$k's manifest has no single stage/bin/$NAME line"
  filerec "ctrl_bin_$k" "$C/build/target/x86_64/$NAME"
  fbin=$(sha256sum -- "$C/build/target/x86_64/$NAME" | cut -d' ' -f1)
  rec "ctrl_bin_sha256_$k stamp=$sbin manifest=$mbin file=$fbin"
  [ "$sbin" = "$mbin" ] && [ "$sbin" = "$fbin" ] || stop "$NAME's binary hashes differ (stamp, manifest, file)"
  kt=$(manline "$M" ktrace_rows) || stop "clone-$k's manifest has no single ktrace_rows line"
  rec "clone_${k}_ktrace_rows=$kt (data: locks/ktrace-matrix's rows in the lab's own matrix image; E5's images replace them with none)"
  # the manifest's mkqnximage command line and qcc flags, read as data and checked word by word
  pre='mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage '
  [ "$(grep -c '^mkqnximage_cmd=' "$M")" = 1 ] || stop "clone-$k's manifest has no single mkqnximage_cmd line"
  mline=$(grep '^mkqnximage_cmd=' "$M")
  [[ "$mline" == "$pre"* ]] || stop "clone-$k's manifest's mkqnximage_cmd is not in the Makefile's form"
  read -r -a margs <<< "${mline#"$pre"}"
  [ "${#margs[@]}" -ge 1 ] || stop "clone-$k's manifest's mkqnximage_cmd has no arguments"
  for w in "${margs[@]}"; do
    [[ "$w" =~ ^--[a-z-]+(=[A-Za-z0-9_./-]+)?$ ]] || stop "unexpected mkqnximage argument in clone-$k's manifest: $w"
  done
  rec "mkqnximage_args_$k=${margs[*]}"
  if [ "$k" = ref ]; then
    margs_ref=("${margs[@]}")
    [ "$(grep -c '^qcc_flags=' "$M")" = 1 ] || stop "clone-ref's manifest has no single qcc_flags line"
    read -r -a qflags <<< "$(sed -n 's/^qcc_flags=//p' "$M")"
    qcc_args=()
    for w in "${qflags[@]}"; do
      if [ "$w" = "-ffile-prefix-map=<repo>=." ]; then
        qcc_args+=("-ffile-prefix-map=$C=.")   # the Makefile's PATHMAP for this checkout (Makefile:129)
      elif [[ "$w" =~ ^-[A-Za-z0-9_=.+-]+$ ]]; then
        qcc_args+=("$w")
      else
        stop "unexpected qcc flag in clone-ref's manifest: $w"
      fi
    done
    rec "qcc_flags=${qflags[*]}"
  else
    margs_lb=("${margs[@]}")
  fi
done

# ---- 3. the unchanged-image trial of each clone (build-q4a.sh's step 3, byte for byte, in trial_of)
trial_of() {   # trial_of ref|lb: C, T, X, L and margs are that clone's; REC is the trial's own record while it runs
local k=$1
C=$S/clone-$k
T=$S/image-trial-$k
X=$S/trial-cmp-$k
L=$LM/$k
if [ "$k" = ref ]; then margs=("${margs_ref[@]}"); else margs=("${margs_lb[@]}"); fi
REC=$R/trial-$k.txt
: > "$REC"
say "3. the unchanged-image trial"
cp -a -- "$C/build/image" "$T"
rm -rf -- "${T:?}/output"
run_in "$T" mkqnximage-trial mki "$MKQNXIMAGE" "${margs[@]}"
for f in ifs.bin disk-qemu.vmdk disk-qemu; do filerec "trial_$f" "$T/output/$f"; done
mkdir -p -- "$X/x-clone" "$X/x-trial"
# R302: the plain listing, not `-V -`. In the first run (at aa37e32) `-V -` printed the table's header entries and
# stopped at the image's first file with "dumpifs: qcrypto_digest_request() failed: library not initialized" (rc 1):
# the comma-separated listing asks the SDP's qcrypto library for a digest, which is not set up on this host. The plain
# form names no listing or checksum option (the SDP's dumpifs usage text: "%C [option...] image_file_system_file
# [name...]"; -V "Output a comma-separated listing", -m "Display MD5 Checksum"; the QNX 8.0 Utilities Reference,
# dumpifs, whose example prints the Offset/Size/Name table and a Checksums line). That Checksums line sums the
# image's bytes, which differ between two builds and are compared as data below (trial_bytes): it is left out of the
# comparison and recorded as data. Any other difference makes trial=DIFFERS, with both listings and their diff kept.
run_in "$C/build/image" dumpifs-list-clone mki "$DUMPIFS" output/ifs.bin
run_in "$T" dumpifs-list-trial mki "$DUMPIFS" output/ifs.bin
run_in "$X/x-clone" dumpifs-x-clone mki "$DUMPIFS" -x "$C/build/image/output/ifs.bin"
run_in "$X/x-trial" dumpifs-x-trial mki "$DUMPIFS" -x "$T/output/ifs.bin"
listfiles() {   # listfiles DIR: "<sha256>  <path>" of every plain file, and "<path> -> <target>" of every link, sorted
  ( cd "$1" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum && find . -type l -printf '%p -> %l\n' | sort )
}
listfiles "$X/x-clone" > "$X/files-clone.txt"
listfiles "$X/x-trial" > "$X/files-trial.txt"
buildfiles() {   # every file of output/build/ but build.date, with its SHA-256
  ( cd "$1/output/build" && find . -type f ! -name build.date -print0 | sort -z | xargs -0 -r sha256sum )
}
buildfiles "$C/build/image" > "$X/build-clone.txt"
buildfiles "$T" > "$X/build-trial.txt"
for f in files-clone.txt files-trial.txt build-clone.txt build-trial.txt; do
  [ -s "$X/$f" ] || stop "the trial comparison $f is empty"
done
nock() { grep -v '^Checksums:' -- "$1" > "$2"; }   # a listing without its Checksums line (R302)
nock "$L/dumpifs-list-clone.txt" "$X/list-clone.txt"
nock "$L/dumpifs-list-trial.txt" "$X/list-trial.txt"
[ -s "$X/list-clone.txt" ] && [ -s "$X/list-trial.txt" ] || stop "a dumpifs listing is empty"
# R304 (the owner's second run, at 76ef222: trial=DIFFERS, build_q1=OK): the two images differed only in
# proc/boot/build.date, which holds the build's time (mkqnximage's date stamp, which (3) leaves out of output/build/),
# and in the listing's two image-wide lines Image SHA512= and Image cksum=, digests over every byte of the image, which
# the date stamp changes. That run's listing had no Checksums line (trial_ifs_checksums clone=[] trial=[]); its other
# two digest lines, Startup SHA512= and Startup cksum=, were the same and stay compared. Decided after seeing that
# run's difference: the trial leaves out exactly these, each written into the record as data, under guards: each
# listing holds exactly one Image SHA512= line (128 hex digits) and one Image cksum= line (0x and 1-8 hex digits) and
# no other line starting so, and build.date is a plain file in both images holding exactly one line of the form
# YYYY-MM-DDThh:mm:ss[+-]hh:mm, the only line left out of each file list. Otherwise trial=DIFFERS.
noimg() {   # noimg IN OUT: IN without its Image SHA512= and Image cksum= lines, each only in its exact form (R304)
  LC_ALL=C grep -v -E -e '^Image SHA512=[0-9a-f]{128}$' -e '^Image cksum=0x[0-9a-f]{1,8}$' -- "$1" > "$2"
}
imglines() {   # imglines LISTING: its two image-wide lines if it holds one of each in its exact form and no other line
  # starting with "Image SHA512=" or "Image cksum=" (R304); otherwise the counts, and status 1
  local a b n
  n=$(LC_ALL=C grep -c -E '^Image (SHA512|cksum)=' -- "$1")
  a=$(LC_ALL=C grep -c -E '^Image SHA512=[0-9a-f]{128}$' -- "$1")
  b=$(LC_ALL=C grep -c -E '^Image cksum=0x[0-9a-f]{1,8}$' -- "$1")
  if [ "$n $a $b" != "2 1 1" ]; then echo "not one of each: image_lines=$n sha512_form=$a cksum_form=$b"; return 1; fi
  LC_ALL=C grep -E '^Image (SHA512|cksum)=' -- "$1" | paste -s -d ' '
}
nodate() {   # nodate IN OUT: a file list without its ./proc/boot/build.date line (R304)
  LC_ALL=C grep -v -x -E '[0-9a-f]{64}  \./proc/boot/build\.date' -- "$1" > "$2"
}
bdate() {   # bdate DIR: the date in DIR/proc/boot/build.date if it is a plain file holding exactly one line of the
  # form YYYY-MM-DDThh:mm:ss[+-]hh:mm (R304); otherwise why not, and status 1
  local f=$1/proc/boot/build.date
  if [ -L "$f" ] || [ ! -f "$f" ]; then echo "missing or not a plain file"; return 1; fi
  python3 -I -c 'import hashlib, re, sys
d = open(sys.argv[1], "rb").read()
m = re.fullmatch(rb"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})\n", d)
if m is None:
    print("not one line of the form: bytes=%d sha256=%s" % (len(d), hashlib.sha256(d).hexdigest()))
    sys.exit(1)
print(m.group(1).decode())' "$f"
}
# R312 (the owner's first build here, at 46f87e3: trial=DIFFERS, build_q3=OK): of the files of output/build/ but
# build.date only ./shadow differed. It holds a line for each user of the image (rootish and ctl_user in that build);
# between the two builds only rootish's line differed, in its field 2 (the password hash, @S@<salt and hash>@<salt>,
# with a new random salt at each build) and its field 3 (a time in seconds, 3 s apart). Decided after seeing that
# build's difference: the trial leaves out exactly those two fields of ./shadow, under guards: (1) both files are
# lines, each ending in a newline, with the same number of lines and on each line the same number of :-separated
# fields; (2) on each line field 1 (the user) and every field after the third are equal; (3) on every line of both,
# field 2 is @S@, base64, @, base64 and field 3 is ASCII digits only; (4) ./shadow is the one line left out of each
# list of output/build/ (so a plain file in both), every other file staying in trial_build_files; (5) trial=SAME
# needs (1)-(4). No field 2 is written anywhere: the record gets each guard's result, the line and field counts, and
# the user names and field 3's values of the lines in their form.
noshadow() {   # noshadow IN OUT: a list of output/build/ without its ./shadow line (R312)
  LC_ALL=C grep -v -x -E '[0-9a-f]{64}  \./shadow' -- "$1" > "$2"
}
shadowf() {   # shadowf CLONE TRIAL: R312's guards 1-3 on the two shadow files; prints each guard's result and the data
  # the record may hold (line and field counts; the user names and field 3's values of the lines in their form),
  # never a field 2; status 1 if a guard fails
  python3 -I -c 'import os, re, sys
b64 = rb"[A-Za-z0-9+/]+={0,2}"
f2form = re.compile(rb"@S@" + b64 + rb"@" + b64)
f3form = re.compile(rb"[0-9]+")
nameform = re.compile(rb"[A-Za-z0-9_.-]{1,32}")
side = []
for i, p in enumerate(sys.argv[1:3]):
    if not os.path.isfile(p):
        print("not read: the %s file is missing or not a file" % ("clone", "trial")[i])
        sys.exit(1)
    with open(p, "rb") as f:
        d = f.read()
    nl = d.endswith(b"\n")
    side.append((nl, [l.split(b":") for l in (d[:-1] if nl else d).split(b"\n")]))
(nc, c), (nt, t) = side
form = lambda r: len(r) >= 3 and f2form.fullmatch(r[1]) is not None and f3form.fullmatch(r[2]) is not None
g1 = nc and nt and len(c) == len(t) and all(len(x) == len(y) for x, y in zip(c, t))
g2 = all(x[0] == y[0] and x[3:] == y[3:] for x, y in zip(c, t))
g3 = all(form(r) for r in c + t)
ok = lambda b: "ok" if b else "failed"
yn = lambda b: "yes" if b else "no"
nf = lambda s: " ".join(str(len(r)) for r in s)
users = lambda s: " ".join(r[0].decode() if form(r) and nameform.fullmatch(r[0]) else "<not shown>" for r in s)
times = lambda s: " ".join(r[2].decode() if form(r) else "<not shown>" for r in s)
print("guard1=%s guard2=%s guard3=%s ends_newline clone=%s trial=%s lines clone=%d trial=%d fields clone=[%s] "
      "trial=[%s] users clone=[%s] trial=[%s] field3 clone=[%s] trial=[%s]" % (ok(g1), ok(g2), ok(g3), yn(nc),
      yn(nt), len(c), len(t), nf(c), nf(t), users(c), users(t), times(c), times(t)))
sys.exit(0 if g1 and g2 and g3 else 1)' "$1" "$2"
}
noimg "$X/list-clone.txt" "$X/list-clone-cmp.txt"
noimg "$X/list-trial.txt" "$X/list-trial-cmp.txt"
nodate "$X/files-clone.txt" "$X/files-clone-cmp.txt"
nodate "$X/files-trial.txt" "$X/files-trial-cmp.txt"
noshadow "$X/build-clone.txt" "$X/build-clone-cmp.txt"
noshadow "$X/build-trial.txt" "$X/build-trial-cmp.txt"
for f in list-clone-cmp.txt list-trial-cmp.txt files-clone-cmp.txt files-trial-cmp.txt build-clone-cmp.txt \
  build-trial-cmp.txt; do
  [ -s "$X/$f" ] || stop "the trial comparison $f is empty"
done
g1=ok
ic=$(imglines "$X/list-clone.txt") || g1=failed
it=$(imglines "$X/list-trial.txt") || g1=failed
g2=ok
dc=$(bdate "$X/x-clone") || g2=failed
dt=$(bdate "$X/x-trial") || g2=failed
nc=$(( $(wc -l < "$X/files-clone.txt") - $(wc -l < "$X/files-clone-cmp.txt") ))
nt=$(( $(wc -l < "$X/files-trial.txt") - $(wc -l < "$X/files-trial-cmp.txt") ))
[ "$nc $nt" = "1 1" ] || g2=failed
g3=ok
sv=$(shadowf "$C/build/image/output/build/shadow" "$T/output/build/shadow") || g3=failed
ns_c=$(( $(wc -l < "$X/build-clone.txt") - $(wc -l < "$X/build-clone-cmp.txt") ))
ns_t=$(( $(wc -l < "$X/build-trial.txt") - $(wc -l < "$X/build-trial-cmp.txt") ))
[ "$ns_c $ns_t" = "1 1" ] || g3=failed
same() { cmp -s -- "$1" "$2" && echo same || echo differ; }
t1=$(same "$X/list-clone-cmp.txt" "$X/list-trial-cmp.txt")
[ "$t1" = same ] || diff -- "$X/list-clone-cmp.txt" "$X/list-trial-cmp.txt" > "$X/list-diff.txt"
t2=$(same "$X/files-clone-cmp.txt" "$X/files-trial-cmp.txt")
t3=$(same "$X/build-clone-cmp.txt" "$X/build-trial-cmp.txt")
rec "trial_ifs_listing=$t1 (dumpifs ifs.bin, the plain listing without its Checksums line and its Image SHA512= and Image cksum= lines, $(wc -l < "$X/list-clone-cmp.txt") lines)"
rec "trial_ifs_checksums clone=[$(grep '^Checksums:' "$L/dumpifs-list-clone.txt" | tr '\n' ' ')] trial=[$(grep '^Checksums:' "$L/dumpifs-list-trial.txt" | tr '\n' ' ')] (data, not decisive: they sum the image's bytes)"
rec "trial_ifs_image_lines=$g1 clone=[$ic] trial=[$it] (R304: left out of trial_ifs_listing; data: digests over every byte of the image)"
rec "digest_check=not_run reason=dumpifs -V asked the SDP's qcrypto library for a digest, which is not set up on this host (the first run at aa37e32: qcrypto_digest_request() failed: library not initialized; R302); -m is not used either; the files' contents are compared by the SHA-256 of what dumpifs -x extracts (trial_ifs_files)"
rec "trial_ifs_files=$t2 ($(wc -l < "$X/files-clone-cmp.txt") entries extracted by dumpifs -x, without proc/boot/build.date)"
rec "trial_build_date=$g2 clone=[$dc] trial=[$dt] lines_left_out clone=$nc trial=$nt (R304: proc/boot/build.date, left out of trial_ifs_files; data: the build's time)"
rec "trial_build_files=$t3 ($(wc -l < "$X/build-clone-cmp.txt") files of output/build/ but build.date and shadow)"
rec "trial_shadow=$g3 $sv lines_left_out clone=$ns_c trial=$ns_t (R312: output/build/shadow, left out of trial_build_files under guards 1-4; data: field 3 is a time; no field 2 is written)"
for f in ifs.bin disk-qemu.vmdk disk-qemu; do
  rec "trial_bytes $f=$(same "$C/build/image/output/$f" "$T/output/$f") (data, not decisive)"
done
if [ "$t1" = same ] && [ "$t2" = same ] && [ "$t3" = same ] && [ "$g1" = ok ] && [ "$g2" = ok ] && [ "$g3" = ok ]; then
  trial=SAME
else
  trial=DIFFERS
fi
rec "trial=$trial"
say "trial=$trial (listing $t1, image lines $g1, files $t2, build.date $g2, build files $t3, shadow $g3)"
REC=$MREC
L=$LM
}
for k in ref lb; do
  trial_of "$k"
  sed "s/^/$k: /" -- "$R/trial-$k.txt" >> "$MREC"
  rec "trial_$k=$trial"
  if [ "$k" = ref ]; then trial_ref=$trial; else trial_lb=$trial; fi
done
if [ "$trial_ref" = SAME ] && [ "$trial_lb" = SAME ]; then trial=SAME; else trial=DIFFERS; fi
rec "trial=$trial"
say "trial=$trial (ref $trial_ref, lb $trial_lb)"

# ---- 4. the hog, by clone-ref's qcc command line for lab programs (Makefile:350), as build-q3.sh built e8_monitor
say "4. qcc e5_hog"
mkdir -p -- "$O"
C=$S/clone-ref
filerec e5_hog_src "$C/$HOG_SRC"
hb=$("$GITB" -C "$C" show "$full:$HOG_SRC" | sha256sum | cut -d' ' -f1)
[ "$hb" = "$(sha256sum -- "$C/$HOG_SRC" | cut -d' ' -f1)" ] || stop "clone-ref's $HOG_SRC is not its blob at $full"
rec "e5_hog_src_blob_sha256=$hb (the blob at the commit)"
run_in "$C" qcc-e5_hog sdp "$QCC" "${qcc_args[@]}" -o "$O/e5_hog" "$HOG_SRC"
filerec e5_hog_bin "$O/e5_hog"
filerec e5_autorun_src "$C/$AUTORUN_SRC"

# ---- 5. E5's four scratch images (e5ha/e5hb from clone-ref, e5qb/e5qa from clone-lb)
step=5
for x in $IMAGES; do
  k=$(cloneof "$x")
  NAME=$(ctrlname "$k")
  args=$(hogargs "$x")
  C=$S/clone-$k
  if [ "$k" = ref ]; then margs=("${margs_ref[@]}"); else margs=("${margs_lb[@]}"); fi
  say "$step. image $x (from clone-$k; hog: $args)"
  step=$((step + 1))
  E=$S/image-$x
  cp -a -- "$C/build/image" "$E"
  rm -rf -- "${E:?}/output"
  df_=$E/local/snippets/data_files.custom
  for want in '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh' \
              '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows'; do
    [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
  done
  ! grep -q -e 'e5_hog' -e 'e5-hog' -- "$df_" || stop "$x: data_files.custom names the hog's files already"
  top=$(cd "$E" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  [ "$top" = "local stage " ] || stop "$x: the image folder holds $top(local and stage only wanted before mkqnximage)"
  [ -f "$E/stage/ktrace-rows" ] && [ ! -L "$E/stage/ktrace-rows" ] || stop "$x: the matrix image has no stage/ktrace-rows"
  [ -f "$E/stage/autorun.sh" ] && [ ! -L "$E/stage/autorun.sh" ] || stop "$x: the matrix image has no stage/autorun.sh"
  [ ! -e "$E/stage/bin/e5_hog" ] && [ ! -e "$E/stage/e5-hog" ] || stop "$x: stage/bin/e5_hog or stage/e5-hog exists in the matrix image"
  cmp -s -- "$E/stage/policy.txt" "$C/target/secpol/lab-policy.txt" || stop "$x: stage/policy.txt is not the lab's policy"
  [ "$(cat "$E/stage/matrix-ctl")" = "$NAME" ] && [ "$(wc -l < "$E/stage/matrix-ctl")" = 1 ] \
    || stop "$x: stage/matrix-ctl is not the one line $NAME"
  bins=$(cd "$E/stage/bin" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  want_bins=$(printf '%s\n' lab_test "$NAME" runner simd | sort | tr '\n' ' ')
  [ "$bins" = "$want_bins" ] || stop "$x: stage/bin holds $bins($want_bins wanted)"
  mode_rows=$(stat -c %a -- "$E/stage/ktrace-rows")
  mode_auto=$(stat -c %a -- "$E/stage/autorun.sh")
  mode_bin=$(stat -c %a -- "$E/stage/bin/simd")
  mode_args=$(stat -c %a -- "$E/stage/matrix-ctl")
  chmod u+w -- "$E/stage/ktrace-rows" "$E/stage/autorun.sh"
  printf 'none\n' > "$E/stage/ktrace-rows"
  chmod "$mode_rows" -- "$E/stage/ktrace-rows"
  cp -- "$C/$AUTORUN_SRC" "$E/stage/autorun.sh"
  chmod "$mode_auto" -- "$E/stage/autorun.sh"
  cp -- "$O/e5_hog" "$E/stage/bin/e5_hog"
  chmod "$mode_bin" -- "$E/stage/bin/e5_hog"
  printf '%s\n' "$args" > "$E/stage/e5-hog"
  chmod "$mode_args" -- "$E/stage/e5-hog"
  {
    echo '[uid=0 gid=0 perms=755] crashlab/bin/e5_hog = stage/bin/e5_hog'
    echo '[uid=0 gid=0 perms=444] crashlab/e5-hog = stage/e5-hog'
  } >> "$df_"
  cmp -s -- "$E/stage/bin/e5_hog" "$O/e5_hog" && cmp -s -- "$E/stage/autorun.sh" "$C/$AUTORUN_SRC" \
    || stop "$x: a staged E5 file is not the one built or copied"
  [ "$(cat "$E/stage/ktrace-rows")" = none ] && [ "$(wc -l < "$E/stage/ktrace-rows")" = 1 ] \
    && [ "$(stat -c %a -- "$E/stage/ktrace-rows")" = "$mode_rows" ] || stop "$x: stage/ktrace-rows is not the one line none"
  [ "$(cat "$E/stage/e5-hog")" = "$args" ] && [ "$(wc -l < "$E/stage/e5-hog")" = 1 ] \
    || stop "$x: stage/e5-hog is not the one line of its fixed arguments"
  # the only changes from the clone's image: these five paths (output/ is made below)
  d=$(treediff "$C/build/image/stage" "$E/stage" | tr '\n' ' ')
  [ "$d" = "autorun.sh bin/e5_hog e5-hog ktrace-rows " ] \
    || stop "$x: stage/ differs from clone-$k's in: ${d:-nothing}(autorun.sh bin/e5_hog e5-hog ktrace-rows wanted)"
  d=$(treediff "$C/build/image/local" "$E/local" | tr '\n' ' ')
  [ "$d" = "snippets/data_files.custom " ] \
    || stop "$x: local/ differs from clone-$k's in: ${d:-nothing}(snippets/data_files.custom wanted)"
  rec "${x}_vs_clone_image=stage/autorun.sh stage/bin/e5_hog stage/e5-hog stage/ktrace-rows local/snippets/data_files.custom (every other file of stage/ and local/ equal to clone-$k's, by content, type and mode; output/ left out, made again)"
  for f in "$E"/stage/bin/*; do filerec "${x}_staged_bin_${f##*/}" "$f"; done
  filerec "${x}_staged_autorun" "$E/stage/autorun.sh"
  filerec "${x}_staged_e5_hog_args" "$E/stage/e5-hog"
  filerec "${x}_staged_ktrace_rows" "$E/stage/ktrace-rows"
  filerec "${x}_staged_matrix_ctl" "$E/stage/matrix-ctl"
  filerec "${x}_staged_policy" "$E/stage/policy.txt"
  filerec "${x}_staged_data_files.custom" "$df_"
  rec "${x}_ktrace_rows=none"
  rec "${x}_hog_args=$args"
  rec "${x}_controller=$NAME"
  run_in "$E" "mkqnximage-$x" mki "$MKQNXIMAGE" "${margs[@]}"
  filerec "${x}_ifs" "$E/output/ifs.bin"
  filerec "${x}_vmdk" "$E/output/disk-qemu.vmdk"
  filerec "${x}_disk" "$E/output/disk-qemu"
  ext=$(cd "$E" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "$x: vmdk_extents.py failed"
  [ "$ext" = output/disk-qemu ] || stop "the $x vmdk names data file(s) other than output/disk-qemu: $ext"
  rec "${x}_vmdk_extents=$ext"
  run_in "$E" "dumpifs-list-$x" mki "$DUMPIFS" output/ifs.bin
  grep -v '^Checksums:' -- "$L/dumpifs-list-$x.txt" > "$S/trial-cmp-$k/list-$x.txt"
  rec "${x}_ifs_listing_vs_clone=$(cmp -s -- "$S/trial-cmp-$k/list-clone.txt" "$S/trial-cmp-$k/list-$x.txt" && echo same || echo differ) (data: both listings without their Checksums line; E5's files are on the disk, not in the IFS)"
done

# ---- the images of each pair against each other (stage/ and local/; output/ holds each mkqnximage run's own output)
say "$step. e5ha/e5hb and e5qb/e5qa differ only in stage/e5-hog"
for pair in "e5ha e5hb" "e5qb e5qa"; do
  set -- $pair
  for sub in stage local; do
    d=$(treediff "$S/image-$1/$sub" "$S/image-$2/$sub" | tr '\n' ' ')
    case $sub in
      stage) [ "$d" = "e5-hog " ] || stop "image-$1/stage and image-$2/stage differ in: ${d:-nothing}(e5-hog only wanted)" ;;
      local) [ -z "$d" ] || stop "image-$1/local and image-$2/local differ in: $d" ;;
    esac
  done
  rec "${1}_${2}_images_differ=stage/e5-hog (stage/ and local/ of image-$1 and image-$2, by content, type and mode)"
done
rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_q4b=OK"
say "done: trial=$trial; record $(tilde "$MREC") sha256 $(sha256sum "$MREC" | cut -d' ' -f1)"

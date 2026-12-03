#!/bin/bash
# build-t07b.sh: throwaway, not product code (T-07b stop 3b; card scope 4; docs/evidence/T-07b/stop-3-design.md section
# (g) with R346). The owner's one build before stop 3b's block (R317 item 2), in the Ubuntu terminal app (not VS Code's:
# R43), from the repository root, with the SDP loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`:
# qnxsdp-env.sh sets it, R301), Docker Desktop quit, and the repository clean at the stop's commit:
#   bash docs/evidence/T-07b/build-t07b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-t07b.sh
# It is T-07's docs/evidence/T-07/build-t07.sh with stop 3b's inputs: the same clone, lab build (now staging HAM, its
# configuration, ham_setup and ham_launch, T-07b M3), unchanged-image trial (its function trial_of, byte for byte:
# S-02's build-q4b.sh lines 269-445) and image steps; stop 3b's are the row driver stop3/f8_rows.c, the autorun
# stop3/f8_autorun.sh, the row lists stop3/rows/<image>.txt, the four scenarios stop3/scn/*.scn and the two images
# t07bn and t07bt, and two more checks of the clone's manifest: A2 (its HAM hashes against lines 51, 53 and 47 of
# docs/evidence/T-07b/ham-install-20261201.txt) and the HAM configuration's hash against the committed
# target/image/ham.conf (R346's A5). It never changes the repository and starts no QEMU. Everything goes under
# ~/t07b-scratch/stop3/ (refused if it exists):
#   clone-ref/    a git clone of this repository at <commit>, built as `make matrix` builds before its QEMU run
#                 (Makefile, matrix: make target, make matrix-ctl, make image PROFILE=matrix), unchanged, for
#                 target/controllers/reference.c NAME=reference; at this commit the matrix image stages simd, runner,
#                 lab_test, hog, ham_setup, ham_launch and reference, HAM's three SDP files in stage/ham/ and the HAM
#                 configuration as stage/ham.conf
#   image-trial-ref/, trial-cmp-ref/  the unchanged-image trial (S-02's build-q4b.sh lines 269-445, its function
#                 trial_of, byte for byte: the scratch images are trusted only after a rebuild of the unchanged image
#                 equals the clone's, R299 Q2, R302, R304, R312)
#   driver/f8_rows  docs/evidence/T-07b/stop3/f8_rows.c, by the clone manifest's qcc command line for lab programs
#   image-t07bn/, image-t07bt/  each a copy of the clone's image folder with output/ removed and exactly these
#                 changes: stage/ktrace-rows = none (lab_test traces no M row; f8_rows traces its own rows);
#                 stage/autorun.sh = docs/evidence/T-07b/stop3/f8_autorun.sh; stage/bin/f8_rows added; stage/f8/ added
#                 (image: the image's name; run-matrix: yes for t07bn, no for t07bt; rows.txt: its row list,
#                 docs/evidence/T-07b/stop3/rows/<image>.txt; the four scenarios docs/evidence/T-07b/stop3/scn/*.scn);
#                 local/snippets/data_files.custom gaining the lines that put them on the disk; then mkqnximage with the
#                 clone manifest's own command line
#   records/build-t07b.txt  the record: every command line, every input's and output's SHA-256 and size
#                 ("file <role> <path under ~/t07b-scratch/stop3> sha256=<hex> bytes=<n>"), the tool versions, the A2
#                 and configuration lines, the trial's lines, trial=SAME or trial=DIFFERS, and build_t07b=OK last
#   records/clone-ref-deploy-manifest.txt  a copy of the clone's manifest (stop 3b's readout reads it)
# Steps stop at the first failure ("build_t07b=STOPPED ..." in the record). Each make, qcc, mkqnximage and dumpifs runs
# with an environment built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full
# path (R270); no make is run with -n.
set -uo pipefail
S=$HOME/t07b-scratch/stop3
R=$S/records
MREC=$R/build-t07b.txt
REC=$MREC
LM=$R/build-t07b-logs
L=$LM
O=$S/driver
GITB=/usr/bin/git
E=docs/evidence/T-07b
DRV_SRC=$E/stop3/f8_rows.c
AUTORUN_SRC=$E/stop3/f8_autorun.sh
HAMREC=$E/ham-install-20261201.txt
CONF_SRC=target/image/ham.conf
SCNS="f8-120 f8-150 f8-180 f8v4-150"
IMAGES="t07bn t07bt"
NAME=reference
CTRL=target/controllers/reference.c
say() { echo "build-t07b: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-t07b: STOPPED: $*"
  if [ -f "$REC" ] && [ "$REC" != "$MREC" ]; then rec "build_t07b=STOPPED $*"; fi
  if [ -f "$MREC" ]; then printf '%s\n' "build_t07b=STOPPED $*" >> "$MREC"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/t07b-scratch/stop3)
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
# A2: the SHA-256 on line LINE of the owner's HAM record if that line names a path ending with SUFFIX (the record's
# lines name the owner's own path, written ~/ or /; only the part from /target/qnx/ on is compared, so no home path is
# written). build-e3b.sh's reader, the same text.
hamline() {   # hamline LINE SUFFIX: the SHA-256 on the record's line LINE if that line ends with SUFFIX; else status 1
  python3 -I -c 'import re, sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
n, suffix = int(sys.argv[2]), sys.argv[3]
m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
if m is None or not m.group(2).endswith(suffix):
    sys.exit(1)
print(m.group(1))' "$HAMREC" "$1" "$2"
}

# ---- checks before anything is made
[ -f docs/evidence/T-07b/build-t07b.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/T-07b/build-t07b.sh <commit>"
full=$("$GITB" rev-parse --verify "$1^{commit}" 2>/dev/null) || stop "$1 is not a commit"
[ "$full" = "$("$GITB" rev-parse HEAD)" ] || stop "the commit must be HEAD (the stop's commit)"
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
for f in "$CTRL" target/runner/hog.c target/runner/ham_setup.c target/runner/ham_launch.c "$CONF_SRC" "$HAMREC" \
         "$DRV_SRC" "$AUTORUN_SRC" "$E/stop3/rows/t07bn.txt" "$E/stop3/rows/t07bt.txt"; do
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
for s in $SCNS; do
  f=$E/stop3/scn/$s.scn
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
[ ! -e "$S" ] || stop "$(tilde "$S") exists already (rename it to repeat)"
mkdir -p -- "$HOME/t07b-scratch"
avail_kb=$(df -Pk "$HOME/t07b-scratch" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || stop "less than 10 GiB free under ~/t07b-scratch"
[ "$mem_kb" -ge $((2 * 1024 * 1024)) ] || stop "less than 2 GiB of memory available"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)
mkpath=$QNX_HOST/usr/bin:/usr/bin:/bin   # the Makefile's MKQNXIMAGE_PATH
mkienv=(env -i "HOME=$HOME" "PATH=$mkpath" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C)

mkdir -p -- "$S" "$R" "$LM" "$LM/ref"
: > "$MREC"
rec "build-t07b: T-07b stop 3b owner build, F8 in the lab (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "script_sha256=$(sha256sum docs/evidence/T-07b/build-t07b.sh | cut -d' ' -f1)"
rec "trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"
rec "a2_record=$HAMREC sha256=$(sha256sum "$HAMREC" | cut -d' ' -f1)"

# ---- 1. the scratch clone
k=ref
C=$S/clone-$k
say "1. clone-$k at ${full:0:12}"
run_in "$PWD" "clone-$k" none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
run_in "$C" "checkout-$k" none "$GITB" checkout -q --detach "$full"
[ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "clone-$k is not at $full"
[ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "clone-$k is not clean"
rec "clone_${k}_head=$full clone_${k}_clean=yes"

# ---- 2. the lab's own build of the clone's matrix image, unchanged (make matrix's three build steps)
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
for b in simd runner lab_test hog ham_setup ham_launch "$NAME"; do
  h=$(manhash "$M" "stage/bin/$b") || stop "clone-$k's manifest has no single stage/bin/$b line"
  rec "manifest_stage_bin_$b=$h"
done
kt=$(manline "$M" ktrace_rows) || stop "clone-$k's manifest has no single ktrace_rows line"
rec "clone_${k}_ktrace_rows=$kt (data: locks/ktrace-matrix's rows in the lab's own matrix image; stop 3b's images replace them with none)"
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
margs_ref=("${margs[@]}")
margs_lb=()
[ "$(grep -c '^qcc_flags=' "$M")" = 1 ] || stop "clone-ref's manifest has no single qcc_flags line"
read -r -a qflags <<< "$(sed -n 's/^qcc_flags=//p' "$M")"
qcc_args=()
for w in "${qflags[@]}"; do
  if [ "$w" = "-ffile-prefix-map=<repo>=." ]; then
    qcc_args+=("-ffile-prefix-map=$C=.")   # the Makefile's PATHMAP for this checkout
  elif [[ "$w" =~ ^-[A-Za-z0-9_=.+-]+$ ]]; then
    qcc_args+=("$w")
  else
    stop "unexpected qcc flag in clone-ref's manifest: $w"
  fi
done
rec "qcc_flags=${qflags[*]}"

# ---- 2b. A2 (card A2) and the HAM configuration (R346's A5) in the clone's manifest and its stage/
say "2b. A2: the manifest's HAM hashes against the owner's record; the HAM configuration against the commit's"
for spec in "51 /target/qnx/x86_64/usr/sbin/ham ham ham" "53 /target/qnx/x86_64/usr/sbin/hamctrl hamctrl hamctrl" \
            "47 /target/qnx/x86_64/usr/lib/libham.so.2 libham libham.so.2"; do
  set -- $spec
  want=$(hamline "$1" "$2") || stop "line $1 of $HAMREC does not name ...$2 with a SHA-256"
  got=$(manline "$M" "${3}_sha256") || stop "clone-$k's manifest has no single ${3}_sha256 line"
  [ "$got" = "$want" ] || stop "A2: the manifest's ${3}_sha256 is not the hash on line $1 of the owner's record"
  got=$(manhash "$M" "stage/ham/$4") || stop "clone-$k's manifest has no single stage/ham/$4 line"
  [ "$got" = "$want" ] || stop "A2: the manifest's stage/ham/$4 line is not the hash on line $1 of the owner's record"
  [ -f "$C/build/image/stage/ham/$4" ] && [ ! -L "$C/build/image/stage/ham/$4" ] \
    && [ "$(sha256sum -- "$C/build/image/stage/ham/$4" | cut -d' ' -f1)" = "$want" ] \
    || stop "A2: clone-$k's stage/ham/$4 is not the file line $1 of the owner's record names"
  rec "a2_manifest $4 sha256=$want record_line=$1 manifest_key=${3}_sha256 stage=equal"
done
rec "a2_manifest=PASS"
rec "(the manifest's ham_sha256, hamctrl_sha256 and libham_sha256 and its stage/ham/ lines, and the staged files, equal lines 51, 53 and 47 of the owner's record)"
cb=$("$GITB" -C "$C" show "$full:$CONF_SRC" | sha256sum | cut -d' ' -f1)
cm=$(manhash "$M" stage/ham.conf) || stop "clone-$k's manifest has no single stage/ham.conf line"
cs=$(sha256sum -- "$C/build/image/stage/ham.conf" | cut -d' ' -f1)
[ "$cm" = "$cb" ] && [ "$cs" = "$cb" ] || stop "the manifest's or the staged stage/ham.conf is not $CONF_SRC at the commit"
rec "conf_manifest_sha256=$cm"
rec "conf_committed_sha256=$cb ($CONF_SRC, the blob at the commit) conf_staged_sha256=$cs conf_equal=yes"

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

trial_of ref
sed "s/^/ref: /" -- "$R/trial-ref.txt" >> "$MREC"
rec "trial_ref=$trial"
rec "trial=$trial"
say "trial=$trial"

# ---- 4. the row driver, by the clone's qcc command line for lab programs (as T-07's build-t07.sh built t07_rows)
say "4. qcc f8_rows"
mkdir -p -- "$O"
C=$S/clone-ref
L=$LM
filerec f8_rows_src "$C/$DRV_SRC"
hb=$("$GITB" -C "$C" show "$full:$DRV_SRC" | sha256sum | cut -d' ' -f1)
[ "$hb" = "$(sha256sum -- "$C/$DRV_SRC" | cut -d' ' -f1)" ] || stop "clone-ref's $DRV_SRC is not its blob at $full"
rec "f8_rows_src_blob_sha256=$hb (the blob at the commit)"
run_in "$C" qcc-f8_rows sdp "$QCC" "${qcc_args[@]}" -I"$C/target/include" -o "$O/f8_rows" "$DRV_SRC"
filerec f8_rows_bin "$O/f8_rows"
filerec f8_autorun_src "$C/$AUTORUN_SRC"
for s in $SCNS; do filerec "scn_$s" "$C/$E/stop3/scn/$s.scn"; done

# ---- 5. stop 3b's two scratch images
step=5
for x in $IMAGES; do
  say "$step. image $x"
  step=$((step + 1))
  X_=$S/image-$x
  cp -a -- "$C/build/image" "$X_"
  rm -rf -- "${X_:?}/output"
  df_=$X_/local/snippets/data_files.custom
  for want in '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh' \
              '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows' \
              '[uid=0 gid=0 perms=755] crashlab/bin/ham_setup = stage/bin/ham_setup' \
              '[uid=0 gid=0 perms=755] crashlab/bin/ham_launch = stage/bin/ham_launch' \
              '[uid=0 gid=0 type=dir dperms=755] crashlab/ham' \
              '[uid=0 gid=0 perms=755] crashlab/ham/ham = stage/ham/ham' \
              '[uid=0 gid=0 perms=755] crashlab/ham/hamctrl = stage/ham/hamctrl' \
              '[uid=0 gid=0 perms=755] crashlab/ham/libham.so.2 = stage/ham/libham.so.2' \
              '[uid=0 gid=0 perms=444] crashlab/ham.conf = stage/ham.conf' \
              '[uid=0 gid=0 type=dir dperms=755] crashlab/out'; do
    [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
  done
  ! grep -q -e 'crashlab/f8' -e 'f8_rows' -- "$df_" || stop "$x: data_files.custom names stop 3b's files already"
  top=$(cd "$X_" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  [ "$top" = "local stage " ] || stop "$x: the image folder holds $top(local and stage only wanted before mkqnximage)"
  [ -f "$X_/stage/ktrace-rows" ] && [ ! -L "$X_/stage/ktrace-rows" ] || stop "$x: the matrix image has no stage/ktrace-rows"
  [ -f "$X_/stage/autorun.sh" ] && [ ! -L "$X_/stage/autorun.sh" ] || stop "$x: the matrix image has no stage/autorun.sh"
  [ ! -e "$X_/stage/bin/f8_rows" ] && [ ! -e "$X_/stage/f8" ] || stop "$x: stop 3b's files exist in the matrix image"
  cmp -s -- "$X_/stage/policy.txt" "$C/target/secpol/lab-policy.txt" || stop "$x: stage/policy.txt is not the lab's policy"
  cmp -s -- "$X_/stage/ham.conf" "$C/$CONF_SRC" || stop "$x: stage/ham.conf is not $CONF_SRC"
  [ "$(cat "$X_/stage/matrix-ctl")" = "$NAME" ] && [ "$(wc -l < "$X_/stage/matrix-ctl")" = 1 ] \
    || stop "$x: stage/matrix-ctl is not the one line $NAME"
  bins=$(cd "$X_/stage/bin" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  want_bins=$(printf '%s\n' ham_launch ham_setup hog lab_test "$NAME" runner simd | sort | tr '\n' ' ')
  [ "$bins" = "$want_bins" ] || stop "$x: stage/bin holds $bins($want_bins wanted)"
  hams=$(cd "$X_/stage/ham" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  [ "$hams" = "ham hamctrl libham.so.2 " ] || stop "$x: stage/ham holds $hams(ham hamctrl libham.so.2 wanted)"
  mode_rows=$(stat -c %a -- "$X_/stage/ktrace-rows")
  mode_auto=$(stat -c %a -- "$X_/stage/autorun.sh")
  mode_bin=$(stat -c %a -- "$X_/stage/bin/simd")
  mode_data=$(stat -c %a -- "$X_/stage/matrix-ctl")
  chmod u+w -- "$X_/stage/ktrace-rows" "$X_/stage/autorun.sh"
  printf 'none\n' > "$X_/stage/ktrace-rows"
  chmod "$mode_rows" -- "$X_/stage/ktrace-rows"
  cp -- "$C/$AUTORUN_SRC" "$X_/stage/autorun.sh"
  chmod "$mode_auto" -- "$X_/stage/autorun.sh"
  cp -- "$O/f8_rows" "$X_/stage/bin/f8_rows"
  chmod "$mode_bin" -- "$X_/stage/bin/f8_rows"
  mkdir -- "$X_/stage/f8"
  printf '%s\n' "$x" > "$X_/stage/f8/image"
  if [ "$x" = t07bn ]; then printf 'yes\n' > "$X_/stage/f8/run-matrix"; else printf 'no\n' > "$X_/stage/f8/run-matrix"; fi
  cp -- "$C/$E/stop3/rows/$x.txt" "$X_/stage/f8/rows.txt"
  for s in $SCNS; do cp -- "$C/$E/stop3/scn/$s.scn" "$X_/stage/f8/$s.scn"; done
  chmod "$mode_data" -- "$X_/stage/f8"/*
  {
    echo '[uid=0 gid=0 perms=755] crashlab/bin/f8_rows = stage/bin/f8_rows'
    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/f8'
    echo '[uid=0 gid=0 perms=444] crashlab/f8/image = stage/f8/image'
    echo '[uid=0 gid=0 perms=444] crashlab/f8/run-matrix = stage/f8/run-matrix'
    echo '[uid=0 gid=0 perms=444] crashlab/f8/rows.txt = stage/f8/rows.txt'
    for s in $SCNS; do echo "[uid=0 gid=0 perms=444] crashlab/f8/$s.scn = stage/f8/$s.scn"; done
  } >> "$df_"
  cmp -s -- "$X_/stage/bin/f8_rows" "$O/f8_rows" && cmp -s -- "$X_/stage/autorun.sh" "$C/$AUTORUN_SRC" \
    && cmp -s -- "$X_/stage/f8/rows.txt" "$C/$E/stop3/rows/$x.txt" || stop "$x: a staged stop 3b file is not the one built or copied"
  for s in $SCNS; do
    cmp -s -- "$X_/stage/f8/$s.scn" "$C/$E/stop3/scn/$s.scn" || stop "$x: the staged $s.scn is not the committed one"
  done
  [ "$(cat "$X_/stage/ktrace-rows")" = none ] && [ "$(wc -l < "$X_/stage/ktrace-rows")" = 1 ] \
    || stop "$x: stage/ktrace-rows is not the one line none"
  want_d="autorun.sh bin/f8_rows f8 f8/f8-120.scn f8/f8-150.scn f8/f8-180.scn f8/f8v4-150.scn f8/image f8/rows.txt f8/run-matrix ktrace-rows "
  d=$(treediff "$C/build/image/stage" "$X_/stage" | tr '\n' ' ')
  [ "$d" = "$want_d" ] || stop "$x: stage/ differs from clone-ref's in: ${d:-nothing}($want_d wanted)"
  d=$(treediff "$C/build/image/local" "$X_/local" | tr '\n' ' ')
  [ "$d" = "snippets/data_files.custom " ] \
    || stop "$x: local/ differs from clone-ref's in: ${d:-nothing}(snippets/data_files.custom wanted)"
  rec "${x}_vs_clone_image=$want_d+ local/snippets/data_files.custom (every other file of stage/ and local/ equal to clone-ref's, by content, type and mode; output/ left out, made again)"
  for f in "$X_"/stage/bin/*; do filerec "${x}_staged_bin_${f##*/}" "$f"; done
  for f in "$X_"/stage/ham/*; do filerec "${x}_staged_ham_${f##*/}" "$f"; done
  filerec "${x}_staged_conf" "$X_/stage/ham.conf"
  filerec "${x}_staged_autorun" "$X_/stage/autorun.sh"
  filerec "${x}_staged_rows" "$X_/stage/f8/rows.txt"
  filerec "${x}_staged_run_matrix" "$X_/stage/f8/run-matrix"
  filerec "${x}_staged_ktrace_rows" "$X_/stage/ktrace-rows"
  filerec "${x}_staged_matrix_ctl" "$X_/stage/matrix-ctl"
  filerec "${x}_staged_policy" "$X_/stage/policy.txt"
  filerec "${x}_staged_data_files.custom" "$df_"
  rec "${x}_ktrace_rows=none"
  rec "${x}_controller=$NAME"
  rec "${x}_conf_sha256=$(sha256sum -- "$X_/stage/ham.conf" | cut -d' ' -f1)"
  run_in "$X_" "mkqnximage-$x" mki "$MKQNXIMAGE" "${margs_ref[@]}"
  filerec "${x}_ifs" "$X_/output/ifs.bin"
  filerec "${x}_vmdk" "$X_/output/disk-qemu.vmdk"
  filerec "${x}_disk" "$X_/output/disk-qemu"
  ext=$(cd "$X_" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "$x: vmdk_extents.py failed"
  [ "$ext" = output/disk-qemu ] || stop "the $x vmdk names data file(s) other than output/disk-qemu: $ext"
  rec "${x}_vmdk_extents=$ext"
done

# ---- the two images against each other (stage/ and local/)
say "$step. the two images differ only in stage/f8's image, run-matrix and rows.txt"
d=$(treediff "$S/image-t07bn/stage" "$S/image-t07bt/stage" | tr '\n' ' ')
[ "$d" = "f8/image f8/rows.txt f8/run-matrix " ] || stop "image-t07bn/stage and image-t07bt/stage differ in: ${d:-nothing}"
d=$(treediff "$S/image-t07bn/local" "$S/image-t07bt/local" | tr '\n' ' ')
[ -z "$d" ] || stop "image-t07bn/local and image-t07bt/local differ in: $d"
rec "t07bn_t07bt_images_differ=$(treediff "$S/image-t07bn/stage" "$S/image-t07bt/stage" | tr '\n' ' ')"
rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_t07b=OK"
say "done: trial=$trial; record $(tilde "$MREC") sha256 $(sha256sum "$MREC" | cut -d' ' -f1)"

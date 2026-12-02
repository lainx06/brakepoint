#!/bin/bash
# build-e3b.sh: throwaway, not product code (T-07b stop 1b; card scope 1; plan sections 2.5-2.8 with R332, R334, R340
# and R342: block B, E3). The owner's one build before block B (R317 item 2), in the Ubuntu terminal app (not VS Code's:
# R43), from the repository root, with the SDP loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`:
# qnxsdp-env.sh sets it, R301), Docker Desktop quit, and the repository clean at the stop's commit:
#   bash docs/evidence/T-07b/build-e3b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3b.sh
# It is docs/evidence/T-07b/build-e3a.sh (block A's build) with block B's inputs: the same clone, lab build,
# unchanged-image trial (its function trial_of, byte for byte: S-02's build-q4b.sh lines 269-445), E3 programs and HAM
# files; block B's are the row list e3/rows-e3.txt, the policy part e3/e3-type-b.txt (R340's P1, checked against
# read-stop.md lines 159-196, then R342's two statements), and the one image e3, whose mkqnximage command line is
# the clone manifest's own, unchanged (--secpol=secure: the policy is enforced). It never changes the repository and
# starts no QEMU. Everything
# goes under ~/t07b-scratch/e3b/ (refused if it exists):
#   clone-ref/    a git clone of this repository at <commit>, built as `make matrix` builds before its QEMU run
#                 (make target, make matrix-ctl CTRL=target/controllers/reference.c NAME=reference, make image
#                 PROFILE=matrix), unchanged
#   image-trial-ref/, trial-cmp-ref/  the unchanged-image trial (the scratch image is trusted only after a rebuild of
#                 the unchanged image equals the clone's, R299 Q2, R302, R304, R312)
#   driver/       e3_rows (docs/evidence/T-07b/e3/e3_rows.c, with -lham) and e3_launch (e3_launch.c), by the clone
#                 manifest's qcc command line for lab programs; copies of the SDP's ham, hamctrl and libham.so.2, each
#                 hash equal to its line (51, 53, 47) of docs/evidence/T-07b/ham-install-20261201.txt (A2, plan 2.8);
#                 policy-copy.txt: target/secpol/lab-policy.txt byte for byte, then
#                 docs/evidence/T-07b/e3/e3-type-b.txt;
#                 e3-part-statements.txt: that part's statements, comments set aside (checked in step 4)
#   image-e3/     a copy of the clone's image folder with output/ removed and exactly these changes: stage/autorun.sh =
#                 e3/e3_autorun.sh; stage/bin/ gaining e3_rows, e3_launch, ham and hamctrl; stage/lib/libham.so.2;
#                 stage/e3/ (image: e3; rows.txt: e3/rows-e3.txt; e3-ham.conf: e3/e3-ham.conf); stage/policy.txt =
#                 the policy copy; local/snippets/data_files.custom gaining the lines that put them on the disk; then
#                 mkqnximage with the clone manifest's own command line, no word changed
#   records/build-e3b.txt  the record: every command line, every input's and output's SHA-256 and size
#                 ("file <role> <path under ~/t07b-scratch/e3b> sha256=<hex> bytes=<n>"), the tool versions, the A2
#                 lines, the trial's lines, trial=SAME or trial=DIFFERS, and build_e3b=OK last
# The image is E3's (R328 item 1): block B's three rows, read by docs/evidence/T-07b/e3/readout.py.
# Steps stop at the first failure ("build_e3b=STOPPED ..." in the record). Each make, qcc, mkqnximage and dumpifs runs
# with an environment built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full
# path (R270); no make is run with -n.
set -uo pipefail
S=$HOME/t07b-scratch/e3b
R=$S/records
MREC=$R/build-e3b.txt
REC=$MREC
LM=$R/build-e3b-logs
L=$LM
O=$S/driver
GITB=/usr/bin/git
E3=docs/evidence/T-07b/e3
DRV_SRC=$E3/e3_rows.c
LAUNCH_SRC=$E3/e3_launch.c
AUTORUN_SRC=$E3/e3_autorun.sh
CONF_SRC=$E3/e3-ham.conf
ROWS_SRC=$E3/rows-e3.txt
TYPE_SRC=$E3/e3-type-b.txt
P1_SRC=docs/evidence/T-07b/read-stop.md
HAMREC=docs/evidence/T-07b/ham-install-20261201.txt
IMAGES="e3"
NAME=reference
CTRL=target/controllers/reference.c
say() { echo "build-e3b: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-e3b: STOPPED: $*"
  if [ -f "$REC" ] && [ "$REC" != "$MREC" ]; then rec "build_e3b=STOPPED $*"; fi
  if [ -f "$MREC" ]; then printf '%s\n' "build_e3b=STOPPED $*" >> "$MREC"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/t07b-scratch/e3b)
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

# ---- checks before anything is made
[ -f docs/evidence/T-07b/build-e3b.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/T-07b/build-e3b.sh <commit>"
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
HAM_BIN=$QNX_TARGET/x86_64/usr/sbin/ham
HAMCTRL_BIN=$QNX_TARGET/x86_64/usr/sbin/hamctrl
LIBHAM=$QNX_TARGET/x86_64/usr/lib/libham.so.2
for t in "$MAKE_SDP" "$QCC" "$GCC" "$DUMPIFS" "$MKQNXIMAGE"; do
  [ -f "$t" ] && [ -x "$t" ] || stop "$(tilde "$t") is missing"
done
for f in "$CTRL" target/runner/hog.c "$DRV_SRC" "$LAUNCH_SRC" "$AUTORUN_SRC" "$CONF_SRC" "$ROWS_SRC" "$TYPE_SRC" \
         "$P1_SRC" "$HAMREC" target/secpol/lab-policy.txt; do
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
# A2 (plan 2.8): each SDP file a plain file whose SHA-256 is the one on its line of the owner's record, that line naming
# the same path under the SDP's target folder (the record's lines name the owner's own path; only the part from
# /target/qnx/ on is compared, so no home path is written)
hamline() {   # hamline LINE SUFFIX: the SHA-256 on the record's line LINE if that line ends with SUFFIX; else status 1
  python3 -I -c 'import re, sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
n, suffix = int(sys.argv[2]), sys.argv[3]
m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
if m is None or not m.group(2).endswith(suffix):
    sys.exit(1)
print(m.group(1))' "$HAMREC" "$1" "$2"
}
a2_ok=1
for spec in "51 /target/qnx/x86_64/usr/sbin/ham $HAM_BIN" "53 /target/qnx/x86_64/usr/sbin/hamctrl $HAMCTRL_BIN" \
            "47 /target/qnx/x86_64/usr/lib/libham.so.2 $LIBHAM"; do
  set -- $spec
  want=$(hamline "$1" "$2") || stop "line $1 of $HAMREC does not name ...$2 with a SHA-256"
  [ -f "$3" ] && [ ! -L "$3" ] || stop "$(tilde "$3") is missing or not a plain file"
  [ "$(sha256sum -- "$3" | cut -d' ' -f1)" = "$want" ] || { a2_ok=0; stop "A2: $(tilde "$3") is not the file line $1 of the owner's record names"; }
done
[ "$a2_ok" = 1 ] || stop "A2 failed"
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
rec "build-e3b: T-07b stop 1b owner build, block B's E3 image (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "script_sha256=$(sha256sum docs/evidence/T-07b/build-e3b.sh | cut -d' ' -f1)"
rec "trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"
rec "a2_record=$HAMREC sha256=$(sha256sum "$HAMREC" | cut -d' ' -f1)"
for spec in "51 ham $HAM_BIN" "53 hamctrl $HAMCTRL_BIN" "47 libham.so.2 $LIBHAM"; do
  set -- $spec
  rec "a2_sdp $2 $(tilde "$3") sha256=$(sha256sum -- "$3" | cut -d' ' -f1) bytes=$(stat -c %s -- "$3") record_line=$1 equal=yes"
done
rec "a2_sdp=PASS"
rec "(the three SDP files equal their lines of the owner's record; the staged copies are checked in step 5)"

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
for b in simd runner lab_test hog "$NAME"; do
  h=$(manhash "$M" "stage/bin/$b") || stop "clone-$k's manifest has no single stage/bin/$b line"
  rec "manifest_stage_bin_$b=$h"
done
kt=$(manline "$M" ktrace_rows) || stop "clone-$k's manifest has no single ktrace_rows line"
rec "clone_${k}_ktrace_rows=$kt (data: locks/ktrace-matrix's rows in the lab's own matrix image; E3's image keeps them: lab_test does not run there)"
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

# ---- 4. E3's two programs, by the clone's qcc command line for lab programs (as build-t07.sh built t07_rows); the
# SDP's HAM files copied; the policy copy
say "4. qcc e3_rows (-lham), e3_launch; ham, hamctrl, libham.so.2; the policy copy"
mkdir -p -- "$O"
C=$S/clone-ref
L=$LM
for src in "$DRV_SRC" "$LAUNCH_SRC" "$AUTORUN_SRC" "$CONF_SRC" "$ROWS_SRC" "$TYPE_SRC" "$P1_SRC"; do
  hb=$("$GITB" -C "$C" show "$full:$src" | sha256sum | cut -d' ' -f1)
  [ "$hb" = "$(sha256sum -- "$C/$src" | cut -d' ' -f1)" ] || stop "clone-ref's $src is not its blob at $full"
  b=${src##*/}
  filerec "src_$b" "$C/$src"
done
run_in "$C" qcc-e3_rows sdp "$QCC" "${qcc_args[@]}" -o "$O/e3_rows" "$DRV_SRC" -lham
filerec e3_rows_bin "$O/e3_rows"
run_in "$C" qcc-e3_launch sdp "$QCC" "${qcc_args[@]}" -o "$O/e3_launch" "$LAUNCH_SRC"
filerec e3_launch_bin "$O/e3_launch"
cp -- "$HAM_BIN" "$O/ham"
cp -- "$HAMCTRL_BIN" "$O/hamctrl"
cp -- "$LIBHAM" "$O/libham.so.2"
for spec in "51 /target/qnx/x86_64/usr/sbin/ham ham" "53 /target/qnx/x86_64/usr/sbin/hamctrl hamctrl" \
            "47 /target/qnx/x86_64/usr/lib/libham.so.2 libham.so.2"; do
  set -- $spec
  want=$(hamline "$1" "$2") || stop "line $1 of $HAMREC does not name ...$2 with a SHA-256"
  [ "$(sha256sum -- "$O/$3" | cut -d' ' -f1)" = "$want" ] || stop "A2: the copy driver/$3 is not the file line $1 of the owner's record names"
  filerec "sdp_$3" "$O/$3"
done
lines_lab=$(wc -l < "$C/target/secpol/lab-policy.txt")
cat -- "$C/target/secpol/lab-policy.txt" "$C/$TYPE_SRC" > "$O/policy-copy.txt"
filerec lab_policy_src "$C/target/secpol/lab-policy.txt"
filerec policy_copy "$O/policy-copy.txt"
[ "$lines_lab" = 501 ] || stop "target/secpol/lab-policy.txt has $lines_lab lines, not the 501 plan section 2.3 names"
head -n "$lines_lab" -- "$O/policy-copy.txt" | cmp -s -- - "$C/target/secpol/lab-policy.txt" \
  || stop "the policy copy's first $lines_lab lines are not the lab's file"
! grep -q 'default__ham' "$C/target/secpol/lab-policy.txt" || stop "the lab policy names default__ham already"
# R340's P1 and R342's two statements: the part after the lab's lines is e3-type-b.txt, 47 lines: a 7-line header,
# read-stop.md lines 159-196 byte for byte (P1), then exactly R342's two statements, each with a comment naming R342.
# Its statements (comments set aside) hold exactly R340's types and derive rules and no rule whose subject is default
# or default__ctl (R340: nothing for default__ctl, no rule on default); a plant device is named only in R342's two
# statements (R342 amends R340's "nothing naming a plant device" for exactly those two).
R342_A='allow default__ham default:sim_motor { write };'
R342_B='allow default__ham__run default:sim_motor { write };'
[ "$(wc -l < "$C/$TYPE_SRC")" = 47 ] \
  && cmp -s -- <(sed -n '8,45p' -- "$C/$TYPE_SRC") <(sed -n '159,196p' -- "$C/$P1_SRC") \
  || stop "$TYPE_SRC has not 47 lines, or its lines 8-45 are not $P1_SRC lines 159-196 (R340's P1)"
[ "$(sed -n '46,47p' -- "$C/$TYPE_SRC" | sed -E 's/[[:space:]]*#.*$//')" = "$R342_A"$'\n'"$R342_B" ] \
  && [ "$(sed -n '46,47p' -- "$C/$TYPE_SRC" | grep -c -E '[[:space:]]#.*R342')" = 2 ] \
  || stop "$TYPE_SRC's lines 46-47 are not R342's two statements, each with a comment naming R342"
tail -n "+$((lines_lab + 1))" -- "$O/policy-copy.txt" | sed -E 's/[[:space:]]*#.*$//' | grep -v -E '^[[:space:]]*$' \
  > "$O/e3-part-statements.txt"
for want in 'type default__ham;' 'type default__ham__run;' 'derive_type default ham default__ham;' \
            'derive_type default__ham run default__ham__run;' 'derive_type default__ham__run ctl default__ctl;'; do
  [ "$(grep -c -x -F -- "$want" "$O/e3-part-statements.txt")" = 1 ] || stop "the E3 part has not exactly one statement '$want'"
done
[ "$(grep -c -E '^(type|derive_type) ' "$O/e3-part-statements.txt")" = 5 ] \
  || stop "the E3 part has a type or derive_type statement other than R340's five"
! grep -q -E '^allow[a-z_]* (default|default__ctl)[ {]' "$O/e3-part-statements.txt" \
  || stop "the E3 part has a rule whose subject is default or default__ctl"
filerec e3_part_statements "$O/e3-part-statements.txt"
part="R340's P1 and R342's two statements: $TYPE_SRC lines 8-45 = $P1_SRC lines 159-196, lines 46-47 = R342's"
rec "e3_part=$part; statements: $(wc -l < "$O/e3-part-statements.txt") lines"
checks="types default__ham and default__ham__run, R340's three derive rules, no rule on default or default__ctl"
rec "e3_part_checks=$checks, a plant device only in R342's two statements"
! tail -n "+$((lines_lab + 1))" -- "$O/policy-copy.txt" | head -n -2 \
  | grep -q -e sim_motor -e sim_ctl -e sim_log -e sim_lidar -e '/dev/sim' \
  || stop "the E3 part names a plant device outside R342's two statements"
[ "$(grep -c -e sim_ -e '/dev/sim' "$O/e3-part-statements.txt")" = 2 ] \
  && [ "$(grep -c -x -F -e "$R342_A" -e "$R342_B" "$O/e3-part-statements.txt")" = 2 ] \
  || stop "the E3 part's statements name a plant device other than in R342's two statements"
rec "policy_copy_lines=$(wc -l < "$O/policy-copy.txt") lab_lines=$lines_lab (the lab's file byte for byte, then $TYPE_SRC)"

# ---- 5. the E3 image e3 (the clone's mkqnximage command line unchanged: --secpol=secure, the policy enforced; the
# policy copy, E3's files)
largs=("${margs_ref[@]}")
nsec=$(printf '%s\n' "${margs_ref[@]}" | grep -c -x -e '--secpol=secure')
[ "$nsec" = 1 ] || stop "the clone's mkqnximage command line has not exactly one --secpol=secure ($nsec)"
[ "$(printf '%s\n' "${margs_ref[@]}" | grep -c -e '^--secpol=')" = 1 ] \
  || stop "the clone's mkqnximage command line has another --secpol= word"
[ "$(printf '%s\n' "${margs_ref[@]}" | grep -c -x -e '--policy=stage/policy.txt')" = 1 ] \
  || stop "the clone's mkqnximage command line has not exactly one --policy=stage/policy.txt"
rec "e3_mkqnximage_args=${largs[*]} (the clone's, no word changed: the policy enforced)"
step=5
for x in $IMAGES; do
  say "$step. image $x"
  step=$((step + 1))
  E=$S/image-$x
  cp -a -- "$C/build/image" "$E"
  rm -rf -- "${E:?}/output"
  df_=$E/local/snippets/data_files.custom
  for want in '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh' \
              '[uid=0 gid=0 perms=755] crashlab/bin/hog = stage/bin/hog'; do
    [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
  done
  ! grep -q -e 'e3_' -e 'crashlab/lib' -e 'crashlab/e3' -e 'ham' -- "$df_" || stop "$x: data_files.custom names E3's files already"
  top=$(cd "$E" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  [ "$top" = "local stage " ] || stop "$x: the image folder holds $top(local and stage only wanted before mkqnximage)"
  [ -f "$E/stage/autorun.sh" ] && [ ! -L "$E/stage/autorun.sh" ] || stop "$x: the matrix image has no stage/autorun.sh"
  [ ! -e "$E/stage/lib" ] && [ ! -e "$E/stage/e3" ] || stop "$x: stage/lib or stage/e3 exists in the matrix image"
  cmp -s -- "$E/stage/policy.txt" "$C/target/secpol/lab-policy.txt" || stop "$x: stage/policy.txt is not the lab's policy"
  [ "$(cat "$E/stage/matrix-ctl")" = "$NAME" ] && [ "$(wc -l < "$E/stage/matrix-ctl")" = 1 ] \
    || stop "$x: stage/matrix-ctl is not the one line $NAME"
  bins=$(cd "$E/stage/bin" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
  want_bins=$(printf '%s\n' hog lab_test "$NAME" runner simd | sort | tr '\n' ' ')
  [ "$bins" = "$want_bins" ] || stop "$x: stage/bin holds $bins($want_bins wanted)"
  mode_auto=$(stat -c %a -- "$E/stage/autorun.sh")
  mode_bin=$(stat -c %a -- "$E/stage/bin/simd")
  mode_data=$(stat -c %a -- "$E/stage/matrix-ctl")
  mode_pol=$(stat -c %a -- "$E/stage/policy.txt")
  chmod u+w -- "$E/stage/autorun.sh" "$E/stage/policy.txt"
  cp -- "$C/$AUTORUN_SRC" "$E/stage/autorun.sh"
  chmod "$mode_auto" -- "$E/stage/autorun.sh"
  cp -- "$O/policy-copy.txt" "$E/stage/policy.txt"
  chmod "$mode_pol" -- "$E/stage/policy.txt"
  for b in e3_rows e3_launch ham hamctrl; do
    cp -- "$O/$b" "$E/stage/bin/$b"
    chmod "$mode_bin" -- "$E/stage/bin/$b"
  done
  mkdir -- "$E/stage/lib" "$E/stage/e3"
  cp -- "$O/libham.so.2" "$E/stage/lib/libham.so.2"
  chmod "$mode_bin" -- "$E/stage/lib/libham.so.2"
  printf '%s\n' "$x" > "$E/stage/e3/image"
  cp -- "$C/$ROWS_SRC" "$E/stage/e3/rows.txt"
  cp -- "$C/$CONF_SRC" "$E/stage/e3/e3-ham.conf"
  chmod "$mode_data" -- "$E/stage/e3"/*
  {
    echo '[uid=0 gid=0 perms=755] crashlab/bin/e3_rows = stage/bin/e3_rows'
    echo '[uid=0 gid=0 perms=755] crashlab/bin/e3_launch = stage/bin/e3_launch'
    echo '[uid=0 gid=0 perms=755] crashlab/bin/ham = stage/bin/ham'
    echo '[uid=0 gid=0 perms=755] crashlab/bin/hamctrl = stage/bin/hamctrl'
    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/lib'
    echo '[uid=0 gid=0 perms=755] crashlab/lib/libham.so.2 = stage/lib/libham.so.2'
    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/e3'
    echo '[uid=0 gid=0 perms=444] crashlab/e3/image = stage/e3/image'
    echo '[uid=0 gid=0 perms=444] crashlab/e3/rows.txt = stage/e3/rows.txt'
    echo '[uid=0 gid=0 perms=444] crashlab/e3/e3-ham.conf = stage/e3/e3-ham.conf'
  } >> "$df_"
  for b in e3_rows e3_launch ham hamctrl; do
    cmp -s -- "$E/stage/bin/$b" "$O/$b" || stop "$x: stage/bin/$b is not the one built or copied"
  done
  cmp -s -- "$E/stage/lib/libham.so.2" "$O/libham.so.2" && cmp -s -- "$E/stage/autorun.sh" "$C/$AUTORUN_SRC" \
    && cmp -s -- "$E/stage/e3/rows.txt" "$C/$ROWS_SRC" && cmp -s -- "$E/stage/e3/e3-ham.conf" "$C/$CONF_SRC" \
    && cmp -s -- "$E/stage/policy.txt" "$O/policy-copy.txt" || stop "$x: a staged E3 file is not the one built or copied"
  want_d="autorun.sh bin/e3_launch bin/e3_rows bin/ham bin/hamctrl e3 e3/e3-ham.conf e3/image e3/rows.txt lib lib/libham.so.2 policy.txt "
  d=$(treediff "$C/build/image/stage" "$E/stage" | tr '\n' ' ')
  [ "$d" = "$want_d" ] || stop "$x: stage/ differs from clone-ref's in: ${d:-nothing}($want_d wanted)"
  d=$(treediff "$C/build/image/local" "$E/local" | tr '\n' ' ')
  [ "$d" = "snippets/data_files.custom " ] \
    || stop "$x: local/ differs from clone-ref's in: ${d:-nothing}(snippets/data_files.custom wanted)"
  rec "${x}_vs_clone_image=$want_d+ local/snippets/data_files.custom (every other file of stage/ and local/ equal to clone-ref's, by content, type and mode; output/ left out, made again)"
  for f in "$E"/stage/bin/*; do filerec "${x}_staged_bin_${f##*/}" "$f"; done
  filerec "${x}_staged_lib_libham.so.2" "$E/stage/lib/libham.so.2"
  filerec "${x}_staged_autorun" "$E/stage/autorun.sh"
  filerec "${x}_staged_rows" "$E/stage/e3/rows.txt"
  filerec "${x}_staged_conf" "$E/stage/e3/e3-ham.conf"
  filerec "${x}_staged_image_name" "$E/stage/e3/image"
  filerec "${x}_staged_matrix_ctl" "$E/stage/matrix-ctl"
  filerec "${x}_staged_policy" "$E/stage/policy.txt"
  filerec "${x}_staged_data_files.custom" "$df_"
  rec "${x}_controller=$NAME"
  rec "${x}_secpol=secure"
  run_in "$E" "mkqnximage-$x" mki "$MKQNXIMAGE" "${largs[@]}"
  filerec "${x}_ifs" "$E/output/ifs.bin"
  filerec "${x}_vmdk" "$E/output/disk-qemu.vmdk"
  filerec "${x}_disk" "$E/output/disk-qemu"
  ext=$(cd "$E" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "$x: vmdk_extents.py failed"
  [ "$ext" = output/disk-qemu ] || stop "the $x vmdk names data file(s) other than output/disk-qemu: $ext"
  rec "${x}_vmdk_extents=$ext"
done
rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_e3b=OK"
say "done: trial=$trial; record $(tilde "$MREC") sha256 $(sha256sum "$MREC" | cut -d' ' -f1)"

#!/bin/bash
# build-t12b-c2.sh: throwaway, not product code (T-12b, NEXT 127 item 2; R403 item 2, Q-14c-2 (a): block C2 "built
# and run as block C was (R370, R372; the mutants by R402 item 2's route)"). The owner's build of block C2's scratch
# image, in the Ubuntu terminal app (not VS Code's: R43), from the repository root, with the SDP loaded
# (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`: qnxsdp-env.sh sets it, R301), Docker Desktop quit,
# and the repository clean at the commit:
#   bash docs/evidence/T-12b/build-t12b-c2.sh HEAD && tools/loop/run-block.sh docs/evidence/T-12b/block-t12b-c2.sh
# (the block needs no SDP; it runs only once the lead lists it in _lead/APPROVED.txt).
# It is block C's docs/evidence/T-12b/build-t12b-c.sh with block C2's names (scratch folder block-c2, image t12bc2,
# record build-t12b-c2.txt ending build_t12b_c2=OK) and block C2's autorun; every step is block C's. Block C's header:
# unchanged-image trial (its function trial_of, byte for byte: S-02's build-q4b.sh lines 269-445) and image step, on
# the lab profile's build (`make target`, `make image PROFILE=lab`, with every program of the build in stage/bin,
# reference, logblock and hog among them, and the lab's policy, unchanged since T-11). Block C's changes to the image are
# the autorun docs/evidence/T-12b/t12b_c2_autorun.sh, the scenarios target/tests/fixtures-t12b/*.scn, staged in a folder
# of that name, where the autorun's rows read them (fixtures/f0, f1, f2, f3 and f5.scn, which other rows read, are the
# lab image's own), and the two deliberate mutations of target/tests/mutants-t12b/ (R394 item 14, R401 item 1): no lab
# build compiles them, so step 3b copies their sources into a second scratch clone's target/tests/, commits them there
# (that clone only), runs the lab's own `make target` there (the SDP's make, the lab's qcc rule and flags) and step 4
# stages only those two programs from it, in this image only. There is no row driver to build and no HAM check (no
# block C row starts HAM). It never changes the repository and starts no QEMU. Everything goes under
# ~/t12b-scratch/block-c2/ (refused if it exists):
#   clone-ref/    a git clone of this repository at <commit>, built as the lab builds it (make target, make image
#                 PROFILE=lab), unchanged
#   image-trial-ref/, trial-cmp-ref/  the unchanged-image trial (S-02's build-q4b.sh lines 269-445, its function
#                 trial_of, byte for byte: the scratch image is trusted only after a rebuild of the unchanged image
#                 equals the clone's, R299 Q2, R302, R304, R312)
#   clone-mut/    a second git clone at <commit>, with target/tests/mutants-t12b/standstill.c and quit_after_speed.c
#                 copied into its target/tests/ and committed there (a commit of that clone only, on <commit>, adding
#                 the two copies and nothing else: the lab's make target refuses a file under target/ that is not
#                 HEAD's blob), built by `make target` (no image)
#   image-t12bc2/  a copy of clone-ref's image folder with output/ removed and exactly these changes:
#                 stage/autorun.sh = docs/evidence/T-12b/t12b_c2_autorun.sh; stage/fixtures-t12b/ added (the committed
#                 scenarios); stage/bin/standstill and stage/bin/quit_after_speed from clone-mut's build;
#                 local/snippets/data_files.custom gaining the lines that put them on the disk; then mkqnximage with
#                 the clone manifest's own command line
#   records/build-t12b-c2.txt  the record: every command line, every input's and output's SHA-256 and size
#                 ("file <role> <path under ~/t12b-scratch/block-c2> sha256=<hex> bytes=<n>"), the tool versions, the
#                 policy's lines, the trial's lines, trial=SAME or trial=DIFFERS, and build_t12b_c2=OK last
#   records/clone-ref-deploy-manifest.txt  a copy of the clone's manifest (the readout reads it)
# Steps stop at the first failure ("build_t12b_c2=STOPPED ..." in the record). Each make and mkqnximage runs with an
# environment built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full path
# (R270); no make is run with -n.
set -uo pipefail
S=$HOME/t12b-scratch/block-c2
R=$S/records
MREC=$R/build-t12b-c2.txt
REC=$MREC
LM=$R/build-t12b-c2-logs
L=$LM
GITB=/usr/bin/git
E=docs/evidence/T-12b
AUTORUN_SRC=$E/t12b_c2_autorun.sh
POLICY_SRC=target/secpol/lab-policy.txt
T11_LINE='allow_attach default { /dev/sim/scan };'
FT12B="lb-d0 lb-d30 lb-d60 lb-d100 qs-2d f7-person"
LABF="f0 f1 f2 f3 f5"   # the lab image's own fixtures block C's other rows read
PROGS="simd runner reference logblock hog"
MUTS="quit_after_speed standstill"
x=t12bc2
say() { echo "build-t12b-c2: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-t12b-c2: STOPPED: $*"
  if [ -f "$REC" ] && [ "$REC" != "$MREC" ]; then rec "build_t12b_c2=STOPPED $*"; fi
  if [ -f "$MREC" ]; then printf '%s\n' "build_t12b_c2=STOPPED $*" >> "$MREC"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/t12b-scratch/block-c2)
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
[ -f docs/evidence/T-12b/build-t12b-c2.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/T-12b/build-t12b-c2.sh <commit>"
full=$("$GITB" rev-parse --verify "$1^{commit}" 2>/dev/null) || stop "$1 is not a commit"
[ "$full" = "$("$GITB" rev-parse HEAD)" ] || stop "the commit must be HEAD (the step's commit)"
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
for f in "$AUTORUN_SRC" "$POLICY_SRC" target/tests/mutants-t12b/standstill.c target/tests/mutants-t12b/quit_after_speed.c \
         target/controllers/logblock.c target/controllers/reference.c target/runner/hog.c; do
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
for f in $(for s in $FT12B; do echo "target/tests/fixtures-t12b/$s.scn"; done) \
         $(for s in $LABF; do echo "target/tests/fixtures/$s.scn"; done); do
  [ "$("$GITB" ls-files -- "$f")" = "$f" ] && [ -s "$f" ] || stop "$f is not tracked at HEAD (or is empty)"
done
[ "$("$GITB" ls-files -- target/tests/fixtures-t12b | wc -l)" = 6 ] || stop "target/tests/fixtures-t12b is not six files"
[ "$("$GITB" ls-files -- target/tests/mutants-t12b | wc -l)" = 2 ] || stop "target/tests/mutants-t12b is not two files"
for b in $MUTS; do
  [ ! -e "target/tests/$b.c" ] || stop "target/tests/$b.c exists: the lab's build would compile it (R401 item 1)"
done
[ "$(tail -n 1 "$POLICY_SRC")" = "$T11_LINE" ] || stop "$POLICY_SRC's last line is not T-11's part's statement"
[ ! -e "$S" ] || stop "$(tilde "$S") exists already (rename it to repeat)"
mkdir -p -- "$HOME/t12b-scratch"
avail_kb=$(df -Pk "$HOME/t12b-scratch" | awk 'NR == 2 {print $4}')
mem_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$avail_kb" -ge $((10 * 1024 * 1024)) ] || stop "less than 10 GiB free under ~/t12b-scratch"
[ "$mem_kb" -ge $((2 * 1024 * 1024)) ] || stop "less than 2 GiB of memory available"
sdpenv=(env -i "HOME=$HOME" "PATH=$PATH" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C
  PYTHONDONTWRITEBYTECODE=1)
mkpath=$QNX_HOST/usr/bin:/usr/bin:/bin   # the Makefile's MKQNXIMAGE_PATH
mkienv=(env -i "HOME=$HOME" "PATH=$mkpath" "QNX_HOST=$QNX_HOST" "QNX_TARGET=$QNX_TARGET"
  "QNX_CONFIGURATION=$QNX_CONFIGURATION" "QNX_CONFIGURATION_EXCLUSIVE=$QNX_CONFIGURATION_EXCLUSIVE" LC_ALL=C)

mkdir -p -- "$S" "$R" "$LM" "$LM/ref"
: > "$MREC"
rec "build-t12b-c2: T-12b owner build, block C2's scratch image (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "script_sha256=$(sha256sum docs/evidence/T-12b/build-t12b-c2.sh | cut -d' ' -f1)"
rec "trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"

# ---- 1. the scratch clone
k=ref
C=$S/clone-$k
say "1. clone-$k at ${full:0:12}"
run_in "$PWD" "clone-$k" none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
run_in "$C" "checkout-$k" none "$GITB" checkout -q --detach "$full"
[ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "clone-$k is not at $full"
[ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "clone-$k is not clean"
rec "clone_${k}_head=$full clone_${k}_clean=yes"

# ---- 2. the lab's own build of the clone's lab image, unchanged (the plan's step 5 builds)
say "2. make target, make image PROFILE=lab (clone-$k)"
run_in "$C" "make-target-$k" sdp "$MAKE_SDP" target
run_in "$C" "make-image-$k" sdp "$MAKE_SDP" image PROFILE=lab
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
[ "$(grep -c '^profile=lab$' "$M")" = 1 ] || stop "clone-$k's manifest is not profile=lab"
for b in $PROGS; do
  h=$(manhash "$M" "stage/bin/$b") || stop "clone-$k's manifest has no single stage/bin/$b line"
  rec "manifest_stage_bin_$b=$h"
done
for f in autorun.sh policy.txt $(for s in $LABF; do echo "fixtures/$s.scn"; done); do
  h=$(manhash "$M" "stage/$f") || stop "clone-$k's manifest has no single stage/$f line"
  rec "manifest_stage_$f=$h"
done
pre='mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage '
[ "$(grep -c '^mkqnximage_cmd=' "$M")" = 1 ] || stop "clone-$k's manifest has no single mkqnximage_cmd line"
mline=$(grep '^mkqnximage_cmd=' "$M")
[[ "$mline" == "$pre"* ]] || stop "clone-$k's manifest's mkqnximage_cmd is not in the Makefile's form"
read -r -a margs <<< "${mline#"$pre"}"
[ "${#margs[@]}" -ge 1 ] || stop "clone-$k's manifest's mkqnximage_cmd has no arguments"
for w in "${margs[@]}"; do
  [[ "$w" =~ ^--[a-z-]+(=[A-Za-z0-9_./-]+)?$ ]] || stop "unexpected mkqnximage argument in clone-$k's manifest: $w"
done
printf '%s\n' "${margs[@]}" | grep -qx -- '--secpol=secure' \
  || stop "clone-$k's mkqnximage_cmd does not enforce the policy (--secpol=secure)"
rec "mkqnximage_args_$k=${margs[*]}"
margs_ref=("${margs[@]}")
margs_lb=()

# ---- 2b. the policy with T-11's part (R366 item 11): the staged policy is the committed file (whose last line, T-11's
# statement, was checked before anything was made), which the image's build compiled (mkqnximage --secpol=secure
# --policy=stage/policy.txt exited 0 above)
say "2b. the staged policy is $POLICY_SRC at the commit, ending with T-11's part"
pb=$("$GITB" -C "$C" show "$full:$POLICY_SRC" | sha256sum | cut -d' ' -f1)
pm=$(manhash "$M" stage/policy.txt) || stop "clone-$k's manifest has no single stage/policy.txt line"
ps_=$(sha256sum -- "$C/build/image/stage/policy.txt" | cut -d' ' -f1)
[ "$pm" = "$pb" ] && [ "$ps_" = "$pb" ] \
  || stop "the manifest's or the staged stage/policy.txt is not $POLICY_SRC at the commit"
rec "policy_committed_sha256=$pb ($POLICY_SRC, the blob at the commit) policy_manifest_sha256=$pm" \
  "policy_staged_sha256=$ps_ policy_equal=yes"
rec "policy_lines=$(wc -l < "$C/build/image/stage/policy.txt") policy_last_line=$T11_LINE"
rec "policy_compiled=yes (make-image-$k rc 0 with --secpol=secure --policy=stage/policy.txt)"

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

# ---- 3b. the two mutants (R401 item 1): a second clone at the commit, the two sources copied into its target/tests/
# and committed in that clone only (the lab's make target refuses a file under target/ that is not HEAD's blob, an
# EXTRA file included: Makefile:319, host/src_stamp.py tree, T-01c scope 2), then the lab's own make target there; only
# the two programs are taken from it
say "3b. clone-mut: the two mutants by the lab's own make target"
CM=$S/clone-mut
L=$LM
run_in "$PWD" clone-mut none "$GITB" clone -q --no-hardlinks "$PWD" "$CM"
run_in "$CM" checkout-mut none "$GITB" checkout -q --detach "$full"
[ "$("$GITB" -C "$CM" rev-parse HEAD)" = "$full" ] || stop "clone-mut is not at $full"
[ -z "$("$GITB" -C "$CM" status --porcelain)" ] || stop "clone-mut is not clean"
for b in $MUTS; do
  [ ! -e "$CM/target/tests/$b.c" ] || stop "clone-mut has target/tests/$b.c already"
  cp -- "$CM/target/tests/mutants-t12b/$b.c" "$CM/target/tests/$b.c"
  cmp -s -- "$CM/target/tests/$b.c" "$S/clone-ref/target/tests/mutants-t12b/$b.c" \
    || stop "clone-mut's copy of $b.c is not clone-ref's target/tests/mutants-t12b/$b.c"
  filerec "mut_src_$b" "$CM/target/tests/$b.c"
done
st=$("$GITB" -C "$CM" status --porcelain | tr '\n' ' ')
[ "$st" = "?? target/tests/quit_after_speed.c ?? target/tests/standstill.c " ] \
  || stop "clone-mut's changes are not the two copies: $st"
run_in "$CM" add-mut none "$GITB" add -- target/tests/quit_after_speed.c target/tests/standstill.c
run_in "$CM" commit-mut none "$GITB" -c user.name=t12b-block-c -c user.email=t12b-block-c@invalid commit -q --no-verify \
  -m "build-t12b-c2: the two deliberate mutations copied into target/tests/ (this scratch clone only; R401 item 1)"
mut_head=$("$GITB" -C "$CM" rev-parse HEAD)
[ "$("$GITB" -C "$CM" rev-parse HEAD^)" = "$full" ] || stop "clone-mut's commit is not on $full"
d=$("$GITB" -C "$CM" diff --name-status "$full" HEAD | tr '\t\n' '  ')
[ "$d" = "A target/tests/quit_after_speed.c A target/tests/standstill.c " ] \
  || stop "clone-mut's commit does more than add the two copies: $d"
[ -z "$("$GITB" -C "$CM" status --porcelain)" ] || stop "clone-mut is not clean after its commit"
rec "clone_mut_base=$full clone_mut_head=$mut_head clone_mut_commit_adds=$d(this scratch clone only)"
run_in "$CM" make-target-mut sdp "$MAKE_SDP" target
MS=$CM/build/target/build-stamp.txt
filerec clone_mut_stamp "$MS"
for want in "git_commit=$mut_head" mutant=none git_modified_tracked_files=0 git_untracked_target_files=0 \
            src_blob_mismatches=0; do
  [ "$(grep -c -x -F -- "$want" "$MS")" = 1 ] || stop "clone-mut's build stamp has not exactly one line '$want'"
done
for b in $MUTS; do
  h1=$("$GITB" -C "$S/clone-ref" hash-object -- "target/tests/mutants-t12b/$b.c")
  want="src_blob $h1 target/tests/$b.c ok"
  [ "$(grep -c -x -F -- "$want" "$MS")" = 1 ] || stop "clone-mut's build stamp has not exactly one line '$want'"
  rec "clone_mut_stamp_$b=$want (the blob of target/tests/mutants-t12b/$b.c at $full)"
  filerec "mut_bin_$b" "$CM/build/target/x86_64/$b"
done
rec "mutants_built=yes (clone-mut, make-target-mut rc 0; its other programs are not used)"

# ---- 4. the block's scratch image
C=$S/clone-ref
L=$LM
filerec autorun_src "$C/$AUTORUN_SRC"
ha=$("$GITB" -C "$C" show "$full:$AUTORUN_SRC" | sha256sum | cut -d' ' -f1)
[ "$ha" = "$(sha256sum -- "$C/$AUTORUN_SRC" | cut -d' ' -f1)" ] || stop "clone-ref's $AUTORUN_SRC is not its blob at $full"
for s in $FT12B; do filerec "scn_fixtures-t12b_$s" "$C/target/tests/fixtures-t12b/$s.scn"; done
say "4. image $x"
X_=$S/image-$x
cp -a -- "$C/build/image" "$X_"
rm -rf -- "${X_:?}/output"
df_=$X_/local/snippets/data_files.custom
for want in '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh' \
            '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures' \
            '[uid=0 gid=0 type=dir dperms=755] crashlab/out'; do
  [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
done
for b in $PROGS; do
  want="[uid=0 gid=0 perms=755] crashlab/bin/$b = stage/bin/$b"
  [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
done
for s in $LABF; do
  want="[uid=0 gid=0 perms=444] crashlab/fixtures/$s.scn = stage/fixtures/$s.scn"
  [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
done
for b in $MUTS; do
  ! grep -q -w -e "$b" -- "$df_" || stop "$x: data_files.custom names $b already (R401 item 1)"
  [ ! -e "$X_/stage/bin/$b" ] || stop "$x: the lab image stages $b already (R401 item 1)"
done
! grep -q -e 'fixtures-t12b' -- "$df_" || stop "$x: data_files.custom names fixtures-t12b already"
top=$(cd "$X_" && find . -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | tr '\n' ' ')
[ "$top" = "local stage " ] || stop "$x: the image folder holds $top(local and stage only wanted before mkqnximage)"
[ -f "$X_/stage/autorun.sh" ] && [ ! -L "$X_/stage/autorun.sh" ] || stop "$x: the lab image has no stage/autorun.sh"
for s in $LABF; do
  [ -f "$X_/stage/fixtures/$s.scn" ] && [ ! -L "$X_/stage/fixtures/$s.scn" ] \
    || stop "$x: the lab image has no stage/fixtures/$s.scn"
done
[ ! -e "$X_/stage/fixtures-t12b" ] || stop "$x: fixtures-t12b exists in the lab image"
cmp -s -- "$X_/stage/policy.txt" "$C/$POLICY_SRC" || stop "$x: stage/policy.txt is not the lab's policy"
for s in $LABF; do
  cmp -s -- "$X_/stage/fixtures/$s.scn" "$C/target/tests/fixtures/$s.scn" \
    || stop "$x: stage/fixtures/$s.scn is not the committed $s.scn"
done
[ "$(cat "$X_/stage/profile")" = lab ] || stop "$x: stage/profile is not lab"
for b in $PROGS; do
  [ -f "$X_/stage/bin/$b" ] && [ ! -L "$X_/stage/bin/$b" ] || stop "$x: stage/bin/$b is missing"
done
mode_auto=$(stat -c %a -- "$X_/stage/autorun.sh")
mode_data=$(stat -c %a -- "$X_/stage/fixtures/f0.scn")
mode_bin=$(stat -c %a -- "$X_/stage/bin/reference")
mode_dir=$(stat -c %a -- "$X_/stage/fixtures")
chmod u+w -- "$X_/stage/autorun.sh"
cp -- "$C/$AUTORUN_SRC" "$X_/stage/autorun.sh"
chmod "$mode_auto" -- "$X_/stage/autorun.sh"
mkdir -- "$X_/stage/fixtures-t12b"
for s in $FT12B; do cp -- "$C/target/tests/fixtures-t12b/$s.scn" "$X_/stage/fixtures-t12b/$s.scn"; done
chmod "$mode_data" -- "$X_/stage/fixtures-t12b"/*
chmod "$mode_dir" -- "$X_/stage/fixtures-t12b"
{
  echo '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures-t12b'
  for s in $FT12B; do echo "[uid=0 gid=0 perms=444] crashlab/fixtures-t12b/$s.scn = stage/fixtures-t12b/$s.scn"; done
  for b in $MUTS; do echo "[uid=0 gid=0 perms=755] crashlab/bin/$b = stage/bin/$b"; done
} >> "$df_"
for b in $MUTS; do
  cp -- "$S/clone-mut/build/target/x86_64/$b" "$X_/stage/bin/$b"
  chmod "$mode_bin" -- "$X_/stage/bin/$b"
  cmp -s -- "$X_/stage/bin/$b" "$S/clone-mut/build/target/x86_64/$b" || stop "$x: the staged $b is not clone-mut's"
done
cmp -s -- "$X_/stage/autorun.sh" "$C/$AUTORUN_SRC" || stop "$x: the staged autorun is not $AUTORUN_SRC"
for s in $FT12B; do
  cmp -s -- "$X_/stage/fixtures-t12b/$s.scn" "$C/target/tests/fixtures-t12b/$s.scn" \
    || stop "$x: the staged $s.scn is not the committed one"
done
want_d=$( { echo autorun.sh; for b in $MUTS; do echo "bin/$b"; done; echo fixtures-t12b;
             for s in $FT12B; do echo "fixtures-t12b/$s.scn"; done; } \
          | LC_ALL=C sort | tr '\n' ' ')
d=$(treediff "$C/build/image/stage" "$X_/stage" | tr '\n' ' ')
[ "$d" = "$want_d" ] || stop "$x: stage/ differs from clone-ref's in: ${d:-nothing}($want_d wanted)"
d=$(treediff "$C/build/image/local" "$X_/local" | tr '\n' ' ')
[ "$d" = "snippets/data_files.custom " ] \
  || stop "$x: local/ differs from clone-ref's in: ${d:-nothing}(snippets/data_files.custom wanted)"
rec "${x}_vs_clone_image=$want_d+ local/snippets/data_files.custom (every other file of stage/ and local/ equal to clone-ref's, by content, type and mode; output/ left out, made again)"
for f in "$X_"/stage/bin/*; do filerec "${x}_staged_bin_${f##*/}" "$f"; done
filerec "${x}_staged_autorun" "$X_/stage/autorun.sh"
rec "${x}_staged_autorun_sha256=$(sha256sum -- "$X_/stage/autorun.sh" | cut -d' ' -f1)"
for s in $FT12B; do filerec "${x}_staged_fixtures-t12b_$s" "$X_/stage/fixtures-t12b/$s.scn"; done
for s in $LABF; do filerec "${x}_staged_fixtures_$s" "$X_/stage/fixtures/$s.scn"; done
filerec "${x}_staged_policy" "$X_/stage/policy.txt"
filerec "${x}_staged_profile" "$X_/stage/profile"
filerec "${x}_staged_data_files.custom" "$df_"
run_in "$X_" "mkqnximage-$x" mki "$MKQNXIMAGE" "${margs_ref[@]}"
filerec "${x}_ifs" "$X_/output/ifs.bin"
filerec "${x}_vmdk" "$X_/output/disk-qemu.vmdk"
filerec "${x}_disk" "$X_/output/disk-qemu"
ext=$(cd "$X_" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "$x: vmdk_extents.py failed"
[ "$ext" = output/disk-qemu ] || stop "the $x vmdk names data file(s) other than output/disk-qemu: $ext"
rec "${x}_vmdk_extents=$ext"

rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_t12b_c2=OK"
say "done: trial=$trial; record $(tilde "$MREC") sha256 $(sha256sum "$MREC" | cut -d' ' -f1)"

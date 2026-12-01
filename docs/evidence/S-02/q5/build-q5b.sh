#!/bin/bash
# build-q5b.sh: throwaway, not product code (S-02 E8, R186; R314 Q-Q4a-6: E8's policy-generation stop, the
# enforcing images). It is docs/evidence/S-02/q3/build-q3.sh (0f2a00e9, R313) with only these changes: the q5b folder
# and record; both images' stage/policy.txt is the scratch policy copy (the lab's target/secpol/lab-policy.txt byte for
# byte, then docs/evidence/S-02/q5/e8mon-type.txt, then docs/evidence/S-02/q5/e8mon-learned.txt: the rules learned
# for e8mon_t from the learning run, as the lead rules on them); and both images' stage/autorun.sh is
# docs/evidence/S-02/scratch/e8q5_autorun.sh (the monitor started as e8mon_t). The images stay --secpol=secure (the
# clone's mkqnximage command line, unchanged) and differ only in stage/ktrace-rows (C9 in e8a, none in e8b), as
# build-q3.sh's. Against E8's first record (4c3ca27) the one new variable is the policy copy and the type the monitor
# starts as (R314).
#
# Run by the owner, once, in the Ubuntu terminal app (not VS Code's: R43), from the repository root, with the SDP
# loaded (`. ~/qnx800/qnxsdp-env.sh`), MAKEFLAGS unset (`unset MAKEFLAGS`: qnxsdp-env.sh sets it, R301) and the
# repository clean at the stop's commit:
#   bash docs/evidence/S-02/q5/build-q5b.sh <that commit>
# It never changes the repository and starts no QEMU. Everything goes under ~/s02-scratch/q5b/ (refused if it exists;
# the other folders under ~/s02-scratch/ are not touched): clone/, image-trial/, trial-cmp/, e8-bin/, image-e8a/,
# image-e8b/ as build-q3.sh's; records/build-q5b.txt (build-q3.sh's form), build_q5b=OK last.
# Steps stop at the first failure ("build_q5b=STOPPED ..." in the record). Each make, mkqnximage, qcc and dumpifs runs
# with an environment built for it (env -i plus the SDP's variables: CLAUDE.md, T-01e); make is the SDP's, by its full
# path (R270); no make is run with -n. The lab's own targets run unchanged: `make target`, `make image PROFILE=lab`.
# The trial is build-q3.sh's step 3 byte for byte (R312's shadow guards included).
set -uo pipefail
S=$HOME/s02-scratch/q5b
C=$S/clone
T=$S/image-trial
X=$S/trial-cmp
O=$S/e8-bin
R=$S/records
REC=$R/build-q5b.txt
L=$R/build-q5b-logs
GITB=/usr/bin/git
IMAGES="e8a e8b"
say() { echo "build-q5b: $*"; }
rec() { printf '%s\n' "$*" >> "$REC"; }
stop() {
  echo "build-q5b: STOPPED: $*"
  if [ -f "$REC" ]; then rec "build_q5b=STOPPED $*"; fi
  exit 1
}
# the home folder written as ~, as data (T-01e: a value pasted into a program's text is program text)
tilde() {
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
filerec() {   # filerec ROLE PATH: one "file" line (PATH under ~/s02-scratch/q5b)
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

# ---- checks before anything is made
[ -f docs/evidence/S-02/q5/build-q5b.sh ] && [ -f Makefile ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
[ $# = 1 ] || stop "usage: bash docs/evidence/S-02/q5/build-q5b.sh <commit>"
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
LEV=$QNX_TARGET/x86_64/lib/libsecpolev.so.1
for t in "$MAKE_SDP" "$QCC" "$GCC" "$DUMPIFS" "$MKQNXIMAGE"; do
  [ -f "$t" ] && [ -x "$t" ] || stop "$(tilde "$t") is missing"
done
[ -f "$LEV" ] && [ ! -L "$LEV" ] && [ -s "$LEV" ] || stop "$(tilde "$LEV") is missing or not a plain file"
for f in scratch/e8_monitor.c scratch/e8_lab_test.c scratch/e8q5_autorun.sh q5/e8mon-type.txt q5/e8mon-learned.txt; do
  [ -s "docs/evidence/S-02/$f" ] || stop "docs/evidence/S-02/$f is missing"
done
# stricter (stop Q5): the learned file holds at least one statement, every statement names e8mon_t as a whole word, and
# none is a type statement (e8mon-type.txt declares the one type); comments (# to the line's end) are left out
lcheck=$(python3 -I -c 'import re, sys
try:
    t = "".join(l.split("#", 1)[0] + "\n" for l in open(sys.argv[1], encoding="ascii"))
except (OSError, UnicodeDecodeError) as e:
    print("learned_check=FAILED unreadable (%s)" % type(e).__name__)
    sys.exit(1)
st, cur, d = [], "", 0
for ch in t:
    cur += ch
    d += (ch == "{") - (ch == "}")
    if ch == ";" and d == 0:
        st.append(cur.strip())
        cur = ""
word = re.compile(r"(?<![A-Za-z0-9_])e8mon_t(?![A-Za-z0-9_])")
bad = [x for x in st if not word.search(x) or x.split()[0] == "type"]
if cur.strip() or d or not st or bad:
    print("learned_check=FAILED statements=%d not_naming_e8mon_t_or_type=%d unended=%s" % (
        len(st), len(bad), "yes" if cur.strip() or d else "no"))
    sys.exit(1)
print("learned_check=ok statements=%d" % len(st))' docs/evidence/S-02/q5/e8mon-learned.txt) \
  || stop "docs/evidence/S-02/q5/e8mon-learned.txt: ${lcheck:-learned_check=FAILED}"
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

mkdir -p -- "$S" "$R" "$L"
: > "$REC"
rec "build-q5b: S-02 stop Q5 owner build (no QEMU); started $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "commit=$full"
rec "$lcheck (docs/evidence/S-02/q5/e8mon-learned.txt)"
rec "script_sha256=$(sha256sum docs/evidence/S-02/q5/build-q5b.sh | cut -d' ' -f1)"
rec "host_os=$(uname -srm)"
rec "qnx_host=$(tilde "$QNX_HOST") qnx_target=$(tilde "$QNX_TARGET")"
rec "make=$(tilde "$MAKE_SDP") sha256=$(sha256sum "$MAKE_SDP" | cut -d' ' -f1) version=$("$MAKE_SDP" --version < /dev/null | head -1)"
rec "gcc=$(tilde "$GCC") version=$("${sdpenv[@]}" "$GCC" --version < /dev/null 2>&1 | head -1)"
for t in "$QCC" "$DUMPIFS" "$MKQNXIMAGE"; do rec "tool $(tilde "$t") sha256=$(sha256sum "$t" | cut -d' ' -f1)"; done
rec "sdp_libsecpolev $(tilde "$LEV") sha256=$(sha256sum "$LEV" | cut -d' ' -f1) bytes=$(stat -c %s "$LEV")"
rec "make_env: env -i HOME PATH QNX_HOST QNX_TARGET QNX_CONFIGURATION QNX_CONFIGURATION_EXCLUSIVE LC_ALL=C PYTHONDONTWRITEBYTECODE=1 (values not recorded but the QNX paths above)"

# ---- 1. the scratch clone
say "1. clone at ${full:0:12}"
run_in "$PWD" clone none "$GITB" clone -q --no-hardlinks "$PWD" "$C"
run_in "$C" checkout none "$GITB" checkout -q --detach "$full"
[ "$("$GITB" -C "$C" rev-parse HEAD)" = "$full" ] || stop "the clone is not at $full"
[ -z "$("$GITB" -C "$C" status --porcelain)" ] || stop "the clone is not clean"
rec "clone_head=$full clone_clean=yes"

# ---- 2. the lab's own build, unchanged
say "2. make target, make image PROFILE=lab (the clone)"
run_in "$C" make-target sdp "$MAKE_SDP" target
run_in "$C" make-image sdp "$MAKE_SDP" image PROFILE=lab
M=$C/build/deploy-manifest.txt
[ -s "$M" ] || stop "the clone's build wrote no deploy manifest"
filerec clone_manifest "$M"
filerec clone_stamp "$C/build/target/build-stamp.txt"
cp -- "$M" "$R/clone-deploy-manifest.txt"
for f in ifs.bin disk-qemu.vmdk disk-qemu; do
  filerec "clone_$f" "$C/build/image/output/$f"
  want=$(awk -v p="output/$f" '$2 == p {print $1}' "$M")
  [ -n "$want" ] && [ "$want" = "$(sha256sum "$C/build/image/output/$f" | cut -d' ' -f1)" ] \
    || stop "the clone's output/$f is not the file its manifest records"
done
[ "$(grep -c '^profile=lab$' "$M")" = 1 ] || stop "the clone's manifest is not profile=lab"
[ "$(grep -c '^ktrace_rows=' "$M")" = 1 ] || stop "the clone's manifest has no single ktrace_rows line"
rec "clone_$(grep '^ktrace_rows=' "$M") (data: locks/ktrace's rows in the lab's own image; E8's images replace them)"
# the manifest's mkqnximage command line and qcc flags, read as data and checked word by word
pre='mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage '
[ "$(grep -c '^mkqnximage_cmd=' "$M")" = 1 ] || stop "the manifest has no single mkqnximage_cmd line"
mline=$(grep '^mkqnximage_cmd=' "$M")
[[ "$mline" == "$pre"* ]] || stop "the manifest's mkqnximage_cmd is not in the Makefile's form"
read -r -a margs <<< "${mline#"$pre"}"
[ "${#margs[@]}" -ge 1 ] || stop "the manifest's mkqnximage_cmd has no arguments"
for w in "${margs[@]}"; do
  [[ "$w" =~ ^--[a-z-]+(=[A-Za-z0-9_./-]+)?$ ]] || stop "unexpected mkqnximage argument in the manifest: $w"
done
rec "mkqnximage_args=${margs[*]}"
[ "$(grep -c '^qcc_flags=' "$M")" = 1 ] || stop "the manifest has no single qcc_flags line"
read -r -a qflags <<< "$(sed -n 's/^qcc_flags=//p' "$M")"
qcc_args=()
for w in "${qflags[@]}"; do
  if [ "$w" = "-ffile-prefix-map=<repo>=." ]; then
    qcc_args+=("-ffile-prefix-map=$C=.")   # the Makefile's PATHMAP for this checkout (Makefile:129)
  elif [[ "$w" =~ ^-[A-Za-z0-9_=.+-]+$ ]]; then
    qcc_args+=("$w")
  else
    stop "unexpected qcc flag in the manifest: $w"
  fi
done
rec "qcc_flags=${qflags[*]}"

# ---- 3. the unchanged-image trial (build-q1.sh's step 3, on the lab profile's image)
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

# ---- 4. E8's two programs, by the clone's qcc command line for lab programs (Makefile:350): e8_monitor with the
# SDP's libsecpolev (-lsecpolev after its source); lab_test from the scratch copy with the lab's -I (Makefile:349)
say "4. qcc e8_monitor, lab_test (the scratch copy); libsecpolev.so.1"
mkdir -p -- "$O"
filerec e8_monitor_src "$C/docs/evidence/S-02/scratch/e8_monitor.c"
run_in "$C" qcc-e8_monitor sdp "$QCC" "${qcc_args[@]}" -o "$O/e8_monitor" docs/evidence/S-02/scratch/e8_monitor.c -lsecpolev
filerec e8_monitor_bin "$O/e8_monitor"
filerec e8_lab_test_src "$C/docs/evidence/S-02/scratch/e8_lab_test.c"
filerec lab_test_src "$C/target/tests/lab_test.c"
rec "lab_test_blob=$("$GITB" -C "$C" rev-parse HEAD:target/tests/lab_test.c) (data: the blob docs/evidence/S-02/q3/make-lab-test.py copied)"
run_in "$C" qcc-e8_lab_test sdp "$QCC" "${qcc_args[@]}" "-I$C/target/include" -o "$O/lab_test" docs/evidence/S-02/scratch/e8_lab_test.c
filerec e8_lab_test_bin "$O/lab_test"
filerec e8q5_autorun_src "$C/docs/evidence/S-02/scratch/e8q5_autorun.sh"
filerec lab_policy_src "$C/target/secpol/lab-policy.txt"
filerec e8mon_type_src "$C/docs/evidence/S-02/q5/e8mon-type.txt"
filerec e8mon_learned_src "$C/docs/evidence/S-02/q5/e8mon-learned.txt"
# the scratch policy copy (R314): the lab policy byte for byte, then the added part(s); never the lab's file
cat -- "$C/target/secpol/lab-policy.txt" "$C/docs/evidence/S-02/q5/e8mon-type.txt" "$C/docs/evidence/S-02/q5/e8mon-learned.txt" > "$O/policy-copy.txt"
filerec policy_copy "$O/policy-copy.txt"
[ "$(grep -c -x 'type e8mon_t;' "$O/policy-copy.txt")" = 1 ] || stop "the policy copy has not exactly one line 'type e8mon_t;'"
! grep -q 'e8mon_t' "$C/target/secpol/lab-policy.txt" || stop "the lab policy names e8mon_t already"
cp -- "$LEV" "$O/libsecpolev.so.1"
cmp -s -- "$LEV" "$O/libsecpolev.so.1" || stop "the copy of libsecpolev.so.1 differs from the SDP's"
filerec e8_libsecpolev "$O/libsecpolev.so.1"

# ---- 5. E8's two enforcing images (one variable between them: stage/ktrace-rows; both carry the policy copy)
step=5
for x in $IMAGES; do
  case $x in
    e8a) rows=C9 ;;
    e8b) rows=none ;;
    *) stop "unknown image $x" ;;
  esac
  say "$step. image $x (ktrace-rows: $rows)"
  step=$((step + 1))
  E=$S/image-$x
  cp -a -- "$C/build/image" "$E"
  rm -rf -- "${E:?}/output"
  df_=$E/local/snippets/data_files.custom
  for want in '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh' \
              '[uid=0 gid=0 perms=755] crashlab/bin/lab_test = stage/bin/lab_test' \
              '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows'; do
    [ "$(grep -c -x -F -- "$want" "$df_")" = 1 ] || stop "$x: data_files.custom has not exactly one line '$want'"
  done
  ! grep -q -e 'e8_monitor' -e 'crashlab/lib' -- "$df_" || stop "$x: data_files.custom names E8's files already"
  [ -f "$E/stage/bin/lab_test" ] && [ ! -L "$E/stage/bin/lab_test" ] || stop "$x: the lab image has no stage/bin/lab_test"
  [ -f "$E/stage/ktrace-rows" ] && [ ! -L "$E/stage/ktrace-rows" ] || stop "$x: the lab image has no stage/ktrace-rows"
  [ ! -e "$E/stage/bin/e8_monitor" ] && [ ! -e "$E/stage/lib" ] || stop "$x: stage/bin/e8_monitor or stage/lib exists in the lab image"
  cmp -s -- "$E/stage/policy.txt" "$C/target/secpol/lab-policy.txt" || stop "$x: stage/policy.txt is not the lab's policy"
  cp -- "$O/lab_test" "$E/stage/bin/lab_test"
  cp -- "$O/e8_monitor" "$E/stage/bin/e8_monitor"
  mkdir -- "$E/stage/lib"
  cp -- "$O/libsecpolev.so.1" "$E/stage/lib/libsecpolev.so.1"
  chmod 755 -- "$E/stage/bin/lab_test" "$E/stage/bin/e8_monitor" "$E/stage/lib/libsecpolev.so.1"
  cp -- "$C/docs/evidence/S-02/scratch/e8q5_autorun.sh" "$E/stage/autorun.sh"
  chmod u+w -- "$E/stage/policy.txt"
  cp -- "$O/policy-copy.txt" "$E/stage/policy.txt"
  chmod 755 -- "$E/stage/autorun.sh"
  chmod u+w -- "$E/stage/ktrace-rows"
  printf '%s\n' "$rows" > "$E/stage/ktrace-rows"
  {
    echo '[uid=0 gid=0 perms=755] crashlab/bin/e8_monitor = stage/bin/e8_monitor'
    echo '[uid=0 gid=0 type=dir dperms=755] crashlab/lib'
    echo '[uid=0 gid=0 perms=755] crashlab/lib/libsecpolev.so.1 = stage/lib/libsecpolev.so.1'
  } >> "$df_"
  cmp -s -- "$E/stage/bin/lab_test" "$O/lab_test" && cmp -s -- "$E/stage/bin/e8_monitor" "$O/e8_monitor" \
    && cmp -s -- "$E/stage/lib/libsecpolev.so.1" "$O/libsecpolev.so.1" \
    && cmp -s -- "$E/stage/autorun.sh" "$C/docs/evidence/S-02/scratch/e8q5_autorun.sh" \
    && cmp -s -- "$E/stage/policy.txt" "$O/policy-copy.txt" \
    || stop "$x: a staged E8 file is not the one built or copied"
  [ "$(cat "$E/stage/ktrace-rows")" = "$rows" ] && [ "$(wc -l < "$E/stage/ktrace-rows")" = 1 ] \
    || stop "$x: stage/ktrace-rows is not the one line $rows"
  for f in "$E"/stage/bin/*; do filerec "${x}_staged_bin_${f##*/}" "$f"; done
  for f in "$E"/stage/lib/*; do filerec "${x}_staged_lib_${f##*/}" "$f"; done
  filerec "${x}_staged_autorun" "$E/stage/autorun.sh"
  filerec "${x}_staged_ktrace_rows" "$E/stage/ktrace-rows"
  filerec "${x}_staged_policy" "$E/stage/policy.txt"
  filerec "${x}_staged_data_files.custom" "$df_"
  rec "${x}_ktrace_rows=$rows"
  run_in "$E" "mkqnximage-$x" mki "$MKQNXIMAGE" "${margs[@]}"
  filerec "${x}_ifs" "$E/output/ifs.bin"
  filerec "${x}_vmdk" "$E/output/disk-qemu.vmdk"
  filerec "${x}_disk" "$E/output/disk-qemu"
  ext=$(cd "$E" && python3 -I "$C/host/vmdk_extents.py" output/disk-qemu.vmdk) || stop "$x: vmdk_extents.py failed"
  [ "$ext" = output/disk-qemu ] || stop "the $x vmdk names data file(s) other than output/disk-qemu: $ext"
  rec "${x}_vmdk_extents=$ext"
  run_in "$E" "dumpifs-list-$x" mki "$DUMPIFS" output/ifs.bin
  nock "$L/dumpifs-list-$x.txt" "$X/list-$x.txt"
  rec "${x}_ifs_listing_vs_clone=$(same "$X/list-clone.txt" "$X/list-$x.txt") (data: E8's files are on the disk, not in the IFS; both listings without their Checksums line)"
done
rec "finished $(date -u +%Y-%m-%dT%H:%M:%SZ)"
rec "build_q5b=OK"
say "done: trial=$trial; record $(tilde "$REC") sha256 $(sha256sum "$REC" | cut -d' ' -f1)"

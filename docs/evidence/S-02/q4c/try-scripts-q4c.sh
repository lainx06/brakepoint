#!/bin/bash --norc
# try-scripts-q4c.sh: throwaway, not product code (S-02 E5, R186). TRIES of docs/evidence/S-02/q4c/build-q4c.sh and
# e5-run-q4c.sh in the builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of
# a build or a run. Every path it writes is under the try folder (made again each time); HOME is a folder there.
# It is docs/evidence/S-02/q4a/try-scripts.sh's method (0c8112a) with q4c's scripts:
# Part 1: build-q4c.sh, copied with host/vmdk_extents.py, target/controllers/reference.c and
#   target/secpol/lab-policy.txt into a scratch git repository, run with FAKE SDP tools (q4a's fake make, qcc, gcc,
#   dumpifs and mkqnximage, their image-name faults pointed at image-e5c; they are not the SDP's): each refusal before
#   anything is made, a full fake run to build_q4c=OK with trial=SAME, a rerun into the same home, and planted faults
#   the script's checks catch. Then a reading of the fake record: the roles and lines e5-run-q4c.sh and a readout need.
# Part 2: e5-run-q4c.sh, in a scratch git repository holding it at its path with the T-04d matrix run's commands.txt,
#   S-01's Rn2b command.txt and the two locks it reads: each refusal that comes before any run folder is made.
# Part 3: build-q4c.sh's step 3, from its line `say "3. the unchanged-image trial"` to its line `say "trial=$trial`,
#   compared byte for byte with build-q4a.sh's (e9c2a873, R314).
# Part 4: each mode's QEMU line built from e5-run-q4c.sh's OWN lines (its "# ---- the QEMU command line" section, cut
#   out with awk and run with a fake run folder under a try HOME; nothing is added to the owner script), its word diff
#   against its reference, and a word check: the same number of words, exactly the expected words differ (e5o: after
#   -smp, -drive, -kernel, -pidfile, -serial, -monitor; e5r: after -icount, -drive, -kernel, -pidfile, -serial,
#   -monitor), each equal after its one swap (the reference's folder for the run's; e5o's -smp 2 for 1). The same check
#   on a mutated copy (-m 2G in each mode) must fail.
# Every try runs under env -i with only the variables it names. Paths in the output: the try folder written as <try>,
# the repository's as <repo>, the home folder as ~ (as data).
# Run from the repository root: bash --norc <this file>. TRY_SCRIPTS_DIR names the folder holding build-q4c.sh and
# e5-run-q4c.sh (default docs/evidence/S-02/q4c); TRY_DIR the try folder, an absolute path ending in /try, under the
# repository's build/ or outside the repository (default build/s02/q4c/try).
set -u
ROOT=$PWD
SRC=$ROOT/docs/evidence/S-02
QD=${TRY_SCRIPTS_DIR:-$SRC/q4c}
T=${TRY_DIR:-$ROOT/build/s02/q4c/try}
[ -f "$QD/build-q4c.sh" ] && [ -f "$QD/e5-run-q4c.sh" ] && [ -f "$SRC/q4a/build-q4a.sh" ] \
  && [ -f "$ROOT/docs/evidence/S-01/part1c/Rn2b/command.txt" ] || { echo "run from the repository root (and see TRY_*)"; exit 1; }
case $T in
  /*/try) ;;
  *) echo "the try folder must be an absolute path ending in /try"; exit 1 ;;
esac
case $T in "$ROOT"/build/*) ;; "$ROOT"|"$ROOT"/*) echo "the try folder must be under build/ or outside the repository"; exit 1 ;; esac
rm -rf -- "${T:?}"
mkdir -p -- "$T"
REPO=$T/repo
FAKE=$T/fake
GITB=/usr/bin/git
scrub() {   # the try folder, the repository and the home folder written as <try>, <repo> and ~, as data (T-01e)
  python3 -I -c 'import sys
d = sys.stdin.read()
for old, new in ((sys.argv[1], "<try>"), (sys.argv[2], "<repo>"), (sys.argv[3], "~")):
    if old.startswith("/"):
        d = d.replace(old, new)
sys.stdout.write(d)' "$T" "$ROOT" "${HOME%/}"
}
g() { env -i PATH=/usr/bin:/bin HOME="$T" "$GITB" -c user.name=try -c user.email=try@invalid -C "$1" "${@:2}" < /dev/null; }
echo "try-scripts-q4c: script sha256=$(sha256sum "$0" | cut -d' ' -f1)"
for f in build-q4c.sh e5-run-q4c.sh; do echo "try-scripts-q4c: $f sha256=$(sha256sum "$QD/$f" | cut -d' ' -f1)"; done

echo "== part 1: build-q4c.sh with FAKE SDP tools, in a scratch git repository"
mkdir -p -- "$REPO/docs/evidence/S-02/q4c" "$REPO/host" "$REPO/target/controllers" "$REPO/target/secpol" \
  "$REPO/target/tests/fixtures"
cp -- "$QD/build-q4c.sh" "$REPO/docs/evidence/S-02/q4c/build-q4c.sh"
cp -- "$ROOT/host/vmdk_extents.py" "$REPO/host/"
cp -- "$ROOT/target/controllers/reference.c" "$REPO/target/controllers/"
cp -- "$ROOT/target/secpol/lab-policy.txt" "$REPO/target/secpol/"
for f in f0 f1 f2 f3 f5; do cp -- "$ROOT/target/tests/fixtures/$f.scn" "$REPO/target/tests/fixtures/"; done
echo '# placeholder' > "$REPO/Makefile"
g "$REPO" init -q
g "$REPO" add -A
g "$REPO" commit -q -m one

# ---- fake SDP: QNX_HOST=$FAKE/host/linux/x86_64; mkqnximage at $QNX_HOST/../../common/bin
H=$FAKE/host/linux/x86_64
QT=$FAKE/target/qnx
mkdir -p -- "$H/usr/bin" "$FAKE/host/common/bin" "$QT/x86_64/lib"
cat > "$H/usr/bin/make" << 'EOF'
#!/bin/bash
# FAKE make for try-scripts-q4c.sh (try-scripts.sh's, q4a) (not the SDP's make). A fault is chosen by $QNX_HOST/fault.
set -eu
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
case $1 in
  --version) echo "GNU Make 4.4.1 (FAKE)" ;;
  target)
    mkdir -p build/target/x86_64
    for p in simd runner lab_test unapproved_client boundary_probe; do
      printf 'fake lab binary %s\n' "$p" > "build/target/x86_64/$p"
    done
    echo "git_commit=$(/usr/bin/git rev-parse HEAD)" > build/target/build-stamp.txt ;;
  matrix-ctl)
    [ "$2" = CTRL=target/controllers/reference.c ] && [ "$3" = NAME=reference ] || { echo "fake make: not reference"; exit 2; }
    printf 'fake controller from %s\n' "$(sha256sum target/controllers/reference.c | cut -d' ' -f1)" > build/target/x86_64/reference
    src=$(sha256sum target/controllers/reference.c | cut -d' ' -f1)
    [ "$fault" != ctlsrc ] || src=$(printf x | sha256sum | cut -d' ' -f1)
    { echo "matrix_ctl_name=reference"; echo "matrix_ctl_src=target/controllers/reference.c"
      echo "matrix_ctl_src_sha256=$src"
      echo "matrix_ctl_bin_sha256=$(sha256sum build/target/x86_64/reference | cut -d' ' -f1)"; } >> build/target/build-stamp.txt ;;
  image)
    [ "$2" = PROFILE=matrix ] || { echo "fake make: not PROFILE=matrix"; exit 2; }
    I=build/image
    mkdir -p "$I/stage/bin" "$I/stage/fixtures" "$I/local/snippets"
    for b in simd runner lab_test reference; do cp -p "build/target/x86_64/$b" "$I/stage/bin/"; done
    [ "$fault" != extrabin ] || cp -p build/target/x86_64/unapproved_client "$I/stage/bin/"
    echo reference > "$I/stage/matrix-ctl"
    echo '#!/bin/sh' > "$I/stage/autorun.sh"
    echo matrix > "$I/stage/profile"
    cp -p target/secpol/lab-policy.txt "$I/stage/policy.txt"
    cp -p target/tests/fixtures/*.scn "$I/stage/fixtures/"
    printf 'M5\n' > "$I/stage/ktrace-rows"
    chmod 444 "$I/stage/ktrace-rows"
    {
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab'
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab/bin'
      for f in "$I"/stage/bin/*; do n=${f##*/}; echo "[uid=0 gid=0 perms=755] crashlab/bin/$n = stage/bin/$n"; done
      echo '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh'
      echo '[uid=0 gid=0 perms=444] crashlab/profile = stage/profile'
      [ "$fault" = noktrace ] || echo '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows'
      echo '[uid=0 gid=0 perms=444] crashlab/matrix-ctl = stage/matrix-ctl'
    } > "$I/local/snippets/data_files.custom"
    args="--noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G --secpol=secure --policy=stage/policy.txt --users=ctl_user"
    ( cd "$I" && "$QNX_HOST/../../common/bin/mkqnximage" $args )
    prof=matrix
    [ "$fault" != profile ] || prof=lab
    { echo "profile=$prof"; cat build/target/build-stamp.txt
      echo "qcc_flags=-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=."
      echo "mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage $args"
      echo "ktrace_rows=M5"
      ( cd "$I" && sha256sum stage/bin/* stage/ktrace-rows output/ifs.bin output/disk-qemu.vmdk output/disk-qemu ); } > build/deploy-manifest.txt ;;
  *) echo "fake make: unknown target $1"; exit 2 ;;
esac
EOF
printf '#!/bin/bash\necho "fake qcc"\n' > "$H/usr/bin/qcc"
printf '#!/bin/bash\necho "ntox86_64-gcc (FAKE) 12.2.0"\n' > "$H/usr/bin/ntox86_64-gcc"
cat > "$FAKE/host/common/bin/mkqnximage" << 'EOF'
#!/bin/bash
# FAKE mkqnximage (not the SDP's): output/ made from the image folder's own files, the same inputs giving the same
# bytes but for output/build/build.date and output/build/shadow's rootish line (a new fake salt and time at each run,
# R312's form); local/misc_files/part.info written on the first run only, as the real tool left local/ unchanged in the
# owner's q3 build; faults: "trial" (image-trial's ifs.bin), "shadow" (image-trial's rootish line names another user),
# "extent" (image-e5c's vmdk names another file), "localgen" (image-e5c's local/ rewritten at each run)
set -eu
mkdir -p output/build local/misc_files
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
[ -f local/misc_files/part.info ] || echo "fake part info" > local/misc_files/part.info
if [ "$fault" = localgen ] && [ "${PWD##*/}" = image-e5c ]; then date +%s%N > local/misc_files/part.info; fi
{ echo "FAKE IFS"; cat local/snippets/*.custom 2>/dev/null | sha256sum; } > output/ifs.bin
if [ "$fault" = trial ] && [ "${PWD##*/}" = image-trial ]; then echo "trial-only" >> output/ifs.bin; fi
( find stage -type f -print0 | sort -z | xargs -0 sha256sum; cat local/snippets/data_files.custom ) > output/disk-qemu
ext=disk-qemu
if [ "$fault" = extent ] && [ "${PWD##*/}" = image-e5c ]; then ext=disk-other; head -c 1024 /dev/zero > output/disk-other; fi
printf '# Disk DescriptorFile\nversion=1\n\n# Extent description\nRW 2 FLAT "%s" 0\n' "$ext" > output/disk-qemu.vmdk
echo "fake ifs build file" > output/build/ifs.build
salt=$(head -c 12 /dev/urandom | base64)
printf 'rootish:@S@FAKE%s@%s:%s:0:0:0:0:0:0\nctl_user:@S@FAKEuser@FAKEsalt:1795977141:0:0:0:0:0:0\n' \
  "$(printf '%s' "$salt" | sha256sum | cut -c1-16)" "$salt" "$(date +%s)" > output/build/shadow
if [ "$fault" = shadow ] && [ "${PWD##*/}" = image-trial ]; then sed -i '1s/^rootish:/rootisx:/' output/build/shadow; fi
date +%Y-%m-%dT%H:%M:%S%:z > output/build/build.date
echo "mkqnximage (FAKE): $*"
EOF
cat > "$H/usr/bin/dumpifs" << 'EOF'
#!/bin/bash
# FAKE dumpifs (not the SDP's): the plain listing (a table, then Image SHA512=, Image cksum=, Startup SHA512=,
# Startup cksum=, in the forms the SDP's dumpifs printed in the owner's runs) or, with -x, two files extracted
set -eu
if [ "$1" = -x ]; then
  mkdir -p proc/boot
  echo "2026-11-29T12:00:00-05:00" > proc/boot/build.date
  sha256sum "$2" | cut -d' ' -f1 > proc/boot/startup.sh
  exit 0
fi
f=$1
echo "   Offset     Size  Name"
echo "        0      100  *.boot"
echo "      100      200  proc/boot/startup.sh"
echo "      300       27  proc/boot/build.date"
echo "Image SHA512=$(sha512sum "$f" | cut -d' ' -f1)"
echo "Image cksum=0x$(sha256sum "$f" | cut -c1-8)"
echo "Startup SHA512=$(printf startup | sha512sum | cut -d' ' -f1)"
echo "Startup cksum=0x1234abcd"
EOF
chmod 755 -- "$H/usr/bin/"* "$FAKE/host/common/bin/mkqnximage"
SDPV=("QNX_HOST=$H" "QNX_TARGET=$QT" QNX_CONFIGURATION=fake QNX_CONFIGURATION_EXCLUSIVE=fake)

n=0
try() {   # try NAME [VAR=VALUE...] -- ARGS...: one run with HOME=$T/home-NAME, the last 4 lines of its output and rc
  local name=$1 rc
  shift
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  n=$((n + 1))
  mkdir -p -- "$T/home-$name"
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4c/build-q4c.sh $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash docs/evidence/S-02/q4c/build-q4c.sh "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
rlast() { echo "   record's last line: $(tail -n 1 "$T/home-$1/s02-scratch/q4c/records/build-q4c.txt" | scrub)"; }
try usage --
try notcommit -- nosuch
echo two > "$REPO/two.txt"; g "$REPO" add -A; g "$REPO" commit -q -m two
try nothead -- HEAD~1
try gitvar GIT_X=1 -- HEAD
try makeflags MAKEFLAGS= -- HEAD
try nosdp -- HEAD
try notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
try ok "${SDPV[@]}" -- HEAD
OK=$T/home-ok/s02-scratch/q4c
REC=$OK/records/build-q4c.txt
echo "   record of try ok, its lines but the file lines of the staged lab programs (shown only as counts):"
grep -v -E '^file e5c_staged_bin_(simd|runner|lab_test) ' "$REC" | scrub | sed 's/^/   > /'
echo "   staged lab program lines: $(grep -c -E '^file e5c_staged_bin_(simd|runner|lab_test) ' "$REC")"
echo "   home-folder occurrences in the record (HOME=<try>/home-ok): $(grep -c -F "$T/home-ok" "$REC")"
echo "   e5c: stage/ktrace-rows: '$(cat "$OK/image-e5c/stage/ktrace-rows")' mode $(stat -c %a "$OK/image-e5c/stage/ktrace-rows") (the clone's: '$(cat "$OK/clone/build/image/stage/ktrace-rows")' mode $(stat -c %a "$OK/clone/build/image/stage/ktrace-rows"))"
echo "   the image's stage/ and local/ against the clone's (diff -r -q):"
( cd "$OK" && diff -r -q clone/build/image/stage image-e5c/stage; diff -r -q clone/build/image/local image-e5c/local ) | scrub | sed 's/^/     /'
echo "   folders under the try home: $(cd "$OK" && find . -maxdepth 1 -mindepth 1 -type d | sort | tr '\n' ' ')"
echo "   the record's roles and lines e5-run-q4c.sh and a readout need:"
env -i PATH=/usr/bin:/bin python3 -I -B -c 'import hashlib, os, re, sys
rec = sys.argv[1]
text = open(rec, "rb").read().decode()
files = {}
for l in text.split("\n"):
    m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", l)
    if m:
        files[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
lines = text.split("\n")
if lines and lines[-1] == "":
    lines.pop()
need = ["clone_manifest", "e5c_ifs", "e5c_vmdk", "e5c_disk"] + ["e5c_staged_bin_%s" % b for b in ("lab_test", "reference", "runner", "simd")]
missing = [r for r in need if r not in files]
staged = sorted(k[len("e5c_staged_bin_"):] for k in files if k.startswith("e5c_staged_bin_"))
other = sorted(k for k in files if re.match(r"^e5[a-z]_", k) and not k.startswith("e5c_"))
man = open(os.path.join(os.path.dirname(rec), "clone-deploy-manifest.txt"), "rb").read()
cm = files.get("clone_manifest")
man_ok = cm is not None and hashlib.sha256(man).hexdigest() == cm[1] and len(man) == cm[2]
print("     file lines %d; roles missing: %s; e5 roles of another image: %s" % (len(files), missing or "none", other or "none"))
print("     staged bin roles: %s" % staged)
print("     last line build_q4c=OK: %s; trial= lines: %s; commit= lines: %d" % (
    lines[-1] == "build_q4c=OK", [l for l in lines if l.startswith("trial=")], sum(1 for l in lines if l.startswith("commit="))))
print("     ktrace rows lines: %s" % [l for l in lines if re.match(r"^e5[a-z]_ktrace_rows=", l)])
print("     clone-deploy-manifest.txt beside the record is the clone_manifest file: %s" % man_ok)
ok = (not missing and not other and lines[-1] == "build_q4c=OK" and [l for l in lines if l.startswith("trial=")] == ["trial=SAME"]
      and man_ok and staged == ["lab_test", "reference", "runner", "simd"]
      and [l for l in lines if re.match(r"^e5[a-z]_ktrace_rows=", l)] == ["e5c_ktrace_rows=none"])
print("     record_reading=%s" % ("ok" if ok else "NOT OK"))' "$REC" < /dev/null | scrub
mkdir -p -- "$T/home-again/s02-scratch/q4c"
try again "${SDPV[@]}" -- HEAD
for f in profile ctlsrc extrabin noktrace extent trial shadow localgen; do
  echo "$f" > "$H/fault"
  try "fault-$f" "${SDPV[@]}" -- HEAD
  rlast "fault-$f"
  if [ "$f" = trial ] || [ "$f" = shadow ]; then
    echo "   its trial= line: $(grep '^trial=' "$T/home-fault-$f/s02-scratch/q4c/records/build-q4c.txt")"
  fi
done
rm -f -- "$H/fault"
echo dirty > "$REPO/untracked.txt"
try dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: e5-run-q4c.sh's refusals before any run folder, in a scratch git repository, HOME a try folder"
RR=$T/runrepo
mkdir -p -- "$RR/docs/evidence/S-02/q4c" "$RR/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z" \
  "$RR/docs/evidence/S-01/part1c/Rn2b" "$RR/locks"
cp -- "$QD/e5-run-q4c.sh" "$RR/docs/evidence/S-02/q4c/e5-run-q4c.sh"
cp -- "$ROOT/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt" \
  "$RR/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/"
cp -- "$ROOT/docs/evidence/S-01/part1c/Rn2b/command.txt" "$RR/docs/evidence/S-01/part1c/Rn2b/"
cp -- "$ROOT/locks/host-tools.lock" "$ROOT/locks/accel" "$RR/locks/"
g "$RR" init -q
g "$RR" add -A
g "$RR" commit -q -m one
m=0
okrec() {   # okrec FILE LAST [EXTRA-LINES...]: a record with the e5c file lines, the extra lines, and LAST as last line
  { printf 'build-q4c: try\n'
    printf 'file e5c_ifs image-e5c/output/ifs.bin sha256=%064d bytes=1\n' 0
    printf 'file e5c_vmdk image-e5c/output/disk-qemu.vmdk sha256=%064d bytes=1\n' 0
    printf 'file e5c_disk image-e5c/output/disk-qemu sha256=%064d bytes=1\n' 0
    printf '%s\n' "${@:3}"
    printf '%s\n' "$2"; } > "$1"
}
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...
  local name=$1 setup=$2 rc h q r
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e5home-$name
  q=$h/s02-scratch/q4c
  r=$q/records/build-q4c.txt
  mkdir -p -- "$h"
  case $setup in
    none|norecord) ;;
    notok) mkdir -p -- "$q/records"; printf 'build-q4c: try\nbuild_q4c=STOPPED try\n' > "$r" ;;
    q4arecord) mkdir -p -- "$q/records"; okrec "$r" build_q4a=OK trial=SAME e5c_ktrace_rows=none ;;
    q4brecord) mkdir -p -- "$q/records"; okrec "$r" build_q4b=OK trial=SAME e5c_ktrace_rows=none ;;
    oklast) mkdir -p -- "$q/records"; printf 'build-q4c: try\nbuild_q4c=OK\nmore\n' > "$r" ;;
    norows) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME e5u_ktrace_rows=none ;;
    wrongrows) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME e5c_ktrace_rows=M5 ;;
    tworows) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME e5c_ktrace_rows=none e5c_ktrace_rows=M5 ;;
    notrial) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=DIFFERS e5c_ktrace_rows=none ;;
    twotrial) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME trial=DIFFERS e5c_ktrace_rows=none ;;
    okmissing) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME e5c_ktrace_rows=none ;;
    wronghash) mkdir -p -- "$q/records" "$q/image-e5c/output"
      for f in ifs.bin disk-qemu.vmdk disk-qemu; do echo try > "$q/image-e5c/output/$f"; done
      okrec "$r" build_q4c=OK trial=SAME e5c_ktrace_rows=none ;;
    refr2) mkdir -p -- "$q/records"; okrec "$r" build_q4c=OK trial=SAME e5c_ktrace_rows=none
      echo "a second line" >> "$RR/docs/evidence/S-01/part1c/Rn2b/command.txt" ;;
  esac
  echo "== e5-run-q4c try $m $name ($setup): env -i HOME=<try>/e5home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4c/e5-run-q4c.sh $*" | scrub
  ( cd "$RR" && env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q4c/e5-run-q4c.sh "$@" < /dev/null ) \
    > "$T/e5out-$name.txt" 2>&1
  rc=$?
  [ "$setup" != refr2 ] || cp -- "$ROOT/docs/evidence/S-01/part1c/Rn2b/command.txt" "$RR/docs/evidence/S-01/part1c/Rn2b/"
  echo "   rc=$rc"
  scrub < "$T/e5out-$name.txt" | tail -n 3 | sed 's/^/   | /'
  echo "   runs/ under the try home afterwards: $([ -e "$q/runs" ] && (cd "$q/runs" && find . -mindepth 1 -maxdepth 1 | sort | tr '\n' ' ') || echo none)"
}
try_run noarg none --
try_run badarg none -- e5x
try_run oldarg none -- e5u
try_run twoargs none -- e5o e5r
try_run norecord norecord -- e5o
try_run notok notok -- e5r
try_run q4arecord q4arecord -- e5o
try_run q4brecord q4brecord -- e5r
try_run oklast oklast -- e5o
try_run norows norows -- e5r
try_run wrongrows wrongrows -- e5o
try_run tworows tworows -- e5r
try_run notrial notrial -- e5o
try_run twotrial twotrial -- e5r
try_run gitvar none GIT_X=1 -- e5o
try_run refr2 refr2 -- e5r
try_run okmissing okmissing -- e5o
try_run wronghash wronghash -- e5r
echo "   reference files unchanged after part 2: $(cmp -s "$ROOT/docs/evidence/S-01/part1c/Rn2b/command.txt" "$RR/docs/evidence/S-01/part1c/Rn2b/command.txt" && echo yes || echo NO)"

echo "== part 3: build-q4c.sh's step 3 against build-q4a.sh's"
cut3() { awk '/^say "3\. the unchanged-image trial"/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$1"; }
cut3 "$QD/build-q4c.sh" > "$T/step3-q4c.txt"
cut3 "$SRC/q4a/build-q4a.sh" > "$T/step3-q4a.txt"
echo "   lines: build-q4c.sh $(wc -l < "$T/step3-q4c.txt"), build-q4a.sh $(wc -l < "$T/step3-q4a.txt") (sha256 $(sha256sum "$SRC/q4a/build-q4a.sh" | cut -c1-16)...); cmp: $(cmp -s "$T/step3-q4c.txt" "$T/step3-q4a.txt" && echo same || echo differ)"

echo "== part 4: each mode's QEMU line from e5-run-q4c.sh's own lines, its word diff and the word check"
H4=$T/home4
mkdir -p -- "$H4"
mkdriver() {   # mkdriver SCRIPT OUT: a driver holding SCRIPT's tilde() and its QEMU command-line section, unchanged
  { echo 'set -u'
    echo 'N=$1; RUN=$2; QEMU=/usr/bin/qemu-system-x86_64; TMO=1200'
    echo 'REF_O=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt'
    echo 'REF_R=docs/evidence/S-01/part1c/Rn2b/command.txt'
    echo 'die() { echo "STOPPED: $*"; exit 1; }; say() { echo "e5-run-q4c: $*"; }'
    awk '/^tilde\(\) \{/ {on = 1} on {print} on && /^\}/ {exit}' "$1"
    awk '/^# ---- the QEMU command line/ {on = 1} /^# ---- the run$/ {exit} on {print}' "$1"; } > "$2"
}
wordcheck() {   # wordcheck MODE RUNNAME RUNDIR: the reference against this line, word by word
  env -i PATH=/usr/bin:/bin python3 -I -B -c 'import sys
mode, run, d = sys.argv[1:4]
ref = open(d + "/ref-qemu.txt").read().split()
mine = open(d + "/qemu-line.txt").read().split()
new = "~/s02-scratch/q4c/runs/%s/" % run
if mode == "e5o":
    want = ["-smp", "-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
    swaps = [("build/run/matrix-reference-20261119T175128Z/", new)]
else:
    want = ["-icount", "-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
    swaps = [("~/s01-scratch/image/", new + "image/output/"), ("~/s01-scratch/runs/Rn2b/", new)]
diffs = [j for j in range(min(len(ref), len(mine))) if ref[j] != mine[j]]
after = [ref[j - 1] for j in diffs]
def swapped(a):
    for o, n in swaps:
        a = a.replace(o, n)
    return a
each = all((ref[j - 1] == "-smp" and ref[j] == "2" and mine[j] == "1") or
           (ref[j - 1] != "-smp" and swapped(ref[j]) == mine[j] and ref[j] != mine[j]) for j in diffs)
ok = len(ref) == len(mine) and after == want and each
print("   wordcheck %s=%s words %d and %d; %d differ, after %s; each equal after its swap: %s" % (
    mode, "PASS" if ok else "FAIL", len(ref), len(mine), len(diffs), " ".join(after), "yes" if each else "no"))' "$1" "$2" "$3" < /dev/null
}
p4() {   # p4 LABEL SCRIPT MODE
  local d run=$3-20990101T000000Z
  d=$H4/$1/s02-scratch/q4c/runs/$run
  mkdir -p -- "$d"
  : > "$d/run.txt"
  mkdriver "$2" "$T/driver-$1.sh"
  ( cd "$ROOT" && env -i "HOME=$H4/$1" PATH=/usr/bin:/bin bash --norc "$T/driver-$1.sh" "$3" "$d" < /dev/null ) > "$T/p4-$1.txt" 2>&1
  echo "   [$1] driver rc=$?; its output (the word diff as e5-run-q4c.sh prints it):"
  scrub < "$T/p4-$1.txt" | sed 's/^/   | /'
  echo "   [$1] run.txt lines: $(scrub < "$d/run.txt" | cut -c1-60 | tr '\n' '|')"
  wordcheck "$3" "$run" "$d"
}
p4 e5o "$QD/e5-run-q4c.sh" e5o
p4 e5r "$QD/e5-run-q4c.sh" e5r
sed 's/ -m 1G / -m 2G /' "$QD/e5-run-q4c.sh" > "$T/mutant-e5-run-q4c.sh"
echo "   mutant: -m 1G -> -m 2G on $(diff "$QD/e5-run-q4c.sh" "$T/mutant-e5-run-q4c.sh" | grep -c '^>') line(s) of a copy (both modes)"
p4 mutant-e5o "$T/mutant-e5-run-q4c.sh" e5o
p4 mutant-e5r "$T/mutant-e5-run-q4c.sh" e5r
echo "try-scripts-q4c: done (read each try's rc and last lines above; part 4 prints wordcheck lines; a try is not a record)"

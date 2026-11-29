#!/bin/bash --norc
# try-scripts-r312.sh: throwaway, not product code (S-02 NEXT 48, R312). docs/evidence/S-02/q3/try-scripts.sh (as
# committed at ebde21b) with three changes, for a whole-script try of build-q3.sh after R312's change: the fake
# mkqnximage also writes output/build/shadow in the form of the owner's first build (two lines; rootish's field 2 made
# up from a new random fake salt and field 3 the time in seconds, at each build), a planted fault "shadow" (image-trial's
# rootish line names another user), and its scratch folder build/s02/q3b/try/. Part 3 is unchanged: after R312 its
# cmp is wanted to say differ. Diff against the original: docs/evidence/S-02/q3b/try-scripts-r312.diff.
# try-scripts.sh: throwaway, not product code (S-02 E8, R186). TRIES of docs/evidence/S-02/q3/build-q3.sh and
# e8-run.sh in the builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of
# a build or a run. Every path it writes is under build/s02/q3/try/ (made again each time); HOME is a folder there.
# Part 1: build-q3.sh, copied with E8's scratch files, host/vmdk_extents.py, target/tests/lab_test.c and
#   target/secpol/lab-policy.txt into a scratch git repository, run with FAKE SDP tools (a fake make, qcc, gcc,
#   dumpifs and mkqnximage, and a fake libsecpolev.so.1: written below, in the forms the real recipes and tools write
#   that build-q3.sh reads; they are not the SDP's): each refusal before anything is made, a full fake run to
#   build_q3=OK with trial=SAME, a rerun into the same home, and planted faults the script's checks catch.
# Part 2: e8-run.sh, in a scratch git repository holding it at its path with the lab run's commands.txt and the two
#   locks it reads: each refusal that comes before any run folder is made.
# Part 3: build-q3.sh's trial comparison, from its line `listfiles() {` to its line `say "trial=$trial`, compared
#   byte for byte with build-q1.sh's (docs/evidence/S-02/q1c/compare-try.sh tried that block, R307).
# Every try runs under env -i with only the variables it names. Paths in the output: the try folder written as <try>,
# the repository's as <repo>, the home folder as ~ (as data).
# Run from the repository root: bash --norc docs/evidence/S-02/q3b/try-scripts-r312.sh
set -u
ROOT=$PWD
SRC=$ROOT/docs/evidence/S-02
QD=${TRY_SCRIPTS_DIR:-$SRC/q3}   # where build-q3.sh and e8-run.sh are read from (the builder's drafts before the move)
T=$ROOT/build/s02/q3b/try
[ -f "$QD/build-q3.sh" ] && [ -f "$QD/e8-run.sh" ] && [ -f "$SRC/q1/build-q1.sh" ] || { echo "run from the repository root"; exit 1; }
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
echo "try-scripts: script sha256=$(sha256sum "$0" | cut -d' ' -f1)"
for f in build-q3.sh e8-run.sh; do echo "try-scripts: $f sha256=$(sha256sum "$QD/$f" | cut -d' ' -f1)"; done
for f in scratch/e8_monitor.c scratch/e8_lab_test.c scratch/e8_autorun.sh; do
  echo "try-scripts: docs/evidence/S-02/$f sha256=$(sha256sum "$SRC/$f" | cut -d' ' -f1)"
done

echo "== part 1: build-q3.sh with FAKE SDP tools, in a scratch git repository"
mkdir -p -- "$REPO/docs/evidence/S-02/q3" "$REPO/docs/evidence/S-02/scratch" "$REPO/host" "$REPO/target/tests" \
  "$REPO/target/secpol" "$REPO/target/include"
cp -- "$QD/build-q3.sh" "$REPO/docs/evidence/S-02/q3/build-q3.sh"
cp -- "$SRC/scratch/e8_monitor.c" "$SRC/scratch/e8_lab_test.c" "$SRC/scratch/e8_autorun.sh" "$REPO/docs/evidence/S-02/scratch/"
cp -- "$ROOT/host/vmdk_extents.py" "$REPO/host/"
cp -- "$ROOT/target/tests/lab_test.c" "$REPO/target/tests/"
cp -- "$ROOT/target/secpol/lab-policy.txt" "$REPO/target/secpol/"
echo '/* placeholder */' > "$REPO/target/include/placeholder.h"
echo '# placeholder' > "$REPO/Makefile"
g "$REPO" init -q
g "$REPO" add -A
g "$REPO" commit -q -m one

# ---- fake SDP: QNX_HOST=$FAKE/host/linux/x86_64; mkqnximage at $QNX_HOST/../../common/bin
H=$FAKE/host/linux/x86_64
QT=$FAKE/target/qnx
mkdir -p -- "$H/usr/bin" "$FAKE/host/common/bin" "$QT/x86_64/lib"
printf 'FAKE libsecpolev.so.1\n' > "$QT/x86_64/lib/libsecpolev.so.1"
cat > "$H/usr/bin/make" << 'EOF'
#!/bin/bash
# FAKE make for try-scripts.sh (not the SDP's make). A fault is chosen by $QNX_HOST/fault.
set -eu
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
case $1 in
  --version) echo "GNU Make 4.4.1 (FAKE)" ;;
  target)
    mkdir -p build/target/x86_64
    for p in simd runner lab_test reference unapproved_client boundary_probe; do
      printf 'fake lab binary %s\n' "$p" > "build/target/x86_64/$p"
    done
    echo "git_commit=$(/usr/bin/git rev-parse HEAD)" > build/target/build-stamp.txt ;;
  image)
    [ "$2" = PROFILE=lab ] || { echo "fake make: not PROFILE=lab"; exit 2; }
    I=build/image
    mkdir -p "$I/stage/bin" "$I/local/snippets"
    cp -p build/target/x86_64/* "$I/stage/bin/"
    echo '#!/bin/sh' > "$I/stage/autorun.sh"
    echo lab > "$I/stage/profile"
    cp -p target/secpol/lab-policy.txt "$I/stage/policy.txt"
    [ "$fault" != policy ] || echo '# changed' >> "$I/stage/policy.txt"
    printf 'C6 C7\n' > "$I/stage/ktrace-rows"
    chmod 444 "$I/stage/ktrace-rows"
    {
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab'
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab/bin'
      for f in "$I"/stage/bin/*; do n=${f##*/}; echo "[uid=0 gid=0 perms=755] crashlab/bin/$n = stage/bin/$n"; done
      echo '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh'
      echo '[uid=0 gid=0 perms=444] crashlab/profile = stage/profile'
      [ "$fault" = noktrace ] || echo '[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows'
    } > "$I/local/snippets/data_files.custom"
    args="--noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G --secpol=secure --policy=stage/policy.txt --users=ctl_user"
    ( cd "$I" && "$QNX_HOST/../../common/bin/mkqnximage" $args )
    prof=lab
    [ "$fault" != profile ] || prof=sim
    { echo "profile=$prof"; cat build/target/build-stamp.txt
      echo "qcc_flags=-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=."
      echo "mkqnximage_cmd=cd build/image && PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin <QNX_HOST>/../../common/bin/mkqnximage $args"
      echo "ktrace_rows=C6 C7"
      ( cd "$I" && sha256sum output/ifs.bin output/disk-qemu.vmdk output/disk-qemu ); } > build/deploy-manifest.txt ;;
  *) echo "fake make: unknown target $1"; exit 2 ;;
esac
EOF
cat > "$H/usr/bin/qcc" << 'EOF'
#!/bin/bash
# FAKE qcc (not the SDP's): writes a small file at -o's path naming the .c source and the -l and -I words it got
set -eu
out="" src="" extra=""
while [ $# -gt 0 ]; do
  case $1 in
    -o) out=$2; shift ;;
    *.c) src=$1 ;;
    -l*|-I*) extra="$extra ${1%%/*}" ;;
  esac
  shift
done
[ -n "$out" ] && [ -f "$src" ] || { echo "fake qcc: no -o or no source"; exit 1; }
printf 'fake qcc output of %s sha256 %s%s\n' "$src" "$(sha256sum "$src" | cut -d' ' -f1)" "$extra" > "$out"
EOF
printf '#!/bin/bash\necho "ntox86_64-gcc (FAKE) 12.2.0"\n' > "$H/usr/bin/ntox86_64-gcc"
cat > "$FAKE/host/common/bin/mkqnximage" << 'EOF'
#!/bin/bash
# FAKE mkqnximage (not the SDP's): output/ made from the image folder's own files, the same inputs giving the same
# bytes but for output/build/build.date; a fault "trial" changes image-trial's ifs.bin
set -eu
mkdir -p output/build
{ echo "FAKE IFS"; cat local/snippets/*.custom 2>/dev/null | sha256sum; } > output/ifs.bin
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
if [ "$fault" = trial ] && [ "${PWD##*/}" = image-trial ]; then echo "trial-only" >> output/ifs.bin; fi
( find stage -type f -print0 | sort -z | xargs -0 sha256sum; cat local/snippets/data_files.custom ) > output/disk-qemu
ext=disk-qemu
if [ "$fault" = extent ] && [ "${PWD##*/}" = image-e8a ]; then ext=disk-other; head -c 1024 /dev/zero > output/disk-other; fi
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
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q3/build-q3.sh $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash docs/evidence/S-02/q3/build-q3.sh "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
rlast() { echo "   record's last line: $(tail -n 1 "$T/home-$1/s02-scratch/q3/records/build-q3.txt" | scrub)"; }
try usage --
try notcommit -- nosuch
echo two > "$REPO/two.txt"; g "$REPO" add -A; g "$REPO" commit -q -m two
try nothead -- HEAD~1
try gitvar GIT_X=1 -- HEAD
try makeflags MAKEFLAGS= -- HEAD
try nosdp -- HEAD
try notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
mv -- "$QT/x86_64/lib/libsecpolev.so.1" "$T/libsecpolev.away"
try nolib "${SDPV[@]}" -- HEAD
mv -- "$T/libsecpolev.away" "$QT/x86_64/lib/libsecpolev.so.1"
try ok "${SDPV[@]}" -- HEAD
OK=$T/home-ok/s02-scratch/q3
echo "   record of try ok, its lines but the file lines of the lab programs staged (shown only as counts):"
grep -v -E '^file e8[ab]_staged_bin_(simd|runner|reference|unapproved_client|boundary_probe) ' "$OK/records/build-q3.txt" \
  | scrub | sed 's/^/   > /'
echo "   staged lab program lines: $(grep -c -E '^file e8[ab]_staged_bin_(simd|runner|reference|unapproved_client|boundary_probe) ' "$OK/records/build-q3.txt")"
echo "   home-folder occurrences in the record (HOME=<try>/home-ok): $(grep -c -F "$T/home-ok" "$OK/records/build-q3.txt")"
for x in e8a e8b; do
  echo "   $x: stage/ktrace-rows: $(cat "$OK/image-$x/stage/ktrace-rows"); data_files.custom's last 3 lines:"
  tail -n 3 "$OK/image-$x/local/snippets/data_files.custom" | sed 's/^/     /'
  echo "   $x: staged lab_test = e8-bin/lab_test: $(cmp -s "$OK/image-$x/stage/bin/lab_test" "$OK/e8-bin/lab_test" && echo yes || echo no); its fake text: $(cut -c1-90 "$OK/image-$x/stage/bin/lab_test")"
done
echo "   the two images' stage/ and local/ differ only in (diff -r -q):"
( cd "$OK" && diff -r -q image-e8a/stage image-e8b/stage; diff -r -q image-e8a/local image-e8b/local ) | scrub | sed 's/^/     /'
echo "   e8_monitor's fake text: $(cut -c1-120 "$OK/e8-bin/e8_monitor" | scrub)"
echo "   folders under the try home: $(cd "$OK" && find . -maxdepth 1 -mindepth 1 -type d | sort | tr '\n' ' ')"
mkdir -p -- "$T/home-again/s02-scratch/q3"
try again "${SDPV[@]}" -- HEAD
for f in profile noktrace policy extent trial shadow; do
  echo "$f" > "$H/fault"
  try "fault-$f" "${SDPV[@]}" -- HEAD
  rlast "fault-$f"
  if [ "$f" = trial ] || [ "$f" = shadow ]; then
    echo "   its trial= line: $(grep '^trial=' "$T/home-fault-$f/s02-scratch/q3/records/build-q3.txt")"
  fi
  if [ "$f" = shadow ]; then
    echo "   its trial_shadow line's first 4 words: $(grep '^trial_shadow=' "$T/home-fault-$f/s02-scratch/q3/records/build-q3.txt" | cut -d' ' -f1-4)"
  fi
done
rm -f -- "$H/fault"
echo dirty > "$REPO/untracked.txt"
try dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: e8-run.sh's refusals before any run folder, in a scratch git repository, HOME a try folder"
RR=$T/runrepo
mkdir -p -- "$RR/docs/evidence/S-02/q3" "$RR/docs/evidence/T-04d/runs/lab-20261119T173829Z" "$RR/locks"
cp -- "$QD/e8-run.sh" "$RR/docs/evidence/S-02/q3/e8-run.sh"
cp -- "$ROOT/docs/evidence/T-04d/runs/lab-20261119T173829Z/commands.txt" "$RR/docs/evidence/T-04d/runs/lab-20261119T173829Z/"
cp -- "$ROOT/locks/host-tools.lock" "$ROOT/locks/accel" "$RR/locks/"
g "$RR" init -q
g "$RR" add -A
g "$RR" commit -q -m one
m=0
okrec() {   # okrec FILE [EXTRA-LINES...]: a record that passes every check before the image files
  { printf 'build-q3: try\n'
    for x in e8a e8b; do
      printf 'file %s_ifs image-%s/output/ifs.bin sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_vmdk image-%s/output/disk-qemu.vmdk sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_disk image-%s/output/disk-qemu sha256=%064d bytes=1\n' "$x" "$x" 0
    done
    printf '%s\n' "${@:2}"
    printf 'build_q3=OK\n'; } > "$1"
}
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...
  local name=$1 setup=$2 rc h q
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e8home-$name
  q=$h/s02-scratch/q3
  mkdir -p -- "$h"
  case $setup in
    none|norecord) ;;
    notok) mkdir -p -- "$q/records"; printf 'build-q3: try\nbuild_q3=STOPPED try\n' > "$q/records/build-q3.txt" ;;
    oklast) mkdir -p -- "$q/records"; printf 'build-q3: try\nbuild_q3=OK\nmore\n' > "$q/records/build-q3.txt" ;;
    norows) mkdir -p -- "$q/records"; okrec "$q/records/build-q3.txt" trial=SAME e8b_ktrace_rows=none ;;
    notrial) mkdir -p -- "$q/records"; okrec "$q/records/build-q3.txt" trial=DIFFERS e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
    okmissing) mkdir -p -- "$q/records"; okrec "$q/records/build-q3.txt" trial=SAME e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
  esac
  echo "== e8-run try $m $name ($setup): env -i HOME=<try>/e8home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q3/e8-run.sh $*" | scrub
  ( cd "$RR" && env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q3/e8-run.sh "$@" < /dev/null ) \
    > "$T/e8out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/e8out-$name.txt" | tail -n 3 | sed 's/^/   | /'
  echo "   folders under the try home afterwards: $(cd "$h" && find . -mindepth 1 -type d | sort | tr '\n' ' ')"
}
try_run noarg none --
try_run badarg none -- e8c
try_run twoargs none -- e8a e8b
try_run norecord norecord -- e8a
try_run notok notok -- e8a
try_run oklast oklast -- e8b
try_run norows norows -- e8a
try_run notrial notrial -- e8a
try_run gitvar none GIT_X=1 -- e8a
try_run okmissing okmissing -- e8b

echo "== part 3: build-q3.sh's trial comparison against build-q1.sh's"
awk '/^listfiles\(\) \{/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$QD/build-q3.sh" > "$T/block-q3.txt"
awk '/^listfiles\(\) \{/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$SRC/q1/build-q1.sh" > "$T/block-q1.txt"
echo "   lines: build-q3.sh $(wc -l < "$T/block-q3.txt"), build-q1.sh $(wc -l < "$T/block-q1.txt"); cmp: $(cmp -s "$T/block-q3.txt" "$T/block-q1.txt" && echo same || echo differ)"
echo "try-scripts: done (read each try's rc and last lines above; no verdict line: a try is not a record)"

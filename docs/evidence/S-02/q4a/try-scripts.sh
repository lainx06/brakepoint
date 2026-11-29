#!/bin/bash --norc
# try-scripts.sh: throwaway, not product code (S-02 E5, R186). TRIES of docs/evidence/S-02/q4a/build-q4a.sh and
# e5-run.sh in the builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of
# a build or a run. Every path it writes is under the try folder (made again each time); HOME is a folder there.
# It is docs/evidence/S-02/q3/try-scripts.sh's method (with docs/evidence/S-02/q3b/try-scripts-r312.sh's fake shadow):
# Part 1: build-q4a.sh, copied with host/vmdk_extents.py, target/controllers/reference.c and
#   target/secpol/lab-policy.txt into a scratch git repository, run with FAKE SDP tools (a fake make, qcc, gcc, dumpifs
#   and mkqnximage: written below, in the forms the real recipes and tools write that build-q4a.sh reads; they are not
#   the SDP's): each refusal before anything is made, a full fake run to build_q4a=OK with trial=SAME, a rerun into
#   the same home, and planted faults the script's checks catch. Then e5_gate.py's own reading of the fake record:
#   its record_files() and the roles, lines and manifest copy its inputs reading needs (docs/evidence/S-02/scratch/
#   e5_gate.py, imported by path).
# Part 2: e5-run.sh, in a scratch git repository holding it at its path with the matrix run's commands.txt and the two
#   locks it reads: each refusal that comes before any run folder is made.
# Part 3: build-q4a.sh's step 3, from its line `say "3. the unchanged-image trial"` to its line `say "trial=$trial`,
#   compared byte for byte with build-q3.sh's (0f2a00e9, R313).
# Every try runs under env -i with only the variables it names. Paths in the output: the try folder written as <try>,
# the repository's as <repo>, the home folder as ~ (as data).
# Run from the repository root: bash --norc <this file> (TRY_SCRIPTS_DIR names the folder holding the drafts of
# build-q4a.sh and e5-run.sh; default docs/evidence/S-02/q4a; TRY_DIR the try folder; default build/s02/q4a/try)
set -u
ROOT=$PWD
SRC=$ROOT/docs/evidence/S-02
QD=${TRY_SCRIPTS_DIR:-$SRC/q4a}
T=$ROOT/${TRY_DIR:-build/s02/q4a/try}
[ -f "$QD/build-q4a.sh" ] && [ -f "$QD/e5-run.sh" ] && [ -f "$SRC/q3/build-q3.sh" ] && [ -f "$SRC/scratch/e5_gate.py" ] \
  || { echo "run from the repository root"; exit 1; }
case $T in "$ROOT"/build/*) ;; *) echo "the try folder must be under build/"; exit 1 ;; esac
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
for f in build-q4a.sh e5-run.sh; do echo "try-scripts: $f sha256=$(sha256sum "$QD/$f" | cut -d' ' -f1)"; done
echo "try-scripts: docs/evidence/S-02/scratch/e5_gate.py sha256=$(sha256sum "$SRC/scratch/e5_gate.py" | cut -d' ' -f1)"

echo "== part 1: build-q4a.sh with FAKE SDP tools, in a scratch git repository"
mkdir -p -- "$REPO/docs/evidence/S-02/q4a" "$REPO/host" "$REPO/target/controllers" "$REPO/target/secpol" \
  "$REPO/target/tests/fixtures"
cp -- "$QD/build-q4a.sh" "$REPO/docs/evidence/S-02/q4a/build-q4a.sh"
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
# FAKE make for try-scripts.sh (not the SDP's make). A fault is chosen by $QNX_HOST/fault.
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
# "extent" (image-e5u's vmdk names another file), "localgen" (image-e5t's local/ rewritten at each run)
set -eu
mkdir -p output/build local/misc_files
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
[ -f local/misc_files/part.info ] || echo "fake part info" > local/misc_files/part.info
if [ "$fault" = localgen ] && [ "${PWD##*/}" = image-e5t ]; then date +%s%N > local/misc_files/part.info; fi
{ echo "FAKE IFS"; cat local/snippets/*.custom 2>/dev/null | sha256sum; } > output/ifs.bin
if [ "$fault" = trial ] && [ "${PWD##*/}" = image-trial ]; then echo "trial-only" >> output/ifs.bin; fi
( find stage -type f -print0 | sort -z | xargs -0 sha256sum; cat local/snippets/data_files.custom ) > output/disk-qemu
ext=disk-qemu
if [ "$fault" = extent ] && [ "${PWD##*/}" = image-e5u ]; then ext=disk-other; head -c 1024 /dev/zero > output/disk-other; fi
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
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4a/build-q4a.sh $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash docs/evidence/S-02/q4a/build-q4a.sh "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
rlast() { echo "   record's last line: $(tail -n 1 "$T/home-$1/s02-scratch/q4a/records/build-q4a.txt" | scrub)"; }
try usage --
try notcommit -- nosuch
echo two > "$REPO/two.txt"; g "$REPO" add -A; g "$REPO" commit -q -m two
try nothead -- HEAD~1
try gitvar GIT_X=1 -- HEAD
try makeflags MAKEFLAGS= -- HEAD
try nosdp -- HEAD
try notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
try ok "${SDPV[@]}" -- HEAD
OK=$T/home-ok/s02-scratch/q4a
REC=$OK/records/build-q4a.txt
echo "   record of try ok, its lines but the file lines of the staged lab programs (shown only as counts):"
grep -v -E '^file e5[ut]_staged_bin_(simd|runner|lab_test) ' "$REC" | scrub | sed 's/^/   > /'
echo "   staged lab program lines: $(grep -c -E '^file e5[ut]_staged_bin_(simd|runner|lab_test) ' "$REC")"
echo "   home-folder occurrences in the record (HOME=<try>/home-ok): $(grep -c -F "$T/home-ok" "$REC")"
for x in e5u e5t; do
  echo "   $x: stage/ktrace-rows: '$(cat "$OK/image-$x/stage/ktrace-rows")' mode $(stat -c %a "$OK/image-$x/stage/ktrace-rows") (the clone's: '$(cat "$OK/clone/build/image/stage/ktrace-rows")' mode $(stat -c %a "$OK/clone/build/image/stage/ktrace-rows"))"
done
echo "   the two images' stage/ and local/ differ only in (diff -r -q):"
( cd "$OK" && diff -r -q image-e5u/stage image-e5t/stage; diff -r -q image-e5u/local image-e5t/local ) | scrub | sed 's/^/     /'
echo "   each image's stage/ and local/ against the clone's (diff -r -q):"
for x in e5u e5t; do
  ( cd "$OK" && diff -r -q clone/build/image/stage "image-$x/stage"; diff -r -q clone/build/image/local "image-$x/local" ) | scrub | sed 's/^/     /'
done
echo "   folders under the try home: $(cd "$OK" && find . -maxdepth 1 -mindepth 1 -type d | sort | tr '\n' ' ')"
echo "   e5_gate.py's reading of this record (its record_files(), imported by path; the roles and lines its inputs need):"
env -i PATH=/usr/bin:/bin python3 -I -B -c 'import hashlib, importlib.util, os, sys
spec = importlib.util.spec_from_file_location("e5_gate_try", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
rec = sys.argv[2]
text = open(rec, "rb").read().decode()
files = m.record_files(text)
lines = text.split("\n")
if lines and lines[-1] == "":
    lines.pop()
need = ["clone_manifest"] + ["%s_%s" % (x, r) for x in ("e5u", "e5t") for r in ("ifs", "vmdk", "disk")]
need += ["%s_staged_bin_%s" % (x, b) for x in ("e5u", "e5t") for b in ("lab_test", "reference", "runner", "simd")]
missing = [r for r in need if r not in files]
staged = {x: sorted(k[len(x) + 12:] for k in files if k.startswith(x + "_staged_bin_")) for x in ("e5u", "e5t")}
man = open(os.path.join(os.path.dirname(rec), "clone-deploy-manifest.txt"), "rb").read()
cm = files.get("clone_manifest")
man_ok = cm is not None and hashlib.sha256(man).hexdigest() == cm[1] and len(man) == cm[2]
print("     record_files(): %d file lines; roles missing: %s" % (len(files), missing or "none"))
print("     staged bin roles: e5u %s, e5t %s" % (staged["e5u"], staged["e5t"]))
print("     last line build_q4a=OK: %s; trial=SAME lines: %d; commit= lines: %d" % (
    lines[-1] == "build_q4a=OK", lines.count("trial=SAME"), sum(1 for l in lines if l.startswith("commit="))))
print("     ktrace rows lines: %s" % [l for l in lines if l.startswith(("e5u_ktrace_rows=", "e5t_ktrace_rows="))])
print("     clone-deploy-manifest.txt beside the record is the clone_manifest file: %s" % man_ok)
ok = not missing and lines[-1] == "build_q4a=OK" and lines.count("trial=SAME") == 1 and man_ok and \
    staged["e5u"] == staged["e5t"] == ["lab_test", "reference", "runner", "simd"]
print("     gate_reading=%s" % ("ok" if ok else "NOT OK"))' "$SRC/scratch/e5_gate.py" "$REC" < /dev/null | scrub
mkdir -p -- "$T/home-again/s02-scratch/q4a"
try again "${SDPV[@]}" -- HEAD
for f in profile ctlsrc extrabin noktrace extent trial shadow localgen; do
  echo "$f" > "$H/fault"
  try "fault-$f" "${SDPV[@]}" -- HEAD
  rlast "fault-$f"
  if [ "$f" = trial ] || [ "$f" = shadow ]; then
    echo "   its trial= line: $(grep '^trial=' "$T/home-fault-$f/s02-scratch/q4a/records/build-q4a.txt")"
  fi
done
rm -f -- "$H/fault"
echo dirty > "$REPO/untracked.txt"
try dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: e5-run.sh's refusals before any run folder, in a scratch git repository, HOME a try folder"
RR=$T/runrepo
mkdir -p -- "$RR/docs/evidence/S-02/q4a" "$RR/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z" "$RR/locks"
cp -- "$QD/e5-run.sh" "$RR/docs/evidence/S-02/q4a/e5-run.sh"
cp -- "$ROOT/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt" \
  "$RR/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/"
cp -- "$ROOT/locks/host-tools.lock" "$ROOT/locks/accel" "$RR/locks/"
g "$RR" init -q
g "$RR" add -A
g "$RR" commit -q -m one
m=0
okrec() {   # okrec FILE [EXTRA-LINES...]: a record that passes every check before the image files
  { printf 'build-q4a: try\n'
    for x in e5u e5t; do
      printf 'file %s_ifs image-%s/output/ifs.bin sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_vmdk image-%s/output/disk-qemu.vmdk sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_disk image-%s/output/disk-qemu sha256=%064d bytes=1\n' "$x" "$x" 0
    done
    printf '%s\n' "${@:2}"
    printf 'build_q4a=OK\n'; } > "$1"
}
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...
  local name=$1 setup=$2 rc h q
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e5home-$name
  q=$h/s02-scratch/q4a
  mkdir -p -- "$h"
  case $setup in
    none|norecord) ;;
    notok) mkdir -p -- "$q/records"; printf 'build-q4a: try\nbuild_q4a=STOPPED try\n' > "$q/records/build-q4a.txt" ;;
    oklast) mkdir -p -- "$q/records"; printf 'build-q4a: try\nbuild_q4a=OK\nmore\n' > "$q/records/build-q4a.txt" ;;
    norows) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=SAME 'e5t_ktrace_rows=M1 M2 M3 M4 M5' ;;
    wrongrows) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=SAME e5u_ktrace_rows=none e5t_ktrace_rows=M5 ;;
    tworows) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=SAME e5u_ktrace_rows=none e5u_ktrace_rows=M5 'e5t_ktrace_rows=M1 M2 M3 M4 M5' ;;
    notrial) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=DIFFERS e5u_ktrace_rows=none 'e5t_ktrace_rows=M1 M2 M3 M4 M5' ;;
    twotrial) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=SAME trial=DIFFERS e5u_ktrace_rows=none 'e5t_ktrace_rows=M1 M2 M3 M4 M5' ;;
    okmissing) mkdir -p -- "$q/records"; okrec "$q/records/build-q4a.txt" trial=SAME e5u_ktrace_rows=none 'e5t_ktrace_rows=M1 M2 M3 M4 M5' ;;
  esac
  echo "== e5-run try $m $name ($setup): env -i HOME=<try>/e5home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4a/e5-run.sh $*" | scrub
  ( cd "$RR" && env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q4a/e5-run.sh "$@" < /dev/null ) \
    > "$T/e5out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/e5out-$name.txt" | tail -n 3 | sed 's/^/   | /'
  echo "   folders under the try home afterwards: $(cd "$h" && find . -mindepth 1 -type d | sort | tr '\n' ' ')"
}
try_run noarg none --
try_run badarg none -- e5x
try_run oldarg none -- e8a
try_run twoargs none -- e5u e5t
try_run norecord norecord -- e5u
try_run notok notok -- e5u
try_run oklast oklast -- e5t
try_run norows norows -- e5u
try_run wrongrows wrongrows -- e5t
try_run tworows tworows -- e5u
try_run notrial notrial -- e5u
try_run twotrial twotrial -- e5t
try_run gitvar none GIT_X=1 -- e5u
try_run okmissing okmissing -- e5t

echo "== part 3: build-q4a.sh's step 3 against build-q3.sh's"
cut3() { awk '/^say "3\. the unchanged-image trial"/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$1"; }
cut3 "$QD/build-q4a.sh" > "$T/step3-q4a.txt"
cut3 "$SRC/q3/build-q3.sh" > "$T/step3-q3.txt"
echo "   lines: build-q4a.sh $(wc -l < "$T/step3-q4a.txt"), build-q3.sh $(wc -l < "$T/step3-q3.txt") (sha256 $(sha256sum "$SRC/q3/build-q3.sh" | cut -c1-16)...); cmp: $(cmp -s "$T/step3-q4a.txt" "$T/step3-q3.txt" && echo same || echo differ)"
echo "try-scripts: done (read each try's rc and last lines above; no verdict line: a try is not a record)"

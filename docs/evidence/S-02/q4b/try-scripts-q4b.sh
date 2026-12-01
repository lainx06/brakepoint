#!/bin/bash --norc
# try-scripts-q4b.sh: throwaway, not product code (S-02 E5, R186). TRIES of docs/evidence/S-02/q4b/build-q4b.sh and
# e5-run-q4b.sh in the builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of
# a build or a run. Every path it writes is under the try folder (made again each time); HOME is a folder there.
# It is docs/evidence/S-02/q4a/try-scripts.sh's method (0c8112a) with q4b's scripts:
# Part 1: build-q4b.sh, copied with host/vmdk_extents.py, target/controllers/reference.c and logblock.c,
#   target/secpol/lab-policy.txt, the five committed matrix fixtures and the two scratch sources it stages
#   (docs/evidence/S-02/scratch/e5_hog.c and e5_autorun.sh) into a scratch git repository, run with FAKE SDP tools (a
#   fake make, qcc, gcc, dumpifs and mkqnximage: written below, in the forms the real recipes and tools write that
#   build-q4b.sh reads; they are not the SDP's): each refusal before anything is made, a full fake run to build_q4b=OK
#   with trial=SAME (both clones' trials SAME), a rerun into the same home, and planted faults the script's checks
#   catch. Then a reading of the fake record: the roles and lines e5-run-q4b.sh and a readout need.
# Part 2: e5-run-q4b.sh, in a scratch git repository holding it at its path with both T-04d matrix runs' commands.txt
#   and the two locks it reads: each refusal that comes before any run folder is made.
# Part 3: build-q4b.sh's step 3, from its line `say "3. the unchanged-image trial"` to its line `say "trial=$trial`,
#   compared byte for byte with build-q4a.sh's (e9c2a873, R314).
# Every try runs under env -i with only the variables it names. Paths in the output: the try folder written as <try>,
# the repository's as <repo>, the home folder as ~ (as data).
# Run from the repository root: bash --norc <this file>. TRY_SCRIPTS_DIR names the folder holding build-q4b.sh and
# e5-run-q4b.sh (default docs/evidence/S-02/q4b); TRY_SCRATCH_DIR the folder holding e5_hog.c and e5_autorun.sh
# (default docs/evidence/S-02/scratch); TRY_DIR the try folder, an absolute path under the repository's build/ or
# outside the repository (default build/s02/q4b/try).
set -u
ROOT=$PWD
SRC=$ROOT/docs/evidence/S-02
QD=${TRY_SCRIPTS_DIR:-$SRC/q4b}
SD=${TRY_SCRATCH_DIR:-$SRC/scratch}
T=${TRY_DIR:-$ROOT/build/s02/q4b/try}
[ -f "$QD/build-q4b.sh" ] && [ -f "$QD/e5-run-q4b.sh" ] && [ -f "$SRC/q4a/build-q4a.sh" ] \
  && [ -s "$SD/e5_hog.c" ] && [ -s "$SD/e5_autorun.sh" ] || { echo "run from the repository root (and see TRY_*)"; exit 1; }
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
echo "try-scripts-q4b: script sha256=$(sha256sum "$0" | cut -d' ' -f1)"
for f in build-q4b.sh e5-run-q4b.sh; do echo "try-scripts-q4b: $f sha256=$(sha256sum "$QD/$f" | cut -d' ' -f1)"; done
for f in e5_hog.c e5_autorun.sh; do echo "try-scripts-q4b: scratch/$f sha256=$(sha256sum "$SD/$f" | cut -d' ' -f1)"; done

echo "== part 1: build-q4b.sh with FAKE SDP tools, in a scratch git repository"
mkdir -p -- "$REPO/docs/evidence/S-02/q4b" "$REPO/docs/evidence/S-02/scratch" "$REPO/host" "$REPO/target/controllers" \
  "$REPO/target/secpol" "$REPO/target/tests/fixtures"
cp -- "$QD/build-q4b.sh" "$REPO/docs/evidence/S-02/q4b/build-q4b.sh"
cp -- "$SD/e5_hog.c" "$SD/e5_autorun.sh" "$REPO/docs/evidence/S-02/scratch/"
cp -- "$ROOT/host/vmdk_extents.py" "$REPO/host/"
cp -- "$ROOT/target/controllers/reference.c" "$ROOT/target/controllers/logblock.c" "$REPO/target/controllers/"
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
    case "$2 $3" in
      "CTRL=target/controllers/reference.c NAME=reference") nm=reference ;;
      "CTRL=target/controllers/logblock.c NAME=logblock") nm=logblock ;;
      *) echo "fake make: not reference or logblock"; exit 2 ;;
    esac
    printf 'fake controller from %s\n' "$(sha256sum target/controllers/$nm.c | cut -d' ' -f1)" > build/target/x86_64/$nm
    src=$(sha256sum target/controllers/$nm.c | cut -d' ' -f1)
    [ "$fault" != ctlsrc ] || [ "$nm" != logblock ] || src=$(printf x | sha256sum | cut -d' ' -f1)
    { echo "matrix_ctl_name=$nm"; echo "matrix_ctl_src=target/controllers/$nm.c"
      echo "matrix_ctl_src_sha256=$src"
      echo "matrix_ctl_bin_sha256=$(sha256sum build/target/x86_64/$nm | cut -d' ' -f1)"; } >> build/target/build-stamp.txt ;;
  image)
    [ "$2" = PROFILE=matrix ] || { echo "fake make: not PROFILE=matrix"; exit 2; }
    I=build/image
    mkdir -p "$I/stage/bin" "$I/stage/fixtures" "$I/local/snippets"
    nm=$(sed -n 's/^matrix_ctl_name=//p' build/target/build-stamp.txt)
    for b in simd runner lab_test "$nm"; do cp -p "build/target/x86_64/$b" "$I/stage/bin/"; done
    [ "$fault" != extrabin ] || cp -p build/target/x86_64/unapproved_client "$I/stage/bin/"
    echo "$nm" > "$I/stage/matrix-ctl"
    chmod 644 "$I/stage/matrix-ctl"
    echo '#!/bin/sh' > "$I/stage/autorun.sh"
    chmod 755 "$I/stage/autorun.sh"
    echo matrix > "$I/stage/profile"
    cp -p target/secpol/lab-policy.txt "$I/stage/policy.txt"
    cp -p target/tests/fixtures/*.scn "$I/stage/fixtures/"
    printf 'M5\n' > "$I/stage/ktrace-rows"
    chmod 444 "$I/stage/ktrace-rows"
    {
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab'
      echo '[uid=0 gid=0 type=dir dperms=755] crashlab/bin'
      for f in "$I"/stage/bin/*; do n=${f##*/}; echo "[uid=0 gid=0 perms=755] crashlab/bin/$n = stage/bin/$n"; done
      [ "$fault" = noautorun ] || echo '[uid=0 gid=0 perms=755] crashlab/autorun.sh = stage/autorun.sh'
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
cat > "$H/usr/bin/qcc" << 'EOF'
#!/bin/bash
# FAKE qcc (not the SDP's): writes its -o file from its last argument's SHA-256
set -eu
out=
while [ $# -gt 1 ]; do [ "$1" = -o ] && out=$2; shift; done
[ -n "$out" ] && [ -f "$1" ] || { echo "fake qcc: no -o or no source"; exit 2; }
printf 'fake e5_hog from %s\n' "$(sha256sum "$1" | cut -d' ' -f1)" > "$out"
echo "fake qcc"
EOF
printf '#!/bin/bash\necho "ntox86_64-gcc (FAKE) 12.2.0"\n' > "$H/usr/bin/ntox86_64-gcc"
cat > "$FAKE/host/common/bin/mkqnximage" << 'EOF'
#!/bin/bash
# FAKE mkqnximage (not the SDP's): output/ made from the image folder's own files, the same inputs giving the same
# bytes but for output/build/build.date and output/build/shadow's rootish line (a new fake salt and time at each run,
# R312's form); local/misc_files/part.info written on the first run only, as the real tool left local/ unchanged in the
# owner's q3 build; faults: "trial-lb" (image-trial-lb's ifs.bin), "shadow" (image-trial-ref's rootish line names
# another user), "extent" (image-e5ha's vmdk names another file), "localgen" (image-e5hb's local/ rewritten)
set -eu
mkdir -p output/build local/misc_files
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
[ -f local/misc_files/part.info ] || echo "fake part info" > local/misc_files/part.info
if [ "$fault" = localgen ] && [ "${PWD##*/}" = image-e5hb ]; then date +%s%N > local/misc_files/part.info; fi
{ echo "FAKE IFS"; cat local/snippets/*.custom 2>/dev/null | sha256sum; } > output/ifs.bin
if [ "$fault" = trial-lb ] && [ "${PWD##*/}" = image-trial-lb ]; then echo "trial-only" >> output/ifs.bin; fi
( find stage -type f -print0 | sort -z | xargs -0 sha256sum; cat local/snippets/data_files.custom ) > output/disk-qemu
ext=disk-qemu
if [ "$fault" = extent ] && [ "${PWD##*/}" = image-e5ha ]; then ext=disk-other; head -c 1024 /dev/zero > output/disk-other; fi
printf '# Disk DescriptorFile\nversion=1\n\n# Extent description\nRW 2 FLAT "%s" 0\n' "$ext" > output/disk-qemu.vmdk
echo "fake ifs build file" > output/build/ifs.build
salt=$(head -c 12 /dev/urandom | base64)
printf 'rootish:@S@FAKE%s@%s:%s:0:0:0:0:0:0\nctl_user:@S@FAKEuser@FAKEsalt:1795977141:0:0:0:0:0:0\n' \
  "$(printf '%s' "$salt" | sha256sum | cut -c1-16)" "$salt" "$(date +%s)" > output/build/shadow
if [ "$fault" = shadow ] && [ "${PWD##*/}" = image-trial-ref ]; then sed -i '1s/^rootish:/rootisx:/' output/build/shadow; fi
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
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4b/build-q4b.sh $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash docs/evidence/S-02/q4b/build-q4b.sh "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
rlast() { echo "   record's last line: $(tail -n 1 "$T/home-$1/s02-scratch/q4b/records/build-q4b.txt" | scrub)"; }
try usage --
try notcommit -- nosuch
echo two > "$REPO/two.txt"; g "$REPO" add -A; g "$REPO" commit -q -m two
try nothead -- HEAD~1
try gitvar GIT_X=1 -- HEAD
try makeflags MAKEFLAGS= -- HEAD
try nosdp -- HEAD
try notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
try ok "${SDPV[@]}" -- HEAD
OK=$T/home-ok/s02-scratch/q4b
REC=$OK/records/build-q4b.txt
echo "   record of try ok, its lines but the file lines of the staged lab programs (shown only as counts) and the trials' copied lines:"
grep -v -E -e '^file e5(ha|hb|qb|qa)_staged_bin_(simd|runner|lab_test) ' -e '^(ref|lb): ' "$REC" | scrub | sed 's/^/   > /'
echo "   staged lab program lines: $(grep -c -E '^file e5(ha|hb|qb|qa)_staged_bin_(simd|runner|lab_test) ' "$REC"); trial lines copied: ref $(grep -c '^ref: ' "$REC"), lb $(grep -c '^lb: ' "$REC") (of them: $(grep -E '^(ref|lb): trial=' "$REC" | tr '\n' ' '))"
echo "   home-folder occurrences in the record (HOME=<try>/home-ok): $(grep -c -F "$T/home-ok" "$REC")"
for x in e5ha e5hb e5qb e5qa; do
  echo "   $x: stage/ktrace-rows '$(cat "$OK/image-$x/stage/ktrace-rows")' mode $(stat -c %a "$OK/image-$x/stage/ktrace-rows"); stage/e5-hog '$(cat "$OK/image-$x/stage/e5-hog")' mode $(stat -c %a "$OK/image-$x/stage/e5-hog"); bin/e5_hog mode $(stat -c %a "$OK/image-$x/stage/bin/e5_hog"); autorun.sh mode $(stat -c %a "$OK/image-$x/stage/autorun.sh")"
done
echo "   each image's stage/ and local/ against its clone's (diff -r -q):"
for x in e5ha e5hb e5qb e5qa; do
  case $x in e5ha|e5hb) k=ref ;; *) k=lb ;; esac
  ( cd "$OK" && diff -r -q "clone-$k/build/image/stage" "image-$x/stage"; diff -r -q "clone-$k/build/image/local" "image-$x/local" ) | scrub | sed 's/^/     /'
done
echo "   the pairs' stage/ and local/ (diff -r -q):"
( cd "$OK" && diff -r -q image-e5ha/stage image-e5hb/stage; diff -r -q image-e5ha/local image-e5hb/local
  diff -r -q image-e5qb/stage image-e5qa/stage; diff -r -q image-e5qb/local image-e5qa/local ) | scrub | sed 's/^/     /'
echo "   folders under the try home: $(cd "$OK" && find . -maxdepth 1 -mindepth 1 -type d | sort | tr '\n' ' ')"
echo "   a reading of this record (the roles and lines e5-run-q4b.sh and a readout need):"
env -i PATH=/usr/bin:/bin python3 -I -B -c 'import hashlib, os, re, sys
rec, repo = sys.argv[1], sys.argv[2]
text = open(rec, "rb").read().decode()
files = {}
for line in text.split("\n"):
    m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", line)
    if m:
        files[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
lines = text.split("\n")
if lines and lines[-1] == "":
    lines.pop()
ctl = {"e5ha": "reference", "e5hb": "reference", "e5qb": "logblock", "e5qa": "logblock"}
need = ["clone_ref_manifest", "clone_lb_manifest", "e5_hog_src", "e5_hog_bin"]
for x, c in ctl.items():
    need += ["%s_%s" % (x, r) for r in ("ifs", "vmdk", "disk", "staged_autorun", "staged_e5_hog_args")]
    need += ["%s_staged_bin_%s" % (x, b) for b in ("lab_test", c, "runner", "simd", "e5_hog")]
missing = [r for r in need if r not in files]
staged = {x: sorted(k[len(x) + 12:] for k in files if k.startswith(x + "_staged_bin_")) for x in ctl}
okman = {}
for k in ("ref", "lb"):
    man = open(os.path.join(os.path.dirname(rec), "clone-%s-deploy-manifest.txt" % k), "rb").read()
    cm = files.get("clone_%s_manifest" % k)
    okman[k] = cm is not None and hashlib.sha256(man).hexdigest() == cm[1] and len(man) == cm[2]
src = open(os.path.join(repo, "docs/evidence/S-02/scratch/e5_hog.c"), "rb").read()
hog_ok = files.get("e5_hog_src", (0, ""))[1] == hashlib.sha256(src).hexdigest()
per = {x: ([l for l in lines if l.startswith(x + "_ktrace_rows=")], [l for l in lines if l.startswith(x + "_hog_args=")],
           [l for l in lines if l.startswith(x + "_controller=")]) for x in ctl}
print("     file lines %d; roles missing: %s" % (len(files), missing or "none"))
print("     staged bin roles: %s" % "; ".join("%s %s" % (x, staged[x]) for x in ctl))
print("     last line build_q4b=OK: %s; trial=SAME lines: %d; trial= lines: %d; trial_ref/trial_lb: %s" % (
    lines[-1] == "build_q4b=OK", lines.count("trial=SAME"), sum(1 for l in lines if l.startswith("trial=")),
    [l for l in lines if l.startswith(("trial_ref=", "trial_lb="))]))
for x in ctl:
    print("     %s: %s" % (x, per[x]))
print("     manifest copies are the record files: ref %s, lb %s; e5_hog_src is the repository file: %s" % (
    okman["ref"], okman["lb"], hog_ok))
ok = (not missing and lines[-1] == "build_q4b=OK" and lines.count("trial=SAME") == 1 and all(okman.values()) and hog_ok
      and all(staged[x] == sorted(["lab_test", ctl[x], "runner", "simd", "e5_hog"]) for x in ctl)
      and all(len(a) == 1 and len(b) == 1 and len(c) == 1 for a, b, c in per.values()))
print("     record_reading=%s" % ("ok" if ok else "NOT OK"))' "$REC" "$REPO" < /dev/null | scrub
mkdir -p -- "$T/home-again/s02-scratch/q4b"
try again "${SDPV[@]}" -- HEAD
for f in profile ctlsrc extrabin noautorun noktrace extent trial-lb shadow localgen; do
  echo "$f" > "$H/fault"
  try "fault-$f" "${SDPV[@]}" -- HEAD
  rlast "fault-$f"
  if [ "$f" = trial-lb ] || [ "$f" = shadow ]; then
    echo "   its trial lines: $(grep -E '^trial(_ref|_lb)?=' "$T/home-fault-$f/s02-scratch/q4b/records/build-q4b.txt" | tr '\n' ' ')"
  fi
done
rm -f -- "$H/fault"
echo dirty > "$REPO/untracked.txt"
try dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: e5-run-q4b.sh's refusals before any run folder, in a scratch git repository, HOME a try folder"
RR=$T/runrepo
mkdir -p -- "$RR/docs/evidence/S-02/q4b" "$RR/docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z" \
  "$RR/docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z" "$RR/locks"
cp -- "$QD/e5-run-q4b.sh" "$RR/docs/evidence/S-02/q4b/e5-run-q4b.sh"
for r in matrix-reference-20261119T175128Z matrix-logblock-20261119T175705Z; do
  cp -- "$ROOT/docs/evidence/T-04d/runs/$r/commands.txt" "$RR/docs/evidence/T-04d/runs/$r/"
done
cp -- "$ROOT/locks/host-tools.lock" "$ROOT/locks/accel" "$RR/locks/"
g "$RR" init -q
g "$RR" add -A
g "$RR" commit -q -m one
A_HA='e5ha_hog_args=--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin'
A_HB='e5hb_hog_args=--threads 1 --prio 33 --burst-ms 300 --period-ms 2000'
A_QB='e5qb_hog_args=--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 2500 --count 2'
A_QA='e5qa_hog_args=--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 6400 --count 1'
GOOD=(trial=SAME e5ha_ktrace_rows=none e5hb_ktrace_rows=none e5qb_ktrace_rows=none e5qa_ktrace_rows=none "$A_HA" "$A_HB"
  "$A_QB" "$A_QA" e5ha_controller=reference e5hb_controller=reference e5qb_controller=logblock e5qa_controller=logblock)
m=0
okrec() {   # okrec FILE [LINES...]: a record of LINES that passes every check before the image files when LINES are GOOD's
  { printf 'build-q4b: try\n'
    for x in e5ha e5hb e5qb e5qa; do
      printf 'file %s_ifs image-%s/output/ifs.bin sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_vmdk image-%s/output/disk-qemu.vmdk sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_disk image-%s/output/disk-qemu sha256=%064d bytes=1\n' "$x" "$x" 0
    done
    printf '%s\n' "${@:2}"
    printf 'build_q4b=OK\n'; } > "$1"
}
without() { local drop=$1 l; shift; for l in "$@"; do [ "$l" = "$drop" ] || printf '%s\n' "$l"; done; }
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...
  local name=$1 setup=$2 rc h q
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e5home-$name
  q=$h/s02-scratch/q4b
  mkdir -p -- "$h"
  local -a L=()
  case $setup in
    none|norecord) ;;
    notok) mkdir -p -- "$q/records"; printf 'build-q4b: try\nbuild_q4b=STOPPED try\n' > "$q/records/build-q4b.txt" ;;
    oklast) mkdir -p -- "$q/records"; printf 'build-q4b: try\nbuild_q4b=OK\nmore\n' > "$q/records/build-q4b.txt" ;;
    q4arec) mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${GOOD[@]}"; sed -i 's/^build_q4b=OK$/build_q4a=OK/' "$q/records/build-q4b.txt" ;;
    norows) mapfile -t L < <(without e5hb_ktrace_rows=none "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${L[@]}" ;;
    wrongrows) mapfile -t L < <(without e5ha_ktrace_rows=none "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${L[@]}" e5ha_ktrace_rows=M5 ;;
    tworows) mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${GOOD[@]}" e5qa_ktrace_rows=M5 ;;
    noargs) mapfile -t L < <(without "$A_HB" "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${L[@]}" ;;
    wrongargs) mapfile -t L < <(without "$A_HA" "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${L[@]}" 'e5ha_hog_args=--threads 1 --prio 50 --burst-ms 30 --period-ms 1000 --pin' ;;
    twoargs) mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${GOOD[@]}" "${A_QB/2500/2600}" ;;
    wrongctl) mapfile -t L < <(without e5qa_controller=logblock "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${L[@]}" e5qa_controller=reference ;;
    notrial) mapfile -t L < <(without trial=SAME "${GOOD[@]}"); mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" trial=DIFFERS "${L[@]}" ;;
    twotrial) mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${GOOD[@]}" trial=DIFFERS ;;
    okmissing) mkdir -p -- "$q/records"; okrec "$q/records/build-q4b.txt" "${GOOD[@]}" ;;
  esac
  echo "== e5-run-q4b try $m $name ($setup): env -i HOME=<try>/e5home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q4b/e5-run-q4b.sh $*" | scrub
  ( cd "$RR" && env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q4b/e5-run-q4b.sh "$@" < /dev/null ) \
    > "$T/e5out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/e5out-$name.txt" | tail -n 3 | sed 's/^/   | /'
  echo "   folders under the try home afterwards: $(cd "$h" && find . -mindepth 1 -type d | sort | tr '\n' ' ')"
}
try_run noarg none --
try_run badarg none -- e5x
try_run oldarg none -- e5u
try_run twoargs none -- e5ha e5hb
try_run norecord norecord -- e5ha
try_run notok notok -- e5ha
try_run oklast oklast -- e5hb
try_run q4arec q4arec -- e5ha
try_run norows norows -- e5hb
try_run wrongrows wrongrows -- e5ha
try_run tworows tworows -- e5qa
try_run noargs noargs -- e5hb
try_run wrongargs wrongargs -- e5ha
try_run twohogargs twoargs -- e5qb
try_run wrongctl wrongctl -- e5qa
try_run notrial notrial -- e5ha
try_run twotrial twotrial -- e5qb
try_run gitvar none GIT_X=1 -- e5ha
try_run okmissing okmissing -- e5qa

echo "== part 3: build-q4b.sh's step 3 against build-q4a.sh's"
cut3() { awk '/^say "3\. the unchanged-image trial"/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$1"; }
cut3 "$QD/build-q4b.sh" > "$T/step3-q4b.txt"
cut3 "$SRC/q4a/build-q4a.sh" > "$T/step3-q4a.txt"
echo "   lines: build-q4b.sh $(wc -l < "$T/step3-q4b.txt"), build-q4a.sh $(wc -l < "$T/step3-q4a.txt") (sha256 $(sha256sum "$SRC/q4a/build-q4a.sh" | cut -c1-16)...); cmp: $(cmp -s "$T/step3-q4b.txt" "$T/step3-q4a.txt" && echo same || echo differ)"
echo "try-scripts-q4b: done (read each try's rc and last lines above; no verdict line: a try is not a record)"

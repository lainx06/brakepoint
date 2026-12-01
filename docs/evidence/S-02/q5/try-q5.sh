#!/bin/bash --norc
# try-q5.sh: throwaway, not product code (S-02 E8, R186; R314 Q-Q4a-6, stop Q5). TRIES of stop Q5's scripts in the
# builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of a build or a run.
# It is docs/evidence/S-02/q3/try-scripts.sh's method (ebde21b) with q4c's fake mkqnximage that writes
# output/build/shadow (R312's form: two lines, rootish with a new fake salt and time at each run, ctl_user the same),
# and q4c's part-2 form:
# Part 1: build-q5a.sh, in a scratch git repository with fake SDP tools (a fake make for the lab profile, qcc, gcc,
#   dumpifs and mkqnximage; they are not the SDP's): each refusal before anything is made, a full fake run to
#   build_q5a=OK with trial=SAME, a reading of its record, a rerun into the same home, and planted faults.
# Part 2: build-q5b.sh in the same repository: the learned file missing, empty, naming another type only, holding a
#   type statement; a full fake run with a planted learned file to build_q5b=OK with trial=SAME, a reading of its record.
# Part 3: e8-run-q5.sh's refusals, each before any run folder.
# Part 4: step 3 (the unchanged-image trial) of build-q5a.sh and build-q5b.sh against build-q3.sh's, byte for byte.
# Part 5: learned.py on T-03b's committed open-mode record and on planted copies of it (--trial).
# Part 6: blockcheck on block-q5a.sh and block-q5b.sh with an empty approval list.
# Every try runs under env -i with only the variables it names; HOME is a folder under the try folder. No shadow field
# 2 is printed: the record's trial_shadow line prints counts and users only (R312), and this script prints no shadow
# file. Paths in the output: the try folder written as <try>, the checkout as <repo>, the home folder as ~ (as data).
# Usage: bash --norc docs/evidence/S-02/q5/try-q5.sh <checkout> <try folder>
#   <checkout>: a repository root whose working tree holds stop Q5's files at their paths; <try folder>: an absolute
#   path that does not exist, under <checkout>/build/ or outside <checkout> (refused otherwise; TMPDIR is never used).
set -u
[ $# = 2 ] || { echo "usage: bash --norc try-q5.sh <checkout> <try folder>"; exit 1; }
ROOT=$(cd "$1" 2> /dev/null && pwd -P) || { echo "no checkout at $1"; exit 1; }
T=$2
case $T in /*) ;; *) echo "the try folder must be an absolute path"; exit 1 ;; esac
[ ! -e "$T" ] || { echo "the try folder exists already (remove or rename it)"; exit 1; }
case $T in "$ROOT"/build/*) ;; "$ROOT"|"$ROOT"/*) echo "the try folder must be under <checkout>/build/ or outside it"; exit 1 ;; esac
SRC=$ROOT/docs/evidence/S-02
QD=$SRC/q5
NEED="q5/build-q5a.sh q5/build-q5b.sh q5/e8-run-q5.sh q5/block-q5a.sh q5/block-q5b.sh q5/learned.py q5/e8mon-type.txt
  scratch/e8q5_autorun.sh scratch/e8q5_readout.py scratch/e8_monitor.c scratch/e8_lab_test.c q3/build-q3.sh"
for f in $NEED; do [ -s "$SRC/$f" ] || { echo "the checkout has no docs/evidence/S-02/$f"; exit 1; }; done
for f in host/vmdk_extents.py target/tests/lab_test.c target/secpol/lab-policy.txt locks/host-tools.lock locks/accel \
  tools/loop/blockcheck.py docs/evidence/T-04d/runs/lab-20261119T173829Z/commands.txt \
  docs/evidence/T-03b/runs/lab-20261115T183132Z/serial.log; do
  [ -s "$ROOT/$f" ] || { echo "the checkout has no $f"; exit 1; }
done
mkdir -p -- "$T"
REPO=$T/repo
FAKE=$T/fake
GITB=/usr/bin/git
scrub() {   # the try folder, the checkout and the home folder written as <try>, <repo> and ~, as data (T-01e)
  python3 -I -c 'import sys
d = sys.stdin.read()
for old, new in ((sys.argv[1], "<try>"), (sys.argv[2], "<repo>"), (sys.argv[3], "~")):
    if old.startswith("/"):
        d = d.replace(old, new)
sys.stdout.write(d)' "$T" "$ROOT" "${HOME%/}"
}
g() { env -i PATH=/usr/bin:/bin HOME="$T" "$GITB" -c user.name=try -c user.email=try@invalid -C "$1" "${@:2}" < /dev/null; }
commit() { g "$REPO" add -A; g "$REPO" commit -q -m "$1"; }
echo "try-q5: script sha256=$(sha256sum "$0" | cut -d' ' -f1)"
for f in $NEED; do echo "try-q5: docs/evidence/S-02/$f sha256=$(sha256sum "$SRC/$f" | cut -d' ' -f1)"; done

mkdir -p -- "$REPO/docs/evidence/S-02/q5" "$REPO/docs/evidence/S-02/scratch" "$REPO/host" "$REPO/target/tests" \
  "$REPO/target/secpol" "$REPO/target/include"
cp -- "$QD/build-q5a.sh" "$QD/build-q5b.sh" "$QD/e8mon-type.txt" "$REPO/docs/evidence/S-02/q5/"
cp -- "$SRC/scratch/e8_monitor.c" "$SRC/scratch/e8_lab_test.c" "$SRC/scratch/e8q5_autorun.sh" "$REPO/docs/evidence/S-02/scratch/"
cp -- "$ROOT/host/vmdk_extents.py" "$REPO/host/"
cp -- "$ROOT/target/tests/lab_test.c" "$REPO/target/tests/"
cp -- "$ROOT/target/secpol/lab-policy.txt" "$REPO/target/secpol/"
echo '/* placeholder */' > "$REPO/target/include/placeholder.h"
echo '# placeholder' > "$REPO/Makefile"
g "$REPO" init -q
commit one

# ---- fake SDP: QNX_HOST=$FAKE/host/linux/x86_64; mkqnximage at $QNX_HOST/../../common/bin
H=$FAKE/host/linux/x86_64
QT=$FAKE/target/qnx
mkdir -p -- "$H/usr/bin" "$FAKE/host/common/bin" "$QT/x86_64/lib"
printf 'FAKE libsecpolev.so.1\n' > "$QT/x86_64/lib/libsecpolev.so.1"
cat > "$H/usr/bin/make" << 'EOF'
#!/bin/bash
# FAKE make for try-q5.sh (q3's try-scripts.sh's lab-profile fake; not the SDP's make). A fault is chosen by
# $QNX_HOST/fault: profile, noktrace, policy, nosecure (the manifest's mkqnximage line has --secpol=no).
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
    sec=secure
    [ "$fault" != nosecure ] || sec=no
    args="--noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G --secpol=$sec --policy=stage/policy.txt --users=ctl_user"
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
# FAKE mkqnximage (not the SDP's; q4c's try's form): output/ made from the image folder's own files, the same inputs
# giving the same bytes but for output/build/build.date and the rootish line of output/build/shadow and
# local/misc_files/shadow (a new fake salt and time at each run, R312's form; ctl_user's line the same each run);
# faults: "trial" (image-trial's ifs.bin), "shadow" (image-trial's rootish line names another user), "extent"
# (image-e8l's and image-e8a's vmdk name another file). It also writes output/secpol-mode (data: the --secpol word).
set -eu
mkdir -p output/build local/misc_files
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
{ echo "FAKE IFS"; cat local/snippets/*.custom 2>/dev/null | sha256sum; } > output/ifs.bin
if [ "$fault" = trial ] && [ "${PWD##*/}" = image-trial ]; then echo "trial-only" >> output/ifs.bin; fi
( find stage -type f -print0 | sort -z | xargs -0 sha256sum; cat local/snippets/data_files.custom ) > output/disk-qemu
ext=disk-qemu
case $fault:${PWD##*/} in extent:image-e8l|extent:image-e8a) ext=disk-other; head -c 1024 /dev/zero > output/disk-other ;; esac
printf '# Disk DescriptorFile\nversion=1\n\n# Extent description\nRW 2 FLAT "%s" 0\n' "$ext" > output/disk-qemu.vmdk
echo "fake ifs build file" > output/build/ifs.build
salt=$(head -c 12 /dev/urandom | base64)
printf 'rootish:@S@FAKE%s@%s:%s:0:0:0:0:0:0\nctl_user:@S@FAKEuser@FAKEsalt:1795977141:0:0:0:0:0:0\n' \
  "$(printf '%s' "$salt" | sha256sum | cut -c1-16)" "$salt" "$(date +%s)" > output/build/shadow
if [ "$fault" = shadow ] && [ "${PWD##*/}" = image-trial ]; then sed -i '1s/^rootish:/rootisx:/' output/build/shadow; fi
cp output/build/shadow local/misc_files/shadow
date +%Y-%m-%dT%H:%M:%S%:z > output/build/build.date
for w in "$@"; do case $w in --secpol=*) echo "${w#--secpol=}" > output/secpol-mode ;; esac; done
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
try() {   # try SCRIPT NAME [VAR=VALUE...] -- ARGS...: one run with HOME=$T/home-NAME, the last 4 lines and rc
  local sc=$1 name=$2 rc
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  n=$((n + 1))
  mkdir -p -- "$T/home-$name"
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q5/$sc $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash "docs/evidence/S-02/q5/$sc" "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
rlast() { echo "   record's last line: $(tail -n 1 "$T/home-$2/s02-scratch/$1/records/build-$1.txt" 2> /dev/null | scrub)"; }
reading() {   # reading q5a|q5b HOME-NAME: the record's lines a run script and a readout need, checked
  env -i PATH=/usr/bin:/bin python3 -I -B -c 'import hashlib, os, re, sys
q, base, repo = sys.argv[1], sys.argv[2], sys.argv[3]
S = os.path.join(base, "s02-scratch", q)
text = open(os.path.join(S, "records", "build-%s.txt" % q), "rb").read().decode()
lines = text.rstrip("\n").split("\n")
files = {}
for l in lines:
    m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", l)
    if m:
        files[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
imgs = ["e8l"] if q == "q5a" else ["e8a", "e8b"]
rows = {"e8l": "none", "e8a": "C9", "e8b": "none"}
parts = [os.path.join(repo, "target/secpol/lab-policy.txt"), os.path.join(repo, "docs/evidence/S-02/q5/e8mon-type.txt")]
if q == "q5b":
    parts.append(os.path.join(repo, "docs/evidence/S-02/q5/e8mon-learned.txt"))
copy = b"".join(open(p, "rb").read() for p in parts)
autorun = open(os.path.join(repo, "docs/evidence/S-02/scratch/e8q5_autorun.sh"), "rb").read()
out, ok = [], True
def chk(name, cond, detail):
    global ok
    ok = ok and cond
    out.append("     %s=%s %s" % (name, "ok" if cond else "NOT OK", detail))
chk("last_line", lines[-1] == "build_%s=OK" % q, lines[-1])
chk("trial", [l for l in lines if l.startswith("trial=")] == ["trial=SAME"], str([l for l in lines if l.startswith("trial=")]))
sh = [l for l in lines if l.startswith("trial_shadow=")]
chk("trial_shadow", len(sh) == 1 and sh[0].startswith("trial_shadow=ok guard1=ok guard2=ok guard3=ok ") and
    "users clone=[rootish ctl_user] trial=[rootish ctl_user]" in sh[0], "one line, guards ok, users rootish ctl_user")
chk("policy_copy_file", "policy_copy" in files and files["policy_copy"][1] == hashlib.sha256(copy).hexdigest(),
    "the record'"'"'s policy_copy is lab-policy.txt + e8mon-type.txt%s" % (" + e8mon-learned.txt" if q == "q5b" else ""))
for x in imgs:
    E = os.path.join(S, "image-%s" % x)
    sp = open(os.path.join(E, "stage", "policy.txt"), "rb").read()
    chk("%s_policy" % x, sp == copy and files.get("%s_staged_policy" % x, (0, ""))[1] == hashlib.sha256(copy).hexdigest(),
        "stage/policy.txt is the copy, and the record says so")
    chk("%s_autorun" % x, open(os.path.join(E, "stage", "autorun.sh"), "rb").read() == autorun, "stage/autorun.sh is e8q5_autorun.sh")
    chk("%s_rows" % x, lines.count("%s_ktrace_rows=%s" % (x, rows[x])) == 1, "%s_ktrace_rows=%s" % (x, rows[x]))
    mode = open(os.path.join(E, "output", "secpol-mode")).read().strip()
    want = "open" if x == "e8l" else "secure"
    chk("%s_secpol" % x, mode == want, "the fake mkqnximage got --secpol=%s (want %s)" % (mode, want))
    for r in ("ifs", "vmdk", "disk"):
        chk("%s_%s" % (x, r), "%s_%s" % (x, r) in files, "file line present")
ma = [l for l in lines if l.startswith("mkqnximage_args=")]
if q == "q5a":
    la = [l for l in lines if l.startswith("e8l_mkqnximage_args=")]
    a = ma[0][len("mkqnximage_args="):].split() if ma else []
    b = la[0][len("e8l_mkqnximage_args="):].split(" (")[0].split() if la else []
    diff = [(u, v) for u, v in zip(a, b) if u != v]
    chk("e8l_args", len(a) == len(b) and diff == [("--secpol=secure", "--secpol=open")], "words differ: %s" % diff)
else:
    A = open(os.path.join(S, "image-e8a", "stage", "ktrace-rows")).read()
    B = open(os.path.join(S, "image-e8b", "stage", "ktrace-rows")).read()
    chk("e8a_e8b_rows", A == "C9\n" and B == "none\n", "stage/ktrace-rows %r and %r" % (A, B))
chk("lcheck", q == "q5a" or any(l.startswith("learned_check=ok ") for l in lines), "the learned_check line (q5b)")
print("\n".join(out))
print("     record_reading=%s" % ("ok" if ok else "NOT OK"))' "$1" "$T/home-$2" "$REPO" < /dev/null | scrub
  echo "   home-folder occurrences in the record: $(grep -c -F "$T/home-$2" "$T/home-$2/s02-scratch/$1/records/build-$1.txt")"
  echo "   text in a shadow field 2's form in the record: $(grep -c -E '@S@[A-Za-z0-9+/=]{4,}@' "$T/home-$2/s02-scratch/$1/records/build-$1.txt")"
}

echo "== part 1: build-q5a.sh with FAKE SDP tools, in a scratch git repository"
try build-q5a.sh usage --
try build-q5a.sh notcommit -- nosuch
echo two > "$REPO/two.txt"; commit two
try build-q5a.sh nothead -- HEAD~1
try build-q5a.sh gitvar GIT_X=1 -- HEAD
try build-q5a.sh makeflags MAKEFLAGS= -- HEAD
try build-q5a.sh nosdp -- HEAD
try build-q5a.sh notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
mv -- "$QT/x86_64/lib/libsecpolev.so.1" "$T/libsecpolev.away"
try build-q5a.sh nolib "${SDPV[@]}" -- HEAD
mv -- "$T/libsecpolev.away" "$QT/x86_64/lib/libsecpolev.so.1"
mv -- "$REPO/docs/evidence/S-02/q5/e8mon-type.txt" "$T/type.away"; commit notype
try build-q5a.sh notype "${SDPV[@]}" -- HEAD
mv -- "$T/type.away" "$REPO/docs/evidence/S-02/q5/e8mon-type.txt"; commit type
try build-q5a.sh ok "${SDPV[@]}" -- HEAD
echo "   the record's reading:"
reading q5a ok
mkdir -p -- "$T/home-again/s02-scratch/q5a"
try build-q5a.sh again "${SDPV[@]}" -- HEAD
for f in profile noktrace policy extent trial shadow nosecure; do
  echo "$f" > "$H/fault"
  try build-q5a.sh "fault-$f" "${SDPV[@]}" -- HEAD
  rlast q5a "fault-$f"
  [ "$f" != trial ] && [ "$f" != shadow ] || echo "   its trial= line: $(grep '^trial=' "$T/home-fault-$f/s02-scratch/q5a/records/build-q5a.txt")"
done
rm -f -- "$H/fault"
cp -- "$REPO/target/secpol/lab-policy.txt" "$T/lab-policy.keep"
echo 'type e8mon_t;' >> "$REPO/target/secpol/lab-policy.txt"; commit labnames
try build-q5a.sh labnames "${SDPV[@]}" -- HEAD
rlast q5a labnames
cp -- "$T/lab-policy.keep" "$REPO/target/secpol/lab-policy.txt"; commit labback
echo "   (labnames is caught by the copy's one-type-line check, which runs first; labnames2 below names e8mon_t only in a
   comment, so it reaches the lab-policy check alone)"
echo '# a comment naming e8mon_t' >> "$REPO/target/secpol/lab-policy.txt"; commit labnames2
try build-q5a.sh labnames2 "${SDPV[@]}" -- HEAD
rlast q5a labnames2
cp -- "$T/lab-policy.keep" "$REPO/target/secpol/lab-policy.txt"; commit labback2
echo dirty > "$REPO/untracked.txt"
try build-q5a.sh dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: build-q5b.sh in the same repository (the learned file planted by this script, not learned)"
echo "   (build-q5b.sh is in the repository since its first commit; its loop's message for a missing or empty file is
   build-q3.sh's: 'is missing')"
L=$REPO/docs/evidence/S-02/q5/e8mon-learned.txt
try build-q5b.sh nolearned "${SDPV[@]}" -- HEAD
: > "$L"; commit empty
try build-q5b.sh emptylearned "${SDPV[@]}" -- HEAD
printf '# only a comment\n' > "$L"; commit comment
try build-q5b.sh commentonly "${SDPV[@]}" -- HEAD
printf 'allow other_t self:ability {\n    io\n};\n' > "$L"; commit other
try build-q5b.sh othertype "${SDPV[@]}" -- HEAD
printf 'type e8mon_t;\nallow e8mon_t self:ability {\n    io\n};\n' > "$L"; commit typeline
try build-q5b.sh typeline "${SDPV[@]}" -- HEAD
printf 'allow e8mon_t self:ability {\n    io\n' > "$L"; commit unended
try build-q5b.sh unended "${SDPV[@]}" -- HEAD
printf '# planted by try-q5.sh (not learned)\nallow_attach e8mon_t {\n    /dev/name/local/_tracelog\n};\nallow e8mon_t self:ability {\n    trace\n    io\n};\n' > "$L"; commit planted
try build-q5b.sh ok5b "${SDPV[@]}" -- HEAD
echo "   the record's reading:"
reading q5b ok5b
echo "   the two images' stage/ and local/ differ only in (diff -r -q; local/misc_files/shadow: the fake writes a new rootish salt
   at each mkqnximage run, R312's form, so it differs between any two images; build-q3.sh does not compare local/):"
( cd "$T/home-ok5b/s02-scratch/q5b" && diff -r -q image-e8a/stage image-e8b/stage; diff -r -q image-e8a/local image-e8b/local ) | scrub | sed 's/^/     /'
echo "extent" > "$H/fault"
try build-q5b.sh fault-extent5b "${SDPV[@]}" -- HEAD
rlast q5b fault-extent5b
rm -f -- "$H/fault"

echo "== part 3: e8-run-q5.sh's refusals before any run folder, in a scratch git repository, HOME a try folder"
RR=$T/runrepo
mkdir -p -- "$RR/docs/evidence/S-02/q5" "$RR/docs/evidence/T-04d/runs/lab-20261119T173829Z" "$RR/locks"
cp -- "$QD/e8-run-q5.sh" "$RR/docs/evidence/S-02/q5/e8-run-q5.sh"
cp -- "$ROOT/docs/evidence/T-04d/runs/lab-20261119T173829Z/commands.txt" "$RR/docs/evidence/T-04d/runs/lab-20261119T173829Z/"
cp -- "$ROOT/locks/host-tools.lock" "$ROOT/locks/accel" "$RR/locks/"
g "$RR" init -q
g "$RR" add -A
g "$RR" commit -q -m one
m=0
okrec() {   # okrec FILE LAST IMAGES [EXTRA-LINES...]: file lines for IMAGES, the extra lines, LAST as last line
  { printf 'build-q5: try\n'
    for x in $3; do
      printf 'file %s_ifs image-%s/output/ifs.bin sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_vmdk image-%s/output/disk-qemu.vmdk sha256=%064d bytes=1\n' "$x" "$x" 0
      printf 'file %s_disk image-%s/output/disk-qemu sha256=%064d bytes=1\n' "$x" "$x" 0
    done
    printf '%s\n' "${@:4}"
    printf '%s\n' "$2"; } > "$1"
}
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...
  local name=$1 setup=$2 rc h a b
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e8home-$name
  a=$h/s02-scratch/q5a
  b=$h/s02-scratch/q5b
  mkdir -p -- "$h" "$a/records" "$b/records"
  case $setup in
    none|norecord) ;;
    notok) printf 'build-q5b: try\nbuild_q5b=STOPPED try\n' > "$b/records/build-q5b.txt" ;;
    oklast) printf 'build-q5a: try\nbuild_q5a=OK\nmore\n' > "$a/records/build-q5a.txt" ;;
    q5aforb) okrec "$b/records/build-q5b.txt" build_q5a=OK "e8a e8b" trial=SAME e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
    q5bforl) okrec "$a/records/build-q5a.txt" build_q5b=OK e8l trial=SAME e8l_ktrace_rows=none ;;
    q3rec) okrec "$b/records/build-q5b.txt" build_q3=OK "e8a e8b" trial=SAME e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
    norows) okrec "$a/records/build-q5a.txt" build_q5a=OK e8l trial=SAME ;;
    wrongrows) okrec "$b/records/build-q5b.txt" build_q5b=OK "e8a e8b" trial=SAME e8a_ktrace_rows=none e8b_ktrace_rows=none ;;
    notrial) okrec "$a/records/build-q5a.txt" build_q5a=OK e8l trial=DIFFERS e8l_ktrace_rows=none ;;
    twotrial) okrec "$b/records/build-q5b.txt" build_q5b=OK "e8a e8b" trial=SAME trial=DIFFERS e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
    okmissing) okrec "$a/records/build-q5a.txt" build_q5a=OK e8l trial=SAME e8l_ktrace_rows=none ;;
    wronghash) mkdir -p -- "$b/image-e8b/output"
      for f in ifs.bin disk-qemu.vmdk disk-qemu; do echo try > "$b/image-e8b/output/$f"; done
      okrec "$b/records/build-q5b.txt" build_q5b=OK "e8a e8b" trial=SAME e8a_ktrace_rows=C9 e8b_ktrace_rows=none ;;
  esac
  echo "== e8-run-q5 try $m $name ($setup): env -i HOME=<try>/e8home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q5/e8-run-q5.sh $*" | scrub
  ( cd "$RR" && env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q5/e8-run-q5.sh "$@" < /dev/null ) \
    > "$T/e8out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/e8out-$name.txt" | tail -n 2 | sed 's/^/   | /'
  echo "   runs/ under the try home afterwards: $( (ls -d "$a/runs" "$b/runs" 2> /dev/null | scrub | tr '\n' ' '); [ -e "$a/runs" ] || [ -e "$b/runs" ] || echo none)"
}
try_run noarg none --
try_run badarg none -- e8c
try_run oldarg none -- e5o
try_run twoargs none -- e8a e8b
try_run norecord norecord -- e8l
try_run notok notok -- e8a
try_run oklast oklast -- e8l
try_run q5aforb q5aforb -- e8a
try_run q5bforl q5bforl -- e8l
try_run q3rec q3rec -- e8b
try_run norows norows -- e8l
try_run wrongrows wrongrows -- e8a
try_run notrial notrial -- e8l
try_run twotrial twotrial -- e8b
try_run gitvar none GIT_X=1 -- e8l
try_run okmissing okmissing -- e8l
try_run wronghash wronghash -- e8b

echo "== part 4: step 3 (the unchanged-image trial) of build-q5a.sh and build-q5b.sh against build-q3.sh's"
cut3() { awk '/^# ---- 3\. the unchanged-image trial/ {on = 1} on && /^# ---- 4\./ {exit} on {print}' "$1"; }
cut3 "$SRC/q3/build-q3.sh" > "$T/step3-q3.txt"
for s in q5a q5b; do
  cut3 "$QD/build-$s.sh" > "$T/step3-$s.txt"
  echo "   build-$s.sh step 3: lines $(wc -l < "$T/step3-$s.txt") (build-q3.sh's $(wc -l < "$T/step3-q3.txt")); cmp: $(cmp -s "$T/step3-q3.txt" "$T/step3-$s.txt" && echo same || echo differ)"
done

echo "== part 5: learned.py --trial on T-03b's committed open-mode record (run lab-20261115T183132Z) and planted copies"
LT=$T/learned
mkdir -p -- "$LT"
env -i PATH=/usr/bin:/bin python3 -I -B -c 'import sys
src, d = sys.argv[1], sys.argv[2]
t = open(src, newline="").read()
def put(name, text):
    open(d + "/" + name, "w", newline="").write(text)
def one(text, old, new):
    assert text.count(old) == 1, (name, old)
    return text.replace(old, new, 1)
put("t1.log", t)
b = "e8 secpolgenerate: present\r\n" + one(t, "=== CRASHLAB END secpol_generated_errors rc=0",
    "=== CRASHLAB END secpol_generated_errors rc=0\r\n=== CRASHLAB BEGIN secpol_generated_unused\r\n# none\r\n"
    "=== CRASHLAB END secpol_generated_unused rc=0")
put("t1b.log", b)
add = ("# === Rules for type e8mon_t ============\r\nallow_attach e8mon_t {\r\n    /dev/name/local/_tracelog\r\n};\r\n"
       "allow e8mon_t self:ability {\r\n    trace\r\n    io\r\n};\r\n# === Rules for type default ============\r\n"
       "allow default self:ability {\r\n    settypeid:e8mon_t\r\n};\r\ntype e8mon_t;\r\n")
name = "t2"
c = one(b, "# === Rules for type qconn_t ============", add + "# === Rules for type qconn_t ============")
put("t2.log", c)
name = "t3"
put("t3.log", one(c, "=== CRASHLAB END secpol_generated_policy rc=0\r\n", ""))
name = "t4"
put("t4.log", one(c, "    trace\r\n    io\r\n};", "    trace\r\n    io\r\n"))' \
  "$ROOT/docs/evidence/T-03b/runs/lab-20261115T183132Z/serial.log" "$LT" < /dev/null || echo "   part 5's planted copies FAILED to build"
for c in "t1:as committed (no env line, no unused section)" "t1b:the env line and an unused section added" \
  "t2:planted: two e8mon_t statements, one default settypeid:e8mon_t, a repeated type line" \
  "t3:t2 with the policy section's END line removed" "t4:t2 with one statement's }; removed"; do
  t=${c%%:*}
  env -i PATH=/usr/bin:/bin python3 -I -B "$QD/learned.py" --trial --serial "$LT/$t.log" --out "$LT/$t-learned.txt" \
    > "$LT/$t.out" 2>&1 < /dev/null
  rc=$?
  echo "   $t (${c#*:}): rc=$rc; $(grep -c '^keep A' "$LT/$t.out") keep A, $(grep -c '^keep B' "$LT/$t.out") keep B, $(grep -c '^left out' "$LT/$t.out") left out; last: $(tail -n 1 "$LT/$t.out" | scrub)"
done
echo "   t2's candidate file:"
sed 's/^/     /' "$LT/t2-learned.txt"

echo "== part 6: blockcheck (an empty approval list, so each is refused for that alone)"
: > "$T/empty-approved.txt"
for b in block-q5a block-q5b; do
  ( cd "$ROOT" && env -i PATH=/usr/bin:/bin python3 -I tools/loop/blockcheck.py "docs/evidence/S-02/q5/$b.sh" \
      "$T/empty-approved.txt" . < /dev/null ) > "$T/blockcheck-$b.txt" 2>&1
  rc=$?
  echo "   $b: rc=$rc; REFUSED lines: $(grep -c '^REFUSED' "$T/blockcheck-$b.txt"); $(grep '^REFUSED' "$T/blockcheck-$b.txt" | cut -c1-60 | scrub); $(grep -E '^(run forms|icount values)' "$T/blockcheck-$b.txt" | tr '\n' ' ')"
done
echo "try-q5: done (read each try's rc and last lines above; no verdict line: a try is not a record)"

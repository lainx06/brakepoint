#!/bin/bash --norc
# try-scripts.sh: throwaway, not product code (S-02 E2q, R186). TRIES of docs/evidence/S-02/q2/build-q2.sh and
# e2-run.sh in the builder's sandbox, where the SDP's licensed tools and QEMU can't run; nothing here is a record of
# a build or a run. Every path it writes is under build/s02/q2/try/ (made again each time); HOME is a folder there.
# Part 1: build-q2.sh, copied with the two controller sources and host/vmdk_extents.py into a scratch git repository,
#   run with FAKE SDP tools (a fake make, qcc, gcc and mkqnximage: shell scripts written below that write files in the
#   forms the real recipes write, read from T-04d's committed matrix manifest; they are not the SDP's tools): each
#   refusal before anything is made, a full fake run to build_q2=OK, and four planted faults the record checks catch.
# Part 2: e2-run.sh, from the repository root, with HOME a try folder: each refusal that comes before any run folder
#   is made (the arguments, the build record, a GIT_ name, an image file that is not the record's).
# Paths in the output: the try folder written as <try>, the repository's as <repo>, the home folder as ~ (as data).
# Run from the repository root: bash --norc docs/evidence/S-02/q2/try-scripts.sh
set -u
ROOT=$PWD
SRC=$ROOT/docs/evidence/S-02
T=$ROOT/build/s02/q2/try
[ -f "$SRC/q2/try-scripts.sh" ] && [ -f "$SRC/q2/build-q2.sh" ] || { echo "run from the repository root"; exit 1; }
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
g() { env -i PATH=/usr/bin:/bin HOME="$T" "$GITB" -c user.name=try -c user.email=try@invalid -C "$REPO" "$@" < /dev/null; }
echo "try-scripts: script sha256=$(sha256sum "$SRC/q2/try-scripts.sh" | cut -d' ' -f1)"
for f in q2/build-q2.sh q2/e2-run.sh scratch/e2_hang.c scratch/e2_crash.c; do
  echo "try-scripts: docs/evidence/S-02/$f sha256=$(sha256sum "$SRC/$f" | cut -d' ' -f1)"
done

echo "== part 1: build-q2.sh with FAKE SDP tools, in a scratch git repository"
mkdir -p -- "$REPO/docs/evidence/S-02/q2" "$REPO/docs/evidence/S-02/scratch" "$REPO/host"
cp -- "$SRC/q2/build-q2.sh" "$REPO/docs/evidence/S-02/q2/build-q2.sh"
cp -- "$SRC/scratch/e2_hang.c" "$SRC/scratch/e2_crash.c" "$REPO/docs/evidence/S-02/scratch/"
cp -- "$ROOT/host/vmdk_extents.py" "$REPO/host/"
echo '# placeholder' > "$REPO/Makefile"
g init -q
g add -A
g commit -q -m one
echo two > "$REPO/two.txt"
g add -A
g commit -q -m two

# ---- fake SDP: QNX_HOST=$FAKE/host/linux/x86_64; mkqnximage at $QNX_HOST/../../common/bin
H=$FAKE/host/linux/x86_64
mkdir -p -- "$H/usr/bin" "$FAKE/host/common/bin" "$FAKE/target/qnx"
cat > "$H/usr/bin/make" << 'EOF'
#!/bin/bash
# FAKE make for try-scripts.sh (not the SDP's make). A fault is chosen by $QNX_HOST/fault (src, bin, ext, out).
set -eu
fault=$(cat "$QNX_HOST/fault" 2>/dev/null || echo none)
case $1 in
  --version) echo "GNU Make 4.4.1 (FAKE)" ;;
  target)
    mkdir -p build/target/x86_64
    echo "git_commit=$(/usr/bin/git rev-parse HEAD)" > build/target/build-stamp.txt ;;
  matrix-ctl)
    ctrl=${2#CTRL=} name=${3#NAME=}
    printf 'fake binary %s\n' "$name" > "build/target/x86_64/$name"
    src_sha=$(sha256sum "$ctrl" | cut -d' ' -f1)
    [ "$fault" != src ] || src_sha=$(printf x | sha256sum | cut -d' ' -f1)
    bin_sha=$(sha256sum "build/target/x86_64/$name" | cut -d' ' -f1)
    [ "$fault" != bin ] || bin_sha=$(printf y | sha256sum | cut -d' ' -f1)
    { echo "matrix_ctl_name=$name"; echo "matrix_ctl_src=$ctrl"; echo "matrix_ctl_src_sha256=$src_sha"
      echo "matrix_ctl_bin_sha256=$bin_sha"; } >> build/target/build-stamp.txt ;;
  image)
    mkdir -p build/image/output
    head -c 1024 /dev/zero > build/image/output/disk-qemu
    ext='"disk-qemu"'
    [ "$fault" != ext ] || { ext='"disk-other"'; head -c 1024 /dev/zero > build/image/output/disk-other; }
    printf '# Disk DescriptorFile\nversion=1\n\n# Extent description\nRW 2 FLAT %s 0\n' "$ext" > build/image/output/disk-qemu.vmdk
    echo "fake ifs" > build/image/output/ifs.bin
    name=$(sed -n 's/^matrix_ctl_name=//p' build/target/build-stamp.txt)
    { echo "profile=matrix"; cat build/target/build-stamp.txt; echo "ktrace_rows=M5"
      echo "$(sha256sum "build/target/x86_64/$name" | cut -d' ' -f1)  stage/bin/$name"
      ( cd build/image && sha256sum output/ifs.bin output/disk-qemu.vmdk output/disk-qemu ); } > build/deploy-manifest.txt
    [ "$fault" != out ] || echo "changed after the manifest" >> build/image/output/ifs.bin ;;
  *) echo "fake make: unknown target $1"; exit 2 ;;
esac
EOF
for t in qcc ntox86_64-gcc; do printf '#!/bin/bash\necho "%s (FAKE) 12.2.0"\n' "$t" > "$H/usr/bin/$t"; done
printf '#!/bin/bash\necho "mkqnximage (FAKE)"\n' > "$FAKE/host/common/bin/mkqnximage"
chmod 755 -- "$H/usr/bin/"* "$FAKE/host/common/bin/mkqnximage"
SDPV=("QNX_HOST=$H" "QNX_TARGET=$FAKE/target/qnx" QNX_CONFIGURATION=fake QNX_CONFIGURATION_EXCLUSIVE=fake)

n=0
try() {   # try NAME [VAR=VALUE...] -- ARGS...: one run with HOME=$T/home-NAME, the last 4 lines of its output and rc
  local name=$1 rc
  shift
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  n=$((n + 1))
  mkdir -p -- "$T/home-$name"
  echo "== try $n $name: env -i HOME=<try>/home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q2/build-q2.sh $*" | scrub
  ( cd "$REPO" && env -i "HOME=$T/home-$name" PATH=/usr/bin:/bin "${vars[@]}" \
      bash docs/evidence/S-02/q2/build-q2.sh "$@" < /dev/null ) > "$T/out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/out-$name.txt" | tail -n 4 | sed 's/^/   | /'
}
try usage --
try notcommit -- nosuch
try nothead -- HEAD~1
try gitvar GIT_X=1 -- HEAD
try makeflags MAKEFLAGS= -- HEAD
try nosdp -- HEAD
try notools QNX_HOST=$T/none QNX_TARGET=$T/none QNX_CONFIGURATION=x QNX_CONFIGURATION_EXCLUSIVE=x -- HEAD
try ok "${SDPV[@]}" -- HEAD
echo "   record of try ok:"
scrub < "$T/home-ok/s02-scratch/q2/records/build-q2.txt" | sed 's/^/   > /'
echo "   home-folder occurrences in the record (HOME=<try>/home-ok): $(grep -c -F "$T/home-ok" "$T/home-ok/s02-scratch/q2/records/build-q2.txt")"
echo "   folders under the try home: $(cd "$T/home-ok/s02-scratch/q2" && find . -maxdepth 3 -type d | sort | tr '\n' ' ')"
# a rerun into the same home: the folder exists
mkdir -p -- "$T/home-again/s02-scratch/q2"
try again "${SDPV[@]}" -- HEAD
for f in src bin ext out; do
  echo "$f" > "$H/fault"
  try "fault-$f" "${SDPV[@]}" -- HEAD
  echo "   record's last line: $(tail -n 1 "$T/home-fault-$f/s02-scratch/q2/records/build-q2.txt" | scrub)"
done
rm -f -- "$H/fault"
echo dirty > "$REPO/untracked.txt"
try dirty "${SDPV[@]}" -- HEAD
rm -f -- "$REPO/untracked.txt"

echo "== part 2: e2-run.sh's refusals before any run folder, from the repository root, HOME a try folder"
m=0
try_run() {   # try_run NAME SETUP [VAR=VALUE...] -- ARGS...: SETUP is none, norecord, notok, oklast, okmissing
  local name=$1 setup=$2 rc h q
  shift 2
  local -a vars=()
  while [ "$1" != -- ]; do vars+=("$1"); shift; done
  shift
  m=$((m + 1))
  h=$T/e2home-$name
  q=$h/s02-scratch/q2
  mkdir -p -- "$h"
  case $setup in
    none|norecord) ;;
    notok) mkdir -p -- "$q/records"; printf 'build-q2: try\nbuild_q2=STOPPED try\n' > "$q/records/build-q2.txt" ;;
    oklast) mkdir -p -- "$q/records"; printf 'build-q2: try\nbuild_q2=OK\nmore\n' > "$q/records/build-q2.txt" ;;
    okmissing) mkdir -p -- "$q/records"
      printf 'build-q2: try\nfile e2_hang_ifs hang/clone/build/image/output/ifs.bin sha256=%064d bytes=1\nfile e2_hang_vmdk hang/clone/build/image/output/disk-qemu.vmdk sha256=%064d bytes=1\nfile e2_hang_disk hang/clone/build/image/output/disk-qemu sha256=%064d bytes=1\nbuild_q2=OK\n' 0 0 0 > "$q/records/build-q2.txt" ;;
  esac
  echo "== e2-run try $m $name ($setup): env -i HOME=<try>/e2home-$name PATH=/usr/bin:/bin ${vars[*]} bash docs/evidence/S-02/q2/e2-run.sh $*" | scrub
  env -i "HOME=$h" PATH=/usr/bin:/bin "${vars[@]}" bash docs/evidence/S-02/q2/e2-run.sh "$@" < /dev/null > "$T/e2out-$name.txt" 2>&1
  rc=$?
  echo "   rc=$rc"
  scrub < "$T/e2out-$name.txt" | tail -n 3 | sed 's/^/   | /'
  echo "   folders under the try home afterwards: $(cd "$h" && find . -mindepth 1 -type d | sort | tr '\n' ' ')"
}
try_run noarg none --
try_run badarg none -- bad
try_run twoargs none -- hang crash
try_run norecord norecord -- hang
try_run notok notok -- hang
try_run oklast oklast -- crash
try_run gitvar none GIT_X=1 -- hang
try_run okmissing okmissing -- hang
echo "try-scripts: done (read each try's rc and last lines above; no verdict line: a try is not a record)"

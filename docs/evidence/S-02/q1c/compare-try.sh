#!/bin/bash
# compare-try.sh: throwaway, not product code (S-02 NEXT 43, R304). A try of build-q1.sh's trial comparison. Nothing
# of the comparison is copied here: the lines of build-q1.sh from its one line starting "say() {" to the next line "}"
# (say, rec, stop) and from its one line starting "listfiles() {" to its one line starting 'say "trial=$trial' (step
# 3's comparison) are read from the SCRIPT named on the command line and run, in a subshell per case, under the
# script's own `set -uo pipefail`, with C, T, X, L and REC pointing into the case's folder.
#
# Synthetic cases, in the form of the owner's second run (at 76ef222): plain dumpifs listings with its table header,
# rows, the Image-trailer row and then Image SHA512=, Image cksum=, Startup SHA512=, Startup cksum=; trees as
# `dumpifs -x` extracts them (plain files, a link, proc/boot/build.date holding one line like
# 2026-11-28T11:04:36-05:00); output/build/ with a build.date; output/ifs.bin, disk-qemu.vmdk, disk-qemu. The base
# case is the second run's difference: the trial's build.date is 3 s later, its two Image lines differ, its ifs.bin and
# disk-qemu bytes differ, all else is equal. Every other case changes one thing; the want is the whole `say` line, so
# each case is judged by which terms failed, not only by trial=:
#   pass                  the base case
#   other-file            the trial's proc/boot/startup.sh differs (t2)
#   date-malformed        the trial's build.date holds "2026-11-28 11:04:39" (g2)
#   date-missing          the trial has no proc/boot/build.date (g2)
#   date-two-lines        the trial's build.date holds its date line and a second line (g2)
#   date-no-newline       the trial's build.date holds its date without the newline (g2)
#   date-link             the trial's build.date is a link to a plain file holding a date (t2, g2)
#   date-not-listed       in both trees proc/boot is a link to one folder outside them: build.date is readable
#                         through it but is in neither file list, so no line is left out (g2's count)
#   other-line            the trial's Startup cksum= line differs (t1)
#   image-line-malformed  the trial's Image cksum= line is "Image cksum=0xZZ" (t1, g1)
#   image-line-twice      both listings hold their Image SHA512= line twice (g1)
#   image-lines-missing   neither listing holds an Image SHA512= or Image cksum= line (g1)
#   build-file            the trial's output/build/ifs.build differs (t3)
# With REPLAY_DIR (the second run's ~/s02-scratch, read only): case replay runs the comparison on that run's own
# listings (records/build-q1-logs), its extracted trees (trial-cmp/x-clone and x-trial, copied here), clone/build/image
# and image-trial; the copies' file lists are compared with that run's trial-cmp/files-*.txt.
#
# Usage (repository root): bash docs/evidence/S-02/q1c/compare-try.sh [--info] SCRIPT [REPLAY_DIR]
#   Without --info every case is judged against the wants above (for R304's change) and the last line is
#   compare-try=PASS or compare-try=FAIL. With --info (an older copy of build-q1.sh) nothing is judged.
# Scratch under build/s02/q1c-try/ only; no QEMU, no network, no SDP tool.
set -uo pipefail
info=no
if [ "${1:-}" = --info ]; then info=yes; shift; fi
[ $# = 1 ] || [ $# = 2 ] || { echo "usage: bash docs/evidence/S-02/q1c/compare-try.sh [--info] SCRIPT [REPLAY_DIR]"; exit 2; }
S=$1
RD=${2:-}
[ -f docs/evidence/S-02/q1c/compare-try.sh ] || { echo "compare-try: run me from the repository root"; exit 2; }
[ -s "$S" ] || { echo "compare-try: $S is missing or empty"; exit 2; }
W=$PWD/build/s02/q1c-try
tilde() {   # as build-q1.sh's: the home folder written as ~, as data
  python3 -I -c 'import os, sys
h = os.environ.get("HOME", "").rstrip("/")
s = sys.argv[1]
print(s.replace(h, "~") if h.startswith("/") else s)' "$1"
}
one() {   # one PATTERN: the number of lines of SCRIPT matching PATTERN must be 1
  [ "$(/usr/bin/grep -c -E -- "$1" "$S")" = 1 ] || { echo "compare-try: not one line matching $1 in $S"; exit 1; }
}
one '^say\(\) \{'
one '^listfiles\(\) \{'
one '^say "trial=\$trial'
if [ -d "$W" ]; then chmod -R u+w -- "$W"; fi
rm -rf -- "${W:?}"
mkdir -p -- "$W"
awk '/^say\(\) \{/ {on = 1} on {print} on && /^\}$/ {exit}' "$S" > "$W/funcs.sh"
awk '/^listfiles\(\) \{/ {on = 1} on {print} on && /^say "trial=\$trial/ {exit}' "$S" > "$W/block.sh"
/usr/bin/grep -q '^rec() {' "$W/funcs.sh" && /usr/bin/grep -q '^stop() {' "$W/funcs.sh" \
  || { echo "compare-try: say, rec and stop not read from $S"; exit 1; }
echo "compare-try: script $(tilde "$S") sha256 $(sha256sum -- "$S" | cut -d' ' -f1); mode $([ "$info" = yes ] && echo 'info (not judged)' || echo judged)"
echo "compare-try: this try sha256 $(sha256sum docs/evidence/S-02/q1c/compare-try.sh | cut -d' ' -f1)"
echo "compare-try: lines read from the script: say/rec/stop $(wc -l < "$W/funcs.sh"), comparison $(wc -l < "$W/block.sh") (sha256 $(sha256sum "$W/block.sh" | cut -d' ' -f1))"

listing() {   # listing IMAGE_SHA512 IMAGE_CKSUM STARTUP_CKSUM: a plain dumpifs listing in the second run's form
  printf '  Offset     Size    Entry Name\n'
  printf ' 1400000      200        0 *.boot\n'
  printf ' 1400200      100     ---- Startup-header flags1=0x21 flags2=0 paddr_bias=0\n'
  printf ' 1400300    30048  1402018 startup.*\n'
  printf ' 1430348       5c     ---- Image-header mountpoint=/\n'
  printf ' 14303a4     1740     ---- Image-directory\n'
  printf '    ----     ----     ---- Root-dirent\n'
  printf ' 1432000    ef000     ---- proc/boot/procnto-smp-instr\n'
  printf ' 1431cb9       1a     ---- proc/boot/build.date\n'
  printf ' 1e66ec1      6fb     ---- proc/boot/startup.sh\n'
  printf '    ----        d     ---- tmp -> /data/var/tmp\n'
  printf ' 1e681a8       44     ---- Image-trailer\n'
  printf 'Image SHA512=%s\n' "$1"
  printf 'Image cksum=%s\n' "$2"
  printf 'Startup SHA512=%s\n' "$(printf startup | sha512sum | cut -d' ' -f1)"
  printf 'Startup cksum=%s\n' "$3"
}
mkworld() {   # mkworld D: the base case under D
  local D=$1 s d
  mkdir -p -- "$D/L" "$D/C/build/image/output/build" "$D/T/output/build"
  listing "$(printf clone | sha512sum | cut -d' ' -f1)" 0xdcf9a8d4 0xf56376bb > "$D/L/dumpifs-list-clone.txt"
  listing "$(printf trial | sha512sum | cut -d' ' -f1)" 0x92632bc4 0xf56376bb > "$D/L/dumpifs-list-trial.txt"
  for s in clone trial; do
    d=$D/X/x-$s
    mkdir -p -- "$d/proc/boot/build" "$d/etc"
    printf 'procnto bytes\n' > "$d/proc/boot/procnto-smp-instr"
    printf '#!/bin/sh\necho start\n' > "$d/proc/boot/startup.sh"
    printf '[virtual=x86_64,multiboot] boot = {\n' > "$d/proc/boot/build/ifs.build"
    printf 'root:x:0:\n' > "$d/etc/group"
    ln -s /data/var/tmp "$d/tmp"
  done
  printf '2026-11-28T11:04:36-05:00\n' > "$D/X/x-clone/proc/boot/build.date"
  printf '2026-11-28T11:04:39-05:00\n' > "$D/X/x-trial/proc/boot/build.date"
  for d in "$D/C/build/image/output" "$D/T/output"; do
    printf '[virtual=x86_64,multiboot] boot = {\n' > "$d/build/ifs.build"
    printf 'data files\n' > "$d/build/data.build"
    printf 'disk descriptor\n' > "$d/disk-qemu.vmdk"
  done
  printf '2026-11-28T11:04:36-05:00\n' > "$D/C/build/image/output/build/build.date"
  printf '2026-11-28T11:04:39-05:00\n' > "$D/T/output/build/build.date"
  printf 'ifs clone\n' > "$D/C/build/image/output/ifs.bin"
  printf 'ifs trial\n' > "$D/T/output/ifs.bin"
  printf 'disk clone\n' > "$D/C/build/image/output/disk-qemu"
  printf 'disk trial\n' > "$D/T/output/disk-qemu"
}
change() {   # change CASE D: the case's one change to the base case
  local D=$2 xt=$2/X/x-trial s
  case $1 in
    pass) ;;
    other-file) printf 'echo changed\n' >> "$xt/proc/boot/startup.sh" ;;
    date-malformed) printf '2026-11-28 11:04:39\n' > "$xt/proc/boot/build.date" ;;
    date-missing) rm -f -- "$xt/proc/boot/build.date" ;;
    date-two-lines) printf '2026-11-28T11:04:39-05:00\nx\n' > "$xt/proc/boot/build.date" ;;
    date-no-newline) printf '2026-11-28T11:04:39-05:00' > "$xt/proc/boot/build.date" ;;
    date-link)
      printf '2026-11-28T11:04:39-05:00\n' > "$xt/etc/stamp"
      rm -f -- "$xt/proc/boot/build.date"
      ln -s ../../etc/stamp "$xt/proc/boot/build.date" ;;
    date-not-listed)
      mv -- "$D/X/x-clone/proc/boot" "$D/X/boot-real"
      rm -rf -- "${xt:?}/proc/boot"
      for s in clone trial; do ln -s ../../boot-real "$D/X/x-$s/proc/boot"; done ;;
    other-line) sed -i 's/^Startup cksum=0xf56376bb$/Startup cksum=0xf56376bc/' "$D/L/dumpifs-list-trial.txt" ;;
    image-line-malformed) sed -i 's/^Image cksum=0x92632bc4$/Image cksum=0xZZ/' "$D/L/dumpifs-list-trial.txt" ;;
    image-line-twice)
      for s in clone trial; do sed -i '/^Image SHA512=/p' "$D/L/dumpifs-list-$s.txt"; done ;;
    image-lines-missing)
      for s in clone trial; do sed -i '/^Image \(SHA512\|cksum\)=/d' "$D/L/dumpifs-list-$s.txt"; done ;;
    build-file) printf 'changed\n' >> "$D/T/output/build/ifs.build" ;;
    *) echo "compare-try: unknown case $1"; exit 1 ;;
  esac
}
runblock() {   # runblock D C T X L: the script's comparison lines, in a subshell, on these folders; prints its say lines
  ( D=$1; C=$2; T=$3; X=$4; L=$5; REC=$D/rec.txt
    : > "$REC"
    . "$W/funcs.sh"
    . "$W/block.sh"
  ) > "$1/out.txt" 2>&1
  echo "rc=$?" >> "$1/out.txt"
}
fails=0
judge() {   # judge NAME WANT: print the case's result lines and judge its say line against WANT
  local D=$W/$1 got
  got=$(/usr/bin/grep -E '^build-q1: (trial=|STOPPED)' "$D/out.txt")
  echo "case $1:"
  sed 's/^/  out: /' "$D/out.txt"
  /usr/bin/grep -E '^(trial|build_q1)' "$D/rec.txt" | sed 's/^/  rec: /'
  if [ "$info" = yes ]; then
    echo "  result: $got (not judged)"
  elif [ "$got" = "build-q1: $2" ]; then
    echo "  result: as wanted"
  else
    echo "  result: NOT AS WANTED; want: build-q1: $2"
    fails=$((fails + 1))
  fi
}
cases=(
  "pass|trial=SAME (listing same, image lines ok, files same, build.date ok, build files same)"
  "other-file|trial=DIFFERS (listing same, image lines ok, files differ, build.date ok, build files same)"
  "date-malformed|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same)"
  "date-missing|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same)"
  "date-two-lines|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same)"
  "date-no-newline|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same)"
  "date-link|trial=DIFFERS (listing same, image lines ok, files differ, build.date failed, build files same)"
  "date-not-listed|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same)"
  "other-line|trial=DIFFERS (listing differ, image lines ok, files same, build.date ok, build files same)"
  "image-line-malformed|trial=DIFFERS (listing differ, image lines failed, files same, build.date ok, build files same)"
  "image-line-twice|trial=DIFFERS (listing same, image lines failed, files same, build.date ok, build files same)"
  "image-lines-missing|trial=DIFFERS (listing same, image lines failed, files same, build.date ok, build files same)"
  "build-file|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files differ)"
)
for c in "${cases[@]}"; do
  name=${c%%|*}
  D=$W/$name
  mkworld "$D"
  change "$name" "$D"
  runblock "$D" "$D/C" "$D/T" "$D/X" "$D/L"
  judge "$name" "${c#*|}"
done
if [ -n "$RD" ]; then
  D=$W/replay
  for f in records/build-q1-logs/dumpifs-list-clone.txt records/build-q1-logs/dumpifs-list-trial.txt \
    trial-cmp/x-clone/proc/boot/build.date trial-cmp/x-trial/proc/boot/build.date trial-cmp/files-clone.txt \
    trial-cmp/files-trial.txt records/build-q1.txt; do
    [ -s "$RD/$f" ] || { echo "compare-try: $(tilde "$RD/$f") is missing or empty"; exit 1; }
    echo "replay input $f sha256=$(sha256sum -- "$RD/$f" | cut -d' ' -f1) bytes=$(stat -c %s -- "$RD/$f")"
  done
  mkdir -p -- "$D/X"
  cp -a -- "$RD/trial-cmp/x-clone" "$RD/trial-cmp/x-trial" "$D/X/"
  runblock "$D" "$RD/clone" "$RD/image-trial" "$D/X" "$RD/records/build-q1-logs"
  for s in clone trial; do
    echo "replay: the copy's files-$s.txt vs the run's trial-cmp/files-$s.txt: $(cmp -s -- "$D/X/files-$s.txt" "$RD/trial-cmp/files-$s.txt" && echo same || echo differ)"
  done
  judge replay "trial=SAME (listing same, image lines ok, files same, build.date ok, build files same)"
fi
if [ "$info" = yes ]; then
  echo "compare-try=INFO (not judged)"
  exit 0
fi
[ "$fails" = 0 ] && echo "compare-try=PASS" || echo "compare-try=FAIL ($fails cases not as wanted)"
[ "$fails" = 0 ]

#!/bin/bash
# compare-try.sh: throwaway, not product code (S-02 NEXT 48, R312). A try of build-q3.sh's trial comparison, in the
# form of docs/evidence/S-02/q1c/compare-try.sh (R304's try of build-q1.sh). Nothing of the comparison is copied here:
# the lines of SCRIPT from its one line starting "say() {" to the next line "}" (say, rec, stop) and from its one line
# starting "listfiles() {" to its one line starting 'say "trial=$trial' (step 3's comparison) are read from the SCRIPT
# named on the command line and run, in a subshell per case, under this try's `set -uo pipefail` (the script's own),
# with C, T, X, L and REC pointing into the case's folder.
#
# Synthetic cases: R304's world (plain dumpifs listings, `dumpifs -x` trees with proc/boot/build.date, output/build/
# with a build.date, output/ifs.bin, disk-qemu.vmdk, disk-qemu), whose output/build/ also holds a passwd and a shadow in
# the form of the owner's first build here (at 46f87e3): two lines, rootish and ctl_user, nine :-separated fields each;
# between clone and trial only rootish's field 2 and field 3 differ. Every field 2 here is made up (FAKE...), never a
# real hash. The base case is that build's difference with R304's (the trial's build.date 3 s later, its Image lines,
# ifs.bin and disk-qemu bytes differ). Every other case changes one thing. The want is the whole `say` line and, from
# the record's trial_shadow line, its start (the result and each of guards 1-3) and its lines_left_out counts:
#   R304's cases (pass, other-file, date-*, other-line, image-line-*, image-lines-missing, build-file), as R304's try
#   had them, now with "shadow ok";
#   shadow-equal              the two shadow files are byte-equal (no difference is needed)
#   shadow-other-user         the trial's rootish line names user rootisx (guard 2 alone)
#   shadow-later-field        the trial's rootish line has a 1 in field 5 (guard 2 alone)
#   shadow-extra-line         the trial has a third line, in its form (guard 1 alone)
#   shadow-no-newline         the trial's file lacks its last newline (guard 1 alone; stricter than R312's words)
#   shadow-field-count        the trial's ctl_user line has a tenth field (guards 1 and 2)
#   shadow-f2-malformed       the trial's rootish field 2 holds a "!" (guard 3 alone)
#   shadow-f2-malformed-clone the clone's ctl_user field 2 is "*" (guard 3 alone, the clone's side)
#   shadow-f3-nondigit        the trial's rootish field 3 ends in "x" (guard 3 alone)
#   shadow-second-file        the trial's output/build/passwd differs too (guard 4: still compared)
#   shadow-named-other        both hold output/build/etc/shadow, differing (guard 4: only ./shadow is left out)
#   shadow-link               the trial's output/build/shadow is a link to a file in its form (guard 4's count)
#   shadow-missing            the trial has no output/build/shadow (guard 4's count; not read)
# With REPLAY_DIR (the owner's ~/s02-scratch/q3, read in place): case replay runs the comparison on that build's own
# listings (records/build-q3-logs), its extracted trees (trial-cmp/x-clone and x-trial, through links made here),
# clone/build/image and image-trial; this try's lists are compared with that build's trial-cmp/ files, and a listing
# of the folder (type, size, modification time and path of every entry) is made before and after, to show nothing was
# written there. No field 2 is printed: the record lines shown are the script's own, which hold none.
#
# Usage (repository root): bash docs/evidence/S-02/q3b/compare-try.sh [--head] SCRIPT [REPLAY_DIR]
#   Without --head every case is judged against the wants above (for R312's change) and the last line is
#   compare-try=PASS or compare-try=FAIL. With --head (HEAD's build-q3.sh, before R312's change) the synthetic cases
#   are not judged, and the replay is judged against the owner's say line of that build.
# Scratch under build/s02/q3b-try/ (or Q3B_TRY_DIR, under build/s02/) only; no QEMU, no network, no SDP tool.
set -uo pipefail
head=no
if [ "${1:-}" = --head ]; then head=yes; shift; fi
[ $# = 1 ] || [ $# = 2 ] || { echo "usage: bash docs/evidence/S-02/q3b/compare-try.sh [--head] SCRIPT [REPLAY_DIR]"; exit 2; }
S=$1
RD=${2:-}
[ -f docs/evidence/S-02/q3b/compare-try.sh ] || { echo "compare-try: run me from the repository root"; exit 2; }
[ -s "$S" ] || { echo "compare-try: $S is missing or empty"; exit 2; }
W=$PWD/build/s02/${Q3B_TRY_DIR:-q3b-try}
case ${Q3B_TRY_DIR:-q3b-try} in */*|.*|'') echo "compare-try: Q3B_TRY_DIR must be one plain folder name"; exit 2 ;; esac
tilde() {   # as build-q3.sh's: the home folder written as ~, as data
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
echo "compare-try: script $(tilde "$S") sha256 $(sha256sum -- "$S" | cut -d' ' -f1); mode $([ "$head" = yes ] && echo 'head (cases not judged; replay judged against the owner'"'"'s say line)' || echo judged)"
echo "compare-try: this try sha256 $(sha256sum docs/evidence/S-02/q3b/compare-try.sh | cut -d' ' -f1)"
echo "compare-try: lines read from the script: say/rec/stop $(wc -l < "$W/funcs.sh"), comparison $(wc -l < "$W/block.sh") (sha256 $(sha256sum "$W/block.sh" | cut -d' ' -f1)); R312's noshadow and shadowf in it: $(/usr/bin/grep -c -E '^(noshadow|shadowf)\(\) \{' "$W/block.sh")"

listing() {   # listing IMAGE_SHA512 IMAGE_CKSUM STARTUP_CKSUM: a plain dumpifs listing in R304's form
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
shadowfile() {   # shadowfile SIDE: a made-up shadow in the form of the owner's first build here (no real hash)
  case $1 in
    clone) printf 'rootish:@S@FAKEhashCLONE0000@FAKEsaltCLONE:1795977141:0:0:0:0:0:0\n' ;;
    trial) printf 'rootish:@S@FAKEhashTRIAL0000@FAKEsaltTRIAL:1795977144:0:0:0:0:0:0\n' ;;
  esac
  printf 'ctl_user:@S@FAKEhashUSER0000+/@FAKEsaltUSER==:1795977141:0:0:0:0:0:0\n'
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
    printf 'rootish:x:0:0::/:/bin/sh\nctl_user:x:1000:1000::/data/home/ctl_user:/bin/sh\n' > "$d/build/passwd"
    printf 'disk descriptor\n' > "$d/disk-qemu.vmdk"
  done
  shadowfile clone > "$D/C/build/image/output/build/shadow"
  shadowfile trial > "$D/T/output/build/shadow"
  printf '2026-11-28T11:04:36-05:00\n' > "$D/C/build/image/output/build/build.date"
  printf '2026-11-28T11:04:39-05:00\n' > "$D/T/output/build/build.date"
  printf 'ifs clone\n' > "$D/C/build/image/output/ifs.bin"
  printf 'ifs trial\n' > "$D/T/output/ifs.bin"
  printf 'disk clone\n' > "$D/C/build/image/output/disk-qemu"
  printf 'disk trial\n' > "$D/T/output/disk-qemu"
}
change() {   # change CASE D: the case's one change to the base case
  local D=$2 xt=$2/X/x-trial cb=$2/C/build/image/output/build tb=$2/T/output/build s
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
    shadow-equal) cp -- "$cb/shadow" "$tb/shadow" ;;
    shadow-other-user) sed -i '1s/^rootish:/rootisx:/' "$tb/shadow" ;;
    shadow-later-field) sed -i '1s/:0:0:0:0:0:0$/:0:1:0:0:0:0/' "$tb/shadow" ;;
    shadow-extra-line) printf 'newuser:@S@FAKEhashNEW0000@FAKEsaltNEW:1795977144:0:0:0:0:0:0\n' >> "$tb/shadow" ;;
    shadow-no-newline) python3 -I -c 'import sys
p = sys.argv[1]
d = open(p, "rb").read()
open(p, "wb").write(d[:-1])' "$tb/shadow" ;;
    shadow-field-count) sed -i '2s/$/:0/' "$tb/shadow" ;;
    shadow-f2-malformed) sed -i '1s/@S@FAKEhashTRIAL0000@/@S@FAKEhash!TRIAL0000@/' "$tb/shadow" ;;
    shadow-f2-malformed-clone) sed -i '2s/^ctl_user:[^:]*:/ctl_user:*:/' "$cb/shadow" ;;
    shadow-f3-nondigit) sed -i '1s/:1795977144:/:179597714x:/' "$tb/shadow" ;;
    shadow-second-file) printf 'changed\n' >> "$tb/passwd" ;;
    shadow-named-other)
      mkdir -p -- "$cb/etc" "$tb/etc"
      printf 'clone side\n' > "$cb/etc/shadow"
      printf 'trial side\n' > "$tb/etc/shadow" ;;
    shadow-link)
      mv -- "$tb/shadow" "$D/shadow-elsewhere"
      ln -s ../../../shadow-elsewhere "$tb/shadow" ;;
    shadow-missing) rm -f -- "$tb/shadow" ;;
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
judge() {   # judge NAME WANT SHADOW_START LEFT_OUT JUDGED: print the case's result lines and judge them
  local D=$W/$1 got sline ok=yes
  got=$(/usr/bin/grep -E '^build-q3: (trial=|STOPPED)' "$D/out.txt")
  sline=$(/usr/bin/grep -E '^trial_shadow=' "$D/rec.txt")
  echo "case $1:"
  sed 's/^/  out: /' "$D/out.txt"
  /usr/bin/grep -E '^(trial|build_q3)' "$D/rec.txt" | sed 's/^/  rec: /'
  if [ "$5" = no ]; then
    echo "  result: $got (not judged)"
    return 0
  fi
  [ "$got" = "build-q3: $2" ] || ok=no
  if [ "$3" != - ]; then
    [ "$(/usr/bin/grep -c -E '^trial_shadow=' "$D/rec.txt")" = 1 ] || ok=no
    [[ "$sline" == "$3 "* ]] || ok=no
    [[ "$sline" == *" $4 "* ]] || ok=no
  fi
  if [ "$ok" = yes ]; then
    echo "  result: as wanted"
  else
    echo "  result: NOT AS WANTED; want: build-q3: $2$([ "$3" != - ] && echo "; trial_shadow line starting '$3' with '$4'")"
    fails=$((fails + 1))
  fi
}
A='guard1=ok guard2=ok guard3=ok'
cases=(
  "pass|trial=SAME (listing same, image lines ok, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "other-file|trial=DIFFERS (listing same, image lines ok, files differ, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-malformed|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-missing|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-two-lines|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-no-newline|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-link|trial=DIFFERS (listing same, image lines ok, files differ, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "date-not-listed|trial=DIFFERS (listing same, image lines ok, files same, build.date failed, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "other-line|trial=DIFFERS (listing differ, image lines ok, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "image-line-malformed|trial=DIFFERS (listing differ, image lines failed, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "image-line-twice|trial=DIFFERS (listing same, image lines failed, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "image-lines-missing|trial=DIFFERS (listing same, image lines failed, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "build-file|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files differ, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "shadow-equal|trial=SAME (listing same, image lines ok, files same, build.date ok, build files same, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "shadow-other-user|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=ok guard2=failed guard3=ok|lines_left_out clone=1 trial=1"
  "shadow-later-field|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=ok guard2=failed guard3=ok|lines_left_out clone=1 trial=1"
  "shadow-extra-line|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=failed guard2=ok guard3=ok|lines_left_out clone=1 trial=1"
  "shadow-no-newline|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=failed guard2=ok guard3=ok|lines_left_out clone=1 trial=1"
  "shadow-field-count|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=failed guard2=failed guard3=ok|lines_left_out clone=1 trial=1"
  "shadow-f2-malformed|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=ok guard2=ok guard3=failed|lines_left_out clone=1 trial=1"
  "shadow-f2-malformed-clone|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=ok guard2=ok guard3=failed|lines_left_out clone=1 trial=1"
  "shadow-f3-nondigit|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed guard1=ok guard2=ok guard3=failed|lines_left_out clone=1 trial=1"
  "shadow-second-file|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files differ, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "shadow-named-other|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files differ, shadow ok)|trial_shadow=ok $A|lines_left_out clone=1 trial=1"
  "shadow-link|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed $A|lines_left_out clone=1 trial=0"
  "shadow-missing|trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files same, shadow failed)|trial_shadow=failed not read: the trial file is missing or not a file|lines_left_out clone=1 trial=0"
)
jc=yes
[ "$head" = yes ] && jc=no
for c in "${cases[@]}"; do
  IFS='|' read -r name want sstart left <<< "$c"
  D=$W/$name
  mkworld "$D"
  change "$name" "$D"
  runblock "$D" "$D/C" "$D/T" "$D/X" "$D/L"
  judge "$name" "$want" "$sstart" "$left" "$jc"
done
echo "compare-try: synthetic cases run: ${#cases[@]}"
if [ -n "$RD" ]; then
  D=$W/replay
  for f in records/build-q3.txt records/build-q3-logs/dumpifs-list-clone.txt records/build-q3-logs/dumpifs-list-trial.txt \
    trial-cmp/files-clone.txt trial-cmp/files-trial.txt trial-cmp/build-clone.txt trial-cmp/build-trial.txt; do
    [ -s "$RD/$f" ] && [ ! -L "$RD/$f" ] || { echo "compare-try: $(tilde "$RD/$f") is missing, empty or a link"; exit 1; }
    echo "replay input $f sha256=$(sha256sum -- "$RD/$f" | cut -d' ' -f1) bytes=$(stat -c %s -- "$RD/$f")"
  done
  for s in clone trial; do
    case $s in
      clone) p=$RD/clone/build/image/output/build/shadow ;;
      trial) p=$RD/image-trial/output/build/shadow ;;
    esac
    [ -f "$p" ] && [ ! -L "$p" ] || { echo "compare-try: the $s shadow file is missing or not a plain file"; exit 1; }
    h=$(sha256sum -- "$p" | cut -d' ' -f1)
    w=$(awk '$2 == "./shadow" {print $1}' "$RD/trial-cmp/build-$s.txt")
    echo "replay: the $s shadow file is the one whose SHA-256 the ./shadow line of trial-cmp/build-$s.txt holds: $([ -n "$h" ] && [ "$h" = "$w" ] && echo yes || echo no) (neither value printed)"
  done
  rdlist() { ( cd "$RD" && find . -printf '%y %s %T@ %P\n' | LC_ALL=C sort | sha256sum | cut -d' ' -f1 ); }
  before=$(rdlist)
  mkdir -p -- "$D/X"
  ln -s -- "$RD/trial-cmp/x-clone" "$D/X/x-clone"
  ln -s -- "$RD/trial-cmp/x-trial" "$D/X/x-trial"
  runblock "$D" "$RD/clone" "$RD/image-trial" "$D/X" "$RD/records/build-q3-logs"
  after=$(rdlist)
  wrote=$([ -n "$before" ] && [ "$before" = "$after" ] && echo same || echo differ)
  echo "replay: listing of the replay folder (type, size, modification time and path of every entry), sha256 before=$before after=$after: $wrote"
  [ "$wrote" = same ] || fails=$((fails + 1))
  for f in files-clone.txt files-trial.txt files-clone-cmp.txt files-trial-cmp.txt list-clone-cmp.txt \
    list-trial-cmp.txt build-clone.txt build-trial.txt; do
    echo "replay: this try's $f vs the build's trial-cmp/$f: $(cmp -s -- "$D/X/$f" "$RD/trial-cmp/$f" && echo same || echo differ)"
  done
  if [ "$head" = yes ]; then
    judge replay "trial=DIFFERS (listing same, image lines ok, files same, build.date ok, build files differ)" - - yes
  else
    judge replay "trial=SAME (listing same, image lines ok, files same, build.date ok, build files same, shadow ok)" \
      "trial_shadow=ok $A" "lines_left_out clone=1 trial=1" yes
  fi
fi
[ "$fails" = 0 ] && echo "compare-try=PASS" || echo "compare-try=FAIL ($fails not as wanted)"
[ "$fails" = 0 ]

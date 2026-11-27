#!/bin/bash
# T-04f: a7.sh's branches tried on scratch repositories (never this repository), each with a clean environment.
# Usage: bash a7-branches.sh A7_SH SCRATCH README [OLD_README]   (SCRATCH must not exist; README: the README.md
# under test, copied into the stub repository; OLD_README, if given: a README in an older step order, which a7.sh
# must refuse (R295); the home folder is printed as ~)
set -u
exec < /dev/null
a7=$(cd -- "$(dirname -- "$1")" && pwd -P)/$(basename -- "$1")
readme=$(cd -- "$(dirname -- "$3")" && pwd -P)/$(basename -- "$3")
old_readme=
if [ $# -ge 4 ]; then old_readme=$(cd -- "$(dirname -- "$4")" && pwd -P)/$(basename -- "$4"); fi
set -- "$1" "$2" "$readme"
s=$2
[ ! -e "$s" ] || { echo "SCRATCH exists"; exit 2; }
mkdir -p -- "$s/stubhome/qnx800" && cd -- "$s" || exit 2
H=$PWD/stubhome
E=(env -i "HOME=$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8)
EH=(env -i "HOME=$H" PATH=/usr/bin:/bin LANG=C.UTF-8)
show() { python3 -I -c 'import sys; h = sys.argv[1]; [print(l.replace(h, "~"), end="") for l in sys.stdin]' "$HOME"; }
case_() { local name=$1; shift; echo "--- case: $name"; "$@" 2>&1 | grep -a -E '^A7 ' | show; echo "rc=${PIPESTATUS[0]}"; }
commit() { "${EH[@]}" git -C "$1" -c user.name=t -c user.email=t@t commit -q "${@:2}"; }

echo "# a7.sh sha256 $(sha256sum -- "$a7" | cut -d' ' -f1); the stub repositories' README.md sha256 $(sha256sum -- "$3" | cut -d' ' -f1)"
"${EH[@]}" git init -q src && commit src --allow-empty -m init
case_ "QNX_HOST set" "${E[@]}" QNX_HOST=x bash "$a7" --trial src out
case_ "a GIT_* variable set" "${E[@]}" GIT_FOO=1 bash "$a7" --trial src out
case_ "no README.md in HEAD" "${E[@]}" bash "$a7" --trial src out
touch src/u; case_ "an untracked file in SRC" "${E[@]}" bash "$a7" --trial src out; rm -f -- src/u
mkdir out; case_ "OUT exists" "${E[@]}" bash "$a7" --trial src out; rmdir out
case_ "a space in OUT's path" "${E[@]}" bash "$a7" --trial src 'o ut'
case_ "owner run, no SDP script" "${EH[@]}" bash "$a7" src out

# a stub repository: the README under test, a Makefile whose targets print and exit 0, a verify.sh that exits 0
mkdir src2
cp -- "$3" src2/README.md
printf '%s\n' '#!/bin/bash' 'echo stub verify QNX_HOST=${QNX_HOST-}; exit 0' > src2/verify.sh; chmod +x src2/verify.sh
printf '%b' 'check-prereqs host-test hero-test a6-check:\n\t@echo stub $@ QNX_HOST=$$QNX_HOST\nlab:\n\t@d=docs/evidence/T-04f/runs/lab-20990101T000000Z; mkdir -p $$d; echo status=COMPLETE > $$d/result.txt; printf "TESTS total=15 pass=15 fail=0 inconclusive=0\\r\\n" > $$d/serial.log; echo stub lab QNX_HOST=$$QNX_HOST\n' > src2/Makefile
printf '%s\n' 'QNX_HOST=/stub/host; QNX_TARGET=/stub/target; export QNX_HOST QNX_TARGET' 'echo QNX_HOST=$QNX_HOST' > stubhome/qnx800/qnxsdp-env.sh
"${EH[@]}" git init -q src2 && "${EH[@]}" git -C src2 add -A && commit src2 -m stub
case_ "trial on the stub (steps 1-4, 6)" "${EH[@]}" bash "$a7" --trial src2 out-trial
case_ "owner run on the stub (steps 1-8)" "${EH[@]}" bash "$a7" src2 out-owner
echo "# owner run on the stub: each step log's stub line, in step order (QNX_HOST is empty before step 5)"
for n in 2 3 4 6 7 8; do printf 'step%s: %s\n' "$n" "$(grep -a -m1 '^stub' "out-owner/a7-log/step$n.txt")"; done
sed 's/^\(| 2 | `make host-test` |\)/| 2 | `make host-tests` |/' "$3" > src2/README.md; commit src2 -a -m row2
case_ "README row 2 changed" "${EH[@]}" bash "$a7" src2 out-row2
sed 's/^\(| 8 | `make a6-check` |.*\), exit 0 |/\1 |/' "$3" > src2/README.md; commit src2 -a -m no-exit0
case_ "README row 8 without exit 0" "${EH[@]}" bash "$a7" src2 out-row8
if [ -n "$old_readme" ]; then
  cp -- "$old_readme" src2/README.md; commit src2 -a -m old-order
  case_ "README in the order before R295 (SDP at step 2)" "${EH[@]}" bash "$a7" src2 out-oldorder
fi
cp -- "$3" src2/README.md; commit src2 -a -m back
sed 's/^MIN_DISK_BYTES=20000000000 /MIN_DISK_BYTES=20000000000000000 /' "$a7" > a7-bigdisk.sh
echo "# test copy a7-bigdisk.sh: MIN_DISK_BYTES lines raised: $(grep -c '^MIN_DISK_BYTES=20000000000000000 ' a7-bigdisk.sh)"
case_ "disk limit above the free disk, at the start" "${EH[@]}" bash a7-bigdisk.sh src2 out-disk
sed 's/^# step 7: the disk and memory checks again, then `make lab`$/MIN_DISK_BYTES=20000000000000000  # test copy only\n&/' "$a7" > a7-step7.sh
echo "# test copy a7-step7.sh: lines added before step 7: $(grep -c 'test copy only' a7-step7.sh)"
case_ "disk limit raised before step 7 only" "${EH[@]}" bash a7-step7.sh src2 out-step7
echo "# OUT folders made: $(ls -d out* 2>/dev/null | tr '\n' ' ')"

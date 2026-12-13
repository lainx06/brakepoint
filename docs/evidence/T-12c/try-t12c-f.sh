#!/bin/bash --norc
# try-t12c-f.sh: throwaway, not product code (T-12c scope item 2; NEXT 135: "the two fresh runs' build and run
# scripts, tried"). The builder's try of docs/evidence/T-12c/t12c-f.sh, build-t12c-f.sh, t12c-f-run.sh and
# t12c-f-decode.sh in the sandbox, for both runs (f1 the lab image, f2 the reference matrix image); never a record of
# a build or a boot (the owner's are). It is docs/evidence/T-12b/try-t12b-l.sh's parts 1, 2 and 5 with T-12c's
# names, the commit rule's cases and the wrapper's; block L's readout parts are not here (the readout is scope item
# 3's, with its own try). Usage (repository root, after the swap commit):
#   bash --norc docs/evidence/T-12c/try-t12c-f.sh > docs/evidence/T-12c/step3/try-t12c-f.txt 2>&1
# (NEXT 137: its records go to step3/; NEXT 136's stay in step2/, NEXT 135's in step2/next-135/.)
# The trial: HOME=<trial-home> (build/t12c/try-t12c-f/trial); <trial-home>/repo is a clone of the trial's base with
# two commits of its own, so that it stands as this repository will stand for the owner. The base is this
# repository at HEAD when HEAD is swapped (no checker8/); before the swap commit exists it is a `git clone --shared`
# of HEAD on which T-12b's swap.sh, unchanged, has made its one commit (the scratch swap commit X0):
#   X1  "the trial's swap commit": a two-line stand-in host/qemu-run.sh that runs docs/evidence/T-12b/l_try.py
#       qemu-run (T-12b's stand-in runner, unchanged: it checks the arguments and CRASHLAB_MAKE_CMD against the
#       Makefile's and writes a run folder with the file names and layout of the latest committed lab- or
#       matrix-reference run and made-up content), and one made-up text file under checker/, so that X1 is the last
#       commit that changes checker/ as the real swap commit is;
#   X2  the working tree's four T-12c scripts and a stand-in clock_check.py that prints a made-up CLOCK=PASS line
#       (under docs/evidence/T-12c/), and, from NEXT 137 on (R419 item 3: the guard accepts commits after the
#       swap commit that change no file the image is built from), one made-up change of each kind the guard's list
#       allows: under docs/tasks/, docs/verify-v8/ and another card's docs/evidence/ folder, in
#       tests/baseline/verdicts.json and in tests/host/test_t12_readers.py. So parts 2's whole runs show the guard
#       accepting those, and parts 1 and 3 show it refusing a planted change of target/include/lab_judge.h (R419:
#       "shown red on a planted change to target/"), of tests/host/sim_replay2d.c, of another host test
#       (tests/host/test_markers.py) and of README.md, each named. The real clock_check.py is tried apart
#       (part 0): the wrapper with it on this machine, whatever its clock is now, and its selftest.
# The SDP's programs are block C's stand-ins (docs/evidence/T-11/step4/sdp_stand_in.py as qcc, ntox86_64-gcc, dumpifs
# and mkqnximage; docs/evidence/T-12b/step14/sdp_stand_in_c.py as make; l_try.py traceprinter as traceprinter, listed
# by SHA-512 in a made-up package descriptor so host/build_tools.py sdp-tool checks it). Nothing is compiled for QNX
# and no QEMU runs here: whether the images build and boot is UNVERIFIED until the owner's runs.
# Part 0, the clock check: its selftest (wanted SELFTEST=PASS), and the wrapper whole with the real clock_check.py in
#   a second trial repository: on a steady clock it goes on to the build; on an unsteady one (as on 2026-12-13) it
#   must stop before the build with nothing made. Which of the two happens is this machine's state, so the try
#   wants: either CLOCK=PASS and a build record, or CLOCK=FAIL, the wrapper's STOPPED line, exit 1 and no scratch.
# Part 1, the commit rule's refusals (before anything is built): the build script with X2 (HEAD, not the swap
#   commit); with X1 while a commit X3 on top changes a file outside docs/evidence/T-12c/; the wrapper asked for f2
#   before f1.
# Part 2, the wrapper whole for f1 and then f2 (build, run, decode): wanted exit 0 and `t12c-f: <mode> exit=0` as the
#   console's last line; each build record's lines (the swap commit X1, HEAD X2, the stamp, the manifest, the make
#   steps); each run record's lines (decode=OK, the lock's rows, status=COMPLETE, the run id); each stand-in run
#   folder's file names equal to the committed run's of that kind. Each record is copied to
#   docs/evidence/T-12c/step3/ with the trial's paths written as names.
# Part 3, refusals after the runs: the wrapper again for f1 (its console exists); the run script with a commit X3 on
#   top (HEAD differs outside the card's folder); the run script again at X2 (one boot per build); the build script
#   for an unknown mode; the run script with no build record; the owner's ~/t12c-scratch unchanged.
# Every child gets </dev/null; scratch only under build/t12c/try-t12c-f (a fixed path, removed first); printed paths:
# <trial-home> for the trial's HOME, <repo> for the repository root, ~ for the real home folder (each replaced as
# data). The last line is TRY=PASS (<n> of <n> as wanted) or TRY=FAIL.
set -u
[ -f docs/tasks/T-12c.md ] && [ -d .git ] || { echo "try-t12c-f: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t12c-f: usage: try-t12c-f.sh (no arguments)"; exit 1; }
E=docs/evidence/T-12c
T=build/t12c/try-t12c-f
H=$PWD/$T/trial
REAL_HOME=$HOME
SDP_STAND_IN=docs/evidence/T-11/step4/sdp_stand_in.py
SDP_C=docs/evidence/T-12b/step14/sdp_stand_in_c.py
LT=docs/evidence/T-12b/l_try.py
LAB=docs/evidence/T-04d/runs/lab-20261119T173829Z
MAT=docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z
scrub() { python3 -I -c 'import os, sys
t = sys.stdin.read()
for old, new in ((sys.argv[1], "<trial-home>"), (sys.argv[2], "<repo>"), (sys.argv[3], "~")):
    if old.startswith("/") and len(old) > 1:
        t = t.replace(old.rstrip("/"), new)
sys.stdout.write(t)' "$H" "$PWD" "$REAL_HOME"; }
n_ok=0
n_all=0
failed=""
expect() {   # expect NAME WANT_REGEX GOT: one line, match=yes|no
  local hit
  n_all=$((n_all + 1))
  if printf '%s\n' "$3" | grep -q -E -- "$2"; then hit=yes; n_ok=$((n_ok + 1)); else hit=no; failed="$failed $1"; fi
  printf '   %s: want /%s/ got [%s] match=%s\n' "$1" "$2" "$3" "$hit" | scrub
}
stop() { echo "try-t12c-f: STOPPED: $*" | scrub; exit 1; }

echo "try-t12c-f: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t12c-f.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/t12c-f.sh" "$E/build-t12c-f.sh" "$E/t12c-f-run.sh" "$E/t12c-f-decode.sh")
for f in "${TRIAL_FILES[@]}" "$LT" "$SDP_STAND_IN" "$SDP_C"; do echo "   $(sha256sum "$f")"; done
OWNER_S=$REAL_HOME/t12c-scratch
snap() { python3 -I -B -c 'import hashlib, os, stat, sys
top = sys.argv[1]
if not os.path.lexists(top):
    print("absent"); sys.exit(0)
rows = []
for d, dirs, files in os.walk(top):
    for n in sorted(dirs) + sorted(files):
        q = os.path.join(d, n)
        st = os.lstat(q)
        rows.append("%s\t%o\t%d\t%d" % (os.path.relpath(q, top), st.st_mode, st.st_size, st.st_mtime_ns))
rows.sort()
print("present entries=%d listing_sha256=%s" % (len(rows), hashlib.sha256("\n".join(rows).encode()).hexdigest()))
' "$OWNER_S" < /dev/null; }
snap_before=$(snap) || stop "the listing of ~/t12c-scratch failed"
echo "   the owner's ~/t12c-scratch at the start: $snap_before"
OUT=$E/step3
mkdir -p -- build/t12c "$OUT"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== the trial repository and the stand-in SDP"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git -c advice.detachedHead=false "$@" < /dev/null; }
ci() { gitx -C "$H/repo" -c user.name=t12c-try -c user.email=t12c-try@invalid commit -q --allow-empty -m "$1"; }
if [ -e checker8 ]; then
  gitx clone -q --shared "$PWD" "$PWD/$T/base" || stop "git clone (base) failed"
  gitx -C "$PWD/$T/base" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD (base) failed"
  env -i PATH=/usr/bin:/bin HOME="$H" LANG=C.UTF-8 bash --norc docs/evidence/T-12b/swap/swap.sh "$PWD/$T/base" \
    > "$T/base-swap.txt" 2>&1 < /dev/null || stop "swap.sh on the base failed"
  BASE=$PWD/$T/base
  echo "   the base: a scratch clone of HEAD with T-12b's swap.sh applied ($(grep -c '^swap: applied ' "$T/base-swap.txt") patches; HEAD is not swapped yet)"
else
  BASE=$PWD
  echo "   the base: this repository at HEAD (swapped)"
fi
X0=$(gitx -C "$BASE" rev-parse HEAD)
gitx clone -q --no-hardlinks "$BASE" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$X0" || stop "checkout the base's HEAD failed"
printf '#!/bin/bash\nexec python3 -I -B docs/evidence/T-12b/l_try.py qemu-run "$@"\n' > "$H/repo/host/qemu-run.sh"
echo "made-up text: the trial's stand-in for a change of checker/ (this clone only)" > "$H/repo/checker/trial-stand-in.txt"
gitx -C "$H/repo" add -- host/qemu-run.sh checker/trial-stand-in.txt || stop "git add failed"
ci "try-t12c-f X1: a stand-in host/qemu-run.sh and a made-up file under checker/ (this clone only)" || stop "commit X1 failed"
X1=$(gitx -C "$H/repo" rev-parse HEAD)
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
printf '%s\n' '#!/usr/bin/env python3' '# a stand-in for clock_check.py (try-t12c-f.sh, this clone only): no clock is read' \
  'print("CLOCK seconds=0 samples=0 steps=0 biggest_step=+0.0000 monotonic_over_raw=1.0000 CLOCK=PASS (a stand-in: made-up line)")' \
  > "$H/repo/$E/clock_check.py"
# NEXT 137 (R419 item 3): one made-up change of each kind a commit after the swap commit may hold
ALLOWED=(docs/tasks/T-12c.md docs/verify-v8/trial-stand-in.txt docs/evidence/T-01/trial-stand-in.txt
         tests/baseline/verdicts.json tests/host/test_t12_readers.py)
mkdir -p -- "$H/repo/docs/verify-v8"
for f in "${ALLOWED[@]}"; do echo "# a try's line (this clone only)" >> "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" "$E/clock_check.py" "${ALLOWED[@]}" || stop "git add failed"
ci "try-t12c-f X2: the working tree's T-12c run scripts (this clone only)" || stop "commit X2 failed"
X2=$(gitx -C "$H/repo" rev-parse HEAD)
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo: X1 and X2 on the base's HEAD; X2 against X1 changes $(gitx -C "$H/repo" diff --name-only "$X1" "$X2" | grep -c .) path(s), outside $E: $(gitx -C "$H/repo" diff --name-only "$X1" "$X2" | grep -v -c "^$E/"); status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin/t11" "$H/sdp/host/common/bin" "$QT/x86_64" "$H/sdp/config"
for p in usr/bin/t11/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$SDP_STAND_IN" "$QH/$p"
done
install -m 755 -- "$SDP_C" "$QH/usr/bin/make"
printf '#!/bin/bash\nexec python3 -I -B %q traceprinter "$@"\n' "$PWD/$LT" > "$QH/usr/bin/traceprinter"
chmod 755 "$QH/usr/bin/traceprinter"
mkdir -p -- "$H/sdp/.packages/metadata/stand-in/1.0"
python3 -I -c 'import base64, hashlib, json, sys
d = base64.b64encode(hashlib.sha512(open(sys.argv[1], "rb").read()).digest()).decode()
json.dump({"assets": [{"name": "host/linux/x86_64/usr/bin/traceprinter", "digestSHA512": d}]}, open(sys.argv[2], "w"))
' "$QH/usr/bin/traceprinter" "$H/sdp/.packages/metadata/stand-in/1.0/AssetDescriptor.json" < /dev/null
sdp_env=(env -i "HOME=$H" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT"
         "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config")
in_repo() { ( cd "$H/repo" && "${sdp_env[@]}" timeout 900 bash --norc "$@" ) < /dev/null 2>&1; }
x3_on() {   # x3_on PATH: a commit X3 on top of X2 that changes PATH, a file the guard's list does not allow
  echo "// a try's line" >> "$H/repo/$1"
  gitx -C "$H/repo" add -- "$1" && ci "try-t12c-f X3: a planted change of $1 (this clone only)"
}
x3_off() { gitx -C "$H/repo" checkout -q --detach "$X2"; }

echo "== part 0: the clock check"
got=$(env -i PATH=/usr/bin:/bin python3 -I -B "$E/clock_check.py" --selftest < /dev/null 2>&1)
printf '%s\n' "$got" | sed 's/^/      /'
expect clock_selftest '^SELFTEST=PASS \(5 of 5 as wanted\)$' "$(printf '%s\n' "$got" | tail -n 1)"
H2=$PWD/$T/trial-clock
mkdir -p -- "$H2"
gitx clone -q --no-hardlinks "$H/repo" "$H2/repo" || stop "git clone (clock trial) failed"
gitx -C "$H2/repo" checkout -q --detach "$X2" || stop "checkout X2 (clock trial) failed"
cp -- "$E/clock_check.py" "$H2/repo/$E/clock_check.py"
gitx -C "$H2/repo" add -- "$E/clock_check.py" || stop "git add failed"
gitx -C "$H2/repo" -c user.name=t12c-try -c user.email=t12c-try@invalid commit -q \
  -m "try-t12c-f: the real clock_check.py (the clock trial only)" || stop "commit (clock trial) failed"
( cd "$H2/repo" && env -i "HOME=$H2" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT" \
    "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config" timeout 900 bash --norc "$E/t12c-f.sh" f1 ) \
  < /dev/null > "$T/wrapper-clock.txt" 2>&1
rc=$?
echo "   t12c-f.sh f1 with the real clock_check.py, on this machine's clock now: rc=$rc; its clock lines:"
grep -E '^step at|^CLOCK |STOPPED|exit=' "$T/wrapper-clock.txt" | sed 's/^/      /' | scrub
if grep -q '^CLOCK .* CLOCK=FAIL$' "$T/wrapper-clock.txt"; then
  echo "   this machine's clock is not steady now: the wrapper must have stopped before the build"
  expect clock_fail_wrapper_stops '^rc=1 t12c-f: f1 exit=1$' "rc=$rc $(tail -n 1 "$T/wrapper-clock.txt")"
  expect clock_fail_stopped_line '^1$' "$(grep -c '^t12c-f: f1: STOPPED: the clock check did not pass: no build, no boot' "$T/wrapper-clock.txt")"
  expect clock_fail_nothing_built '^absent$' "$([ -e "$H2/t12c-scratch" ] && echo present || echo absent)"
else
  echo "   this machine's clock is steady now: the wrapper must have gone on to the build"
  expect clock_pass_line '^1$' "$(grep -c '^CLOCK .* CLOCK=PASS$' "$T/wrapper-clock.txt" | sed 's/^2$/1/')"
  expect clock_pass_build_record '^build_t12c_f1=OK$' "$(tail -n 1 "$H2/t12c-scratch/run-f1/records/build-t12c-f1.txt" 2> /dev/null)"
fi

echo "== part 1: the commit rule's refusals, before anything is built"
got=$(in_repo "$E/build-t12c-f.sh" f1 "$X2")
expect build_head_is_not_the_swap_commit "^build-t12c-f: f1: STOPPED: the commit is not the swap commit: the last commit that changes checker/ is ${X1:0:12}\$" "$(printf '%s\n' "$got" | tail -n 1)"
for pair in target:target/include/lab_judge.h replay_driver:tests/host/sim_replay2d.c other_host_test:tests/host/test_markers.py readme:README.md; do
  x3_on "${pair#*:}" || stop "commit X3 failed"
  got=$(in_repo "$E/build-t12c-f.sh" f1 "$X1")
  expect "build_refuses_planted_${pair%%:*}" "^build-t12c-f: f1: STOPPED: HEAD differs from the commit in ${pair#*:} \\(after the swap commit only " "$(printf '%s\n' "$got" | tail -n 1)"
  x3_off || stop "checkout X2 failed"
done
got=$(in_repo "$E/t12c-f.sh" f2)
expect wrapper_f2_before_f1 "^t12c-f: STOPPED: f2 runs only after f1 printed 't12c-f: f1 exit=0'" "$(printf '%s\n' "$got" | tail -n 1)"
expect nothing_built_yet '^absent$' "$([ -e "$H/t12c-scratch" ] && echo present || echo absent)"

echo "== part 2: the wrapper whole, f1 then f2 (the builds with the stand-in SDP, the runs with the stand-in runner)"
for m in f1 f2; do
  in_repo "$E/t12c-f.sh" "$m" > "$T/wrapper-out-$m.txt"
  rc=$?
  echo "   t12c-f.sh $m (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
  sed 's/^/      /' "$T/wrapper-out-$m.txt" | scrub
  expect "wrapper_${m}_rc" '^0$' "$rc"
  expect "wrapper_${m}_console_last" "^t12c-f: $m exit=0\$" "$(tail -n 1 "$H/repo/build/t12c/$m-console.txt" 2> /dev/null)"
  expect "wrapper_${m}_console_is_output" '^same$' "$(cmp -s "$T/wrapper-out-$m.txt" "$H/repo/build/t12c/$m-console.txt" && echo same || echo differs)"
  expect "wrapper_${m}_swap_commit" "the swap commit $X1;" "$(head -n 1 "$T/wrapper-out-$m.txt")"
  REC=$H/t12c-scratch/run-$m/records/build-t12c-$m.txt
  expect "build_${m}_last_line" "^build_t12c_$m=OK\$" "$(tail -n 1 "$REC" 2> /dev/null)"
  expect "build_${m}_commit" "^commit=$X1\$" "$(grep '^commit=' "$REC")"
  expect "build_${m}_head" "^head=$X2 " "$(grep '^head=' "$REC")"
  expect "build_${m}_stamp_line" "^clone_stamp_lines=git_commit=$X1 mutant=none git_modified_tracked_files=0 git_untracked_target_files=0 src_blob_mismatches=0\$" "$(grep '^clone_stamp_lines=' "$REC")"
  case $m in
    f1) expect build_f1_manifest '^manifest_profile=lab manifest_ktrace_rows=C6 C7$' "$(grep '^manifest_profile=' "$REC")"
        expect build_f1_makes '^make-target make-image $' "$(sed -n 's/^cmd \([a-z-]*\): .*/\1/p' "$REC" | grep make | tr '\n' ' ')" ;;
    f2) expect build_f2_manifest '^manifest_profile=matrix manifest_ktrace_rows=M5$' "$(grep '^manifest_profile=' "$REC")"
        expect build_f2_makes '^make-target make-matrix-ctl make-image $' "$(sed -n 's/^cmd \([a-z-]*\): .*/\1/p' "$REC" | grep make | tr '\n' ' ')"
        expect build_f2_ctl '^manifest_matrix_ctl_src_blob=5c510674e7bd1848a3c6fe53fa74ddca8f5a87ce$' "$(grep '^manifest_matrix_ctl_src_blob=' "$REC")"
        expect build_f2_matrix_ctl_cmd 'matrix-ctl CTRL=target/controllers/reference.c NAME=reference\)$' "$(grep '^cmd make-matrix-ctl:' "$REC")" ;;
  esac
  [ ! -e "$OUT/try-build-t12c-$m.txt" ] || stop "$OUT/try-build-t12c-$m.txt exists already"
  scrub < "$REC" > "$OUT/try-build-t12c-$m.txt"
  RR=$H/t12c-scratch/run-$m/records/run-$m.txt
  echo "   its record run-$m.txt:"
  sed 's/^/      /' "$RR" | scrub
  expect "run_${m}_decode" '^decode=OK$' "$(grep '^decode=' "$RR")"
  expect "run_${m}_built_commit" "^built_commit=$X1 " "$(grep '^built_commit=' "$RR")"
  expect "run_${m}_repo_head" "^repo_head=$X2\$" "$(grep '^repo_head=' "$RR")"
  case $m in
    f1) expect run_f1_rows '^decoded_rows=C6 C7 lock_rows=C6 C7$' "$(grep '^decoded_rows=' "$RR")"
        expect run_f1_id '^run_id=lab-[0-9]{8}T[0-9]{6}Z$' "$(grep '^run_id=' "$RR")"
        ref=$LAB ;;
    f2) expect run_f2_rows '^decoded_rows=M5 lock_rows=M5$' "$(grep '^decoded_rows=' "$RR")"
        expect run_f2_id '^run_id=matrix-reference-[0-9]{8}T[0-9]{6}Z$' "$(grep '^run_id=' "$RR")"
        ref=$MAT ;;
  esac
  expect "run_${m}_status" '^result status=COMPLETE$' "$(grep '^result status=' "$RR")"
  id=$(sed -n 's/^run_id=//p' "$RR")
  C=$H/t12c-scratch/run-$m/clone
  expect "run_${m}_clone_at_swap_commit" "^$X1\$" "$(gitx -C "$C" rev-parse HEAD)"
  mine=$(cd "$C/$E/runs/$id" && find . -type f | sed 's#^\./##' | sort | tr '\n' ' ')
  theirs=$(git ls-files -- "$ref" | sed "s#^$ref/##" | sort | tr '\n' ' ')
  echo "   the stand-in run's files: $mine"
  expect "run_${m}_layout_names" "^$(printf '%s' "$theirs" | sed 's/[.]/[.]/g')\$" "$mine"
  expect "run_${m}_decode_record" '^decoded rows: ' "$(grep '^decoded rows: ' "$H/t12c-scratch/run-$m/records/decode-$m.txt")"
  scrub < "$RR" > "$OUT/try-run-$m.txt"
done

echo "== part 3: refusals after the runs"
got=$(in_repo "$E/t12c-f.sh" f1)
expect wrapper_console_exists '^t12c-f: STOPPED: build/t12c/f1-console.txt exists already ' "$(printf '%s\n' "$got" | tail -n 1)"
for pair in target:target/include/lab_judge.h readme:README.md; do
  x3_on "${pair#*:}" || stop "commit X3 failed"
  got=$(in_repo "$E/t12c-f-run.sh" f1)
  expect "run_refuses_planted_${pair%%:*}" "^t12c-f-run: STOPPED: HEAD differs from the built commit in ${pair#*:} \\(after it only " "$(printf '%s\n' "$got" | tail -n 1)"
  x3_off || stop "checkout X2 failed"
done
got=$(in_repo "$E/t12c-f-run.sh" f1)
expect run_one_boot_per_build '^t12c-f-run: STOPPED: .*clone has changes or untracked files|^t12c-f-run: STOPPED: ~/t12c-scratch/run-f1/records/run-f1.txt exists already' "$(printf '%s\n' "$got" | tail -n 1 | sed "s#$H#~#")"
EH=$PWD/$T/trial-empty
mkdir -p -- "$EH"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t12c-f.sh" f3 HEAD < /dev/null 2>&1)
expect build_unknown_mode '^build-t12c-f: STOPPED: usage: bash docs/evidence/T-12c/build-t12c-f.sh f1\|f2 <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t12c-f-run.sh" < /dev/null 2>&1)
expect run_usage '^t12c-f-run: STOPPED: usage: bash docs/evidence/T-12c/t12c-f-run.sh f1\|f2$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(cd "$H/repo" && "${sdp_env[@]}" HOME="$EH" bash --norc "$E/t12c-f-run.sh" f1 < /dev/null 2>&1)
expect run_no_record '^t12c-f-run: STOPPED: no build record ~/t12c-scratch/run-f1/records/build-t12c-f1.txt \(run build-t12c-f.sh f1 first\)$' "$(printf '%s\n' "$got" | tail -n 1 | sed "s#$EH#~#")"
expect empty_home_still_empty '^0$' "$(find "$EH" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t12c-scratch failed"
echo "   the owner's ~/t12c-scratch now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"

if [ "$n_ok" = "$n_all" ]; then
  echo "TRY=PASS ($n_ok of $n_all as wanted)"
else
  echo "TRY=FAIL ($n_ok of $n_all as wanted; not as wanted:$failed)"
  exit 1
fi

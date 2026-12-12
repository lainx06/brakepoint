#!/bin/bash --norc
# try-t12b-l.sh: throwaway, not product code (T-12b step 14h; NEXT 129 item 1; R407 items 1-3). The builder's try of
# block L's build, run and block scripts and of its readout in the sandbox, for both blocks (L1 and L2), never a record
# of a build or a boot (the owner's are). Usage (repository root):
#   bash --norc docs/evidence/T-12b/try-t12b-l.sh > docs/evidence/T-12b/step14h/try-t12b-l.txt 2>&1
# Part 1, the records: docs/evidence/T-12b/build-t12b-l.sh itself runs, whole and unchanged, for l1 and then l2, with
#   HOME=<trial-home> (build/t12b/try-t12b-l/trial), in a clone of this repository at <trial-home>/repo at HEAD with the
#   working tree's block L files committed in that clone only, and with block C's stand-ins for the SDP's programs
#   (docs/evidence/T-11/step4/sdp_stand_in.py as qcc, ntox86_64-gcc, dumpifs and mkqnximage, which makes the lab and
#   the matrix images' made-up files; docs/evidence/T-12b/step14/sdp_stand_in_c.py as make; both unchanged). Every
#   line of each record is what the build script's own `rec` calls print; only values from the SDP's programs are
#   stand-ins. Nothing is compiled for QNX here: whether the images build is UNVERIFIED until the owner's build. Each
#   record is copied to docs/evidence/T-12b/step14h/try-build-t12b-<mode>.txt.
# Part 2, the runs: docs/evidence/T-12b/t12b-l-run.sh runs whole for l1 and l2 on part 1's clones, with host/qemu-run.sh
#   in <trial-home>/repo's commit (so in each clone, HEAD's blob as the run script checks) a two-line stand-in that runs
#   docs/evidence/T-12b/l_try.py qemu-run, which checks the arguments and CRASHLAB_MAKE_CMD against the Makefile's and
#   writes a run folder with the file names and layout of the latest committed lab- or matrix-reference run and made-up
#   content (R407 item 3); and with a stand-in traceprinter (l_try.py traceprinter) in the made-up SDP tree, listed by
#   SHA-512 in a made-up package descriptor there, so the decode's host/build_tools.py sdp-tool check runs on it. Wanted:
#   each run exits 0 with decode=OK and the lock's rows; each run folder's file names are the committed run's.
# Part 3, the run gate and the readout on the two stand-in folders, with their decode records: the readout reads every
#   row; wanted: the run gate refuses both made-up runs (a6=FAIL), every LABROW is there, DECODE=PASS for both, A6=FAIL
#   for those two reasons only, exit 1.
# Part 4, the readout on the committed runs (the green path: the latest committed lab and reference matrix runs, with
#   made-up decode records by l_try.py decode; wanted A6=PASS, DECODE=PASS, exit 0), then one planted fault at a time in
#   a copy of the committed lab run (l_try.py plant), each wanted to give its own reason: no_test, malformed,
#   inconclusive, differs, tests_line, result, and a decode record without C7 (DECODE=FAIL, A6 not decided by it).
# Part 5, scripts up to their first refusal, and the blocks: the build script's usage and its refusal of an unknown
#   mode; the run script's usage and its refusal with no build record; each block under env -i (refused: no SDP); the
#   owner's ~/t12b-scratch unchanged; each block's six `uses` lines (the run script, the decode, host/qemu-run.sh and
#   the three Python files it and the decode run, each by its SHA-256 here) and timeout; tools/loop/run-block.sh --check-only on each
#   block, wanted: refused only for not being in _lead/APPROVED.txt.
# Every child gets </dev/null; scratch only under build/t12b/try-t12b-l (a fixed path, removed first); printed paths:
# <trial-home> for the trial's HOME, <repo> for the repository root, ~ for the real home folder (each replaced as data).
# The last line is TRY=PASS (<n> of <n> as wanted) or TRY=FAIL.
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "try-t12b-l: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t12b-l: usage: try-t12b-l.sh (no arguments)"; exit 1; }
E=docs/evidence/T-12b
T=build/t12b/try-t12b-l
H=$PWD/$T/trial
REAL_HOME=$HOME
SDP_STAND_IN=docs/evidence/T-11/step4/sdp_stand_in.py
SDP_C=$E/step14/sdp_stand_in_c.py
LT=$E/l_try.py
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
stop() { echo "try-t12b-l: STOPPED: $*" | scrub; exit 1; }
pyx() { env -i PATH=/usr/bin:/bin HOME="$REAL_HOME" LANG=C.UTF-8 python3 -I -B "$@" < /dev/null; }

echo "try-t12b-l: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t12b-l.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/build-t12b-l.sh" "$E/t12b-l-run.sh" "$E/t12b-l-decode.sh" "$E/block-t12b-l1.sh" "$E/block-t12b-l2.sh"
             "$E/readout_l.py" "$LT")
for f in "${TRIAL_FILES[@]}" "$SDP_STAND_IN" "$SDP_C"; do echo "   $(sha256sum "$f")"; done
OWNER_S=$REAL_HOME/t12b-scratch
snap() { python3 -I -B -c 'import hashlib, os, stat, sys
top = sys.argv[1]
if not os.path.lexists(top):
    print("absent"); sys.exit(0)
rows = []
for d, dirs, files in os.walk(top):
    for n in sorted(dirs) + sorted(files):
        q = os.path.join(d, n)
        st = os.lstat(q)
        if stat.S_ISREG(st.st_mode):
            h = hashlib.sha256()
            with open(q, "rb") as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
            x = h.hexdigest()
        elif stat.S_ISLNK(st.st_mode):
            x = "-> " + os.readlink(q)
        else:
            x = "-"
        rows.append("%s\t%o\t%d\t%d\t%s" % (os.path.relpath(q, top), st.st_mode, st.st_size, st.st_mtime_ns, x))
rows.sort()
print("present entries=%d listing_sha256=%s" % (len(rows), hashlib.sha256("\n".join(rows).encode()).hexdigest()))
' "$OWNER_S" < /dev/null; }
snap_before=$(snap) || stop "the listing of ~/t12b-scratch failed"
echo "   the owner's ~/t12b-scratch at the start: $snap_before"
mkdir -p -- build/t12b "$E/step14h"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the records, from build-t12b-l.sh's own runs with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
printf '#!/bin/bash\nexec python3 -I -B docs/evidence/T-12b/l_try.py qemu-run "$@"\n' > "$H/repo/host/qemu-run.sh"
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" host/qemu-run.sh || stop "git add failed"
gitx -C "$H/repo" -c user.name=t12b-try -c user.email=t12b-try@invalid commit -q \
  -m "try-t12b-l: the working tree's block L files and a stand-in host/qemu-run.sh (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${#TRIAL_FILES[@]} block L files + the stand-in host/qemu-run.sh), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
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
for m in l1 l2; do
  ( cd "$H/repo" && "${sdp_env[@]}" timeout 600 bash --norc docs/evidence/T-12b/build-t12b-l.sh "$m" HEAD ) < /dev/null \
    > "$T/build-out-$m.txt" 2>&1
  rc=$?
  echo "   build-t12b-l.sh $m HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
  sed 's/^/      /' "$T/build-out-$m.txt" | scrub
  REC=$H/t12b-scratch/block-$m/records/build-t12b-$m.txt
  expect "build_${m}_rc" '^0$' "$rc"
  expect "build_${m}_last_line" "^build_t12b_$m=OK\$" "$(tail -n 1 "$REC" 2> /dev/null)"
  expect "build_${m}_stamp_line" '^clone_stamp_lines=git_commit=[0-9a-f]{40} mutant=none git_modified_tracked_files=0 git_untracked_target_files=0 src_blob_mismatches=0$' "$(grep '^clone_stamp_lines=' "$REC")"
  case $m in
    l1) expect build_l1_manifest '^manifest_profile=lab manifest_ktrace_rows=C6 C7$' "$(grep '^manifest_profile=' "$REC")"
        expect build_l1_makes '^make-target make-image $' "$(sed -n 's/^cmd \([a-z-]*\): .*/\1/p' "$REC" | grep make | tr '\n' ' ')" ;;
    l2) expect build_l2_manifest '^manifest_profile=matrix manifest_ktrace_rows=M5$' "$(grep '^manifest_profile=' "$REC")"
        expect build_l2_makes '^make-target make-matrix-ctl make-image $' "$(sed -n 's/^cmd \([a-z-]*\): .*/\1/p' "$REC" | grep make | tr '\n' ' ')"
        expect build_l2_ctl '^manifest_matrix_ctl_src_blob=5c510674e7bd1848a3c6fe53fa74ddca8f5a87ce$' "$(grep '^manifest_matrix_ctl_src_blob=' "$REC")"
        expect build_l2_matrix_ctl_cmd 'matrix-ctl CTRL=target/controllers/reference.c NAME=reference\)$' "$(grep '^cmd make-matrix-ctl:' "$REC")" ;;
  esac
  [ ! -e "$E/step14h/try-build-t12b-$m.txt" ] || stop "$E/step14h/try-build-t12b-$m.txt exists already"
  scrub < "$REC" > "$E/step14h/try-build-t12b-$m.txt"
  echo "   record copied to $E/step14h/try-build-t12b-$m.txt (sha256 $(sha256sum "$E/step14h/try-build-t12b-$m.txt" | cut -d' ' -f1))"
done

echo "== part 2: the runs, t12b-l-run.sh with the stand-in host/qemu-run.sh and traceprinter"
for m in l1 l2; do
  ( cd "$H/repo" && "${sdp_env[@]}" timeout 600 bash --norc docs/evidence/T-12b/t12b-l-run.sh "$m" ) < /dev/null \
    > "$T/run-out-$m.txt" 2>&1
  rc=$?
  echo "   t12b-l-run.sh $m (in <trial-home>/repo, env -i): rc=$rc; its output:"
  sed 's/^/      /' "$T/run-out-$m.txt" | scrub
  RR=$H/t12b-scratch/block-$m/records/run-$m.txt
  echo "   its record run-$m.txt:"
  sed 's/^/      /' "$RR" | scrub
  expect "run_${m}_rc" '^0$' "$rc"
  expect "run_${m}_decode" '^decode=OK$' "$(grep '^decode=' "$RR")"
  case $m in
    l1) expect run_l1_rows '^decoded_rows=C6 C7 lock_rows=C6 C7$' "$(grep '^decoded_rows=' "$RR")"
        expect run_l1_id '^run_id=lab-[0-9]{8}T[0-9]{6}Z$' "$(grep '^run_id=' "$RR")"
        ref=$LAB ;;
    l2) expect run_l2_rows '^decoded_rows=M5 lock_rows=M5$' "$(grep '^decoded_rows=' "$RR")"
        expect run_l2_id '^run_id=matrix-reference-[0-9]{8}T[0-9]{6}Z$' "$(grep '^run_id=' "$RR")"
        ref=$MAT ;;
  esac
  expect "run_${m}_status" '^result status=COMPLETE$' "$(grep '^result status=' "$RR")"
  id=$(sed -n 's/^run_id=//p' "$RR")
  C=$H/t12b-scratch/block-$m/clone
  mine=$(cd "$C/$E/runs/$id" && find . -type f | sed 's#^\./##' | sort | tr '\n' ' ')
  theirs=$(git ls-files -- "$ref" | sed "s#^$ref/##" | sort | tr '\n' ' ')
  echo "   the stand-in run's files: $mine"
  expect "run_${m}_layout_names" "^$(printf '%s' "$theirs" | sed 's/[.]/[.]/g')\$" "$mine"
  expect "run_${m}_decode_record" '^decoded rows: ' "$(grep '^decoded rows: ' "$H/t12b-scratch/block-$m/records/decode-$m.txt")"
  eval "ID_$m=\$id"
done

echo "== part 3: the run gate and the readout on the two stand-in folders, with their decode records"
D1=$H/t12b-scratch/block-l1/clone/build/ktrace/$ID_l1/decode.txt
D2=$H/t12b-scratch/block-l2/clone/build/ktrace/$ID_l2/decode.txt
pyx "$E/readout_l.py" --l1 "$H/t12b-scratch/block-l1/clone/$E/runs/$ID_l1" --l2 "$H/t12b-scratch/block-l2/clone/$E/runs/$ID_l2" \
  --decode-l1 "$D1" --decode-l2 "$D2" > "$T/readout-standin.txt" 2>&1
rc=$?
echo "   readout_l.py on the stand-in folders: rc=$rc; its lines:"
sed 's/^/      /' "$T/readout-standin.txt" | scrub
expect standin_readout_rc '^1$' "$rc"
expect standin_rungate '^RUNGATE l1 a6=FAIL .*RUNGATE l2 a6=FAIL ' "$(grep '^RUNGATE' "$T/readout-standin.txt" | tr '\n' ' ')"
expect standin_labrows '^20$' "$(grep -c '^LABROW ' "$T/readout-standin.txt")"
expect standin_decode '^DECODE=PASS l1 .*DECODE=PASS l2 ' "$(grep '^DECODE=' "$T/readout-standin.txt" | tr '\n' ' ')"
expect standin_a6 '^A6=FAIL \(l1 run gate a6=FAIL; l2 run gate a6=FAIL\) malformed=0 inconclusive=0 differs=0$' "$(tail -n 1 "$T/readout-standin.txt")"

echo "== part 4: the readout on the committed runs, then one planted fault at a time"
mkdir -p -- "$T/dec" "$T/runs-none"
pyx "$LT" decode "$LAB" "$T/dec/lab.txt" > /dev/null || stop "decode record failed"
pyx "$LT" decode "$MAT" "$T/dec/mat.txt" > /dev/null || stop "decode record failed"
pyx "$LT" decode "$LAB" "$T/dec/lab-no-c7.txt" --drop C7 > /dev/null || stop "decode record failed"
pyx "$E/readout_l.py" --l1 "$LAB" --l2 "$MAT" --decode-l1 "$T/dec/lab.txt" --decode-l2 "$T/dec/mat.txt" > "$T/readout-green.txt" 2>&1
rc=$?
echo "   readout_l.py on the committed runs: rc=$rc; its lines but the gate's own and the inputs:"
grep -v '^  | \|^# input' "$T/readout-green.txt" | sed 's/^/      /' | scrub
expect green_rc '^0$' "$rc"
expect green_a6 '^A6=PASS malformed=0 inconclusive=0 differs=0$' "$(tail -n 1 "$T/readout-green.txt")"
expect green_decode '^DECODE=PASS l1 rows=C6 C7 .*DECODE=PASS l2 rows=M5 ' "$(grep '^DECODE=' "$T/readout-green.txt" | tr '\n' ' ')"
expect green_v8_rows '^20$' "$(grep -c '^v8 ' "$T/readout-green.txt")"
red() {   # red KIND WANT_REGEX: a copy of the committed lab run with KIND planted, the readout's last line
  local k=$1 want=$2
  mkdir -p -- "$T/runs-$k"
  pyx "$LT" plant "$LAB" "$T/runs-$k" "$k" > /dev/null || stop "plant $k failed"
  pyx "$E/readout_l.py" --l1 "$T/runs-$k/${LAB##*/}" --l2 "$MAT" > "$T/readout-$k.txt" 2>&1
  rc=$?
  expect "red_${k}" "$want" "rc=$rc $(tail -n 1 "$T/readout-$k.txt")"
}
red none '^rc=0 A6=PASS malformed=0 inconclusive=0 differs=0$'
red no_test '^rc=1 A6=FAIL \(.*l1 row C3 has no TEST line.*\) .*differs=1$'
red malformed '^rc=1 A6=FAIL \(.*malformed=1.*\) malformed=1 '
red inconclusive '^rc=1 A6=FAIL \(.*inconclusive=1 \(not given by the committed run\).*\) malformed=0 inconclusive=1 differs=1$'
red differs '^rc=1 A6=FAIL \(.*differs=1 \(a row.s verdict is not the committed run.s\).*\) malformed=0 inconclusive=0 differs=1$'
red tests_line '^rc=1 A6=FAIL \(.*l1 lab_test.s TESTS line does not count its TEST lines.*\)'
red result '^rc=1 A6=FAIL \(.*l1 result status=INCONCLUSIVE.*\)'
pyx "$E/readout_l.py" --l1 "$LAB" --l2 "$MAT" --decode-l1 "$T/dec/lab-no-c7.txt" --decode-l2 "$T/dec/mat.txt" > "$T/readout-decode.txt" 2>&1
rc=$?
expect red_decode_missing_row '^rc=0 DECODE=FAIL l1 rows=C6 second_pass_identical=1 manifest_ktrace_rows=C6 C7 ' "rc=$rc $(grep '^DECODE=' "$T/readout-decode.txt" | head -n 1)"
expect red_decode_a6_not_decided '^A6=PASS ' "$(tail -n 1 "$T/readout-decode.txt")"

echo "== part 5: scripts up to their first refusal, and the blocks"
EH=$PWD/$T/trial-empty
mkdir -p -- "$EH"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t12b-l.sh" l3 HEAD < /dev/null 2>&1)
expect build_unknown_mode '^build-t12b-l: STOPPED: usage: bash docs/evidence/T-12b/build-t12b-l.sh l1\|l2 <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t12b-l-run.sh" < /dev/null 2>&1)
expect run_usage '^t12b-l-run: STOPPED: usage: bash docs/evidence/T-12b/t12b-l-run.sh l1\|l2$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(cd "$H/repo" && "${sdp_env[@]}" HOME="$EH" bash --norc "$E/t12b-l-run.sh" l1 < /dev/null 2>&1)
expect run_no_record '^t12b-l-run: STOPPED: no build record ~/t12b-scratch/block-l1/records/build-t12b-l1.txt \(run build-t12b-l.sh l1 first\)$' "$(printf '%s\n' "$got" | tail -n 1 | sed "s#$EH#~#")"
for m in l1 l2; do
  bf=$E/block-t12b-$m.sh
  got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$bf" < /dev/null 2>&1)
  rc=$?
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  expect "block_${m}_refused" "^== block-t12b-$m summary: t12b-l-run 1:$m exit=1\$" "$(printf '%s\n' "$got" | grep "^== block-t12b-$m summary")"
  expect "block_${m}_no_sdp" "^t12b-l-run: STOPPED: QNX_HOST is not set" "$(printf '%s\n' "$got" | grep '^t12b-l-run: STOPPED')"
  expect "block_${m}_rc" '^1$' "$rc"
  uses_want="docs/evidence/T-12b/t12b-l-run.sh docs/evidence/T-12b/t12b-l-decode.sh host/qemu-run.sh host/serial_dump.py host/vmdk_extents.py host/build_tools.py "
  expect "block_${m}_uses_files" "^${uses_want}\$" "$(sed -n 's/^# uses: \(\S*\) [0-9a-f]\{64\}$/\1/p' "$bf" | tr '\n' ' ')"
  uses_bad=0
  while read -r _ _ up uh; do [ "$(sha256sum -- "$up" | cut -d' ' -f1)" = "$uh" ] || uses_bad=$((uses_bad + 1)); done < <(grep '^# uses: ' "$bf")
  expect "block_${m}_uses_hashes" '^0$' "$uses_bad"
  expect "block_${m}_timeout" '^3000$' "$(sed -n 's/^# timeout: \([0-9]*\)$/\1/p' "$bf")"
  env -i HOME="$REAL_HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$bf" < /dev/null > "$T/check-only-$m.txt" 2>&1
  echo "   run-block.sh --check-only $bf: rc=$?"
  scrub < "$T/check-only-$m.txt" | sed 's/^/     /'
  expect "block_${m}_check_only_refusals" '^1$' "$(grep -c '^REFUSED' "$T/check-only-$m.txt")"
  expect "block_${m}_check_only_reason" 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only-$m.txt")"
done
expect empty_home_still_empty '^0$' "$(find "$EH" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t12b-scratch failed"
echo "   the owner's ~/t12b-scratch now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"

if [ "$n_ok" = "$n_all" ]; then
  echo "TRY=PASS ($n_ok of $n_all as wanted)"
else
  echo "TRY=FAIL ($n_ok of $n_all as wanted; not as wanted:$failed)"
  exit 1
fi

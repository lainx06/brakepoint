#!/bin/bash --norc
# try-t07b.sh: throwaway, not product code (T-07b stop 3b, NEXT 80). The builder's try of stop 3b's block scripts in the
# sandbox, never a record of a build or a boot (the owner's are). Usage (repository root):
#   bash --norc docs/evidence/T-07b/try-t07b.sh > docs/evidence/T-07b/stop3/try-t07b.txt 2>&1
# Part 1, the record (NEXT 69's try form, as docs/evidence/T-07b/try-e3b.sh): build-t07b.sh itself runs, whole and
#   unchanged, with HOME=<trial-home> (build/t07b/try-t07b/home), in a clone of this repository at <trial-home>/repo at
#   HEAD with the working tree's stop 3b build inputs committed in that clone only (build-t07b.sh and stop3/'s driver,
#   autorun, row lists and scenarios), with stand-ins for the SDP programs it calls (docs/evidence/T-07b/stop3/
#   sdp_stand_in.py as make, qcc, ntox86_64-gcc, dumpifs and mkqnximage). Its HAM files are copies of the SDP's own ham,
#   hamctrl and libham.so.2, so its A2 check runs on the real bytes and the owner's committed install record. Every
#   line of the record is what the build script's own `rec` calls print; only values from the SDP's programs are
#   stand-ins. Nothing is compiled for QNX and no policy is compiled here (no licence in the sandbox): whether the
#   images build is UNVERIFIED until the owner's build.
# Part 2, t07b-run.sh's checks on that record: its record checks and the lock, disk, memory and image-file checks, read
#   from the file with the lines they need before them (settings and functions; N=$1), each line number asserted by its
#   text, under env -i with HOME=<trial-home>, for t07bn and t07bt; then the record checks alone on planted copies of
#   the record, each with one change, and on block B's trial record (docs/evidence/T-07b/stop1b-fix/try-build-e3b.txt),
#   each of which must be refused.
# Part 3, the build script's new checks (2b: A2 against the owner's record, the HAM configuration against the commit),
#   cut from build-t07b.sh by their first and last lines with the functions they call, on the try's own clone,
#   manifest and stage files and on planted copies of the manifest, the staged files and the owner's record.
# Part 4, scripts up to their first refusal, and the block: build-t07b.sh with no argument (usage) and with HEAD in this
#   repository (refused: it has changes); t07b-run.sh with a wrong image name (usage), with t07bn and no QNX_HOST
#   (refused) and with a stand-in traceprinter and an empty HOME (refused: no build record); the block itself under
#   env -i with an empty HOME (each boot refused before anything starts; the summary line); the owner's
#   ~/t07b-scratch/stop3 unchanged (a listing before part 1 and after part 4); no script in the try gets the real HOME
#   but run-block.sh --check-only; block-t07b.sh's `uses` hash equal to t07b-run.sh's; tools/loop/run-block.sh
#   --check-only (wanted: refused only for not being in _lead/APPROVED.txt).
# Part 5 (data): the record's line keys against block B's trial record's.
# Every child gets </dev/null; scratch only under build/t07b/try-t07b (a fixed path, removed first); the record is copied
# to docs/evidence/T-07b/stop3/try-build-t07b.txt (refused if it exists). Printed paths: <trial-home> for the trial's
# HOME, <repo> for the repository root, ~ for the real home folder (each replaced as data).
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "try-t07b: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t07b: usage: try-t07b.sh (no arguments)"; exit 1; }
E=docs/evidence/T-07b
HAMREC=$E/ham-install-20261201.txt
T=build/t07b/try-t07b
H=$PWD/$T/home
REAL_HOME=$HOME
REAL_TARGET=$REAL_HOME/qnx800/target/qnx
OUT=$E/stop3/try-build-t07b.txt
BLOCK_B_REC=$E/stop1b-fix/try-build-e3b.txt
SCNS="f8-120 f8-150 f8-180 f8v4-150"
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
  n_all=$((n_all + 1))
  if printf '%s\n' "$3" | grep -q -E -- "$2"; then m=yes; n_ok=$((n_ok + 1)); else m=no; failed="$failed $1"; fi
  printf '   %s: want /%s/ got [%s] match=%s\n' "$1" "$2" "$3" "$m" | scrub
}
stop() { echo "try-t07b: STOPPED: $*" | scrub; exit 1; }
same() { cmp -s -- "$1" "$2" && echo same || echo differs; }

echo "try-t07b: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t07b.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/build-t07b.sh" "$E/stop3/f8_rows.c" "$E/stop3/f8_autorun.sh" "$E/stop3/rows/t07bn.txt"
             "$E/stop3/rows/t07bt.txt")
for s in $SCNS; do TRIAL_FILES+=("$E/stop3/scn/$s.scn"); done
for f in "${TRIAL_FILES[@]}" "$E/t07b-run.sh" "$E/block-t07b.sh" "$HAMREC" "$E/stop3/sdp_stand_in.py" "$BLOCK_B_REC" \
         target/image/ham.conf locks/ktrace-matrix; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
OWNER_S=$REAL_HOME/t07b-scratch/stop3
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
snap_before=$(snap) || stop "the listing of ~/t07b-scratch/stop3 failed"
echo "   the owner's ~/t07b-scratch/stop3 at the start: $snap_before"
mkdir -p -- build/t07b "$E/stop3"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the record, from build-t07b.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" || stop "git add failed"
gitx -C "$H/repo" -c user.name=t07b-try -c user.email=t07b-try@invalid commit -q \
  -m "try-t07b: the working tree's stop 3b build inputs (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${#TRIAL_FILES[@]} stop 3b files), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin" "$H/sdp/host/common/bin" "$QT/x86_64/usr/sbin" "$QT/x86_64/usr/lib" "$H/sdp/config"
for p in usr/bin/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$E/stop3/sdp_stand_in.py" "$QH/$p"
done
for p in x86_64/usr/sbin/ham x86_64/usr/sbin/hamctrl x86_64/usr/lib/libham.so.2; do
  cp -- "$REAL_TARGET/$p" "$QT/$p"
  echo "   A2 input: a copy of the SDP's $p, sha256 $(sha256sum "$QT/$p" | cut -d' ' -f1)"
done
( cd "$H/repo" && env -i HOME="$H" PATH="$QH/usr/bin:/usr/bin:/bin" QNX_HOST="$QH" QNX_TARGET="$QT" \
    QNX_CONFIGURATION="$H/sdp/config" QNX_CONFIGURATION_EXCLUSIVE="$H/sdp/config" \
    timeout 600 bash --norc docs/evidence/T-07b/build-t07b.sh HEAD ) < /dev/null > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-t07b.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
S=$H/t07b-scratch/stop3
REC=$S/records/build-t07b.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_t07b=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its trial_block, a2, conf, ktrace_rows, controller and trial lines:"
grep -n -E '^(trial_block|a2_|\(the manifest|conf_|t07b[nt]_(ktrace_rows|controller|conf_sha256|vs_clone_image)|t07bn_t07bt|trial)' "$REC" | sed 's/^/      /' | scrub
expect trial_block_line '^1$' "$(grep -c -x 'trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)' "$REC")"
a=$(grep -n '^# ---- 3. the unchanged-image trial' "$E/build-t07b.sh" | cut -d: -f1)
expect trial_block_bytes '^f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451$' "$(sed -n "${a},$((a + 176))p" "$E/build-t07b.sh" | sha256sum | cut -d' ' -f1)"
expect trial_block_end '^}$' "$(sed -n "$((a + 176))p" "$E/build-t07b.sh")"
expect trial_same '^1 1$' "$(grep -c -x 'trial=SAME' "$REC") $(grep -c '^trial=' "$REC")"
expect a2_line_alone '^1 1$' "$(grep -c -x 'a2_manifest=PASS' "$REC") $(grep -c '^a2_manifest=' "$REC")"
for spec in "ham 51" "hamctrl 53" "libham.so.2 47"; do
  set -- $spec
  want=$(sed -n "${2}p" "$HAMREC" | cut -d' ' -f1)
  expect "a2_$1" '^1$' "$(grep -c -E "^a2_manifest $1 sha256=$want record_line=$2 manifest_key=[a-z]+_sha256 stage=equal\$" "$REC")"
done
cb=$(sha256sum target/image/ham.conf | cut -d' ' -f1)
expect conf_lines '^1 1 2$' "$(grep -c -x "conf_manifest_sha256=$cb" "$REC") $(grep -c -x "conf_committed_sha256=$cb (target/image/ham.conf, the blob at the commit) conf_staged_sha256=$cb conf_equal=yes" "$REC") $(grep -c '^conf_' "$REC")"
for x in t07bn t07bt; do
  expect "${x}_lines" '^1 1 1$' "$(grep -c -x "${x}_ktrace_rows=none" "$REC") $(grep -c -x "${x}_controller=reference" "$REC") $(grep -c -x "${x}_conf_sha256=$cb" "$REC")"
  I=$S/image-$x/stage
  expect "${x}_staged_rows" '^same$' "$(same "$I/f8/rows.txt" "$E/stop3/rows/$x.txt")"
  expect "${x}_staged_autorun" '^same$' "$(same "$I/autorun.sh" "$E/stop3/f8_autorun.sh")"
  expect "${x}_staged_conf" '^same$' "$(same "$I/ham.conf" target/image/ham.conf)"
  for s in $SCNS; do expect "${x}_staged_$s" '^same$' "$(same "$I/f8/$s.scn" "$E/stop3/scn/$s.scn")"; done
  expect "${x}_staged_image_name" "^$x\$" "$(cat "$I/f8/image")"
  expect "${x}_staged_ktrace_rows" '^none$' "$(cat "$I/ktrace-rows")"
  expect "${x}_data_files_tail" '^same$' "$(diff -q <(tail -n 9 "$S/image-$x/local/snippets/data_files.custom") <(printf '%s\n' \
    '[uid=0 gid=0 perms=755] crashlab/bin/f8_rows = stage/bin/f8_rows' '[uid=0 gid=0 type=dir dperms=755] crashlab/f8' \
    '[uid=0 gid=0 perms=444] crashlab/f8/image = stage/f8/image' '[uid=0 gid=0 perms=444] crashlab/f8/run-matrix = stage/f8/run-matrix' \
    '[uid=0 gid=0 perms=444] crashlab/f8/rows.txt = stage/f8/rows.txt' '[uid=0 gid=0 perms=444] crashlab/f8/f8-120.scn = stage/f8/f8-120.scn' \
    '[uid=0 gid=0 perms=444] crashlab/f8/f8-150.scn = stage/f8/f8-150.scn' '[uid=0 gid=0 perms=444] crashlab/f8/f8-180.scn = stage/f8/f8-180.scn' \
    '[uid=0 gid=0 perms=444] crashlab/f8/f8v4-150.scn = stage/f8/f8v4-150.scn') > /dev/null && echo same || echo differs)"
done
expect run_matrix_words '^yes no$' "$(cat "$S/image-t07bn/stage/f8/run-matrix") $(cat "$S/image-t07bt/stage/f8/run-matrix")"
expect staged_driver_src '^same$' "$(same "$S/clone-ref/$E/stop3/f8_rows.c" "$E/stop3/f8_rows.c")"
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" -e "$H" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: t07b-run.sh's checks on the record (lines read from the file)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
want = {23: "set -uo pipefail", 41: "}", 46: "N=$1", 81: "done"}
for n, w in want.items():
    if lines[n - 1] != w:
        sys.exit("line %d is not %r" % (n, w))
starts = {39: "recline() {", 52: "[ -s \"$B\" ]", 68: "  || die \"the build record does not show $N" + chr(39) + "s staged HAM",
          69: "lock_sha=$(sed", 75: "[ \"$avail_kb\" -ge"}
for n, w in starts.items():
    if not lines[n - 1].startswith(w):
        sys.exit("line %d does not start with %r" % (n, w))
for x in ("t07bn", "t07bt"):
    body = lines[22:41] + ["set -- " + x, lines[45]] + lines[51:81] + ["say \"checks passed (lines 52-81)\""]
    open(sys.argv[2] + "/run-52-81-" + x + ".sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
body = lines[22:41] + ["set -- t07bn", lines[45], "B=$PLANT"] + lines[51:68] + ["say \"checks passed (lines 52-68)\""]
open(sys.argv[2] + "/run-52-68-planted.sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/t07b-run.sh" "$T" < /dev/null || stop "t07b-run.sh's lines are not the expected ones"
for x in t07bn t07bt; do
  echo "   run-52-81-$x.sh: lines 23-41, 'set -- $x', 46, 52-81 of t07b-run.sh and a last say; sha256 $(sha256sum "$T/run-52-81-$x.sh" | cut -d' ' -f1)"
  got=$(env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$T/run-52-81-$x.sh" < /dev/null 2>&1)
  rc=$?
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  echo "      rc=$rc"
  expect "run_52_81_$x" '^t07b-run: checks passed \(lines 52-81\)$' "$(printf '%s\n' "$got" | tail -n 1)"
done
echo "   run-52-68-planted.sh: lines 23-41, 'set -- t07bn', 46, 'B=\$PLANT', 52-68 and a last say; sha256 $(sha256sum "$T/run-52-68-planted.sh" | cut -d' ' -f1)"
plant() {   # plant NAME WANT_REGEX PYTHON_EXPR_ON_LINES: a copy of the record changed by the expression, then the checks
  python3 -I -B -c 'import sys
ls = open(sys.argv[1], encoding="utf-8").read().rstrip("\n").split("\n")
new = eval(sys.argv[3])   # the expressions are this script'"'"'s own literals, never read from a file
if sys.argv[4] != "unchanged_copy" and new == ls:
    sys.exit("the plant changed nothing")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(new) + "\n")' "$REC" "$T/plant-$1.txt" "$3" "$1" < /dev/null \
    || stop "plant $1 failed"
  got=$(env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$PWD/$T/plant-$1.txt" bash --norc "$T/run-52-68-planted.sh" < /dev/null 2>&1)
  expect "planted_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
W_CONF='STOPPED: the build record does not show the HAM configuration equal to the committed file \(R346.s A5\)$'
W_A2='STOPPED: the build record has not one a2_manifest=PASS line \(A2\)$'
plant unchanged_copy '^t07b-run: checks passed \(lines 52-68\)$' 'ls'
plant build_t07_last 'STOPPED: the build record does not end with build_t07b=OK$' 'ls[:-1] + ["build_t07=OK"]'
plant build_ok_not_last 'STOPPED: build_t07b=OK is not the build record.s last line$' 'ls + ["finished again"]'
plant ktrace_rows_m5 'STOPPED: the build record does not name t07bn.s lab_test ktrace rows \(none\) in one line$' '[("t07bn_ktrace_rows=M5" if l == "t07bn_ktrace_rows=none" else l) for l in ls]'
plant ktrace_rows_two 'STOPPED: the build record does not name t07bn.s lab_test ktrace rows \(none\) in one line$' '[x for l in ls for x in ([l, "t07bn_ktrace_rows=M5"] if l == "t07bn_ktrace_rows=none" else [l])]'
plant controller_other 'STOPPED: the build record does not name t07bn.s controller reference in one line$' '[("t07bn_controller=hog" if l == "t07bn_controller=reference" else l) for l in ls]'
plant trial_differs 'STOPPED: the build record.s unchanged-image trial did not give trial=SAME' '[("trial=DIFFERS" if l == "trial=SAME" else l) for l in ls]'
plant trial_two 'STOPPED: the build record has more than one trial= line$' '[x for l in ls for x in ([l, "trial=DIFFERS"] if l == "trial=SAME" else [l])]'
plant no_a2 "$W_A2" '[l for l in ls if l != "a2_manifest=PASS"]'
plant a2_two "$W_A2" '[x for l in ls for x in ([l, l] if l == "a2_manifest=PASS" else [l])]'
plant a2_and_fail "$W_A2" '[x for l in ls for x in ([l, "a2_manifest=FAIL"] if l == "a2_manifest=PASS" else [l])]'
plant conf_committed_other "$W_CONF" '[(l.replace("conf_committed_sha256=" + l.split("=")[1][:64], "conf_committed_sha256=" + "0" * 64) if l.startswith("conf_committed_sha256=") else l) for l in ls]'
plant conf_staged_other "$W_CONF" '[(l.replace("conf_staged_sha256=" + l.split("conf_staged_sha256=")[1][:64], "conf_staged_sha256=" + "0" * 64) if l.startswith("conf_committed_sha256=") else l) for l in ls]'
plant conf_equal_no "$W_CONF" '[(l.replace("conf_equal=yes", "conf_equal=no") if l.startswith("conf_committed_sha256=") else l) for l in ls]'
plant conf_manifest_missing "$W_CONF" '[l for l in ls if not l.startswith("conf_manifest_sha256=")]'
plant conf_manifest_other "$W_CONF" '[("conf_manifest_sha256=" + "0" * 64 if l.startswith("conf_manifest_sha256=") else l) for l in ls]'
plant conf_extra_line "$W_CONF" '[x for l in ls for x in ([l, "conf_note=x"] if l.startswith("conf_manifest_sha256=") else [l])]'
plant conf_committed_missing "$W_CONF" '[l for l in ls if not l.startswith("conf_committed_sha256=")]'
plant image_conf_other 'STOPPED: the build record does not show t07bn.s staged HAM configuration as the committed one in one line$' '[("t07bn_conf_sha256=" + "0" * 64 if l.startswith("t07bn_conf_sha256=") else l) for l in ls]'
plant image_conf_two 'STOPPED: the build record does not show t07bn.s staged HAM configuration as the committed one in one line$' '[x for l in ls for x in ([l, l] if l.startswith("t07bn_conf_sha256=") else [l])]'
cp -- "$BLOCK_B_REC" "$T/plant-block_b_record.txt"
got=$(env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$PWD/$T/plant-block_b_record.txt" bash --norc "$T/run-52-68-planted.sh" < /dev/null 2>&1)
expect planted_block_b_record 'STOPPED: the build record does not end with build_t07b=OK$' "$(printf '%s\n' "$got" | tail -n 1)"

echo "== part 3: build-t07b.sh's step 2b (A2 and the HAM configuration), cut from the file, on planted inputs"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def one(pred, what):
    hits = [i for i, l in enumerate(lines) if pred(l)]
    if len(hits) != 1:
        sys.exit("not one %s line" % what)
    return hits[0]
f0 = one(lambda l: l == "say() { echo \"build-t07b: $*\"; }", "say")
f1 = one(lambda l: l == "# ---- checks before anything is made", "checks")
a = one(lambda l: l.startswith("# ---- 2b. A2"), "2b")
b = one(lambda l: l.startswith("rec \"conf_committed_sha256="), "conf_committed")
if not (f0 < f1 < a < b):
    sys.exit("the lines are not in order")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines[f0:f1] + lines[a:b + 1]) + "\n")
print("   a2check: build-t07b.sh lines %d-%d (functions) and %d-%d (step 2b)" % (f0 + 1, f1, a + 1, b + 1))
' "$E/build-t07b.sh" "$T/a2check.sh" < /dev/null || stop "the 2b lines were not found"
echo "   a2check.sh sha256 $(sha256sum "$T/a2check.sh" | cut -d' ' -f1)"
A2ABS=$PWD/$T/a2check.sh
CL=$S/clone-ref
FULL=$(gitx -C "$CL" rev-parse HEAD)
a2() {   # a2 NAME WANT_REGEX KIND PYTHON_EXPR: the check with one input changed (KIND: manifest, record, stage-<file>)
  local d=$PWD/$T/a2-$1
  mkdir -p -- "$d/C/build/image/stage/ham"
  printf 'gitdir: %s\n' "$CL/.git" > "$d/C/.git"
  cp -- "$CL/build/deploy-manifest.txt" "$d/manifest.txt"
  cp -- "$HAMREC" "$d/hamrec.txt"
  cp -- "$CL/build/image/stage/ham.conf" "$d/C/build/image/stage/ham.conf"
  for n in ham hamctrl libham.so.2; do cp -- "$CL/build/image/stage/ham/$n" "$d/C/build/image/stage/ham/$n"; done
  if [ "$3" != real ]; then
    local tgt
    case $3 in
      manifest) tgt=$d/manifest.txt ;;
      record) tgt=$d/hamrec.txt ;;
      stage-*) tgt=$d/C/build/image/stage/${3#stage-} ;;
      *) stop "a2: unknown kind $3" ;;
    esac
    python3 -I -B -c 'import sys
b = open(sys.argv[1], "rb").read()
ls = b.decode("latin-1").split("\n")
new = eval(sys.argv[2])   # the expressions are this script'"'"'s own literals, never read from a file
out = new.encode("latin-1") if isinstance(new, str) else "\n".join(new).encode("latin-1")
if out == b:
    sys.exit("the plant changed nothing")
open(sys.argv[1], "wb").write(out)' "$tgt" "$4" < /dev/null || stop "a2 plant $1 failed"
  fi
  got=$(cd "$d" && env -i HOME="$d" PATH=/usr/bin:/bin bash --norc -c 'set -u
S=$PWD/S; R=$S/records; MREC=$R/rec.txt; REC=$MREC; LM=$R/logs; L=$LM
GITB=/usr/bin/git; E=docs/evidence/T-07b; HAMREC=$PWD/hamrec.txt; CONF_SRC=target/image/ham.conf
k=ref; C=$PWD/C; M=$PWD/manifest.txt; full=$1
mkdir -p -- "$R" "$LM"; : > "$MREC"
[ -f "$2" ] && [ -s "$2" ] || { echo "A2CHECK HARNESS: no a2check.sh at $2"; exit 3; }
. "$2" || { echo "A2CHECK HARNESS: sourcing a2check.sh failed"; exit 3; }
sed "s/^/REC: /" -- "$MREC"
echo "A2CHECK PASSED"' _ "$FULL" "$A2ABS" < /dev/null 2>&1)
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  expect "a2_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
W_CONF2='^build-t07b: STOPPED: the manifest.s or the staged stage/ham.conf is not target/image/ham.conf at the commit$'
a2 real '^A2CHECK PASSED$' real ''
a2 manifest_ham_sha '^build-t07b: STOPPED: A2: the manifest.s ham_sha256 is not the hash on line 51 of the owner.s record$' manifest '[("ham_sha256=" + "0" * 64 if l.startswith("ham_sha256=") else l) for l in ls]'
a2 manifest_hamctrl_stage '^build-t07b: STOPPED: A2: the manifest.s stage/ham/hamctrl line is not the hash on line 53 of the owner.s record$' manifest '[("0" * 64 + "  stage/ham/hamctrl" if l.endswith("  stage/ham/hamctrl") else l) for l in ls]'
a2 manifest_two_libham '^build-t07b: STOPPED: clone-ref.s manifest has no single libham_sha256 line$' manifest '[x for l in ls for x in ([l, l] if l.startswith("libham_sha256=") else [l])]'
a2 manifest_no_libham '^build-t07b: STOPPED: clone-ref.s manifest has no single libham_sha256 line$' manifest '[l for l in ls if not l.startswith("libham_sha256=")]'
a2 manifest_no_stage_ham '^build-t07b: STOPPED: clone-ref.s manifest has no single stage/ham/ham line$' manifest '[l for l in ls if not l.endswith("  stage/ham/ham")]'
a2 staged_libham_byte '^build-t07b: STOPPED: A2: clone-ref.s stage/ham/libham.so.2 is not the file line 47 of the owner.s record names$' stage-ham/libham.so.2 '"\n".join(ls) + "x"'
a2 record_line_51 '^build-t07b: STOPPED: A2: the manifest.s ham_sha256 is not the hash on line 51 of the owner.s record$' record '[("0" * 64 + l[64:] if i == 50 else l) for i, l in enumerate(ls)]'
a2 record_shifted '^build-t07b: STOPPED: line 51 of .*hamrec.txt does not name \.\.\./target/qnx/x86_64/usr/sbin/ham with a SHA-256$' record '["# a line more"] + ls'
a2 record_53_other '^build-t07b: STOPPED: line 53 of .*hamrec.txt does not name \.\.\./target/qnx/x86_64/usr/sbin/hamctrl with a SHA-256$' record '[(l + ".sym" if i == 52 else l) for i, l in enumerate(ls)]'
a2 record_47_short_hash '^build-t07b: STOPPED: line 47 of .*hamrec.txt does not name \.\.\./target/qnx/x86_64/usr/lib/libham.so.2 with a SHA-256$' record '[(l[1:] if i == 46 else l) for i, l in enumerate(ls)]'
a2 manifest_conf_other "$W_CONF2" manifest '[("0" * 64 + "  stage/ham.conf" if l.endswith("  stage/ham.conf") else l) for l in ls]'
a2 manifest_conf_missing '^build-t07b: STOPPED: clone-ref.s manifest has no single stage/ham.conf line$' manifest '[l for l in ls if not l.endswith("  stage/ham.conf")]'
a2 manifest_conf_two '^build-t07b: STOPPED: clone-ref.s manifest has no single stage/ham.conf line$' manifest '[x for l in ls for x in ([l, l] if l.endswith("  stage/ham.conf") else [l])]'
a2 staged_conf_other "$W_CONF2" stage-ham.conf '"\n".join(ls).replace("rearm=no", "rearm=yes")'

echo "== part 4: scripts up to their first refusal, and the block"
mkdir -p -- "$T/home-empty"
EH=$PWD/$T/home-empty
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t07b.sh" < /dev/null 2>&1)
expect build_no_argument '^build-t07b: STOPPED: usage: bash docs/evidence/T-07b/build-t07b.sh <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t07b.sh" HEAD < /dev/null 2>&1)
expect build_head_dirty '^build-t07b: STOPPED: the repository has changes: commit or remove them first$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t07b-run.sh" t07n < /dev/null 2>&1)
expect run_wrong_image '^t07b-run: STOPPED: usage: bash docs/evidence/T-07b/t07b-run.sh t07bn\|t07bt$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t07b-run.sh" t07bn < /dev/null 2>&1)
expect run_no_sdp '^t07b-run: STOPPED: QNX_HOST is not set or has no traceprinter: load the SDP first \(R237 Q3\)$' "$(printf '%s\n' "$got" | tail -n 1)"
install -m 755 -- "$E/stop3/sdp_stand_in.py" "$QH/usr/bin/traceprinter"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin QNX_HOST="$QH" bash --norc "$E/t07b-run.sh" t07bn < /dev/null 2>&1)
expect run_no_record '^t07b-run: STOPPED: no build record ~/t07b-scratch/stop3/records/build-t07b.txt \(run build-t07b.sh first\)$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/block-t07b.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
expect block_refused_both '^== block-t07b summary: t07b-run 1:t07bn exit=1 2:t07bt exit=1$' "$(printf '%s\n' "$got" | grep '^== block-t07b summary')"
expect block_rc '^1$' "$rc"
expect empty_home_still_empty '^0$' "$(find "$T/home-empty" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t07b-scratch/stop3 failed"
echo "   the owner's ~/t07b-scratch/stop3 now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"
u=$(sed -n 's/^# uses: docs\/evidence\/T-07b\/t07b-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$E/block-t07b.sh")
expect uses_hash "^$(sha256sum "$E/t07b-run.sh" | cut -d' ' -f1)\$" "$u"
expect uses_lines '^1$' "$(grep -c '^# uses:' "$E/block-t07b.sh")"
expect block_timeout '^3600$' "$(sed -n 's/^# timeout: \([0-9]*\)$/\1/p' "$E/block-t07b.sh")"
env -i HOME="$REAL_HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$E/block-t07b.sh" < /dev/null > "$T/check-only.txt" 2>&1
echo "   run-block.sh --check-only: rc=$?"
scrub < "$T/check-only.txt" | sed 's/^/     /'
expect check_only_refusals '^1$' "$(grep -c '^REFUSED' "$T/check-only.txt")"
expect check_only_reason 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only.txt")"

echo "== part 5 (data): the record's line keys against block B's trial record ($BLOCK_B_REC)"
python3 -I -B -c 'import difflib, re, sys
def keys(p):
    out = []
    for l in open(p, encoding="utf-8").read().rstrip("\n").split("\n"):
        pre = ""
        if l.startswith("ref: "):
            pre, l = "ref: ", l[5:]
        m = re.match(r"(file \S+|cmd [^:]+:|rc [^=]+|tool|a2_sdp [^ =]+|a2_manifest [^ =]+|[^ =]+)", l)
        out.append(pre + (m.group(1) if m else l))
    return out
a, b = keys(sys.argv[1]), keys(sys.argv[2])
print("   block B trial record %d keys, this record %d keys; differing keys (- block B, + stop 3b):" % (len(a), len(b)))
for d in difflib.unified_diff(a, b, lineterm="", n=0):
    if not d.startswith(("---", "+++", "@@")):
        print("      " + d)' "$BLOCK_B_REC" "$REC" < /dev/null

echo "== summary"
echo "   expectations not met:${failed:- none}"
echo "try-t07b: $n_ok of $n_all tries gave the line they should"

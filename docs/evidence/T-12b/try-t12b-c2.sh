#!/bin/bash --norc
# try-t12b-c2.sh: throwaway, not product code (T-12b, NEXT 127 item 2; R403 item 2: "Its try's guest stand-in writes
# every file the runner writes for each row kind (the hog record included), and the try judges every row through the
# readout, not only the run's lines"). The builder's try of block C2's build and block scripts and of its image's
# autorun in the sandbox, never a record of a build or a boot (the owner's are). It is block C's
# docs/evidence/T-12b/try-t12b-c.sh with block C2's names, its parts 1 to 4 as block C's, and part 5 as below. Usage
# (repository root):
#   bash --norc docs/evidence/T-12b/try-t12b-c2.sh > docs/evidence/T-12b/step14f/try-t12b-c2.txt 2>&1
# Part 1, the record: build-t12b-c2.sh itself runs, whole and unchanged, with HOME=<trial-home> (build/t12b/
#   try-t12b-c2/home), in a clone of this repository at <trial-home>/repo at HEAD with the working tree's block C2
#   build inputs committed in that clone only (build-t12b-c2.sh, t12b_c2_autorun.sh, target/tests/mutants-t12b/ and
#   target/tests/fixtures-t12b/), with block C's stand-ins for the SDP programs it calls: T-11's
#   docs/evidence/T-11/step4/sdp_stand_in.py as qcc, ntox86_64-gcc, dumpifs and mkqnximage, and
#   docs/evidence/T-12b/step14/sdp_stand_in_c.py as make, both unchanged. Every line of the record is what the build
#   script's own `rec` calls print; only values from the SDP's programs are stand-ins. Nothing is compiled for QNX and
#   no policy is compiled here (no licence in the sandbox): whether the image builds, the policy compiles and the two
#   mutants compile with qcc is UNVERIFIED until the owner's build.
# Part 2, t12b-c2-run.sh's checks on that record, and on T-11b's trial record (refused), as block C's part 2.
# Part 3, build-t12b-c2.sh's mkqnximage_cmd and policy lines byte for byte build-t11b.sh's, as block C's part 3.
# Part 4, scripts up to their first refusal, and the block, as block C's part 4 with block C2's names (planted clones:
#   the policy's last line removed; a seventh file in fixtures-t12b/; standstill.c removed from mutants-t12b/; a copy of
#   standstill.c committed in target/tests/; build-t12b-c2.sh without its clone-mut commit; t12b-c2-run.sh's usage and
#   its refusal with no build record; the block under env -i; the owner's ~/t12b-scratch unchanged; the block's `uses`
#   line and timeout; tools/loop/run-block.sh --check-only on the block, wanted: refused only for not being in
#   _lead/APPROVED.txt).
# Part 5, the autorun: a copy of docs/evidence/T-12b/t12b_c2_autorun.sh whose line D=/data/crashlab names a scratch
#   folder instead (replaced as data), holding the staged files of part 1's image (bin/, fixtures/, fixtures-t12b/,
#   profile) with docs/evidence/T-12b/step14f/guest_stand_in_c2.py as bin/runner, run by dash with the same stand-in as
#   pidin, slay, shutdown and uname first on PATH. The stand-in's runner writes every file the runner writes for its
#   row (its section on stdout, simd.L.trace and, for the F7 row, hog.L.txt), copied from made-up rows that
#   docs/evidence/T-12b/c2_try_rows.py writes first (`prep`: the host's section printer through
#   tests/host/test_t12_readers.py, as r404_cal.py makes the host rows, and step 13's F7 hog record). Run 1 (every
#   runner exits 0): the run's lines, then `c2_try_rows.py judge` on its output: each row cut as the readout cuts it,
#   the row gate, the rules, the timing gate and the witness, and the witness test's excerpt reader over the output;
#   wanted TRY_ROWS=PASS. Run 2: a planted copy without the autorun's hog lines (block C's form, Q-14c-2): the judge
#   must refuse f7-person for its missing hog section (TRY_ROWS=FAIL). Run 3: qs-f1f2's runner exits 1 (DONE rc=1).
#   What the guest's own programs print is UNVERIFIED until the block; the made-up rows' verdicts are information.
#   c2_try_rows.py runs under env -i with PATH, HOME, TMPDIR (a folder of this try's scratch) and LANG only.
# Every child gets </dev/null; scratch only under build/t12b/try-t12b-c2 (a fixed path, removed first); the record is
# copied to docs/evidence/T-12b/step14f/try-build-t12b-c2.txt (refused if it exists). Printed paths: <trial-home> for
# the trial's HOME, <repo> for the repository root, <guest> for part 5's folder, ~ for the real home folder (each
# replaced as data).
set -u
[ -f docs/tasks/T-12b.md ] && [ -d .git ] || { echo "try-t12b-c2: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t12b-c2: usage: try-t12b-c2.sh (no arguments)"; exit 1; }
E=docs/evidence/T-12b
T=build/t12b/try-t12b-c2
H=$PWD/$T/home
AD=$PWD/$T/guest
REAL_HOME=$HOME
OUT=$E/step14f/try-build-t12b-c2.txt
T11B_REC=docs/evidence/T-11b/step5/try-build-t11b.txt
SDP_STAND_IN=docs/evidence/T-11/step4/sdp_stand_in.py
SDP_C=$E/step14/sdp_stand_in_c.py
GUEST_STAND_IN=$E/step14f/guest_stand_in_c2.py
ROWS_HELPER=$E/c2_try_rows.py
POLICY=target/secpol/lab-policy.txt
T11_LINE='allow_attach default { /dev/sim/scan };'
FT12B="lb-d0 lb-d30 lb-d60 lb-d100 qs-2d f7-person"
LABF="f0 f1 f2 f3 f5"
MUTS="quit_after_speed standstill"
scrub() { python3 -I -c 'import os, sys
t = sys.stdin.read()
for old, new in ((sys.argv[4], "<guest>"), (sys.argv[1], "<trial-home>"), (sys.argv[2], "<repo>"), (sys.argv[3], "~")):
    if old.startswith("/") and len(old) > 1:
        t = t.replace(old.rstrip("/"), new)
sys.stdout.write(t)' "$H" "$PWD" "$REAL_HOME" "$AD"; }
n_ok=0
n_all=0
failed=""
expect() {   # expect NAME WANT_REGEX GOT: one line, match=yes|no
  n_all=$((n_all + 1))
  if printf '%s\n' "$3" | grep -q -E -- "$2"; then m=yes; n_ok=$((n_ok + 1)); else m=no; failed="$failed $1"; fi
  printf '   %s: want /%s/ got [%s] match=%s\n' "$1" "$2" "$3" "$m" | scrub
}
stop() { echo "try-t12b-c2: STOPPED: $*" | scrub; exit 1; }
same() { cmp -s -- "$1" "$2" && echo same || echo differs; }

echo "try-t12b-c2: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t12b-c2.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/build-t12b-c2.sh" "$E/t12b_c2_autorun.sh")
for b in $MUTS; do TRIAL_FILES+=("target/tests/mutants-t12b/$b.c"); done
for s in $FT12B; do TRIAL_FILES+=("target/tests/fixtures-t12b/$s.scn"); done
for f in "${TRIAL_FILES[@]}" "$POLICY" "$E/t12b-c2-run.sh" "$E/block-t12b-c2.sh" "$SDP_STAND_IN" "$SDP_C" "$GUEST_STAND_IN" \
         "$ROWS_HELPER" "$T11B_REC" docs/evidence/T-11b/build-t11b.sh docs/evidence/T-11b/t11b-run.sh; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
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
mkdir -p -- build/t12b "$E/step14f"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the record, from build-t12b-c2.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" || stop "git add failed"
gitx -C "$H/repo" -c user.name=t12b-try -c user.email=t12b-try@invalid commit -q \
  -m "try-t12b-c2: the working tree's step 14 build inputs (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${#TRIAL_FILES[@]} step 14 files), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin/t11" "$H/sdp/host/common/bin" "$QT/x86_64" "$H/sdp/config"
for p in usr/bin/t11/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$SDP_STAND_IN" "$QH/$p"
done
install -m 755 -- "$SDP_C" "$QH/usr/bin/make"
sdp_env=(env -i "HOME=$H" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT"
         "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config")
( cd "$H/repo" && "${sdp_env[@]}" timeout 600 bash --norc docs/evidence/T-12b/build-t12b-c2.sh HEAD ) < /dev/null \
  > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-t12b-c2.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
S=$H/t12b-scratch/block-c2
REC=$S/records/build-t12b-c2.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_t12b_c2=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its trial_block, policy, manifest_stage, clone_mut, mutants, t12bc2 and trial lines:"
grep -n -E '^(trial_block|policy_|manifest_stage_|mkqnximage_args|clone_mut|mutants_built|t12bc2_(staged_autorun_sha256|vs_clone_image|vmdk)|trial)' "$REC" \
  | sed 's/^/      /' | scrub
expect trial_block_line '^1$' "$(grep -c -x 'trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)' "$REC")"
expect trial_same '^1 1$' "$(grep -c -x 'trial=SAME' "$REC") $(grep -c '^trial=' "$REC")"
pb=$(sha256sum "$POLICY" | cut -d' ' -f1)
expect policy_line '^1$' "$(grep -c -x "policy_committed_sha256=$pb ($POLICY, the blob at the commit) policy_manifest_sha256=$pb policy_staged_sha256=$pb policy_equal=yes" "$REC")"
expect policy_last_line '^1$' "$(grep -c -x "policy_lines=$(wc -l < "$POLICY") policy_last_line=$T11_LINE" "$REC")"
expect policy_compiled '^1$' "$(grep -c -x 'policy_compiled=yes (make-image-ref rc 0 with --secpol=secure --policy=stage/policy.txt)' "$REC")"
expect manifest_stage_bin '^5$' "$(grep -c -E '^manifest_stage_bin_(simd|runner|reference|logblock|hog)=[0-9a-f]{64}$' "$REC")"
expect manifest_stage_fixtures '^5$' "$(grep -c -E '^manifest_stage_fixtures/f[01235]\.scn=[0-9a-f]{64}$' "$REC")"
expect staged_autorun_line '^1 1$' "$(grep -c -x "t12bc2_staged_autorun_sha256=$(sha256sum "$E/t12b_c2_autorun.sh" | cut -d' ' -f1)" "$REC") $(grep -c '^t12bc2_staged_autorun_sha256=' "$REC")"
base=$(gitx -C "$H/repo" rev-parse HEAD)
expect clone_mut_line '^1$' "$(grep -c -E "^clone_mut_base=$base clone_mut_head=[0-9a-f]{40} clone_mut_commit_adds=A target/tests/quit_after_speed.c A target/tests/standstill.c \(this scratch clone only\)$" "$REC")"
CM=$S/clone-mut
expect clone_mut_parent '^yes$' "$([ "$(gitx -C "$CM" rev-parse HEAD^)" = "$base" ] && echo yes || echo no)"
expect clone_mut_author '^t12b-block-c$' "$(gitx -C "$CM" log -1 --format=%an)"
for b in $MUTS; do
  h1=$(gitx -C "$H/repo" rev-parse "HEAD:target/tests/mutants-t12b/$b.c")
  expect "clone_mut_stamp_$b" '^1$' "$(grep -c -x "clone_mut_stamp_$b=src_blob $h1 target/tests/$b.c ok (the blob of target/tests/mutants-t12b/$b.c at $base)" "$REC")"
done
expect mutants_built '^1$' "$(grep -c -x 'mutants_built=yes (clone-mut, make-target-mut rc 0; its other programs are not used)' "$REC")"
expect stamp_untracked '^1$' "$(grep -c -x 'git_untracked_target_files=0' "$CM/build/target/build-stamp.txt")"
I=$S/image-t12bc2/stage
expect staged_autorun '^same$' "$(same "$I/autorun.sh" "$E/t12b_c2_autorun.sh")"
expect staged_policy '^same$' "$(same "$I/policy.txt" "$POLICY")"
for s in $LABF; do expect "staged_fixtures_$s" '^same$' "$(same "$I/fixtures/$s.scn" "target/tests/fixtures/$s.scn")"; done
for s in $FT12B; do expect "staged_fixtures-t12b_$s" '^same$' "$(same "$I/fixtures-t12b/$s.scn" "target/tests/fixtures-t12b/$s.scn")"; done
for b in $MUTS; do
  expect "staged_mutant_$b" '^same$' "$(same "$I/bin/$b" "$CM/build/target/x86_64/$b")"
  expect "mutant_from_its_copy_$b" '^1$' "$(grep -c -x -F "program $b from target/tests/$b.c, stand-in (T-12b step 14 try, not the SDP's)" "$I/bin/$b")"
  expect "lab_image_without_$b" '^absent 0$' "$([ -e "$S/clone-ref/build/image/stage/bin/$b" ] && echo present || echo absent) $(grep -c -w -e "$b" "$S/clone-ref/build/deploy-manifest.txt")"
done
expect other_bins_unchanged '^same$' "$(for f in "$S"/clone-ref/build/image/stage/bin/*; do cmp -s -- "$f" "$I/bin/${f##*/}" || echo "differs ${f##*/}"; done | grep -q . && echo differs || echo same)"
expect data_files_tail '^same$' "$(diff -q <(tail -n 9 "$S/image-t12bc2/local/snippets/data_files.custom") <(
  echo '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures-t12b'
  for s in $FT12B; do echo "[uid=0 gid=0 perms=444] crashlab/fixtures-t12b/$s.scn = stage/fixtures-t12b/$s.scn"; done
  for b in $MUTS; do echo "[uid=0 gid=0 perms=755] crashlab/bin/$b = stage/bin/$b"; done) > /dev/null && echo same || echo differs)"
expect vs_clone_line '^1$' "$(grep -c '^t12bc2_vs_clone_image=autorun.sh bin/quit_after_speed bin/standstill fixtures-t12b fixtures-t12b/f7-person.scn fixtures-t12b/lb-d0.scn fixtures-t12b/lb-d100.scn fixtures-t12b/lb-d30.scn fixtures-t12b/lb-d60.scn fixtures-t12b/qs-2d.scn + local/snippets/data_files.custom ' "$REC")"
expect record_no_matrix '^0$' "$(grep -c -E '^(m-|file m-|cmd make-matrix)' "$REC")"
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" -e "$H" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: t12b-c2-run.sh's checks on the record (lines found by their text)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def one(pred, what):
    ix = [i for i, l in enumerate(lines) if pred(l)]
    if len(ix) != 1:
        sys.exit("t12b-c2-run.sh has %d lines %s, not one" % (len(ix), what))
    return ix[0]
h0 = one(lambda l: l == "set -uo pipefail", "set -uo pipefail")
h1 = one(lambda l: l.startswith("recline() {"), "starting recline() {") + 2
a0 = one(lambda l: l == "N=$1", "N=$1")
a1 = one(lambda l: l.startswith("[ -f docs/evidence/T-12b/t12b-c2-run.sh ]"), "starting the root check") - 1
c0 = one(lambda l: l.startswith("[ -s \"$B\" ]"), "starting [ -s \"$B\" ]")
c1 = one(lambda l: l.startswith("lock_sha=$(sed"), "starting lock_sha=$(sed") - 1
d1 = c1 + 1 + lines[c1 + 1:].index("done")
if lines[h1] != "}" or not lines[a1].startswith("TMO=3600") or "staged autorun as $AUTORUN at HEAD" not in lines[c1]:
    sys.exit("the cut lines do not end where they should")
if "build record names" not in lines[d1 - 1]:
    sys.exit("line %d does not end the image files loop" % (d1 + 1))
print("   settings %d-%d, per-image settings %d-%d, record checks %d-%d, lock, disk, memory and image checks %d-%d"
      % (h0 + 1, h1 + 1, a0 + 1, a1 + 1, c0 + 1, c1 + 1, c1 + 2, d1 + 1))
pre = lines[h0:h1 + 1] + ["set -- t12bc2"] + lines[a0:a1 + 1]
for name, body in (("run-all.sh", pre + lines[c0:d1 + 1] + ["say \"checks passed (all)\""]),
                   ("run-rec-planted.sh", pre + ["B=$PLANT"] + lines[c0:c1 + 1] + ["say \"checks passed (record)\""]),
                   ("run-all-planted.sh", pre + ["B=$PLANT"] + lines[c0:d1 + 1] + ["say \"checks passed (all)\""])):
    open(sys.argv[2] + "/" + name, "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/t12b-c2-run.sh" "$T" < /dev/null || stop "t12b-c2-run.sh's lines are not the expected ones"
RUNABS=$PWD/$T
echo "   run-all.sh: the settings, 'set -- t12bc2', the per-image settings, the checks and a last say; sha256 $(sha256sum "$T/run-all.sh" | cut -d' ' -f1)"
got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$RUNABS/run-all.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
echo "      rc=$rc"
expect run_all '^t12b-c2-run: checks passed \(all\)$' "$(printf '%s\n' "$got" | tail -n 1)"
echo "   run-rec-planted.sh: the settings, 'set -- t12bc2', the per-image settings, 'B=\$PLANT', the record checks and a last say"
echo "   run-all-planted.sh: the same with all the checks"
plant() {   # plant NAME WANT_REGEX PYTHON_EXPR_ON_LINES [SCRIPT]: a copy of the record changed by the expression, then
  # the checks (run-rec-planted.sh, or SCRIPT)
  python3 -I -B -c 'import sys
ls = open(sys.argv[1], encoding="utf-8").read().rstrip("\n").split("\n")
new = eval(sys.argv[3])   # the expressions are this script'"'"'s own literals, never read from a file
if sys.argv[4] != "unchanged_copy" and new == ls:
    sys.exit("the plant changed nothing")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(new) + "\n")' "$REC" "$T/plant-$1.txt" "$3" "$1" < /dev/null \
    || stop "plant $1 failed"
  got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$RUNABS/plant-$1.txt" bash --norc \
        "$RUNABS/${4:-run-rec-planted.sh}" < /dev/null 2>&1)
  expect "planted_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
W_AUTO='STOPPED: the build record does not show t12bc2.s staged autorun as docs/evidence/T-12b/t12b_c2_autorun.sh at HEAD in one line$'
plant unchanged_copy '^t12b-c2-run: checks passed \(record\)$' 'ls'
plant build_t11b_last 'STOPPED: the build record does not end with build_t12b_c2=OK$' 'ls[:-1] + ["build_t11b=OK"]'
plant build_ok_not_last 'STOPPED: build_t12b_c2=OK is not the build record.s last line$' 'ls + ["finished again"]'
plant trial_differs 'STOPPED: the build record.s unchanged-image trial did not give trial=SAME' '[("trial=DIFFERS" if l == "trial=SAME" else l) for l in ls]'
plant trial_two 'STOPPED: the build record has more than one trial= line$' '[x for l in ls for x in ([l, "trial=DIFFERS"] if l == "trial=SAME" else [l])]'
plant commit_other 'STOPPED: the build record is not of HEAD.s commit$' '[("commit=" + "0" * 40 if l.startswith("commit=") else l) for l in ls]'
plant commit_two 'STOPPED: the build record is not of HEAD.s commit$' '[x for l in ls for x in ([l, l] if l.startswith("commit=") else [l])]'
plant autorun_other "$W_AUTO" '[("t12bc2_staged_autorun_sha256=" + "0" * 64 if l.startswith("t12bc2_staged_autorun_sha256=") else l) for l in ls]'
plant autorun_two "$W_AUTO" '[x for l in ls for x in ([l, "t12bc2_staged_autorun_sha256=" + "0" * 64] if l.startswith("t12bc2_staged_autorun_sha256=") else [l])]'
plant autorun_missing "$W_AUTO" '[l for l in ls if not l.startswith("t12bc2_staged_autorun_sha256=")]'
plant ifs_other 'STOPPED: ~/t12b-scratch/block-c2/image-t12bc2/output/ifs.bin is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file t12bc2_ifs ") else l) for l in ls]' run-all-planted.sh
plant vmdk_missing 'STOPPED: the build record has no single file line for t12bc2_vmdk$' '[l for l in ls if not l.startswith("file t12bc2_vmdk ")]' run-all-planted.sh
plant disk_other 'STOPPED: ~/t12b-scratch/block-c2/image-t12bc2/output/disk-qemu is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file t12bc2_disk ") else l) for l in ls]' run-all-planted.sh
cp -- "$T11B_REC" "$T/plant-t11b_record.txt"
got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$RUNABS/plant-t11b_record.txt" bash --norc \
      "$RUNABS/run-rec-planted.sh" < /dev/null 2>&1)
expect planted_t11b_record 'STOPPED: the build record does not end with build_t12b_c2=OK$' "$(printf '%s\n' "$got" | tail -n 1)"

echo "== part 3: build-t12b-c2.sh's lines that T-11's try ran on planted inputs, against build-t11b.sh's"
python3 -I -B -c 'import hashlib, sys
def lines(p):
    return open(p, encoding="utf-8").read().split("\n")
def one(ls, pred, what):
    ix = [i for i, l in enumerate(ls) if pred(l)]
    if len(ix) != 1:
        sys.exit("not one %s line" % what)
    return ix[0]
def seg(ls):
    a = one(ls, lambda l: l.startswith("pre=" + chr(39) + "mkqnximage_cmd="), "pre")
    b = one(ls, lambda l: l.startswith("rec \"policy_compiled=yes"), "policy_compiled")
    return a, b, "\n".join(ls[a:b + 1]) + "\n"
def trial(ls):
    a = one(ls, lambda l: l.startswith("# ---- 3. the unchanged-image trial"), "trial")
    return a, "\n".join(ls[a:a + 177]) + "\n", ls[a + 176]
old, new = lines(sys.argv[1]), lines(sys.argv[2])
oa, ob, ot = seg(old)
na, nb, nt = seg(new)
print("   build-t11b.sh lines %d-%d and build-t12b-c2.sh lines %d-%d (mkqnximage_cmd .. policy_compiled): %s; sha256 %s"
      % (oa + 1, ob + 1, na + 1, nb + 1, "same" if ot == nt else "differ", hashlib.sha256(nt.encode()).hexdigest()))
print("polcheck_lines=" + ("same" if ot == nt else "differ"))
ta, tt, tend = trial(new)
print("   build-t12b-c2.sh lines %d-%d (the trial block): sha256 %s, last line %r" % (ta + 1, ta + 177,
      hashlib.sha256(tt.encode()).hexdigest(), tend))
print("trial_block_sha256=" + hashlib.sha256(tt.encode()).hexdigest())
print("trial_block_end=" + tend)
' docs/evidence/T-11b/build-t11b.sh "$E/build-t12b-c2.sh" < /dev/null > "$T/part3.txt" 2>&1 || stop "part 3's lines were not found"
grep '^   ' "$T/part3.txt"
expect polcheck_lines_same '^same$' "$(sed -n 's/^polcheck_lines=//p' "$T/part3.txt")"
expect trial_block_bytes '^f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451$' "$(sed -n 's/^trial_block_sha256=//p' "$T/part3.txt")"
expect trial_block_end '^}$' "$(sed -n 's/^trial_block_end=//p' "$T/part3.txt")"
expect t11b_try_part3 '^4 none$' "$(sed -n '/^== part 3/,/^== part 4/p' docs/evidence/T-11b/step5/try-t11b.txt | grep -c 'match=yes') $(sed -n 's/^   expectations not met: //p' docs/evidence/T-11b/step5/try-t11b.txt)"

echo "== part 4: scripts up to their first refusal, and the block"
mkdir -p -- "$T/home-empty"
EH=$PWD/$T/home-empty
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t12b-c2.sh" < /dev/null 2>&1)
expect build_no_argument '^build-t12b-c2: STOPPED: usage: bash docs/evidence/T-12b/build-t12b-c2.sh <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t12b-c2.sh" HEAD < /dev/null 2>&1)
expect build_head_dirty '^build-t12b-c2: STOPPED: the repository has changes: commit or remove them first$' "$(printf '%s\n' "$got" | tail -n 1)"
variant() {   # variant NAME WANT_REGEX PYTHON_CODE: a clone of <trial-home>/repo with one committed change (the code runs
  # in the clone's root), then build-t12b-c2.sh HEAD there with the stand-ins and an empty HOME of its own
  local v=$PWD/$T/variant-$1
  gitx -c advice.detachedHead=false clone -q --no-hardlinks "$H/repo" "$v/repo" || stop "variant $1: clone failed"
  ( cd "$v/repo" && python3 -I -B -c "$3" < /dev/null ) || stop "variant $1: the change failed"
  gitx -C "$v/repo" add -A || stop "variant $1: git add failed"
  gitx -C "$v/repo" -c user.name=t12b-try -c user.email=t12b-try@invalid commit -q -m "try-t12b-c2 variant $1" \
    || stop "variant $1: commit failed"
  mkdir -p -- "$v/home"
  got=$(cd "$v/repo" && env -i "HOME=$v/home" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT" \
        "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config" \
        timeout 300 bash --norc docs/evidence/T-12b/build-t12b-c2.sh HEAD < /dev/null 2>&1)
  expect "variant_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
variant policy_no_t11_line "^build-t12b-c2: STOPPED: target/secpol/lab-policy.txt's last line is not T-11's part's statement$" 'p = "target/secpol/lab-policy.txt"
t = open(p).read().split("\n")
assert t[-1] == "" and t[-2] == "allow_attach default { /dev/sim/scan };"
open(p, "w").write("\n".join(t[:-2]) + "\n")'
expect variant_policy_no_t11_line_home_empty '^0$' "$(find "$PWD/$T/variant-policy_no_t11_line/home" -mindepth 1 | wc -l)"
variant fixtures_t12b_seven '^build-t12b-c2: STOPPED: target/tests/fixtures-t12b is not six files$' 'open("target/tests/fixtures-t12b/x.scn", "w").write("name=x\n")'
variant no_standstill '^build-t12b-c2: STOPPED: target/tests/mutants-t12b/standstill.c is not tracked at HEAD \(or is empty\)$' 'import os
os.remove("target/tests/mutants-t12b/standstill.c")'
variant standstill_in_group '^build-t12b-c2: STOPPED: target/tests/standstill.c exists: the lab.s build would compile it \(R401 item 1\)$' 'import shutil
shutil.copy("target/tests/mutants-t12b/standstill.c", "target/tests/standstill.c")'
variant no_mut_commit '^build-t12b-c2: STOPPED: make-target-mut failed \(rc 1; see ~/t12b-scratch/block-c2/records/build-t12b-c2-logs/make-target-mut.txt\)$' 'p = "docs/evidence/T-12b/build-t12b-c2.sh"
t = open(p).read().split("\n")
a = [i for i, l in enumerate(t) if l.startswith("run_in \"$CM\" add-mut ")]
b = [i for i, l in enumerate(t) if l.startswith("rec \"clone_mut_base=")]
assert len(a) == 1 and len(b) == 1 and a[0] < b[0]
open(p, "w").write("\n".join(t[:a[0]] + t[b[0] + 1:]))'
NH=$PWD/$T/variant-no_mut_commit/home   # the variant's HOME (block C's try spelled the whole path: A5 item 4)
NL=$NH/t12b-scratch/block-c2/records/build-t12b-c2-logs/make-target-mut.txt
expect variant_no_mut_commit_refusal '^refusing: 2 file\(s\) under target/ differ from HEAD.s blobs' "$(head -n 1 "$NL" 2>&1)"
expect variant_no_mut_commit_files '^target/tests/quit_after_speed.c EXTRA target/tests/standstill.c EXTRA $' "$(sed -n 's/^  //p' "$NL" | tr '\n' ' ')"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t12b-c2-run.sh" t11b < /dev/null 2>&1)
expect run_wrong_image '^t12b-c2-run: STOPPED: usage: bash docs/evidence/T-12b/t12b-c2-run.sh t12bc2$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t12b-c2-run.sh" t12bc2 < /dev/null 2>&1)
expect run_no_record '^t12b-c2-run: STOPPED: no build record ~/t12b-scratch/block-c2/records/build-t12b-c2.txt \(run build-t12b-c2.sh first\)$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/block-t12b-c2.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
expect block_refused '^== block-t12b-c2 summary: t12b-c2-run 1:t12bc2 exit=1$' "$(printf '%s\n' "$got" | grep '^== block-t12b-c2 summary')"
expect block_rc '^1$' "$rc"
expect empty_home_still_empty '^0$' "$(find "$T/home-empty" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t12b-scratch failed"
echo "   the owner's ~/t12b-scratch now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"
bf=$E/block-t12b-c2.sh
u=$(sed -n 's/^# uses: docs\/evidence\/T-12b\/t12b-c2-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$bf")
expect block_uses_hash "^$(sha256sum "$E/t12b-c2-run.sh" | cut -d' ' -f1)\$" "$u"
expect block_uses_lines '^1$' "$(grep -c '^# uses:' "$bf")"
expect block_timeout '^4000$' "$(sed -n 's/^# timeout: \([0-9]*\)$/\1/p' "$bf")"
env -i HOME="$REAL_HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$bf" < /dev/null > "$T/check-only.txt" 2>&1
echo "   run-block.sh --check-only $bf: rc=$?"
scrub < "$T/check-only.txt" | sed 's/^/     /'
expect block_check_only_refusals '^1$' "$(grep -c '^REFUSED' "$T/check-only.txt")"
expect block_check_only_reason 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only.txt")"

echo "== part 5: the autorun under dash, with stand-ins for the guest's programs"
GP=$PWD/$T/guest-path
mkdir -p -- "$AD/bin" "$AD/out" "$GP"
for f in "$I"/bin/*; do cp -- "$f" "$AD/bin/${f##*/}"; done
install -m 755 -- "$GUEST_STAND_IN" "$AD/bin/runner"
for n in pidin slay shutdown uname; do install -m 755 -- "$GUEST_STAND_IN" "$GP/$n"; done
cp -a -- "$I/fixtures" "$I/fixtures-t12b" "$I/profile" "$AD/"
mkdir -p -- "$T/helper-tmp"
helper() { env -i PATH=/usr/bin:/bin HOME="$REAL_HOME" TMPDIR="$PWD/$T/helper-tmp" LANG=C.UTF-8 python3 -I -B "$ROWS_HELPER" "$@"; }
helper prep "$AD" < /dev/null > "$T/rows-prep.txt" 2>&1 || stop "the rows' made-up files failed"
sed 's/^/   /' "$T/rows-prep.txt" | scrub
python3 -I -B -c 'import sys
t = open(sys.argv[1], encoding="utf-8").read()
if t.count("\nD=/data/crashlab\n") != 1:
    sys.exit("not one line D=/data/crashlab")
open(sys.argv[2], "w", encoding="utf-8").write(t.replace("\nD=/data/crashlab\n", "\nD=" + sys.argv[3] + "\n"))
' "$I/autorun.sh" "$T/autorun-copy.sh" "$AD" < /dev/null || stop "the autorun copy failed"
echo "   autorun-copy.sh: the staged autorun (sha256 $(sha256sum "$I/autorun.sh" | cut -d' ' -f1)) with its line D=/data/crashlab as D=<guest>; sha256 of the copy not kept (it holds a path)"
expect autorun_copy_diff '^1$' "$(diff "$I/autorun.sh" "$T/autorun-copy.sh" | grep -c '^>')"
python3 -I -B -c 'import sys
t = open(sys.argv[1], encoding="utf-8").read()
a = t.index("    if [ \"$X\" = hog ]; then\n")
b = t.index("    fi\n", a) + len("    fi\n")
open(sys.argv[2], "w", encoding="utf-8").write(t[:a] + t[b:])
' "$T/autorun-copy.sh" "$T/autorun-nohog.sh" < /dev/null || stop "the planted copy failed"
echo "   autorun-nohog.sh: autorun-copy.sh without its hog lines (block C's autorun printed no hog section: Q-14c-2)"
expect autorun_nohog_diff '^5$' "$(diff "$T/autorun-copy.sh" "$T/autorun-nohog.sh" | grep -c '^<')"
ROWS="f7-person:reference:fixtures-t12b/f7-person.scn:hog qs-f0f2:quit_after_speed:fixtures/f0.scn:F2 qs-f1f2:quit_after_speed:fixtures/f1.scn:F2"
autorun_run() {   # autorun_run N COPY [VAR=VALUE...]: one run of COPY under dash; its output in $T/autorun-run<N>.txt
  local n=$1 copy=$2
  shift 2
  rm -f -- "${AD:?}"/out/*
  env -i HOME="$EH" PATH="$GP:/usr/bin:/bin" STAND_IN_D="$AD" "$@" timeout 120 dash "$copy" < /dev/null \
    > "$T/autorun-run$n.txt" 2>&1
  echo "$?"
}
check_run() {   # check_run N: the facts of run N's output that the expectations below compare
  python3 -I -B -c 'import os, re, sys
path, ad, rows = sys.argv[1], sys.argv[2], sys.argv[3].split()
text = open(path, encoding="utf-8", errors="replace").read()
L = text.split("\n")
out = []
def say(k, v):
    out.append("%s=%s" % (k, v))
def dumps():
    d = {}
    for m in re.finditer(r"(?ms)^=== CRASHLAB DUMP BEGIN (\S+) (\d+)\n(.*?)^=== CRASHLAB DUMP END (\S+)\n", text):
        data = bytes.fromhex("".join(m.group(3).split()))
        d[m.group(1)] = (int(m.group(2)), data, m.group(4))
    return d
say("done_lines", " ".join(l for l in L if l.startswith("=== CRASHLAB DONE")))
say("row_order", " ".join(l.split()[-1] for l in L if l.startswith("=== CRASHLAB BEGIN t12bc2_row ")))
ends = [l for l in L if l.startswith("=== CRASHLAB END t12bc2_row ")]
say("row_ends", " ".join("%s:%s" % (e.split()[4], e.split()[5]) for e in ends))
say("simd_sections", "%d %d" % (sum(1 for l in L if l.startswith("=== CRASHLAB BEGIN simd.")),
                                sum(1 for l in L if l.startswith("=== CRASHLAB END simd."))))
say("hog_sections", " ".join(l.split()[3] for l in L if l.startswith("=== CRASHLAB BEGIN hog.")) or "none")
order = [l.split()[3] for l in L if re.match(r"=== CRASHLAB BEGIN (t12bc2_row|runner\.|simd\.|hog\.)", l)]
say("section_order", " ".join(order))
d = dumps()
fx = sorted(k for k in d if k.startswith(("fixtures-t12b/", "fixtures/")))
say("fixture_dumps", " ".join(fx))
ok = all(d[k][2] == k and len(d[k][1]) == d[k][0] and d[k][1] == open(ad + "/" + k, "rb").read() for k in fx)
say("fixture_dumps_bytes", "same" if ok and fx else "differs")
bins = sorted("bin/" + n for n in os.listdir(ad + "/bin"))
ok = all(d[k][2] == k and len(d[k][1]) == d[k][0] and d[k][1] == open(ad + "/" + k, "rb").read() for k in bins if k in d)
say("bin_dumps", "same" if sorted(k for k in d if k.startswith("bin/")) == bins and ok else "differs")
say("env_lines", "%d %d" % (L.count("secpolgenerate: absent"), sum(L.count(r) for r in rows)))
say("last_line", L[-2] if L[-1] == "" else L[-1])
print("\n".join(out))
' "$T/autorun-run$1.txt" "$AD" "$ROWS" < /dev/null
}
judge_run() {   # judge_run N: c2_try_rows.py's judgement of run N's output through the readout's row path
  helper judge "$AD" "$T/autorun-run$1.txt" < /dev/null > "$T/judge-run$1.txt" 2>&1
  echo "$?"
}
v() { printf '%s\n' "$1" | sed -n "s/^$2=//p"; }
ORDER="t12bc2_row runner.f7-person simd.f7-person hog.f7-person t12bc2_row runner.qs-f0f2 simd.qs-f0f2 t12bc2_row runner.qs-f1f2 simd.qs-f1f2"
r1=$(autorun_run 1 "$T/autorun-copy.sh")
echo "   run 1 (every runner exits 0): exit=$r1; $(wc -l < "$T/autorun-run1.txt") lines, sha256 of the output not kept (it holds paths)"
c1=$(check_run 1)
printf '%s\n' "$c1" | sed 's/^/      /' | scrub
expect run1_exit '^0$' "$r1"
expect run1_done '^=== CRASHLAB DONE rc=0$' "$(v "$c1" done_lines)"
expect run1_row_order '^f7-person qs-f0f2 qs-f1f2$' "$(v "$c1" row_order)"
expect run1_row_ends '^f7-person:rc=0 qs-f0f2:rc=0 qs-f1f2:rc=0$' "$(v "$c1" row_ends)"
expect run1_simd_sections '^3 3$' "$(v "$c1" simd_sections)"
expect run1_hog_sections '^hog\.f7-person$' "$(v "$c1" hog_sections)"
expect run1_section_order "^$ORDER\$" "$(v "$c1" section_order)"
expect run1_fixture_dumps '^fixtures-t12b/f7-person.scn fixtures-t12b/lb-d0.scn fixtures-t12b/lb-d100.scn fixtures-t12b/lb-d30.scn fixtures-t12b/lb-d60.scn fixtures-t12b/qs-2d.scn fixtures/f0.scn fixtures/f1.scn fixtures/f2.scn fixtures/f3.scn fixtures/f5.scn$' "$(v "$c1" fixture_dumps)"
expect run1_fixture_bytes '^same$' "$(v "$c1" fixture_dumps_bytes)"
expect run1_bin_dumps '^same$' "$(v "$c1" bin_dumps)"
expect run1_env_lines '^1 3$' "$(v "$c1" env_lines)"
expect run1_last_line "^STAND_IN_SHUTDOWN " "$(v "$c1" last_line)"
for f in "$AD"/fixtures-t12b/*; do
  n=${f#"$AD"/}
  expect "run1_committed_$n" '^same$' "$(same "$f" "target/tests/$n")"
done
j1=$(judge_run 1)
echo "   run 1 judged through the readout's row path (c2_try_rows.py judge; made-up rows): exit=$j1"
sed 's/^/      /' "$T/judge-run1.txt" | scrub
expect run1_judge_exit '^0$' "$j1"
expect run1_judge_rows '^ROW f7-person sections=runner,simd,hog gate=ok ' "$(grep '^ROW f7-person ' "$T/judge-run1.txt")"
expect run1_judge_qs0 '^ROW qs-f0f2 sections=runner,simd gate=ok .* K4=FAIL ' "$(grep '^ROW qs-f0f2 ' "$T/judge-run1.txt")"
expect run1_judge_qs1 '^ROW qs-f1f2 sections=runner,simd gate=ok .* K4=FAIL ' "$(grep '^ROW qs-f1f2 ' "$T/judge-run1.txt")"
expect run1_judge_excerpt '^EXCERPT live simd sections read: simd.f7-person,simd.qs-f0f2,simd.qs-f1f2; not read: none$' "$(grep '^EXCERPT ' "$T/judge-run1.txt")"
expect run1_try_rows '^TRY_ROWS=PASS ' "$(tail -n 1 "$T/judge-run1.txt")"
r2=$(autorun_run 2 "$T/autorun-nohog.sh")
echo "   run 2 (the planted copy without the hog lines, block C's form): exit=$r2; $(wc -l < "$T/autorun-run2.txt") lines"
c2=$(check_run 2)
printf '%s\n' "$c2" | sed 's/^/      /' | scrub
expect run2_hog_sections '^none$' "$(v "$c2" hog_sections)"
j2=$(judge_run 2)
echo "   run 2 judged: exit=$j2"
sed 's/^/      /' "$T/judge-run2.txt" | scrub
expect run2_judge_exit '^1$' "$j2"
expect run2_judge_f7 '^ROW f7-person sections=runner,simd refused by the row gate: .*hog' "$(grep '^ROW f7-person ' "$T/judge-run2.txt")"
expect run2_try_rows '^TRY_ROWS=FAIL \(f7-person refused\)$' "$(tail -n 1 "$T/judge-run2.txt")"
r3=$(autorun_run 3 "$T/autorun-copy.sh" STAND_IN_FAIL=qs-f1f2)
echo "   run 3 (qs-f1f2's runner exits 1): exit=$r3; $(wc -l < "$T/autorun-run3.txt") lines"
c3=$(check_run 3)
printf '%s\n' "$c3" | sed 's/^/      /' | scrub
expect run3_done '^=== CRASHLAB DONE rc=1$' "$(v "$c3" done_lines)"
expect run3_row_ends '^f7-person:rc=0 qs-f0f2:rc=0 qs-f1f2:rc=1$' "$(v "$c3" row_ends)"
expect run3_last_line "^STAND_IN_SHUTDOWN " "$(v "$c3" last_line)"

echo "== summary"
echo "   expectations not met:${failed:- none}"
echo "try-t12b-c2: $n_ok of $n_all tries gave the line they should"

#!/bin/bash --norc
# try-t11.sh: throwaway, not product code (T-11 step 4; docs/evidence/T-11/plan.md step 4: "the build and block scripts
# (tried in the sandbox where they can be; their QEMU steps UNVERIFIED)"). The builder's try of step 4's build and
# block scripts and of the 2D image's autorun in the sandbox, never a record of a build or a boot (the owner's are). It
# is T-07b's docs/evidence/T-07b/try-t07b.sh with T-11's scripts (both blocks, R370), and part 5 added. Usage
# (repository root):
#   bash --norc docs/evidence/T-11/try-t11.sh > docs/evidence/T-11/step4/try-t11.txt 2>&1
# Part 1, the record: build-t11.sh itself runs, whole and unchanged, with HOME=<trial-home> (build/t11/try-t11/home), in
#   a clone of this repository at <trial-home>/repo at HEAD with the working tree's step 4 build inputs committed in
#   that clone only (build-t11.sh, t11_autorun.sh, target/tests/fixtures-t11/, the policy with T-11's part and the three
#   new target/tests programs), with stand-ins for the SDP programs it calls (docs/evidence/T-11/step4/sdp_stand_in.py
#   as make, qcc, ntox86_64-gcc, dumpifs and mkqnximage). Every line of the record is what the build script's own `rec`
#   calls print; only values from the SDP's programs are stand-ins. Nothing is compiled for QNX and no policy is
#   compiled here (no licence in the sandbox): whether the images build and the policy compiles is UNVERIFIED until the
#   owner's build. The stand-in make also takes `matrix-ctl CTRL=<c> NAME=<n>` and `image PROFILE=matrix`, so the record
#   holds the five matrix clones' lines (R370), each checked here: the three make commands and their rc, the source's
#   blob equal to its committed run's, the controller, the ktrace rows, the manifest's copy and the seven staged
#   programs.
# Part 2, t11-run.sh's checks on that record, cut from the file at lines found by their text (each found once; the
#   line numbers printed): its settings and functions (from `set -uo pipefail` to recline's end), its per-image
#   settings (from `N=$1` to the `fi` before the root check), and its checks (from `[ -s "$B" ]`: the record checks
#   to the `fi` before `lock_sha=`, then the lock, disk, memory and image files to the image loop's `done`), run for
#   t11-2d and each m-<name> in <trial-home>/repo (whose HEAD is the record's commit) under env -i with
#   HOME=<trial-home>; then the record checks alone on planted copies of the record, each with one change, and on
#   T-07b's trial record (docs/evidence/T-07b/stop3/try-build-t07b.txt), each of which must be refused (for t11-2d,
#   and for m-reference the controller, ktrace-rows and source-blob lines); and all the checks on planted copies whose
#   image file line names another hash.
# Part 3, build-t11.sh's mkqnximage_cmd and policy checks (from the line pre='mkqnximage_cmd=... through step 2b's last
#   line), cut from the file by their first and last lines with the functions they call, on the try's own clone,
#   manifest and staged policy and on planted copies of the manifest and the staged policy.
# Part 4, scripts up to their first refusal, and the block: build-t11.sh with no argument (usage), with HEAD in this
#   repository (refused: it has changes), and in three planted clones of <trial-home>/repo (the policy's last line
#   removed; a third file in fixtures-t11/; a fifth scenario in fixtures2d/), each refused by its own check; t11-run.sh
#   with a wrong image name (usage), with t11-2d and an empty HOME (refused: no build record) and with m-reference and
#   no SDP (refused: no traceprinter); each block itself under env -i with an empty HOME (every boot refused before
#   anything starts; the summary line); the owner's ~/t11-scratch unchanged (a listing before part 1 and after part
#   4); no script in the try gets the real HOME but run-block.sh --check-only; each block's `uses` hash equal to
#   t11-run.sh's, its one `uses` line and its timeout; tools/loop/run-block.sh --check-only on each block (wanted:
#   refused only for not being in _lead/APPROVED.txt).
# Part 5, the autorun: a copy of docs/evidence/T-11/t11_autorun.sh whose line D=/data/crashlab names a scratch folder
#   instead (replaced as data), holding the staged files of part 1's image (bin/, fixtures2d/, fixtures-t11/, fixtures/,
#   profile) with docs/evidence/T-11/step4/guest_stand_in.py as bin/runner and bin/mono_ns, run by dash with the same
#   stand-in as pidin, slay, shutdown and uname first on PATH: run 1 (every row's runner exits 0) and run 2 (c-stp's
#   runner exits 1, pidin's family listing names no simd). What the guest's own programs print is UNVERIFIED until the
#   block.
# Part 6 (data): the record's line keys against T-07b's trial record.
# Every child gets </dev/null; scratch only under build/t11/try-t11 (a fixed path, removed first); the record is copied
# to docs/evidence/T-11/step4/try-build-t11.txt (refused if it exists). Printed paths: <trial-home> for the trial's
# HOME, <repo> for the repository root, <guest> for part 5's folder, ~ for the real home folder (each replaced as data).
set -u
[ -f docs/tasks/T-11.md ] && [ -d .git ] || { echo "try-t11: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t11: usage: try-t11.sh (no arguments)"; exit 1; }
E=docs/evidence/T-11
T=build/t11/try-t11
H=$PWD/$T/home
AD=$PWD/$T/guest
REAL_HOME=$HOME
OUT=$E/step4/try-build-t11.txt
T07B_REC=docs/evidence/T-07b/stop3/try-build-t07b.txt
POLICY=target/secpol/lab-policy.txt
T11_LINE='allow_attach default { /dev/sim/scan };'
F2D="d-aisle d-contact d-max d-turn"
FT11="d-long v5-1d"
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
stop() { echo "try-t11: STOPPED: $*" | scrub; exit 1; }
same() { cmp -s -- "$1" "$2" && echo same || echo differs; }

echo "try-t11: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t11.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/build-t11.sh" "$E/t11_autorun.sh" "$POLICY" target/tests/steer_probe.c target/tests/contract_probe.c
             target/tests/mono_ns.c)
for s in $FT11; do TRIAL_FILES+=("target/tests/fixtures-t11/$s.scn"); done
for f in "${TRIAL_FILES[@]}" "$E/t11-run.sh" "$E/block-t11-2d.sh" "$E/block-t11-6a.sh" "$E/step4/sdp_stand_in.py" "$E/step4/guest_stand_in.py" \
         "$T07B_REC" locks/ktrace; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
OWNER_S=$REAL_HOME/t11-scratch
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
snap_before=$(snap) || stop "the listing of ~/t11-scratch failed"
echo "   the owner's ~/t11-scratch at the start: $snap_before"
mkdir -p -- build/t11 "$E/step4"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the record, from build-t11.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" || stop "git add failed"
gitx -C "$H/repo" -c user.name=t11-try -c user.email=t11-try@invalid commit -q \
  -m "try-t11: the working tree's step 4 build inputs (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${#TRIAL_FILES[@]} step 4 files), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin" "$H/sdp/host/common/bin" "$QT/x86_64" "$H/sdp/config"
for p in usr/bin/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$E/step4/sdp_stand_in.py" "$QH/$p"
done
sdp_env=(env -i "HOME=$H" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT"
         "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config")
( cd "$H/repo" && "${sdp_env[@]}" timeout 600 bash --norc docs/evidence/T-11/build-t11.sh HEAD ) < /dev/null \
  > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-t11.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
S=$H/t11-scratch/step4
REC=$S/records/build-t11.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_t11=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its trial_block, policy, manifest_stage, t11-2d and trial lines:"
grep -n -E '^(trial_block|policy_|manifest_stage_|mkqnximage_args|t11-2d_(staged_autorun_sha256|vs_clone_image|vmdk)|trial)' "$REC" \
  | sed 's/^/      /' | scrub
expect trial_block_line '^1$' "$(grep -c -x 'trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)' "$REC")"
a=$(grep -n '^# ---- 3. the unchanged-image trial' "$E/build-t11.sh" | cut -d: -f1)
expect trial_block_bytes '^f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451$' "$(sed -n "${a},$((a + 176))p" "$E/build-t11.sh" | sha256sum | cut -d' ' -f1)"
expect trial_block_end '^}$' "$(sed -n "$((a + 176))p" "$E/build-t11.sh")"
expect trial_same '^1 1$' "$(grep -c -x 'trial=SAME' "$REC") $(grep -c '^trial=' "$REC")"
pb=$(sha256sum "$POLICY" | cut -d' ' -f1)
expect policy_line '^1$' "$(grep -c -x "policy_committed_sha256=$pb ($POLICY, the blob at the commit) policy_manifest_sha256=$pb policy_staged_sha256=$pb policy_equal=yes" "$REC")"
expect policy_last_line '^1$' "$(grep -c -x "policy_lines=$(wc -l < "$POLICY") policy_last_line=$T11_LINE" "$REC")"
expect policy_compiled '^1$' "$(grep -c -x 'policy_compiled=yes (make-image-ref rc 0 with --secpol=secure --policy=stage/policy.txt)' "$REC")"
expect manifest_stage_bin '^6$' "$(grep -c -E '^manifest_stage_bin_(simd|runner|reference|steer_probe|contract_probe|mono_ns)=[0-9a-f]{64}$' "$REC")"
expect staged_autorun_line '^1 1$' "$(grep -c -x "t11-2d_staged_autorun_sha256=$(sha256sum "$E/t11_autorun.sh" | cut -d' ' -f1)" "$REC") $(grep -c '^t11-2d_staged_autorun_sha256=' "$REC")"
I=$S/image-t11-2d/stage
expect staged_autorun '^same$' "$(same "$I/autorun.sh" "$E/t11_autorun.sh")"
expect staged_policy '^same$' "$(same "$I/policy.txt" "$POLICY")"
expect staged_s1 '^same$' "$(same "$I/fixtures/s1.scn" target/tests/fixtures/s1.scn)"
for s in $F2D; do expect "staged_fixtures2d_$s" '^same$' "$(same "$I/fixtures2d/$s.scn" "target/tests/fixtures2d/$s.scn")"; done
for s in $FT11; do expect "staged_fixtures-t11_$s" '^same$' "$(same "$I/fixtures-t11/$s.scn" "target/tests/fixtures-t11/$s.scn")"; done
expect staged_programs '^ok$' "$(for b in simd runner reference steer_probe contract_probe mono_ns; do [ -f "$I/bin/$b" ] || echo "no $b"; done | grep -q . && echo missing || echo ok)"
expect data_files_tail '^same$' "$(diff -q <(tail -n 8 "$S/image-t11-2d/local/snippets/data_files.custom") <(printf '%s\n' \
  '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures2d' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures2d/d-aisle.scn = stage/fixtures2d/d-aisle.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures2d/d-contact.scn = stage/fixtures2d/d-contact.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures2d/d-max.scn = stage/fixtures2d/d-max.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures2d/d-turn.scn = stage/fixtures2d/d-turn.scn' \
  '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures-t11' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures-t11/d-long.scn = stage/fixtures-t11/d-long.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures-t11/v5-1d.scn = stage/fixtures-t11/v5-1d.scn') > /dev/null && echo same || echo differs)"
expect vs_clone_line '^1$' "$(grep -c '^t11-2d_vs_clone_image=autorun.sh fixtures-t11 fixtures-t11/d-long.scn fixtures-t11/v5-1d.scn fixtures2d fixtures2d/d-aisle.scn fixtures2d/d-contact.scn fixtures2d/d-max.scn fixtures2d/d-turn.scn + local/snippets/data_files.custom ' "$REC")"
MATRIX="reference:target/controllers/reference.c logblock:target/controllers/logblock.c
contract-only-1:docs/evidence/T-04b/contract-only-1/agent/controller.c ai-patch-1:docs/evidence/T-04b/ai-patch-1/agent/plain.c
ai-patch-2:docs/evidence/T-04b/ai-patch-2/agent/plain.c"
KM=$(cat locks/ktrace-matrix)
for spec in $MATRIX; do
  n=${spec%%:*}
  c=${spec#*:}
  k=m-$n
  expect "${k}_ctl_cmd" '^1$' "$(grep -c -x -F "cmd make-matrix-ctl-$k: (cd ~/t11-scratch/step4/clone-$k && [env:sdp] ~/sdp/host/linux/x86_64/usr/bin/make matrix-ctl CTRL=$c NAME=$n)" "$REC")"
  expect "${k}_make_rcs" '^0 0 0$' "$(for s in target matrix-ctl image; do sed -n "s/^rc make-$s-$k=//p" "$REC"; done | paste -s -d' ')"
  b=$(git rev-parse "HEAD:$c")
  expect "${k}_src_blob" '^1 1$' "$(grep -c -x "${k}_src_blob=$b committed_run=docs/evidence/T-04b/runs/matrix-$n-[0-9]*T[0-9]*Z committed_blob=$b head_blob=$b equal=yes" "$REC") $(grep -c "^${k}_src_blob=" "$REC")"
  expect "${k}_controller" '^1 1$' "$(grep -c -x "${k}_controller=$n" "$REC") $(grep -c "^${k}_controller=" "$REC")"
  expect "${k}_ktrace_rows" '^1 1$' "$(grep -c -x "${k}_ktrace_rows=$KM" "$REC") $(grep -c "^${k}_ktrace_rows=" "$REC")"
  expect "${k}_manifest_copy" '^same$' "$(same "$S/records/clone-$k-deploy-manifest.txt" "$S/clone-$k/build/deploy-manifest.txt")"
  expect "${k}_stage_bins" '^7$' "$(grep -c -E "^${k}_manifest_stage_bin_(simd|runner|lab_test|hog|ham_setup|ham_launch|$n)=[0-9a-f]{64}$" "$REC")"
done
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" -e "$H" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: t11-run.sh's checks on the record (lines found by their text)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def one(pred, what):
    ix = [i for i, l in enumerate(lines) if pred(l)]
    if len(ix) != 1:
        sys.exit("t11-run.sh has %d lines %s, not one" % (len(ix), what))
    return ix[0]
h0 = one(lambda l: l == "set -uo pipefail", "set -uo pipefail")
h1 = one(lambda l: l.startswith("recline() {"), "starting recline() {") + 2
a0 = one(lambda l: l == "N=$1", "N=$1")
a1 = one(lambda l: l.startswith("[ -f docs/evidence/T-11/t11-run.sh ]"), "starting the root check") - 1
c0 = one(lambda l: l.startswith("[ -s \"$B\" ]"), "starting [ -s \"$B\" ]")
c1 = one(lambda l: l.startswith("lock_sha=$(sed"), "starting lock_sha=$(sed") - 1
d1 = c1 + 1 + lines[c1 + 1:].index("done")
for n, w in ((h1, "}"), (a1, "fi"), (c1, "fi")):
    if lines[n] != w:
        sys.exit("line %d is not %r" % (n + 1, w))
if not lines[d1 - 1].strip().startswith("[ -f \"$S/$1\" ]") and "build record names" not in lines[d1 - 1]:
    sys.exit("line %d does not end the image files loop" % (d1 + 1))
print("   settings %d-%d, per-image settings %d-%d, record checks %d-%d, lock, disk, memory and image checks %d-%d"
      % (h0 + 1, h1 + 1, a0 + 1, a1 + 1, c0 + 1, c1 + 1, c1 + 2, d1 + 1))
hdr = lines[h0:h1 + 1]
for x in ("t11-2d", "m-reference", "m-logblock", "m-contract-only-1", "m-ai-patch-1", "m-ai-patch-2"):
    pre = hdr + ["set -- " + x] + lines[a0:a1 + 1]
    body = pre + lines[c0:d1 + 1] + ["say \"checks passed (all)\""]
    open(sys.argv[2] + "/run-all-" + x + ".sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
    body = pre + ["B=$PLANT"] + lines[c0:c1 + 1] + ["say \"checks passed (record)\""]
    open(sys.argv[2] + "/run-rec-planted-" + x + ".sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
    body = pre + ["B=$PLANT"] + lines[c0:d1 + 1] + ["say \"checks passed (all)\""]
    open(sys.argv[2] + "/run-all-planted-" + x + ".sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/t11-run.sh" "$T" < /dev/null || stop "t11-run.sh's lines are not the expected ones"
RUNABS=$PWD/$T
for x in t11-2d m-reference m-logblock m-contract-only-1 m-ai-patch-1 m-ai-patch-2; do
  echo "   run-all-$x.sh: the settings, 'set -- $x', the per-image settings, the checks and a last say; sha256 $(sha256sum "$T/run-all-$x.sh" | cut -d' ' -f1)"
  got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$RUNABS/run-all-$x.sh" < /dev/null 2>&1)
  rc=$?
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  echo "      rc=$rc"
  expect "run_all_$x" '^t11-run: checks passed \(all\)$' "$(printf '%s\n' "$got" | tail -n 1)"
done
echo "   run-rec-planted-<x>.sh: the settings, 'set -- <x>', the per-image settings, 'B=\$PLANT', the record checks and a last say"
echo "   run-all-planted-<x>.sh: the same with all the checks"
plant() {   # plant NAME WANT_REGEX PYTHON_EXPR_ON_LINES [SCRIPT]: a copy of the record changed by the expression, then
  # the checks (run-rec-planted-t11-2d.sh, or SCRIPT)
  python3 -I -B -c 'import sys
ls = open(sys.argv[1], encoding="utf-8").read().rstrip("\n").split("\n")
new = eval(sys.argv[3])   # the expressions are this script'"'"'s own literals, never read from a file
if sys.argv[4] not in ("unchanged_copy", "m_unchanged_copy") and new == ls:
    sys.exit("the plant changed nothing")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(new) + "\n")' "$REC" "$T/plant-$1.txt" "$3" "$1" < /dev/null \
    || stop "plant $1 failed"
  got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$RUNABS/plant-$1.txt" bash --norc \
        "$RUNABS/${4:-run-rec-planted-t11-2d.sh}" < /dev/null 2>&1)
  expect "planted_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
W_AUTO='STOPPED: the build record does not show t11-2d.s staged autorun as docs/evidence/T-11/t11_autorun.sh at HEAD in one line$'
plant unchanged_copy '^t11-run: checks passed \(record\)$' 'ls'
plant build_t07b_last 'STOPPED: the build record does not end with build_t11=OK$' 'ls[:-1] + ["build_t07b=OK"]'
plant build_ok_not_last 'STOPPED: build_t11=OK is not the build record.s last line$' 'ls + ["finished again"]'
plant trial_differs 'STOPPED: the build record.s unchanged-image trial did not give trial=SAME' '[("trial=DIFFERS" if l == "trial=SAME" else l) for l in ls]'
plant trial_two 'STOPPED: the build record has more than one trial= line$' '[x for l in ls for x in ([l, "trial=DIFFERS"] if l == "trial=SAME" else [l])]'
plant commit_other 'STOPPED: the build record is not of HEAD.s commit$' '[("commit=" + "0" * 40 if l.startswith("commit=") else l) for l in ls]'
plant commit_two 'STOPPED: the build record is not of HEAD.s commit$' '[x for l in ls for x in ([l, l] if l.startswith("commit=") else [l])]'
plant autorun_other "$W_AUTO" '[("t11-2d_staged_autorun_sha256=" + "0" * 64 if l.startswith("t11-2d_staged_autorun_sha256=") else l) for l in ls]'
plant autorun_two "$W_AUTO" '[x for l in ls for x in ([l, "t11-2d_staged_autorun_sha256=" + "0" * 64] if l.startswith("t11-2d_staged_autorun_sha256=") else [l])]'
plant autorun_missing "$W_AUTO" '[l for l in ls if not l.startswith("t11-2d_staged_autorun_sha256=")]'
plant ifs_other 'STOPPED: ~/t11-scratch/step4/image-t11-2d/output/ifs.bin is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file t11-2d_ifs ") else l) for l in ls]' run-all-planted-t11-2d.sh
plant vmdk_missing 'STOPPED: the build record has no single file line for t11-2d_vmdk$' '[l for l in ls if not l.startswith("file t11-2d_vmdk ")]' run-all-planted-t11-2d.sh
W_CTL='STOPPED: the build record does not name m-reference.s controller reference in one line$'
W_KT='STOPPED: the build record does not name m-reference.s ktrace rows \(locks/ktrace-matrix.s\) in one line$'
W_BLOB='STOPPED: the build record does not show m-reference.s controller source as its committed run.s blob in one line$'
R=run-rec-planted-m-reference.sh
plant m_unchanged_copy '^t11-run: checks passed \(record\)$' 'ls' "$R"
plant m_no_autorun_line '^t11-run: checks passed \(record\)$' '[l for l in ls if not l.startswith("t11-2d_staged_autorun_sha256=")]' "$R"
plant m_ctl_other "$W_CTL" '[("m-reference_controller=logblock" if l == "m-reference_controller=reference" else l) for l in ls]' "$R"
plant m_ctl_two "$W_CTL" '[x for l in ls for x in ([l, l] if l == "m-reference_controller=reference" else [l])]' "$R"
plant m_ctl_missing "$W_CTL" '[l for l in ls if l != "m-reference_controller=reference"]' "$R"
plant m_ktrace_other "$W_KT" '[("m-reference_ktrace_rows=none" if l.startswith("m-reference_ktrace_rows=") else l) for l in ls]' "$R"
plant m_ktrace_two "$W_KT" '[x for l in ls for x in ([l, l] if l.startswith("m-reference_ktrace_rows=") else [l])]' "$R"
plant m_blob_not_equal "$W_BLOB" '[(l.replace(" equal=yes", " equal=no") if l.startswith("m-reference_src_blob=") else l) for l in ls]' "$R"
plant m_blob_two "$W_BLOB" '[x for l in ls for x in ([l, l] if l.startswith("m-reference_src_blob=") else [l])]' "$R"
plant m_blob_missing "$W_BLOB" '[l for l in ls if not l.startswith("m-reference_src_blob=")]' "$R"
plant m_ifs_other 'STOPPED: ~/t11-scratch/step4/clone-m-reference/build/image/output/ifs.bin is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file m-reference_ifs ") else l) for l in ls]' run-all-planted-m-reference.sh
cp -- "$T07B_REC" "$T/plant-t07b_record.txt"
got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$RUNABS/plant-t07b_record.txt" bash --norc \
      "$RUNABS/run-rec-planted-t11-2d.sh" < /dev/null 2>&1)
expect planted_t07b_record 'STOPPED: the build record does not end with build_t11=OK$' "$(printf '%s\n' "$got" | tail -n 1)"

echo "== part 3: build-t11.sh's mkqnximage_cmd and policy checks, cut from the file, on planted inputs"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def one(pred, what):
    hits = [i for i, l in enumerate(lines) if pred(l)]
    if len(hits) != 1:
        sys.exit("not one %s line" % what)
    return hits[0]
f0 = one(lambda l: l == "say() { echo \"build-t11: $*\"; }", "say")
f1 = one(lambda l: l == "# ---- checks before anything is made", "checks")
a = one(lambda l: l.startswith("pre=" + chr(39) + "mkqnximage_cmd="), "pre")
b = one(lambda l: l.startswith("rec \"policy_compiled=yes"), "policy_compiled")
if not (f0 < f1 < a < b):
    sys.exit("the lines are not in order")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines[f0:f1] + lines[a:b + 1]) + "\n")
print("   polcheck: build-t11.sh lines %d-%d (functions) and %d-%d (mkqnximage_cmd and step 2b)" % (f0 + 1, f1, a + 1, b + 1))
' "$E/build-t11.sh" "$T/polcheck.sh" < /dev/null || stop "the step 2/2b lines were not found"
echo "   polcheck.sh sha256 $(sha256sum "$T/polcheck.sh" | cut -d' ' -f1)"
PCABS=$PWD/$T/polcheck.sh
CL=$S/clone-ref
FULL=$(gitx -C "$CL" rev-parse HEAD)
pc() {   # pc NAME WANT_REGEX KIND PYTHON_EXPR: the check with one input changed (KIND: real, manifest, stage-policy)
  local d=$PWD/$T/pc-$1
  mkdir -p -- "$d/C/build/image/stage"
  printf 'gitdir: %s\n' "$CL/.git" > "$d/C/.git"
  cp -- "$CL/build/deploy-manifest.txt" "$d/manifest.txt"
  cp -- "$CL/build/image/stage/policy.txt" "$d/C/build/image/stage/policy.txt"
  if [ "$3" != real ]; then
    local tgt
    case $3 in
      manifest) tgt=$d/manifest.txt ;;
      stage-policy) tgt=$d/C/build/image/stage/policy.txt ;;
      *) stop "pc: unknown kind $3" ;;
    esac
    python3 -I -B -c 'import sys
b = open(sys.argv[1], "rb").read()
ls = b.decode("latin-1").split("\n")
new = eval(sys.argv[2])   # the expressions are this script'"'"'s own literals, never read from a file
out = new.encode("latin-1") if isinstance(new, str) else "\n".join(new).encode("latin-1")
if out == b:
    sys.exit("the plant changed nothing")
open(sys.argv[1], "wb").write(out)' "$tgt" "$4" < /dev/null || stop "pc plant $1 failed"
  fi
  got=$(cd "$d" && env -i HOME="$d" PATH=/usr/bin:/bin bash --norc -c 'set -u
S=$PWD/S; R=$S/records; MREC=$R/rec.txt; REC=$MREC; LM=$R/logs; L=$LM
GITB=/usr/bin/git; POLICY_SRC=target/secpol/lab-policy.txt; T11_LINE="allow_attach default { /dev/sim/scan };"
k=ref; C=$PWD/C; M=$PWD/manifest.txt; full=$1
mkdir -p -- "$R" "$LM"; : > "$MREC"
[ -f "$2" ] && [ -s "$2" ] || { echo "POLCHECK HARNESS: no polcheck.sh at $2"; exit 3; }
. "$2" || { echo "POLCHECK HARNESS: sourcing polcheck.sh failed"; exit 3; }
sed "s/^/REC: /" -- "$MREC"
echo "POLCHECK PASSED"' _ "$FULL" "$PCABS" < /dev/null 2>&1)
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  expect "pc_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
W_POL='^build-t11: STOPPED: the manifest.s or the staged stage/policy.txt is not target/secpol/lab-policy.txt at the commit$'
W_MKQ1='^build-t11: STOPPED: clone-ref.s manifest has no single mkqnximage_cmd line$'
W_PM='^build-t11: STOPPED: clone-ref.s manifest has no single stage/policy.txt line$'
pc real '^POLCHECK PASSED$' real ''
pc mkq_secpol_open '^build-t11: STOPPED: clone-ref.s mkqnximage_cmd does not enforce the policy \(--secpol=secure\)$' manifest '[(l.replace("--secpol=secure", "--secpol=open") if l.startswith("mkqnximage_cmd=") else l) for l in ls]'
pc mkq_missing "$W_MKQ1" manifest '[l for l in ls if not l.startswith("mkqnximage_cmd=")]'
pc mkq_two "$W_MKQ1" manifest '[x for l in ls for x in ([l, l] if l.startswith("mkqnximage_cmd=") else [l])]'
pc mkq_form '^build-t11: STOPPED: clone-ref.s manifest.s mkqnximage_cmd is not in the Makefile.s form$' manifest '[(l.replace("PATH=<QNX_HOST>/usr/bin:/usr/bin:/bin", "PATH=/usr/bin") if l.startswith("mkqnximage_cmd=") else l) for l in ls]'
pc mkq_word '^build-t11: STOPPED: unexpected mkqnximage argument in clone-ref.s manifest: --x=\$\(id\)$' manifest '[(l + " --x=$(id)" if l.startswith("mkqnximage_cmd=") else l) for l in ls]'
pc policy_manifest_other "$W_POL" manifest '[("0" * 64 + "  stage/policy.txt" if l.endswith("  stage/policy.txt") else l) for l in ls]'
pc policy_manifest_missing "$W_PM" manifest '[l for l in ls if not l.endswith("  stage/policy.txt")]'
pc policy_manifest_two "$W_PM" manifest '[x for l in ls for x in ([l, l] if l.endswith("  stage/policy.txt") else [l])]'
pc policy_staged_other "$W_POL" stage-policy '"\n".join(ls) + "# x\n"'

echo "== part 4: scripts up to their first refusal, and the block"
mkdir -p -- "$T/home-empty"
EH=$PWD/$T/home-empty
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t11.sh" < /dev/null 2>&1)
expect build_no_argument '^build-t11: STOPPED: usage: bash docs/evidence/T-11/build-t11.sh <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t11.sh" HEAD < /dev/null 2>&1)
expect build_head_dirty '^build-t11: STOPPED: the repository has changes: commit or remove them first$' "$(printf '%s\n' "$got" | tail -n 1)"
variant() {   # variant NAME WANT_REGEX PYTHON_CODE: a clone of <trial-home>/repo with one committed change (the code runs
  # in the clone's root), then build-t11.sh HEAD there with the stand-ins and an empty HOME of its own
  local v=$PWD/$T/variant-$1
  gitx -c advice.detachedHead=false clone -q --no-hardlinks "$H/repo" "$v/repo" || stop "variant $1: clone failed"
  ( cd "$v/repo" && python3 -I -B -c "$3" < /dev/null ) || stop "variant $1: the change failed"
  gitx -C "$v/repo" add -A || stop "variant $1: git add failed"
  gitx -C "$v/repo" -c user.name=t11-try -c user.email=t11-try@invalid commit -q -m "try-t11 variant $1" \
    || stop "variant $1: commit failed"
  mkdir -p -- "$v/home"
  got=$(cd "$v/repo" && env -i "HOME=$v/home" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT" \
        "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config" \
        timeout 120 bash --norc docs/evidence/T-11/build-t11.sh HEAD < /dev/null 2>&1)
  expect "variant_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
  expect "variant_$1_home_empty" '^0$' "$(find "$v/home" -mindepth 1 | wc -l)"
}
variant policy_no_t11_line "^build-t11: STOPPED: target/secpol/lab-policy.txt's last line is not T-11's part's statement$" 'p = "target/secpol/lab-policy.txt"
t = open(p).read().split("\n")
assert t[-1] == "" and t[-2] == "allow_attach default { /dev/sim/scan };"
open(p, "w").write("\n".join(t[:-2]) + "\n")'
variant fixtures_t11_three '^build-t11: STOPPED: target/tests/fixtures-t11 is not two files$' 'open("target/tests/fixtures-t11/x.scn", "w").write("name=x\n")'
variant fixtures2d_five "^build-t11: STOPPED: target/tests/fixtures2d does not hold T-17's four scenarios$" 'open("target/tests/fixtures2d/x.scn", "w").write("name=x\n")'
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t11-run.sh" t11-3d < /dev/null 2>&1)
expect run_wrong_image '^t11-run: STOPPED: usage: bash docs/evidence/T-11/t11-run.sh t11-2d\|m-reference\|m-logblock\|m-contract-only-1\|m-ai-patch-1\|m-ai-patch-2$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t11-run.sh" m-reference < /dev/null 2>&1)
expect run_m_no_sdp '^t11-run: STOPPED: QNX_HOST is not set or has no traceprinter: load the SDP first \(R237 Q3\)$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t11-run.sh" t11-2d < /dev/null 2>&1)
expect run_no_record '^t11-run: STOPPED: no build record ~/t11-scratch/step4/records/build-t11.txt \(run build-t11.sh first\)$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/block-t11-2d.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
expect block_refused '^== block-t11-2d summary: t11-run 1:t11-2d exit=1$' "$(printf '%s\n' "$got" | grep '^== block-t11-2d summary')"
expect block_rc '^1$' "$rc"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/block-t11-6a.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
expect block_6a_refused '^== block-t11-6a summary: t11-run 1:m-reference exit=1 2:m-logblock exit=1 3:m-contract-only-1 exit=1 4:m-ai-patch-1 exit=1 5:m-ai-patch-2 exit=1$' "$(printf '%s\n' "$got" | grep '^== block-t11-6a summary')"
expect block_6a_rc '^1$' "$rc"
expect empty_home_still_empty '^0$' "$(find "$T/home-empty" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t11-scratch failed"
echo "   the owner's ~/t11-scratch now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"
for blk in block-t11-2d:4000 block-t11-6a:7800; do
  bf=$E/${blk%%:*}.sh
  u=$(sed -n 's/^# uses: docs\/evidence\/T-11\/t11-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$bf")
  expect "${blk%%:*}_uses_hash" "^$(sha256sum "$E/t11-run.sh" | cut -d' ' -f1)\$" "$u"
  expect "${blk%%:*}_uses_lines" '^1$' "$(grep -c '^# uses:' "$bf")"
  expect "${blk%%:*}_timeout" "^${blk#*:}\$" "$(sed -n 's/^# timeout: \([0-9]*\)$/\1/p' "$bf")"
  env -i HOME="$REAL_HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$bf" < /dev/null > "$T/check-only.txt" 2>&1
  echo "   run-block.sh --check-only $bf: rc=$?"
  scrub < "$T/check-only.txt" | sed 's/^/     /'
  expect "${blk%%:*}_check_only_refusals" '^1$' "$(grep -c '^REFUSED' "$T/check-only.txt")"
  expect "${blk%%:*}_check_only_reason" 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only.txt")"
done

echo "== part 5: the autorun under dash, with stand-ins for the guest's programs"
I=$S/image-t11-2d/stage
GP=$PWD/$T/guest-path
mkdir -p -- "$AD/bin" "$AD/out" "$GP"
for f in "$I"/bin/*; do cp -- "$f" "$AD/bin/${f##*/}"; done
for n in runner mono_ns; do install -m 755 -- "$E/step4/guest_stand_in.py" "$AD/bin/$n"; done
for n in pidin slay shutdown uname; do install -m 755 -- "$E/step4/guest_stand_in.py" "$GP/$n"; done
cp -a -- "$I/fixtures" "$I/fixtures2d" "$I/fixtures-t11" "$I/profile" "$AD/"
python3 -I -B -c 'import sys
t = open(sys.argv[1], encoding="utf-8").read()
if t.count("\nD=/data/crashlab\n") != 1:
    sys.exit("not one line D=/data/crashlab")
open(sys.argv[2], "w", encoding="utf-8").write(t.replace("\nD=/data/crashlab\n", "\nD=" + sys.argv[3] + "\n"))
' "$I/autorun.sh" "$T/autorun-copy.sh" "$AD" < /dev/null || stop "the autorun copy failed"
echo "   autorun-copy.sh: the staged autorun (sha256 $(sha256sum "$I/autorun.sh" | cut -d' ' -f1)) with its line D=/data/crashlab as D=<guest>; sha256 of the copy not kept (it holds a path)"
expect autorun_copy_diff '^1$' "$(diff "$I/autorun.sh" "$T/autorun-copy.sh" | grep -c '^>')"
ROWS="a-ref:reference:fixtures2d/d-aisle.scn a-stp:steer_probe:fixtures2d/d-aisle.scn c-ref:reference:fixtures2d/d-contact.scn c-stp:steer_probe:fixtures2d/d-contact.scn t-ref:reference:fixtures2d/d-turn.scn t-stp:steer_probe:fixtures2d/d-turn.scn p-2d:contract_probe:fixtures2d/d-aisle.scn p-1d5:contract_probe:fixtures-t11/v5-1d.scn p-4:contract_probe:fixtures/s1.scn long:reference:fixtures-t11/d-long.scn"
autorun_run() {   # autorun_run N [VAR=VALUE...]: one run of the copy under dash; its output in $T/autorun-run<N>.txt
  local n=$1
  shift
  rm -f -- "${AD:?}"/out/*
  env -i HOME="$EH" PATH="$GP:/usr/bin:/bin" STAND_IN_D="$AD" "$@" timeout 120 dash "$T/autorun-copy.sh" < /dev/null \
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
labels = [r.split(":")[0] for r in rows]
say("done_lines", " ".join(l for l in L if l.startswith("=== CRASHLAB DONE")))
say("row_order", " ".join(l.split()[-1] for l in L if l.startswith("=== CRASHLAB BEGIN t11_row ")))
ends = [l for l in L if l.startswith("=== CRASHLAB END t11_row ")]
say("row_ends", " ".join("%s:%s" % (e.split()[4], e.split()[5]) for e in ends))
argv = [l.split(" argv=", 1)[1] for l in L if l.startswith("STAND_IN_RUNNER ")]
want = ["--simd <D>/bin/simd --controller <D>/bin/%s --scenario <D>/%s --label %s --out <D>/out" % (r.split(":")[1],
        r.split(":")[2], r.split(":")[0]) for r in rows]
say("runner_argv", "same" if argv == want else "differs %r" % argv)
say("simd_sections", sum(1 for l in L if l.startswith("=== CRASHLAB BEGIN simd.")))
d = dumps()
cdumps = sorted(k for k in d if k.startswith("out/controller."))
say("controller_dumps", " ".join(cdumps))
ok = all(d[k][2] == k and len(d[k][1]) == d[k][0] and d[k][1] == open(ad + "/" + k, "rb").read() for k in cdumps)
say("controller_dumps_bytes", "same" if ok and cdumps else "differs")
fx = sorted(k for k in d if k.startswith(("fixtures2d/", "fixtures-t11/", "fixtures/")))
say("fixture_dumps", " ".join(fx))
ok = all(d[k][2] == k and len(d[k][1]) == d[k][0] and d[k][1] == open(ad + "/" + k, "rb").read() for k in fx)
say("fixture_dumps_bytes", "same" if ok and fx else "differs")
bins = sorted("bin/" + n for n in os.listdir(ad + "/bin"))
say("bin_dumps", "same" if sorted(k for k in d if k.startswith("bin/")) == bins else "differs")
samples = [l for l in L if l.startswith("--- sample ")]
mem = [l for l in samples if re.fullmatch(r"--- sample \d+ pidin -p \d+ mem", l)]
none = [l for l in samples if re.fullmatch(r"--- sample \d+ simd_pid=none", l)]
fam = [l for l in samples if re.fullmatch(r"--- sample \d+ pidin -P \d+ -F %a %n", l)]
say("mem_samples", "family=%d mem=%d none=%d" % (len(fam), len(mem), len(none)))
i = [n for n, l in enumerate(L) if l.startswith("t11_dump trace=simd.long.trace bytes=")]
ok = False
if len(i) == 1:
    n = i[0]
    size = os.path.getsize(ad + "/out/simd.long.trace")
    body = open(ad + "/out/simd.long.trace", encoding="ascii").read().rstrip("\n").split("\n")
    ok = (L[n] == "t11_dump trace=simd.long.trace bytes=%d" % size and re.fullmatch(r"mono_ns=\d+", L[n + 1]) is not None
          and L[n + 2:n + 2 + len(body)] == body and re.fullmatch(r"mono_ns=\d+", L[n + 2 + len(body)]) is not None)
say("long_dump", "ok" if ok else "problem")
say("env_lines", "%d %d" % (L.count("secpolgenerate: absent"), L.count("long:reference:fixtures-t11/d-long.scn")))
say("last_line", L[-2] if L[-1] == "" else L[-1])
print("\n".join(out))
' "$T/autorun-run$1.txt" "$AD" "$ROWS" < /dev/null
}
r1=$(autorun_run 1)
echo "   run 1 (every runner exits 0): exit=$r1; $(wc -l < "$T/autorun-run1.txt") lines, sha256 of the output not kept (it holds paths)"
c1=$(check_run 1)
printf '%s\n' "$c1" | sed 's/^/      /' | scrub
v() { printf '%s\n' "$1" | sed -n "s/^$2=//p"; }
ALL_LABELS="a-ref a-stp c-ref c-stp t-ref t-stp p-2d p-1d5 p-4 long"
expect run1_exit '^0$' "$r1"
expect run1_done '^=== CRASHLAB DONE rc=0$' "$(v "$c1" done_lines)"
expect run1_row_order "^$ALL_LABELS\$" "$(v "$c1" row_order)"
expect run1_row_ends '^a-ref:rc=0 a-stp:rc=0 c-ref:rc=0 c-stp:rc=0 t-ref:rc=0 t-stp:rc=0 p-2d:rc=0 p-1d5:rc=0 p-4:rc=0 long:rc=0$' "$(v "$c1" row_ends)"
expect run1_runner_argv '^same$' "$(v "$c1" runner_argv)"
expect run1_simd_sections '^10$' "$(v "$c1" simd_sections)"
expect run1_controller_dumps '^out/controller.p-1d5.txt out/controller.p-2d.txt out/controller.p-4.txt$' "$(v "$c1" controller_dumps)"
expect run1_controller_bytes '^same$' "$(v "$c1" controller_dumps_bytes)"
expect run1_fixture_dumps '^fixtures-t11/d-long.scn fixtures-t11/v5-1d.scn fixtures/s1.scn fixtures2d/d-aisle.scn fixtures2d/d-contact.scn fixtures2d/d-max.scn fixtures2d/d-turn.scn$' "$(v "$c1" fixture_dumps)"
expect run1_fixture_bytes '^same$' "$(v "$c1" fixture_dumps_bytes)"
expect run1_bin_dumps '^same$' "$(v "$c1" bin_dumps)"
expect run1_mem_samples '^family=([2-9]|[1-9][0-9]) mem=([2-9]|[1-9][0-9]) none=0$' "$(v "$c1" mem_samples)"
expect run1_mem_pairs '^yes$' "$(m=$(v "$c1" mem_samples); f=${m#family=}; f=${f%% *}; g=${m#*mem=}; g=${g%% *}; [ "$f" = "$g" ] && echo yes || echo no)"
expect run1_long_dump '^ok$' "$(v "$c1" long_dump)"
expect run1_env_lines '^1 1$' "$(v "$c1" env_lines)"
expect run1_last_line "^STAND_IN_SHUTDOWN " "$(v "$c1" last_line)"
for f in "$AD"/fixtures2d/* "$AD"/fixtures-t11/*; do
  n=${f#"$AD"/}
  expect "run1_committed_$n" '^same$' "$(same "$f" "target/tests/$n")"
done
r2=$(autorun_run 2 STAND_IN_FAIL=c-stp STAND_IN_NO_SIMD=1)
echo "   run 2 (c-stp's runner exits 1; pidin names no simd): exit=$r2; $(wc -l < "$T/autorun-run2.txt") lines"
c2=$(check_run 2)
printf '%s\n' "$c2" | sed 's/^/      /' | scrub
expect run2_done '^=== CRASHLAB DONE rc=1$' "$(v "$c2" done_lines)"
expect run2_row_order "^$ALL_LABELS\$" "$(v "$c2" row_order)"
expect run2_row_ends '^a-ref:rc=0 a-stp:rc=0 c-ref:rc=0 c-stp:rc=1 t-ref:rc=0 t-stp:rc=0 p-2d:rc=0 p-1d5:rc=0 p-4:rc=0 long:rc=0$' "$(v "$c2" row_ends)"
expect run2_runner_argv '^same$' "$(v "$c2" runner_argv)"
expect run2_mem_samples '^family=([2-9]|[1-9][0-9]) mem=0 none=([2-9]|[1-9][0-9])$' "$(v "$c2" mem_samples)"
expect run2_long_dump '^ok$' "$(v "$c2" long_dump)"

echo "== part 6 (data): the record's line keys against T-07b's trial record ($T07B_REC)"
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
print("   T-07b trial record %d keys, this record %d keys; differing keys (- T-07b, + T-11):" % (len(a), len(b)))
for d in difflib.unified_diff(a, b, lineterm="", n=0):
    if not d.startswith(("---", "+++", "@@")):
        print("      " + d)' "$T07B_REC" "$REC" < /dev/null

echo "== summary"
echo "   expectations not met:${failed:- none}"
echo "try-t11: $n_ok of $n_all tries gave the line they should"

#!/bin/bash --norc
# try-t11b.sh: throwaway, not product code (T-11b step 5; docs/evidence/T-11b/plan.md section 6, "The block": "The
# block's scripts are made from T-11's ... tried with stand-ins before the owner's run"). The builder's try of step 5's
# build and block scripts and of the block image's autorun in the sandbox, never a record of a build or a boot (the
# owner's are). It is T-11's docs/evidence/T-11/try-t11.sh with T-11b's scripts, without the matrix parts and part 6,
# and with part 3 replaced as below. Usage (repository root):
#   bash --norc docs/evidence/T-11b/try-t11b.sh > docs/evidence/T-11b/step5/try-t11b.txt 2>&1
# Part 1, the record: build-t11b.sh itself runs, whole and unchanged, with HOME=<trial-home> (build/t11b/try-t11b/home),
#   in a clone of this repository at <trial-home>/repo at HEAD with the working tree's step 5 build inputs committed in
#   that clone only (build-t11b.sh, t11b_autorun.sh, target/tests/reject_probe.c and target/tests/fixtures-t11b/), with
#   stand-ins for the SDP programs it calls (T-11's docs/evidence/T-11/step4/sdp_stand_in.py, unchanged, as make, qcc,
#   ntox86_64-gcc, dumpifs and mkqnximage: its lab image stages one file for every target/<group>/*.c, so reject_probe
#   and logblock among them). Every line of the record is what the build script's own `rec` calls print; only values
#   from the SDP's programs are stand-ins. Nothing is compiled for QNX and no policy is compiled here (no licence in the
#   sandbox): whether the image builds and the policy compiles is UNVERIFIED until the owner's build.
# Part 2, t11b-run.sh's checks on that record, cut from the file at lines found by their text (each found once; the
#   line numbers printed): its settings and functions (from `set -uo pipefail` to recline's end), its per-image
#   settings (from `N=$1` to the line before the root check), and its checks (from `[ -s "$B" ]`: the record checks to
#   the line before `lock_sha=`, then the lock, disk, memory and image files to the image loop's `done`), run in
#   <trial-home>/repo (whose HEAD is the record's commit) under env -i with HOME=<trial-home>; then the record checks
#   alone on planted copies of the record, each with one change, and on T-11's trial record
#   (docs/evidence/T-11/step4/try-build-t11.txt), each of which must be refused; and all the checks on planted copies
#   whose image file lines name another hash or are missing.
# Part 3, in place of T-11's planted runs of build-t11.sh's mkqnximage_cmd and policy checks: those lines (from the line
#   pre='mkqnximage_cmd=... through step 2b's last line) and the trial block are shown byte for byte the same in
#   build-t11b.sh as in build-t11.sh, whose planted runs passed in T-11's try (docs/evidence/T-11/step4/try.txt, part
#   3); the trial block's lines are S-02's (sha256 f9ac73a2...).
# Part 4, scripts up to their first refusal, and the block: build-t11b.sh with no argument (usage), with HEAD in this
#   repository (refused: it has changes), and in three planted clones of <trial-home>/repo (the policy's last line
#   removed; a fourth file in fixtures-t11b/; reject_probe.c removed), each refused by its own check; t11b-run.sh with
#   a wrong image name (usage) and with t11b and an empty HOME (refused: no build record); the block itself under env -i
#   with an empty HOME (the boot refused before anything starts; the summary line); the owner's ~/t11b-scratch
#   unchanged (a listing before part 1 and after part 4); no script in the try gets the real HOME but
#   run-block.sh --check-only; the block's `uses` hash equal to t11b-run.sh's, its one `uses` line and its timeout;
#   tools/loop/run-block.sh --check-only on the block (wanted: refused only for not being in _lead/APPROVED.txt).
# Part 5, the autorun: a copy of docs/evidence/T-11b/t11b_autorun.sh whose line D=/data/crashlab names a scratch folder
#   instead (replaced as data), holding the staged files of part 1's image (bin/, fixtures-t11b/, fixtures/, profile)
#   with docs/evidence/T-11b/step5/guest_stand_in.py as bin/runner, run by dash with the same stand-in as pidin, slay,
#   shutdown and uname first on PATH: run 1 (every row's runner exits 0), run 2 (flood's runner, the one in the
#   background, exits 1 and pidin's family listing names no simd) and run 3 (a-lb's runner, in the foreground, exits
#   1). What the guest's own programs print is UNVERIFIED until the block.
# Every child gets </dev/null; scratch only under build/t11b/try-t11b (a fixed path, removed first); the record is
# copied to docs/evidence/T-11b/step5/try-build-t11b.txt (refused if it exists). Printed paths: <trial-home> for the
# trial's HOME, <repo> for the repository root, <guest> for part 5's folder, ~ for the real home folder (each replaced
# as data).
set -u
[ -f docs/tasks/T-11b.md ] && [ -d .git ] || { echo "try-t11b: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-t11b: usage: try-t11b.sh (no arguments)"; exit 1; }
E=docs/evidence/T-11b
T=build/t11b/try-t11b
H=$PWD/$T/home
AD=$PWD/$T/guest
REAL_HOME=$HOME
OUT=$E/step5/try-build-t11b.txt
T11_REC=docs/evidence/T-11/step4/try-build-t11.txt
SDP_STAND_IN=docs/evidence/T-11/step4/sdp_stand_in.py
GUEST_STAND_IN=$E/step5/guest_stand_in.py
POLICY=target/secpol/lab-policy.txt
T11_LINE='allow_attach default { /dev/sim/scan };'
FT11B="b-1d b-2d b-flood"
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
stop() { echo "try-t11b: STOPPED: $*" | scrub; exit 1; }
same() { cmp -s -- "$1" "$2" && echo same || echo differs; }

echo "try-t11b: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-t11b.sh" | cut -d' ' -f1)"
TRIAL_FILES=("$E/build-t11b.sh" "$E/t11b_autorun.sh" target/tests/reject_probe.c)
for s in $FT11B; do TRIAL_FILES+=("target/tests/fixtures-t11b/$s.scn"); done
for f in "${TRIAL_FILES[@]}" "$POLICY" "$E/t11b-run.sh" "$E/block-t11b.sh" "$SDP_STAND_IN" "$GUEST_STAND_IN" "$T11_REC" \
         docs/evidence/T-11/build-t11.sh docs/evidence/T-11/t11-run.sh; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
OWNER_S=$REAL_HOME/t11b-scratch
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
snap_before=$(snap) || stop "the listing of ~/t11b-scratch failed"
echo "   the owner's ~/t11b-scratch at the start: $snap_before"
mkdir -p -- build/t11b "$E/step5"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the record, from build-t11b.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
for f in "${TRIAL_FILES[@]}"; do mkdir -p -- "$H/repo/$(dirname "$f")"; cp -- "$f" "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" || stop "git add failed"
gitx -C "$H/repo" -c user.name=t11b-try -c user.email=t11b-try@invalid commit -q \
  -m "try-t11b: the working tree's step 5 build inputs (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${#TRIAL_FILES[@]} step 5 files), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin" "$H/sdp/host/common/bin" "$QT/x86_64" "$H/sdp/config"
for p in usr/bin/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$SDP_STAND_IN" "$QH/$p"
done
sdp_env=(env -i "HOME=$H" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT"
         "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config")
( cd "$H/repo" && "${sdp_env[@]}" timeout 600 bash --norc docs/evidence/T-11b/build-t11b.sh HEAD ) < /dev/null \
  > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-t11b.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
S=$H/t11b-scratch/step5
REC=$S/records/build-t11b.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_t11b=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its trial_block, policy, manifest_stage, t11b and trial lines:"
grep -n -E '^(trial_block|policy_|manifest_stage_|mkqnximage_args|t11b_(staged_autorun_sha256|vs_clone_image|vmdk)|trial)' "$REC" \
  | sed 's/^/      /' | scrub
expect trial_block_line '^1$' "$(grep -c -x 'trial_block=docs/evidence/S-02/q4b/build-q4b.sh lines 269-445 sha256=f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451 (byte for byte)' "$REC")"
expect trial_same '^1 1$' "$(grep -c -x 'trial=SAME' "$REC") $(grep -c '^trial=' "$REC")"
pb=$(sha256sum "$POLICY" | cut -d' ' -f1)
expect policy_line '^1$' "$(grep -c -x "policy_committed_sha256=$pb ($POLICY, the blob at the commit) policy_manifest_sha256=$pb policy_staged_sha256=$pb policy_equal=yes" "$REC")"
expect policy_last_line '^1$' "$(grep -c -x "policy_lines=$(wc -l < "$POLICY") policy_last_line=$T11_LINE" "$REC")"
expect policy_compiled '^1$' "$(grep -c -x 'policy_compiled=yes (make-image-ref rc 0 with --secpol=secure --policy=stage/policy.txt)' "$REC")"
expect manifest_stage_bin '^6$' "$(grep -c -E '^manifest_stage_bin_(simd|runner|reference|logblock|contract_probe|reject_probe)=[0-9a-f]{64}$' "$REC")"
expect staged_autorun_line '^1 1$' "$(grep -c -x "t11b_staged_autorun_sha256=$(sha256sum "$E/t11b_autorun.sh" | cut -d' ' -f1)" "$REC") $(grep -c '^t11b_staged_autorun_sha256=' "$REC")"
I=$S/image-t11b/stage
expect staged_autorun '^same$' "$(same "$I/autorun.sh" "$E/t11b_autorun.sh")"
expect staged_policy '^same$' "$(same "$I/policy.txt" "$POLICY")"
expect staged_s1 '^same$' "$(same "$I/fixtures/s1.scn" target/tests/fixtures/s1.scn)"
for s in $FT11B; do expect "staged_fixtures-t11b_$s" '^same$' "$(same "$I/fixtures-t11b/$s.scn" "target/tests/fixtures-t11b/$s.scn")"; done
expect staged_programs '^ok$' "$(for b in simd runner reference logblock contract_probe reject_probe; do [ -f "$I/bin/$b" ] || echo "no $b"; done | grep -q . && echo missing || echo ok)"
expect data_files_tail '^same$' "$(diff -q <(tail -n 4 "$S/image-t11b/local/snippets/data_files.custom") <(printf '%s\n' \
  '[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures-t11b' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures-t11b/b-1d.scn = stage/fixtures-t11b/b-1d.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures-t11b/b-2d.scn = stage/fixtures-t11b/b-2d.scn' \
  '[uid=0 gid=0 perms=444] crashlab/fixtures-t11b/b-flood.scn = stage/fixtures-t11b/b-flood.scn') > /dev/null && echo same || echo differs)"
expect vs_clone_line '^1$' "$(grep -c '^t11b_vs_clone_image=autorun.sh fixtures-t11b fixtures-t11b/b-1d.scn fixtures-t11b/b-2d.scn fixtures-t11b/b-flood.scn + local/snippets/data_files.custom ' "$REC")"
expect record_no_matrix '^0$' "$(grep -c -E '^(m-|file m-|cmd make-matrix)' "$REC")"
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" -e "$H" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: t11b-run.sh's checks on the record (lines found by their text)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
def one(pred, what):
    ix = [i for i, l in enumerate(lines) if pred(l)]
    if len(ix) != 1:
        sys.exit("t11b-run.sh has %d lines %s, not one" % (len(ix), what))
    return ix[0]
h0 = one(lambda l: l == "set -uo pipefail", "set -uo pipefail")
h1 = one(lambda l: l.startswith("recline() {"), "starting recline() {") + 2
a0 = one(lambda l: l == "N=$1", "N=$1")
a1 = one(lambda l: l.startswith("[ -f docs/evidence/T-11b/t11b-run.sh ]"), "starting the root check") - 1
c0 = one(lambda l: l.startswith("[ -s \"$B\" ]"), "starting [ -s \"$B\" ]")
c1 = one(lambda l: l.startswith("lock_sha=$(sed"), "starting lock_sha=$(sed") - 1
d1 = c1 + 1 + lines[c1 + 1:].index("done")
if lines[h1] != "}" or not lines[a1].startswith("TMO=3600") or "staged autorun as $AUTORUN at HEAD" not in lines[c1]:
    sys.exit("the cut lines do not end where they should")
if "build record names" not in lines[d1 - 1]:
    sys.exit("line %d does not end the image files loop" % (d1 + 1))
print("   settings %d-%d, per-image settings %d-%d, record checks %d-%d, lock, disk, memory and image checks %d-%d"
      % (h0 + 1, h1 + 1, a0 + 1, a1 + 1, c0 + 1, c1 + 1, c1 + 2, d1 + 1))
pre = lines[h0:h1 + 1] + ["set -- t11b"] + lines[a0:a1 + 1]
for name, body in (("run-all.sh", pre + lines[c0:d1 + 1] + ["say \"checks passed (all)\""]),
                   ("run-rec-planted.sh", pre + ["B=$PLANT"] + lines[c0:c1 + 1] + ["say \"checks passed (record)\""]),
                   ("run-all-planted.sh", pre + ["B=$PLANT"] + lines[c0:d1 + 1] + ["say \"checks passed (all)\""])):
    open(sys.argv[2] + "/" + name, "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/t11b-run.sh" "$T" < /dev/null || stop "t11b-run.sh's lines are not the expected ones"
RUNABS=$PWD/$T
echo "   run-all.sh: the settings, 'set -- t11b', the per-image settings, the checks and a last say; sha256 $(sha256sum "$T/run-all.sh" | cut -d' ' -f1)"
got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$RUNABS/run-all.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
echo "      rc=$rc"
expect run_all '^t11b-run: checks passed \(all\)$' "$(printf '%s\n' "$got" | tail -n 1)"
echo "   run-rec-planted.sh: the settings, 'set -- t11b', the per-image settings, 'B=\$PLANT', the record checks and a last say"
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
W_AUTO='STOPPED: the build record does not show t11b.s staged autorun as docs/evidence/T-11b/t11b_autorun.sh at HEAD in one line$'
plant unchanged_copy '^t11b-run: checks passed \(record\)$' 'ls'
plant build_t11_last 'STOPPED: the build record does not end with build_t11b=OK$' 'ls[:-1] + ["build_t11=OK"]'
plant build_ok_not_last 'STOPPED: build_t11b=OK is not the build record.s last line$' 'ls + ["finished again"]'
plant trial_differs 'STOPPED: the build record.s unchanged-image trial did not give trial=SAME' '[("trial=DIFFERS" if l == "trial=SAME" else l) for l in ls]'
plant trial_two 'STOPPED: the build record has more than one trial= line$' '[x for l in ls for x in ([l, "trial=DIFFERS"] if l == "trial=SAME" else [l])]'
plant commit_other 'STOPPED: the build record is not of HEAD.s commit$' '[("commit=" + "0" * 40 if l.startswith("commit=") else l) for l in ls]'
plant commit_two 'STOPPED: the build record is not of HEAD.s commit$' '[x for l in ls for x in ([l, l] if l.startswith("commit=") else [l])]'
plant autorun_other "$W_AUTO" '[("t11b_staged_autorun_sha256=" + "0" * 64 if l.startswith("t11b_staged_autorun_sha256=") else l) for l in ls]'
plant autorun_two "$W_AUTO" '[x for l in ls for x in ([l, "t11b_staged_autorun_sha256=" + "0" * 64] if l.startswith("t11b_staged_autorun_sha256=") else [l])]'
plant autorun_missing "$W_AUTO" '[l for l in ls if not l.startswith("t11b_staged_autorun_sha256=")]'
plant ifs_other 'STOPPED: ~/t11b-scratch/step5/image-t11b/output/ifs.bin is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file t11b_ifs ") else l) for l in ls]' run-all-planted.sh
plant vmdk_missing 'STOPPED: the build record has no single file line for t11b_vmdk$' '[l for l in ls if not l.startswith("file t11b_vmdk ")]' run-all-planted.sh
plant disk_other 'STOPPED: ~/t11b-scratch/step5/image-t11b/output/disk-qemu is not the file the build record names$' '[(l[:l.index("sha256=") + 7] + "0" * 64 + l[l.index(" bytes="):] if l.startswith("file t11b_disk ") else l) for l in ls]' run-all-planted.sh
cp -- "$T11_REC" "$T/plant-t11_record.txt"
got=$(cd "$H/repo" && env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$RUNABS/plant-t11_record.txt" bash --norc \
      "$RUNABS/run-rec-planted.sh" < /dev/null 2>&1)
expect planted_t11_record 'STOPPED: the build record does not end with build_t11b=OK$' "$(printf '%s\n' "$got" | tail -n 1)"

echo "== part 3: build-t11b.sh's lines that T-11's try ran on planted inputs, against build-t11.sh's"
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
print("   build-t11.sh lines %d-%d and build-t11b.sh lines %d-%d (mkqnximage_cmd .. policy_compiled): %s; sha256 %s"
      % (oa + 1, ob + 1, na + 1, nb + 1, "same" if ot == nt else "differ", hashlib.sha256(nt.encode()).hexdigest()))
print("polcheck_lines=" + ("same" if ot == nt else "differ"))
ta, tt, tend = trial(new)
print("   build-t11b.sh lines %d-%d (the trial block): sha256 %s, last line %r" % (ta + 1, ta + 177,
      hashlib.sha256(tt.encode()).hexdigest(), tend))
print("trial_block_sha256=" + hashlib.sha256(tt.encode()).hexdigest())
print("trial_block_end=" + tend)
' docs/evidence/T-11/build-t11.sh "$E/build-t11b.sh" < /dev/null > "$T/part3.txt" 2>&1 || stop "part 3's lines were not found"
grep '^   ' "$T/part3.txt"
expect polcheck_lines_same '^same$' "$(sed -n 's/^polcheck_lines=//p' "$T/part3.txt")"
expect trial_block_bytes '^f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451$' "$(sed -n 's/^trial_block_sha256=//p' "$T/part3.txt")"
expect trial_block_end '^}$' "$(sed -n 's/^trial_block_end=//p' "$T/part3.txt")"
expect t11_try_part3 '^10 none$' "$(sed -n '/^== part 3/,/^== part 4/p' docs/evidence/T-11/step4/try.txt | grep -c 'match=yes') $(sed -n 's/^   expectations not met: //p' docs/evidence/T-11/step4/try.txt)"

echo "== part 4: scripts up to their first refusal, and the block"
mkdir -p -- "$T/home-empty"
EH=$PWD/$T/home-empty
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t11b.sh" < /dev/null 2>&1)
expect build_no_argument '^build-t11b: STOPPED: usage: bash docs/evidence/T-11b/build-t11b.sh <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/build-t11b.sh" HEAD < /dev/null 2>&1)
expect build_head_dirty '^build-t11b: STOPPED: the repository has changes: commit or remove them first$' "$(printf '%s\n' "$got" | tail -n 1)"
variant() {   # variant NAME WANT_REGEX PYTHON_CODE: a clone of <trial-home>/repo with one committed change (the code runs
  # in the clone's root), then build-t11b.sh HEAD there with the stand-ins and an empty HOME of its own
  local v=$PWD/$T/variant-$1
  gitx -c advice.detachedHead=false clone -q --no-hardlinks "$H/repo" "$v/repo" || stop "variant $1: clone failed"
  ( cd "$v/repo" && python3 -I -B -c "$3" < /dev/null ) || stop "variant $1: the change failed"
  gitx -C "$v/repo" add -A || stop "variant $1: git add failed"
  gitx -C "$v/repo" -c user.name=t11b-try -c user.email=t11b-try@invalid commit -q -m "try-t11b variant $1" \
    || stop "variant $1: commit failed"
  mkdir -p -- "$v/home"
  got=$(cd "$v/repo" && env -i "HOME=$v/home" "PATH=$QH/usr/bin:/usr/bin:/bin" "QNX_HOST=$QH" "QNX_TARGET=$QT" \
        "QNX_CONFIGURATION=$H/sdp/config" "QNX_CONFIGURATION_EXCLUSIVE=$H/sdp/config" \
        timeout 120 bash --norc docs/evidence/T-11b/build-t11b.sh HEAD < /dev/null 2>&1)
  expect "variant_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
  expect "variant_$1_home_empty" '^0$' "$(find "$v/home" -mindepth 1 | wc -l)"
}
variant policy_no_t11_line "^build-t11b: STOPPED: target/secpol/lab-policy.txt's last line is not T-11's part's statement$" 'p = "target/secpol/lab-policy.txt"
t = open(p).read().split("\n")
assert t[-1] == "" and t[-2] == "allow_attach default { /dev/sim/scan };"
open(p, "w").write("\n".join(t[:-2]) + "\n")'
variant fixtures_t11b_four '^build-t11b: STOPPED: target/tests/fixtures-t11b is not three files$' 'open("target/tests/fixtures-t11b/x.scn", "w").write("name=x\n")'
variant no_reject_probe '^build-t11b: STOPPED: target/tests/reject_probe.c is not tracked at HEAD \(or is empty\)$' 'import os
os.remove("target/tests/reject_probe.c")'
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t11b-run.sh" t11-2d < /dev/null 2>&1)
expect run_wrong_image '^t11b-run: STOPPED: usage: bash docs/evidence/T-11b/t11b-run.sh t11b$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/t11b-run.sh" t11b < /dev/null 2>&1)
expect run_no_record '^t11b-run: STOPPED: no build record ~/t11b-scratch/step5/records/build-t11b.txt \(run build-t11b.sh first\)$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$EH" PATH=/usr/bin:/bin bash --norc "$E/block-t11b.sh" < /dev/null 2>&1)
rc=$?
printf '%s\n' "$got" | sed 's/^/      /' | scrub
expect block_refused '^== block-t11b summary: t11b-run 1:t11b exit=1$' "$(printf '%s\n' "$got" | grep '^== block-t11b summary')"
expect block_rc '^1$' "$rc"
expect empty_home_still_empty '^0$' "$(find "$T/home-empty" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t11b-scratch failed"
echo "   the owner's ~/t11b-scratch now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"
bf=$E/block-t11b.sh
u=$(sed -n 's/^# uses: docs\/evidence\/T-11b\/t11b-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$bf")
expect block_uses_hash "^$(sha256sum "$E/t11b-run.sh" | cut -d' ' -f1)\$" "$u"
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
cp -a -- "$I/fixtures" "$I/fixtures-t11b" "$I/profile" "$AD/"
python3 -I -B -c 'import sys
t = open(sys.argv[1], encoding="utf-8").read()
if t.count("\nD=/data/crashlab\n") != 1:
    sys.exit("not one line D=/data/crashlab")
open(sys.argv[2], "w", encoding="utf-8").write(t.replace("\nD=/data/crashlab\n", "\nD=" + sys.argv[3] + "\n"))
' "$I/autorun.sh" "$T/autorun-copy.sh" "$AD" < /dev/null || stop "the autorun copy failed"
echo "   autorun-copy.sh: the staged autorun (sha256 $(sha256sum "$I/autorun.sh" | cut -d' ' -f1)) with its line D=/data/crashlab as D=<guest>; sha256 of the copy not kept (it holds a path)"
expect autorun_copy_diff '^1$' "$(diff "$I/autorun.sh" "$T/autorun-copy.sh" | grep -c '^>')"
ROWS="a-ref1:reference:fixtures-t11b/b-1d.scn a-ref2:reference:fixtures-t11b/b-2d.scn a-lb:logblock:fixtures-t11b/b-1d.scn p-5:contract_probe:fixtures-t11b/b-2d.scn flood:reject_probe:fixtures-t11b/b-flood.scn c-4:reference:fixtures/s1.scn"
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
say("done_lines", " ".join(l for l in L if l.startswith("=== CRASHLAB DONE")))
say("row_order", " ".join(l.split()[-1] for l in L if l.startswith("=== CRASHLAB BEGIN t11b_row ")))
ends = [l for l in L if l.startswith("=== CRASHLAB END t11b_row ")]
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
fx = sorted(k for k in d if k.startswith(("fixtures-t11b/", "fixtures/")))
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
def at(s):
    ix = [i for i, l in enumerate(L) if l == s or l.startswith(s + " ")]
    return ix[0] if len(ix) == 1 else -1
fb, fe = at("=== CRASHLAB BEGIN t11b_row flood"), at("=== CRASHLAB END t11b_row flood")
mb, me = at("=== CRASHLAB BEGIN t11b_mem flood"), at("=== CRASHLAB END t11b_mem flood rc=0")
first = min([i for i, l in enumerate(L) if l.startswith("--- sample ")] or [-1])
last = max([i for i, l in enumerate(L) if l.startswith("--- sample ")] or [-1])
say("mem_in_flood", "yes" if -1 not in (fb, fe, mb, me, first) and fb < mb < first <= last < me < fe else "no")
say("env_lines", "%d %d" % (L.count("secpolgenerate: absent"), L.count("flood:reject_probe:fixtures-t11b/b-flood.scn")))
say("last_line", L[-2] if L[-1] == "" else L[-1])
print("\n".join(out))
' "$T/autorun-run$1.txt" "$AD" "$ROWS" < /dev/null
}
v() { printf '%s\n' "$1" | sed -n "s/^$2=//p"; }
ALL_LABELS="a-ref1 a-ref2 a-lb p-5 flood c-4"
r1=$(autorun_run 1)
echo "   run 1 (every runner exits 0): exit=$r1; $(wc -l < "$T/autorun-run1.txt") lines, sha256 of the output not kept (it holds paths)"
c1=$(check_run 1)
printf '%s\n' "$c1" | sed 's/^/      /' | scrub
expect run1_exit '^0$' "$r1"
expect run1_done '^=== CRASHLAB DONE rc=0$' "$(v "$c1" done_lines)"
expect run1_row_order "^$ALL_LABELS\$" "$(v "$c1" row_order)"
expect run1_row_ends '^a-ref1:rc=0 a-ref2:rc=0 a-lb:rc=0 p-5:rc=0 flood:rc=0 c-4:rc=0$' "$(v "$c1" row_ends)"
expect run1_runner_argv '^same$' "$(v "$c1" runner_argv)"
expect run1_simd_sections '^6$' "$(v "$c1" simd_sections)"
expect run1_controller_dumps '^out/controller.flood.txt out/controller.p-5.txt$' "$(v "$c1" controller_dumps)"
expect run1_controller_bytes '^same$' "$(v "$c1" controller_dumps_bytes)"
expect run1_fixture_dumps '^fixtures-t11b/b-1d.scn fixtures-t11b/b-2d.scn fixtures-t11b/b-flood.scn fixtures/s1.scn$' "$(v "$c1" fixture_dumps)"
expect run1_fixture_bytes '^same$' "$(v "$c1" fixture_dumps_bytes)"
expect run1_bin_dumps '^same$' "$(v "$c1" bin_dumps)"
expect run1_mem_samples '^family=([2-9]|[1-9][0-9]) mem=([2-9]|[1-9][0-9]) none=0$' "$(v "$c1" mem_samples)"
expect run1_mem_pairs '^yes$' "$(m=$(v "$c1" mem_samples); f=${m#family=}; f=${f%% *}; g=${m#*mem=}; g=${g%% *}; [ "$f" = "$g" ] && echo yes || echo no)"
expect run1_mem_in_flood '^yes$' "$(v "$c1" mem_in_flood)"
expect run1_env_lines '^1 1$' "$(v "$c1" env_lines)"
expect run1_last_line "^STAND_IN_SHUTDOWN " "$(v "$c1" last_line)"
for f in "$AD"/fixtures-t11b/*; do
  n=${f#"$AD"/}
  expect "run1_committed_$n" '^same$' "$(same "$f" "target/tests/$n")"
done
r2=$(autorun_run 2 STAND_IN_FAIL=flood STAND_IN_NO_SIMD=1)
echo "   run 2 (flood's runner, in the background, exits 1; pidin names no simd): exit=$r2; $(wc -l < "$T/autorun-run2.txt") lines"
c2=$(check_run 2)
printf '%s\n' "$c2" | sed 's/^/      /' | scrub
expect run2_done '^=== CRASHLAB DONE rc=1$' "$(v "$c2" done_lines)"
expect run2_row_order "^$ALL_LABELS\$" "$(v "$c2" row_order)"
expect run2_row_ends '^a-ref1:rc=0 a-ref2:rc=0 a-lb:rc=0 p-5:rc=0 flood:rc=1 c-4:rc=0$' "$(v "$c2" row_ends)"
expect run2_runner_argv '^same$' "$(v "$c2" runner_argv)"
expect run2_mem_samples '^family=([2-9]|[1-9][0-9]) mem=0 none=([2-9]|[1-9][0-9])$' "$(v "$c2" mem_samples)"
expect run2_mem_in_flood '^yes$' "$(v "$c2" mem_in_flood)"
r3=$(autorun_run 3 STAND_IN_FAIL=a-lb)
echo "   run 3 (a-lb's runner, in the foreground, exits 1): exit=$r3; $(wc -l < "$T/autorun-run3.txt") lines"
c3=$(check_run 3)
printf '%s\n' "$c3" | sed 's/^/      /' | scrub
expect run3_done '^=== CRASHLAB DONE rc=1$' "$(v "$c3" done_lines)"
expect run3_row_ends '^a-ref1:rc=0 a-ref2:rc=0 a-lb:rc=1 p-5:rc=0 flood:rc=0 c-4:rc=0$' "$(v "$c3" row_ends)"
expect run3_last_line "^STAND_IN_SHUTDOWN " "$(v "$c3" last_line)"

echo "== summary"
echo "   expectations not met:${failed:- none}"
echo "try-t11b: $n_ok of $n_all tries gave the line they should"

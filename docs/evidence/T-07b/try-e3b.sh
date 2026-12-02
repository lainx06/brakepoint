#!/bin/bash --norc
# try-e3b.sh: throwaway, not product code (T-07b NEXT 74 step 3; NEXT 75 step 3, R342). The builder's try of block B's scripts in the
# sandbox, never a record of a build or a boot (the owner's are). Usage (repository root):
#   bash --norc docs/evidence/T-07b/try-e3b.sh > docs/evidence/T-07b/stop1b-fix/try-e3b.txt 2>&1
# (stop 1b's records, docs/evidence/T-07b/stop1b/try-e3b.txt and try-build-e3b.txt, were made by it at 44cf489.)
# Part 1, the record (NEXT 69's try form, as docs/evidence/T-07b/try-fix1a.sh green): build-e3b.sh itself runs, whole
#   and unchanged, with HOME=<trial-home> (build/t07b/try-e3b/home), in a clone of this repository at <trial-home>/repo
#   at HEAD with the working tree's block B files committed in that clone only (build-e3b.sh, e3/e3-type-b.txt,
#   e3/e3_launch.c, e3/e3-type-a.txt), with stand-ins for the SDP programs it calls (docs/evidence/T-07b/fix1a/
#   sdp_stand_in.py as make, qcc, ntox86_64-gcc, dumpifs and mkqnximage). Its A2 files are copies of the SDP's own ham,
#   hamctrl and libham.so.2, so its A2 check runs on the real bytes. Every line of the record is what the build
#   script's own `rec` calls print; only values from the SDP's programs are stand-ins. The policy copy is never
#   compiled here: secpolcompile refuses in the sandbox (no licence), so whether the enforcing policy compiles is
#   UNVERIFIED until the owner's build (its mkqnximage compiles it; a refusal stops the build before any boot).
# Part 2, e3b-run.sh's checks on that record: its lines 43-63 (the record's checks and the disk check) and 43-69 (adding
#   the memory check and the image files' hashes), read from the file with the lines they need before them (17-35:
#   settings and functions; 39: N=$1 with $1=e3), under env -i with HOME=<trial-home>; then lines 43-56 (the record's
#   checks only) on planted copies of the record, each with one change, and on block A's trial record
#   (docs/evidence/T-07b/fix1a/green-build-e3a.txt), each of which must be refused.
# Part 3, R340's P1 and R342's two statements: build-e3b.sh's step-4 policy lines (from `lines_lab=` to the `policy_copy_lines` line, cut
#   from the build script by those first and last lines) on the committed e3-type-b.txt and on planted copies.
# Part 4, scripts up to their first refusal, and the block: build-e3b.sh with no argument (usage) and with HEAD under
#   env -i in this repository (refused: it has changes); e3b-run.sh with e3l (usage) and with e3 under an empty HOME
#   (refused: no build record), each with HOME=<trial-home>-empty (build/t07b/try-e3b/home-empty); the owner's
#   ~/t07b-scratch/e3b unchanged from the try's start (NEXT 75: the owner's failed build's folder stays until after
#   the hand-off, so the try runs beside it: a listing of every path's type, size, mode and mtime and every file's
#   SHA-256, made before part 1 and after part 4, must be equal; at 44cf489 the try refused to run beside it); no
#   script in the try gets the real HOME but run-block.sh --check-only; block-e3b.sh's `uses` hash equal to
#   e3b-run.sh's; tools/loop/run-block.sh --check-only (wanted: refused only for not being in _lead/APPROVED.txt).
# Part 5 (data): the record's line keys against block A's trial record's.
# Every child gets </dev/null; scratch only under build/t07b/try-e3b (a fixed path, removed first); the record is copied
# to docs/evidence/T-07b/stop1b-fix/try-build-e3b.txt (refused if it exists). Printed paths: <trial-home> for the trial's
# HOME, <repo> for the repository root, ~ for the real home folder (each replaced as data).
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "try-e3b: run me from the repository root"; exit 1; }
[ $# = 0 ] || { echo "try-e3b: usage: try-e3b.sh (no arguments)"; exit 1; }
E=docs/evidence/T-07b
HAMREC=$E/ham-install-20261201.txt
T=build/t07b/try-e3b
H=$PWD/$T/home
REAL_HOME=$HOME
REAL_TARGET=$REAL_HOME/qnx800/target/qnx
OUT=$E/stop1b-fix/try-build-e3b.txt
BLOCK_A_REC=$E/fix1a/green-build-e3a.txt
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
stop() { echo "try-e3b: STOPPED: $*" | scrub; exit 1; }

echo "try-e3b: HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-e3b.sh" | cut -d' ' -f1)"
for f in "$E/build-e3b.sh" "$E/e3b-run.sh" "$E/block-e3b.sh" "$E/e3/e3-type-b.txt" "$E/e3/e3_launch.c" \
         "$E/e3/e3-type-a.txt" "$E/read-stop.md" target/secpol/lab-policy.txt "$HAMREC" "$E/fix1a/sdp_stand_in.py" \
         "$BLOCK_A_REC"; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
OWNER_S=$REAL_HOME/t07b-scratch/e3b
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
snap_before=$(snap) || stop "the listing of ~/t07b-scratch/e3b failed"
echo "   the owner's ~/t07b-scratch/e3b at the start: $snap_before"
mkdir -p -- build/t07b "$E/stop1b-fix"
rm -rf -- "${T:?}"
mkdir -p -- "$H"

echo "== part 1: the record, from build-e3b.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
TRIAL_FILES=("$E/build-e3b.sh" "$E/e3/e3-type-b.txt" "$E/e3/e3_launch.c" "$E/e3/e3-type-a.txt")
for f in "${TRIAL_FILES[@]}"; do cp -- "$f" "$H/repo/$f"; done
gitx -C "$H/repo" add -- "${TRIAL_FILES[@]}" || stop "git add failed"
gitx -C "$H/repo" -c user.name=t07b-try -c user.email=t07b-try@invalid commit -q \
  -m "try-e3b: the working tree's block B files (this clone only)" || stop "commit failed"
for f in "${TRIAL_FILES[@]}"; do cmp -s -- "$f" "$H/repo/$f" || stop "the clone's $f is not the working tree's"; done
echo "   <trial-home>/repo at a commit of this clone only (HEAD + ${TRIAL_FILES[*]}), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
QH=$H/sdp/host/linux/x86_64
QT=$H/sdp/target/qnx
mkdir -p -- "$QH/usr/bin" "$H/sdp/host/common/bin" "$QT/x86_64/usr/sbin" "$QT/x86_64/usr/lib" "$H/sdp/config"
for p in usr/bin/make usr/bin/qcc usr/bin/ntox86_64-gcc usr/bin/dumpifs ../../common/bin/mkqnximage; do
  install -m 755 -- "$E/fix1a/sdp_stand_in.py" "$QH/$p"
done
for p in x86_64/usr/sbin/ham x86_64/usr/sbin/hamctrl x86_64/usr/lib/libham.so.2; do
  cp -- "$REAL_TARGET/$p" "$QT/$p"
  echo "   A2 input: a copy of the SDP's $p, sha256 $(sha256sum "$QT/$p" | cut -d' ' -f1)"
done
( cd "$H/repo" && env -i HOME="$H" PATH="$QH/usr/bin:/usr/bin:/bin" QNX_HOST="$QH" QNX_TARGET="$QT" \
    QNX_CONFIGURATION="$H/sdp/config" QNX_CONFIGURATION_EXCLUSIVE="$H/sdp/config" \
    timeout 600 bash --norc docs/evidence/T-07b/build-e3b.sh HEAD ) < /dev/null > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-e3b.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
S=$H/t07b-scratch/e3b
REC=$S/records/build-e3b.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_e3b=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its e3_part, secpol and mkqnximage lines:"
grep -n -E '^(e3_part|e3_secpol|e3_mkqnximage_args|policy_copy_lines|a2_sdp|trial=)' "$REC" | sed 's/^/      /' | scrub
expect a2_line_alone '^1$' "$(grep -c -x 'a2_sdp=PASS' "$REC")"
expect trial_same '^1$' "$(grep -c -x 'trial=SAME' "$REC")"
expect e3_secpol_secure '^1 1$' "$(grep -c -x 'e3_secpol=secure' "$REC") $(grep -c '^e3_secpol=' "$REC")"
expect e3_mkqnximage_secure '^1 0$' "$(grep '^e3_mkqnximage_args=' "$REC" | grep -c -e ' --secpol=secure ') $(grep -c -e '--secpol=open' "$REC")"
expect e3_part_line '^1$' "$(grep -c -x "e3_part=R340's P1 and R342's two statements: $E/e3/e3-type-b.txt lines 8-45 = $E/read-stop.md lines 159-196, lines 46-47 = R342's; statements: 39 lines" "$REC")"
expect e3_part_checks_line '^1$' "$(grep -c -x "e3_part_checks=types default__ham and default__ham__run, R340's three derive rules, no rule on default or default__ctl, a plant device only in R342's two statements" "$REC")"
expect policy_copy_lines '^1$' "$(grep -c -x "policy_copy_lines=548 lab_lines=501 (the lab's file byte for byte, then $E/e3/e3-type-b.txt)" "$REC")"
POL=$S/image-e3/stage/policy.txt
expect staged_policy_is_lab_then_p1 '^same$' "$(cmp -s -- "$POL" <(cat target/secpol/lab-policy.txt "$E/e3/e3-type-b.txt") && echo same || echo differs)"
expect staged_image_name '^e3$' "$(od -An -c "$S/image-e3/stage/e3/image" | tr -s ' ' | sed 's/^ //;s/ $//;s/ //g;s/\\n$//')"
expect staged_rows '^same$' "$(cmp -s -- "$S/image-e3/stage/e3/rows.txt" "$E/e3/rows-e3.txt" && echo same || echo differs)"
expect staged_e3_launch_src '^same$' "$(cmp -s -- "$S/clone-ref/$E/e3/e3_launch.c" "$E/e3/e3_launch.c" && echo same || echo differs)"
expect statements_r342 '^2$' "$(grep -c -x -F -e 'allow default__ham default:sim_motor { write };' -e 'allow default__ham__run default:sim_motor { write };' "$S/driver/e3-part-statements.txt")"
expect statements_file '^same$' "$(diff -q <(grep -v -E '^[[:space:]]*(#|$)' "$E/e3/e3-type-b.txt" | sed -E 's/[[:space:]]*#.*$//') "$S/driver/e3-part-statements.txt" > /dev/null && echo same || echo differs)"
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: e3b-run.sh's checks on the record (lines read from the file)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
want = {17: "set -uo pipefail", 35: "}", 39: "N=$1", 69: "done"}
for n, w in want.items():
    if lines[n - 1] != w:
        sys.exit("line %d is not %r" % (n, w))
if not lines[42].startswith("[ -s \"$B\" ]") or not lines[62].startswith("[ \"$avail_kb\" -ge") \
        or not lines[55].startswith("[ \"$(grep -c " + chr(39) + "^trial=" + chr(39) + " \"$B\")\" = 1 ]"):
    sys.exit("lines 43, 56 or 63 are not the expected ones")
for hi, name in ((63, "e3b-43-63.sh"), (69, "e3b-43-69.sh")):
    body = lines[16:35] + ["set -- e3", lines[38]] + lines[42:hi] + ["say \"checks passed (lines 43-%d)\"" % hi]
    open(sys.argv[2] + "/" + name, "w", encoding="utf-8").write("\n".join(body) + "\n")
body = lines[16:35] + ["set -- e3", lines[38], "B=$PLANT"] + lines[42:56] + ["say \"checks passed (lines 43-56)\""]
open(sys.argv[2] + "/e3b-43-56-planted.sh", "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/e3b-run.sh" "$T" < /dev/null || stop "e3b-run.sh's lines are not the expected ones"
for hi in 63 69; do
  echo "   e3b-43-$hi.sh: lines 17-35, 'set -- e3', 39, 43-$hi of e3b-run.sh and a last say; sha256 $(sha256sum "$T/e3b-43-$hi.sh" | cut -d' ' -f1)"
  got=$(env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$T/e3b-43-$hi.sh" < /dev/null 2>&1)
  rc=$?
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  echo "      rc=$rc"
  expect "e3b_43_$hi" '^e3b-run: checks passed' "$(printf '%s\n' "$got" | tail -n 1)"
done
echo "   e3b-43-56-planted.sh: lines 17-35, 'set -- e3', 39, 'B=\$PLANT', 43-56 and a last say; sha256 $(sha256sum "$T/e3b-43-56-planted.sh" | cut -d' ' -f1)"
plant() {   # plant NAME WANT_REGEX PYTHON_EXPR_ON_LINES: a copy of the record changed by the expression, then the checks
  python3 -I -B -c 'import sys
ls = open(sys.argv[1], encoding="utf-8").read().rstrip("\n").split("\n")
new = eval(sys.argv[3])   # the expressions are this script'"'"'s own literals, never read from a file
if sys.argv[4] != "unchanged_copy" and new == ls:
    sys.exit("the plant changed nothing")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(new) + "\n")' "$REC" "$T/plant-$1.txt" "$3" "$1" < /dev/null \
    || stop "plant $1 failed"
  got=$(env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$PWD/$T/plant-$1.txt" bash --norc "$T/e3b-43-56-planted.sh" < /dev/null 2>&1)
  expect "planted_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
plant unchanged_copy '^e3b-run: checks passed' 'ls'
plant secpol_open 'STOPPED: the build record does not name e3.s policy mode \(secure\)' '[("e3_secpol=open" if l == "e3_secpol=secure" else l) for l in ls]'
plant secpol_two 'STOPPED: the build record does not name e3.s policy mode \(secure\)' '[x for l in ls for x in ([l, "e3_secpol=open"] if l == "e3_secpol=secure" else [l])]'
plant build_e3a_last 'STOPPED: the build record does not end with build_e3b=OK' 'ls[:-1] + ["build_e3a=OK"]'
plant build_ok_not_last 'STOPPED: build_e3b=OK is not the build record.s last line' 'ls + ["finished again"]'
plant trial_differs 'STOPPED: the build record.s unchanged-image trial did not give trial=SAME' '[("trial=DIFFERS" if l == "trial=SAME" else l) for l in ls]'
plant no_e3_part 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[l for l in ls if not l.startswith("e3_part=")]'
plant e3_part_type_a 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[l.replace("e3-type-b.txt", "e3-type-a.txt") if l.startswith("e3_part=") else l for l in ls]'
plant e3_part_other_lines 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[l.replace("lines 159-196", "lines 159-195") if l.startswith("e3_part=") else l for l in ls]'
plant no_e3_part_checks 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[l for l in ls if not l.startswith("e3_part_checks=")]'
plant e3_part_stop1b_form 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[(l.replace("R340\x27s P1 and R342\x27s two statements: ", "R340\x27s P1: ").replace(", lines 46-47 = R342\x27s", "") if l.startswith("e3_part=") else l) for l in ls]'
plant two_e3_part 'STOPPED: the build record does not name R340.s P1 and R342.s two statements \(one e3_part= line, one e3_part_checks=\)$' '[x for l in ls for x in ([l, l] if l.startswith("e3_part=") else [l])]'
plant no_a2 'STOPPED: the build record has no a2_sdp=PASS line' '[l for l in ls if l != "a2_sdp=PASS"]'
plant controller_other 'STOPPED: the build record does not name e3.s controller reference' '[("e3_controller=hog" if l == "e3_controller=reference" else l) for l in ls]'
cp -- "$BLOCK_A_REC" "$T/plant-block_a_record.txt"
got=$(env -i HOME="$H" PATH=/usr/bin:/bin PLANT="$PWD/$T/plant-block_a_record.txt" bash --norc "$T/e3b-43-56-planted.sh" < /dev/null 2>&1)
expect planted_block_a_record 'STOPPED: the build record does not end with build_e3b=OK' "$(printf '%s\n' "$got" | tail -n 1)"

echo "== part 3: R340's P1 and R342's check, cut from build-e3b.sh, on the committed part and planted copies"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
a = [i for i, l in enumerate(lines) if l == "lines_lab=$(wc -l < \"$C/target/secpol/lab-policy.txt\")"]
b = [i for i, l in enumerate(lines) if l.startswith("rec \"policy_copy_lines=")]
if len(a) != 1 or len(b) != 1 or b[0] < a[0]:
    sys.exit("not one first and one last line")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines[a[0]:b[0] + 1]) + "\n")
print("   p1check: build-e3b.sh lines %d-%d" % (a[0] + 1, b[0] + 1))
' "$E/build-e3b.sh" "$T/p1check.sh" < /dev/null || stop "the P1 lines were not found"
echo "   p1check.sh sha256 $(sha256sum "$T/p1check.sh" | cut -d' ' -f1)"
P1ABS=$PWD/$T/p1check.sh
p1() {   # p1 NAME WANT_REGEX PYTHON_EXPR_ON_LINES: the check on a copy of e3-type-b.txt changed by the expression
  local d=$T/p1-$1
  mkdir -p -- "$d/C/target/secpol" "$d/C/$E/e3" "$d/O"
  cp -- target/secpol/lab-policy.txt "$d/C/target/secpol/lab-policy.txt"
  cp -- "$E/read-stop.md" "$d/C/$E/read-stop.md"
  python3 -I -B -c 'import sys
ls = open(sys.argv[1], encoding="utf-8").read().split("\n")
new = eval(sys.argv[3])   # the expressions are this script'"'"'s own literals, never read from a file
if sys.argv[4] != "real" and new == ls:
    sys.exit("the plant changed nothing")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(new))' "$E/e3/e3-type-b.txt" "$d/C/$E/e3/e3-type-b.txt" "$3" "$1" \
    < /dev/null || stop "p1 plant $1 failed"
  got=$(cd "$d" && env -i PATH=/usr/bin:/bin bash --norc -c 'set -u
C=$PWD/C; O=$PWD/O; TYPE_SRC=docs/evidence/T-07b/e3/e3-type-b.txt; P1_SRC=docs/evidence/T-07b/read-stop.md
stop() { echo "STOP: $*"; exit 1; }
rec() { echo "REC: $*"; }
filerec() { :; }
[ -f "$1" ] && [ -s "$1" ] || { echo "P1CHECK HARNESS: no p1check.sh at $1"; exit 3; }
. "$1" || { echo "P1CHECK HARNESS: sourcing p1check.sh failed"; exit 3; }
echo "P1CHECK PASSED"' _ "$P1ABS" < /dev/null 2>&1)
  printf '%s\n' "$got" | sed 's/^/      /'
  expect "p1_$1" "$2" "$(printf '%s\n' "$got" | tail -n 1)"
}
p1 real '^P1CHECK PASSED$' 'ls'
W47='^STOP: .*e3-type-b.txt has not 47 lines, or its lines 8-45 are not .*read-stop.md lines 159-196 \(R340.s P1\)$'
W4647='^STOP: .*e3-type-b.txt.s lines 46-47 are not R342.s two statements, each with a comment naming R342$'
p1 p1_byte "$W47" '[(l.replace("setuid:1000", "setuid:0") if i == 15 else l) for i, l in enumerate(ls)]'
p1 p1_last_line_dropped "$W47" 'ls[:44] + ls[45:]'
p1 r342_line_dropped "$W47" 'ls[:46] + ls[47:]'
p1 r342_extra_line "$W47" 'ls[:47] + ["allow default__ham default:sim_ctl { write }; # R342"] + ls[47:]'
p1 r342_no_comment "$W4647" '[("allow default__ham default:sim_motor { write };" if i == 45 else l) for i, l in enumerate(ls)]'
p1 r342_comment_other "$W4647" '[(l.replace("R342", "R340") if i == 45 else l) for i, l in enumerate(ls)]'
p1 r342_other_device "$W4647" '[(l.replace("sim_motor", "sim_ctl") if i == 46 else l) for i, l in enumerate(ls)]'
p1 r342_on_default "$W4647" '[(l.replace("allow default__ham ", "allow default ") if i == 45 else l) for i, l in enumerate(ls)]'
p1 r342_more_rights "$W4647" '[(l.replace("{ write }", "{ read write }") if i == 46 else l) for i, l in enumerate(ls)]'
p1 r342_swapped "$W4647" 'ls[:45] + [ls[46], ls[45]] + ls[47:]'
p1 header_rule_on_default '^STOP: the E3 part has a rule whose subject is default or default__ctl$' '[("allow default self:ability { nonroot };" if i == 2 else l) for i, l in enumerate(ls)]'
p1 header_rule_on_ctl '^STOP: the E3 part has a rule whose subject is default or default__ctl$' '[("allow default__ctl self:ability {" if i == 2 else ("    nonroot };" if i == 3 else l)) for i, l in enumerate(ls)]'
p1 header_extra_derive '^STOP: the E3 part has a type or derive_type statement other than R340.s five$' '[("derive_type default__ham__run x default__ctl;" if i == 2 else l) for i, l in enumerate(ls)]'
p1 header_device '^STOP: the E3 part names a plant device outside R342.s two statements$' '[("# /dev/sim/motor" if i == 2 else l) for i, l in enumerate(ls)]'
p1 header_statement_device '^STOP: the E3 part names a plant device outside R342.s two statements$' '[("allow default__ham default:sim_ctl { write };" if i == 2 else l) for i, l in enumerate(ls)]'
p1 header_sim_other '^STOP: the E3 part.s statements name a plant device other than in R342.s two statements$' '[("allow default__ham default:sim_trace { read };" if i == 2 else l) for i, l in enumerate(ls)]'

echo "== part 4: scripts up to their first refusal, and the block"
mkdir -p -- "$T/home-empty"
got=$(env -i HOME="$PWD/$T/home-empty" PATH=/usr/bin:/bin bash --norc "$E/build-e3b.sh" < /dev/null 2>&1)
expect build_no_argument '^build-e3b: STOPPED: usage: bash docs/evidence/T-07b/build-e3b.sh <commit>$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$PWD/$T/home-empty" PATH=/usr/bin:/bin bash --norc "$E/build-e3b.sh" HEAD < /dev/null 2>&1)
expect build_head_dirty '^build-e3b: STOPPED: the repository has changes: commit or remove them first$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$PWD/$T/home-empty" PATH=/usr/bin:/bin bash --norc "$E/e3b-run.sh" e3l < /dev/null 2>&1)
expect run_wrong_image '^e3b-run: STOPPED: usage: bash docs/evidence/T-07b/e3b-run.sh e3$' "$(printf '%s\n' "$got" | tail -n 1)"
got=$(env -i HOME="$PWD/$T/home-empty" PATH=/usr/bin:/bin bash --norc "$E/e3b-run.sh" e3 < /dev/null 2>&1)
expect run_no_record '^e3b-run: STOPPED: no build record ~/t07b-scratch/e3b/records/build-e3b.txt \(run build-e3b.sh first\)$' "$(printf '%s\n' "$got" | tail -n 1)"
expect empty_home_still_empty '^0$' "$(find "$T/home-empty" -mindepth 1 | wc -l)"
snap_after=$(snap) || stop "the listing of ~/t07b-scratch/e3b failed"
echo "   the owner's ~/t07b-scratch/e3b now: $snap_after"
expect owner_scratch_unchanged '^same$' "$([ "$snap_after" = "$snap_before" ] && echo same || echo differs)"
u=$(sed -n 's/^# uses: docs\/evidence\/T-07b\/e3b-run.sh \([0-9a-f]\{64\}\)$/\1/p' "$E/block-e3b.sh")
expect uses_hash "^$(sha256sum "$E/e3b-run.sh" | cut -d' ' -f1)\$" "$u"
expect block_timeout '^1800$' "$(sed -n 's/^# timeout: \([0-9]*\)$/\1/p' "$E/block-e3b.sh")"
env -i HOME="$REAL_HOME" PATH=/usr/bin:/bin timeout 60 tools/loop/run-block.sh --check-only "$E/block-e3b.sh" < /dev/null > "$T/check-only.txt" 2>&1
echo "   run-block.sh --check-only: rc=$?"
scrub < "$T/check-only.txt" | sed 's/^/     /'
expect check_only_refusals '^1$' "$(grep -c '^REFUSED' "$T/check-only.txt")"
expect check_only_reason 'is not listed in _lead/APPROVED.txt' "$(grep '^REFUSED' "$T/check-only.txt")"

echo "== part 5 (data): the record's line keys against block A's trial record ($BLOCK_A_REC)"
python3 -I -B -c 'import difflib, re, sys
def keys(p):
    out = []
    for l in open(p, encoding="utf-8").read().rstrip("\n").split("\n"):
        pre = ""
        if l.startswith("ref: "):
            pre, l = "ref: ", l[5:]
        m = re.match(r"(file \S+|cmd [^:]+:|rc [^=]+|tool|a2_sdp [^ =]+|[^ =]+)", l)
        out.append(pre + (m.group(1) if m else l))
    return out
a, b = keys(sys.argv[1]), keys(sys.argv[2])
print("   block A trial record %d keys, this record %d keys; differing keys (- block A, + block B):" % (len(a), len(b)))
for d in difflib.unified_diff(a, b, lineterm="", n=0):
    if not d.startswith(("---", "+++", "@@")):
        print("      " + d)' "$BLOCK_A_REC" "$REC" < /dev/null

echo "== summary"
echo "   expectations not met:${failed:- none}"
echo "try-e3b: $n_ok of $n_all tries gave the line they should"

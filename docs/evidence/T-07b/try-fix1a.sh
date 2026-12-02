#!/bin/bash --norc
# try-fix1a.sh: throwaway, not product code (T-07b NEXT 69 step 2: "a try, red then green"). The builder's try in the
# sandbox, never a record of a build or a boot (the owner's are). Usage (repository root):
#   bash --norc docs/evidence/T-07b/try-fix1a.sh red   > docs/evidence/T-07b/fix1a/try-red.txt 2>&1
#   bash --norc docs/evidence/T-07b/try-fix1a.sh green > docs/evidence/T-07b/fix1a/try-green.txt 2>&1
# red tries build-e3a.sh as committed at 4b6d591 (the script the owner ran for block A); green tries the working
# tree's build-e3a.sh (NEXT 69 step 1). Both modes make the same tries with the same wanted results (the fixed
# behaviour), so red shows which of them the old script fails; the red set is predicted below before any run.
# Part 1, the record: build-e3a.sh itself runs, whole and unchanged, with HOME=<trial-home>
#   (build/t07b/fix1a-<mode>/home), in a clone of this repository at <trial-home>/repo (red: at 4b6d591; green: at
#   HEAD with the working tree's build-e3a.sh committed in that clone only), and with stand-ins for the SDP programs it
#   calls (docs/evidence/T-07b/fix1a/sdp_stand_in.py as make, qcc, ntox86_64-gcc, dumpifs and mkqnximage under
#   <trial-home>/sdp/host). Its A2 files are copies of the SDP's own ham, hamctrl and libham.so.2 (under
#   <trial-home>/sdp/target), so its A2 check runs on the real bytes. So every line of the record is what the build
#   script's own `rec` calls print; only the values that come from the SDP's programs are stand-ins. The build runs
#   under env -i with the SDP's four variable names set to those folders, as the owner's shell has them after
#   qnxsdp-env.sh. In the record, `~` is <trial-home> (the build script writes its HOME as ~).
# Part 2, e3a-run.sh's checks on that record: its lines 42-58 (NEXT 69's range), read from the file with the lines
#   they need before them (16-34: settings and functions; 38: N=$1 with $1=e3l), run under env -i with
#   HOME=<trial-home> from the repository root (they read locks/); then the same with lines 42-64 (adding line 59's
#   memory check and lines 60-64's check of the record's three image file lines: a stricter try than NEXT 69 names).
#   learned.py's own build-record checks (its lines 220-224, read from the file) on the same record (stricter too).
# Part 3, hamline: build-e3a.sh's A2 reader (the function, cut from the build script under test by its first and last
#   lines) on the committed record's lines 51, 53 and 47, on the `/`-form record as committed at 4b6d591 (old sha256
#   d1f96887...), and on planted lines (each form it must take or refuse).
# Part 4: the record's line keys against the owner's block A build record (~/t07b-scratch/e3a/records/build-e3a.txt,
#   sha256 2aa13f65... in NEXT 69), when that file is there with that hash: the same keys in the same order, once a
#   line right after `a2_sdp=PASS` that holds the old explanation is set aside.
# Every child gets </dev/null; scratch only under build/t07b/fix1a-<mode> (a fixed path, removed first); the record is
# copied to docs/evidence/T-07b/fix1a/<mode>-build-e3a.txt (refused if it exists). Printed paths: <trial-home> for
# the trial's HOME, <repo> for the repository root, ~ for the real home folder (each replaced as data).
set -u
[ -f docs/tasks/T-07b.md ] && [ -d .git ] || { echo "try-fix1a: run me from the repository root"; exit 1; }
[ $# = 1 ] && { [ "$1" = red ] || [ "$1" = green ]; } || { echo "try-fix1a: usage: try-fix1a.sh red|green"; exit 1; }
mode=$1
E=docs/evidence/T-07b
RED_REV=4b6d591cee2684970a73e2f1f95f78d8fdc6d9ba
RUN_SHA=0e245f66001123f00ab8ae1415ec09cb7f73ae74ef0916986d7052d06cb2a5f8     # e3a-run.sh, unchanged (R335's listing)
BLOCK_SHA=161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36   # block-e3a.sh, unchanged
OWNER_REC_SHA=2aa13f6552393439ae8a2385dcbcb50ba208a11cfc78e7023f2ef9544d620ca7  # NEXT 69: the owner's block A record
HAMREC=$E/ham-install-20261201.txt
T=build/t07b/fix1a-$mode
H=$PWD/$T/home
REAL_HOME=$HOME
REAL_TARGET=$REAL_HOME/qnx800/target/qnx
OUT=$E/fix1a/$mode-build-e3a.txt
# the red set, predicted before the first run: the old script writes `a2_sdp=PASS (...)` on one line, and its hamline
# takes only the `/` form
PREDICTED_RED="a2_line_alone a2_note_next e3a_42_58 e3a_42_64 learned_220_224 hamline_committed_51 hamline_committed_53 hamline_committed_47 hamline_planted_tilde"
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
stop() { echo "try-fix1a: STOPPED: $*" | scrub; exit 1; }

echo "try-fix1a: mode=$mode HEAD=$(git rev-parse HEAD); script sha256 $(sha256sum "$E/try-fix1a.sh" | cut -d' ' -f1)"
echo "   predicted red set (red mode only): $PREDICTED_RED"
[ "$(sha256sum "$E/e3a-run.sh" | cut -d' ' -f1)" = "$RUN_SHA" ] || stop "e3a-run.sh is not the file R335 lists"
[ "$(sha256sum "$E/block-e3a.sh" | cut -d' ' -f1)" = "$BLOCK_SHA" ] || stop "block-e3a.sh is not the file R335 lists"
for f in "$E/e3a-run.sh" "$E/block-e3a.sh" "$HAMREC" "$E/fix1a/sdp_stand_in.py" "$E/e3/learned.py"; do
  echo "   $(sha256sum "$f")"
done
[ ! -e "$OUT" ] || stop "$OUT exists already"
mkdir -p -- build/t07b
rm -rf -- "${T:?}"
mkdir -p -- "$H"

# ---- the build script under test
if [ "$mode" = red ]; then
  git show "$RED_REV:$E/build-e3a.sh" > "$T/build-e3a.sh" || stop "no build-e3a.sh at $RED_REV"
else
  cp -- "$E/build-e3a.sh" "$T/build-e3a.sh"
fi
echo "   build-e3a.sh under test ($mode): sha256 $(sha256sum "$T/build-e3a.sh" | cut -d' ' -f1), $(wc -l < "$T/build-e3a.sh") lines"

echo "== part 1: the record, from build-e3a.sh's own run with stand-ins for the SDP's programs"
gitx() { env -i HOME="$H" PATH=/usr/bin:/bin /usr/bin/git "$@" < /dev/null; }
gitx clone -q --no-hardlinks "$PWD" "$H/repo" || stop "git clone failed"
if [ "$mode" = red ]; then
  gitx -C "$H/repo" checkout -q --detach "$RED_REV" || stop "checkout $RED_REV failed"
else
  gitx -C "$H/repo" checkout -q --detach "$(git rev-parse HEAD)" || stop "checkout HEAD failed"
  cp -- "$T/build-e3a.sh" "$H/repo/$E/build-e3a.sh"
  gitx -C "$H/repo" -c user.name=t07b-try -c user.email=t07b-try@invalid commit -q \
    -m "try-fix1a green: the working tree's build-e3a.sh (this clone only)" -- "$E/build-e3a.sh" || stop "commit failed"
fi
cmp -s -- "$T/build-e3a.sh" "$H/repo/$E/build-e3a.sh" || stop "the clone's build-e3a.sh is not the one under test"
echo "   <trial-home>/repo at $(gitx -C "$H/repo" rev-parse HEAD) (red: $RED_REV; green: a commit of this clone only), status lines: $(gitx -C "$H/repo" status --porcelain | wc -l)"
echo "   <trial-home>/repo's ham-install record sha256 $(sha256sum "$H/repo/$HAMREC" | cut -d' ' -f1)"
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
    timeout 600 bash --norc docs/evidence/T-07b/build-e3a.sh HEAD ) < /dev/null > "$T/build-out.txt" 2>&1
rc=$?
echo "   build-e3a.sh HEAD (in <trial-home>/repo, env -i, the stand-ins): rc=$rc; its output:"
sed 's/^/      /' "$T/build-out.txt" | scrub
REC=$H/t07b-scratch/e3a/records/build-e3a.txt
[ -s "$REC" ] || stop "no record"
expect build_rc '^0$' "$rc"
expect build_last_line '^build_e3a=OK$' "$(tail -n 1 "$REC")"
echo "   record: $(wc -l < "$REC") lines, sha256 $(sha256sum "$REC" | cut -d' ' -f1); its a2 lines and the line after them:"
grep -n -A1 '^a2_sdp' "$REC" | sed 's/^/      /' | scrub
expect a2_line_alone '^1$' "$(grep -c -x 'a2_sdp=PASS' "$REC")"
expect a2_note_next "^\(the three SDP files equal their lines of the owner's record; the staged copies are checked in step 5\)$" \
  "$(grep -x -A1 'a2_sdp=PASS' "$REC" | sed -n 2p)"
hp=$(grep -c -F -e "$REAL_HOME" -e "$PWD" "$REC")
expect record_no_real_path '^0$' "$hp"
cp -- "$REC" "$OUT"
cmp -s -- "$REC" "$OUT" || stop "the copy of the record differs"
echo "   copied to $OUT"

echo "== part 2: e3a-run.sh's checks on the record (lines read from the file)"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
want = {16: "set -uo pipefail", 34: "}", 38: "N=$1"}
for n, w in want.items():
    if lines[n - 1] != w:
        sys.exit("line %d is not %r" % (n, w))
if not lines[41].startswith("[ -s \"$B\" ]") or not lines[57].startswith("[ \"$avail_kb\" -ge") \
        or not lines[63] == "done":
    sys.exit("lines 42, 58 or 64 are not the ones NEXT 69 names")
for hi, name in ((58, "e3a-42-58.sh"), (64, "e3a-42-64.sh")):
    body = lines[15:34] + ["set -- e3l", lines[37]] + lines[41:hi] + ["say \"checks passed (lines 42-%d)\"" % hi]
    open(sys.argv[2] + "/" + name, "w", encoding="utf-8").write("\n".join(body) + "\n")
' "$E/e3a-run.sh" "$T" < /dev/null || stop "e3a-run.sh's lines are not the expected ones"
for hi in 58 64; do
  echo "   e3a-42-$hi.sh: lines 16-34, 'set -- e3l', 38, 42-$hi of e3a-run.sh and a last say; sha256 $(sha256sum "$T/e3a-42-$hi.sh" | cut -d' ' -f1)"
  got=$(env -i HOME="$H" PATH=/usr/bin:/bin bash --norc "$T/e3a-42-$hi.sh" < /dev/null 2>&1)
  rc=$?
  printf '%s\n' "$got" | sed 's/^/      /' | scrub
  echo "      rc=$rc"
  expect "e3a_42_$hi" '^e3a-run: checks passed' "$(printf '%s\n' "$got" | tail -n 1)"
  [ "$hi" = 58 ] && last58=$(printf '%s\n' "$got" | tail -n 1)
done
lg=$(python3 -I -B -c 'import sys, textwrap
src = open(sys.argv[1], encoding="utf-8").read().split("\n")
part = src[219:224]
if not part[0].strip().startswith("blines = ") or "a2_sdp=PASS" not in part[3]:
    sys.exit("learned.py lines 220-224 are not the build-record checks")
btext = open(sys.argv[2], encoding="utf-8").read()
env = {"btext": btext, "IMAGE": "e3l", "problems": []}
exec(textwrap.dedent("\n".join(part)), env)
print("problems=%r" % env["problems"])' "$E/e3/learned.py" "$REC" < /dev/null 2>&1)
expect learned_220_224 '^problems=\[\]$' "$lg"

echo "== part 3: hamline, the A2 reader of the build script under test"
python3 -I -B -c 'import sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
a = [i for i, l in enumerate(lines) if l.startswith("hamline() {")]
if len(a) != 1:
    sys.exit("not one hamline() line")
b = lines.index("}", a[0])
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines[a[0]:b + 1]) + "\n")
print("   hamline: lines %d-%d of the build script under test" % (a[0] + 1, b + 1))
' "$T/build-e3a.sh" "$T/hamline.sh" < /dev/null || stop "hamline not found"
echo "   hamline.sh sha256 $(sha256sum "$T/hamline.sh" | cut -d' ' -f1)"
ham() {   # ham RECORD LINE SUFFIX: hamline's output and status
  env -i PATH=/usr/bin:/bin bash --norc -c 'HAMREC=$1; . "$2"; hamline "$3" "$4"' _ "$1" "$T/hamline.sh" "$2" "$3" < /dev/null 2>&1
  echo "rc=$?"
}
git show "$RED_REV:$HAMREC" > "$T/ham-slash.txt"
echo "   the /-form record (at $RED_REV): sha256 $(sha256sum "$T/ham-slash.txt" | cut -d' ' -f1); the committed record: sha256 $(sha256sum "$HAMREC" | cut -d' ' -f1)"
for spec in "51 /target/qnx/x86_64/usr/sbin/ham" "53 /target/qnx/x86_64/usr/sbin/hamctrl" \
            "47 /target/qnx/x86_64/usr/lib/libham.so.2"; do
  set -- $spec
  want=$(sed -n "${1}p" "$HAMREC" | cut -c1-64)
  [ "$want" = "$(sed -n "${1}p" "$T/ham-slash.txt" | cut -c1-64)" ] || stop "line $1's hash differs between the two records"
  expect "hamline_committed_$1" "^$want rc=0\$" "$(ham "$HAMREC" "$1" "$2" | paste -s -d ' ')"
  expect "hamline_slash_$1" "^$want rc=0\$" "$(ham "$T/ham-slash.txt" "$1" "$2" | paste -s -d ' ')"
done
P=$(printf 'planted\n' | sha256sum | cut -d' ' -f1)
S=/target/qnx/x86_64/usr/sbin/ham
{
  echo "$P  ~/q/target/qnx/x86_64/usr/sbin/ham"            # 1 the ~/ form: taken
  echo "$P  /q/target/qnx/x86_64/usr/sbin/ham"             # 2 the / form: taken
  echo "$P  ~u/q/target/qnx/x86_64/usr/sbin/ham"           # 3 ~name/: refused
  echo "$P  q/target/qnx/x86_64/usr/sbin/ham"              # 4 relative: refused
  echo "$P  ~/q/target/qnx/x86_64/usr/sbin/hamctrl"        # 5 another file: refused
  echo "${P:0:63}  ~/q/target/qnx/x86_64/usr/sbin/ham"     # 6 63 hex digits: refused
  echo "$P ~/q/target/qnx/x86_64/usr/sbin/ham"             # 7 one space: refused
  echo "$P  ~/q/target/qnx/x86_64/usr/sbin/ham x"          # 8 a second word: refused
  echo "$P  ~~/q/target/qnx/x86_64/usr/sbin/ham"           # 9 two tildes: refused
} > "$T/ham-planted.txt"
expect hamline_planted_tilde "^$P rc=0\$" "$(ham "$T/ham-planted.txt" 1 "$S" | paste -s -d ' ')"
expect hamline_planted_slash "^$P rc=0\$" "$(ham "$T/ham-planted.txt" 2 "$S" | paste -s -d ' ')"
n=3
for name in tilde_name relative other_file short_hash one_space second_word two_tildes; do
  expect "hamline_planted_$name" '^rc=1$' "$(ham "$T/ham-planted.txt" "$n" "$S" | paste -s -d ' ')"
  n=$((n + 1))
done

echo "== part 4: the record's line keys against the owner's block A build record"
OWN=$REAL_HOME/t07b-scratch/e3a/records/build-e3a.txt
if [ -f "$OWN" ] && [ "$(sha256sum "$OWN" | cut -d' ' -f1)" = "$OWNER_REC_SHA" ]; then
  kc=$(python3 -I -B -c 'import re, sys
NOTE = "(the three SDP files equal their lines of the owner'"'"'s record; the staged copies are checked in step 5)"
def keys(p, drop_note):
    ls = open(p, encoding="utf-8").read().rstrip("\n").split("\n")
    out, dropped = [], 0
    for i, l in enumerate(ls):
        if drop_note and l == NOTE and i > 0 and ls[i - 1] == "a2_sdp=PASS":
            dropped += 1
            continue
        pre = ""
        if l.startswith("ref: "):
            pre, l = "ref: ", l[5:]
        m = re.match(r"(file \S+|cmd [^:]+:|rc [^=]+|tool|a2_sdp [^ =]+|[^ =]+)", l)
        out.append(pre + (m.group(1) if m else l))
    return out, len(ls), dropped
a, na, _ = keys(sys.argv[1], False)
b, nb, d = keys(sys.argv[2], True)
first = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), None)
print("owner_lines=%d trial_lines=%d note_lines_set_aside=%d keys_equal=%s%s" % (na, nb, d, "yes" if a == b else "no",
      "" if first is None else " first_difference_line=%d owner=%r trial=%r" % (first + 1, a[first], b[first])))' "$OWN" "$REC" < /dev/null 2>&1)
  expect record_keys_vs_owner 'keys_equal=yes' "$kc"
  o17=$(sed -n 17p "$OWN")
  if [ "$mode" = red ]; then
    expect red_a2_line_as_owner '^same$' "$([ "$(grep '^a2_sdp=PASS' "$REC")" = "$o17" ] && echo same || echo differs)"
  fi
else
  echo "   UNVERIFIED: the owner's record is not at ~/t07b-scratch/e3a/records/build-e3a.txt with sha256 $OWNER_REC_SHA; not compared"
fi

echo "== summary"
echo "   expectations not met:${failed:- none}"
if [ "$mode" = red ]; then
  echo "   red_set_as_predicted=$([ "$(printf '%s\n' $failed | sort | paste -s -d ' ')" = "$(printf '%s\n' $PREDICTED_RED | sort | paste -s -d ' ')" ] && echo yes || echo no)"
  echo "   red_reason_e3a_42_58=[$last58] owner_line=$([ "$last58" = 'e3a-run: STOPPED: the build record has no a2_sdp=PASS line' ] && echo yes || echo no)"
fi
echo "try-fix1a: $mode: $n_ok of $n_all tries gave the line they should"

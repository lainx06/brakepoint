#!/bin/bash
# docs/evidence/S-02/recheck/seed.sh: S-02 NEXT 44 (R306), shows recheck.sh's conditions failing once on planted
# differences (CLAUDE.md, T-01 M5). It runs this tree's recheck.sh, unchanged, in a scratch clone of HEAD whose one
# scratch commit holds that script and three planted records, with one more plant in the clone's object store:
#   P1 docs/evidence/S-02/e4/records.txt: one byte of line 50 changed (re-check 4's byte comparison; want
#      "e4-records.txt: DIFFERENT")
#   P2 docs/evidence/S-02/e6/redgreen.txt: its first "   Ran N tests in S.SSSs" line replaced by the text
#      "<duration line>", the mask's own replacement, so the masked texts are equal and only the count of duration
#      lines differs (want "e6-redgreen.txt: DIFFERENT" after a "committed 1 ..., re-made 2" line)
#   P3 docs/evidence/T-04f/verify-close.txt: line 2's "  a6 PASS  " made "  a6 FAIL  ", its totals line unchanged
#      (re-check 2's comparison past line 1 alone; want "recheck2=FAIL" with the two totals lines equal)
#   P4 an unreferenced loose object of garbage bytes in the clone's object store (re-check 1; want "recheck1=FAIL")
#   Not planted: e2/e2h.txt and e6/readout.txt (the controls; want SAME), and the owner's decode is not in the clone
#   (want the E7 line "the join is not re-made (INCONCLUSIVE)"); want "recheck4=FAIL".
# Run from the repository root:
#   bash docs/evidence/S-02/recheck/seed.sh > docs/evidence/S-02/recheck/seed.txt
# It writes only build/s02/recheck-seed/ (removed first, then made again) and its standard output. Every git and
# python3 call runs with an environment built for it (env -i, R282); the clone's own commit has the author "seed".
set -uo pipefail
[ -f docs/tasks/S-02.md ] && [ -d .git ] || { echo "seed: run it from the repository root" >&2; exit 1; }
root=$(pwd -P)
E=docs/evidence/S-02
W=build/s02/recheck-seed
C=$W/clone
g() { env -i PATH=/usr/bin:/bin LC_ALL=C git "$@" < /dev/null; }
sha() { sha256sum < "$1" | cut -c1-64; }
[ -s "$E/recheck/recheck.sh" ] || { echo "seed: no $E/recheck/recheck.sh" >&2; exit 1; }
[ -L "$W" ] && { echo "seed: $W is a symbolic link" >&2; exit 1; }
rm -rf -- "${W:?}"
mkdir -p -- "$W"

echo "# S-02 NEXT 44 (R306): recheck.sh on planted differences, written by $E/recheck/seed.sh (sha256" \
     "$(sha "$E/recheck/seed.sh")) at $(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD $(g -C "$root" rev-parse HEAD), in the" \
     "builder's sandbox; recheck.sh sha256 $(sha "$E/recheck/recheck.sh"); the clone is $W/clone, removed and made again"
echo "\$ git clone --quiet --no-hardlinks -- <repo> $C"
g clone --quiet --no-hardlinks -- "$root" "$C" || { echo "seed: the clone failed" >&2; exit 1; }
mkdir -p -- "$C/$E/recheck"
cp -- "$E/recheck/recheck.sh" "$C/$E/recheck/recheck.sh"
plant='
import sys
c = sys.argv[1]
def edit(path, fn):
    p = c + "/" + path
    lines = open(p, "rb").read().split(b"\n")
    i = fn(lines)
    open(p, "wb").write(b"\n".join(lines))
    print("  %s: line %d planted" % (path, i + 1))
def p1(lines):
    i = 49
    b = lines[i]
    lines[i] = b[:-1] + (b"Y" if b[-1:] == b"X" else b"X")
    return i
def p2(lines):
    at = [i for i, l in enumerate(lines) if l.startswith(b"   Ran ") and b" tests in " in l]
    if len(at) != 2:
        sys.exit("seed: e6/redgreen.txt does not hold two duration lines")
    lines[at[0]] = b"<duration line>"
    return at[0]
def p3(lines):
    if lines[1].count(b"  a6 PASS  ") != 1:
        sys.exit("seed: verify-close.txt line 2 does not hold one a6 PASS")
    lines[1] = lines[1].replace(b"  a6 PASS  ", b"  a6 FAIL  ")
    return 1
edit("docs/evidence/S-02/e4/records.txt", p1)
edit("docs/evidence/S-02/e6/redgreen.txt", p2)
edit("docs/evidence/T-04f/verify-close.txt", p3)
'
echo "\$ the plants P1-P3 (python3, in the clone's working tree)"
env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B -c "$plant" "$C" < /dev/null || { echo "seed: a plant failed" >&2; exit 1; }
g -C "$C" add -- "$E/recheck/recheck.sh" "$E/e4/records.txt" "$E/e6/redgreen.txt" docs/evidence/T-04f/verify-close.txt
g -C "$C" -c user.name=seed -c user.email=seed@example.invalid commit --quiet -m "seed: recheck.sh and plants P1-P3"
echo "\$ git -C $C show --stat --format='%h %s' HEAD"
g -C "$C" show --stat --format='%h %s' HEAD | sed 's/^/  /'
o=$C/.git/objects/ff/ffffffffffffffffffffffffffffffffffffff
printf 'garbage, not a git object\n' > "$o"
echo "\$ printf 'garbage, not a git object\\n' > $o   (P4)"
echo "  clone's recheck.sh sha256 $(sha "$C/$E/recheck/recheck.sh") (this tree's: $(sha "$E/recheck/recheck.sh"))"

echo "\$ cd $C && timeout 1800 bash $E/recheck/recheck.sh > $E/recheck/recheck.txt 2> ../recheck.err"
( cd "$C" && timeout 1800 bash "$E/recheck/recheck.sh" > "$E/recheck/recheck.txt" 2> ../recheck.err < /dev/null )
rc=$?
O=$C/$E/recheck/recheck.txt
echo "  exit=$rc; stderr $(wc -c < "$W/recheck.err") bytes"
echo "## the clone's recheck.txt, its result lines"
grep -E '^recheck[0-9]=|: (SAME|DIFFERENT)$|duration lines set aside|totals line|past line 1|INCONCLUSIVE|^  rc=' "$O" \
  | cut -c1-240 | sed 's/^/  /'

want() { if grep -q -x -F -e "$1" "$O"; then echo "  want [$1]: yes"; else echo "  want [$1]: NO"; ok=0; fi; }
ok=1
echo "## wants"
want "recheck1=FAIL"
want "recheck2=FAIL"
want "  e4-records.txt: DIFFERENT"
want "  e2h.txt: SAME"
want "  e6-readout.txt: SAME"
want "  e6-redgreen.txt: DIFFERENT"
want "  E7: build/ktrace/lab-20261119T173829Z/decode.txt or C7.txt is missing or empty: the join is not re-made (INCONCLUSIVE)"
want "recheck4=FAIL"
S2=$C/build/s02/recheck
# P2 alone: the count of duration lines differs, the masked texts do not
if grep -q -E '^  duration lines set aside: committed 1 \(.*\), re-made 2 \(' "$O" \
   && cmp -s "$S2/e6-redgreen.txt.c2" "$S2/e6-redgreen.txt.n2"; then
  echo "  want [P2: duration lines committed 1, re-made 2; masked texts equal (cmp)]: yes"
else
  echo "  want [P2: duration lines committed 1, re-made 2; masked texts equal (cmp)]: NO"; ok=0
fi
# P1 alone: the e4 comparison differs in one line on each side
n1=$(diff -- "$S2/e4-records.txt.c2" "$S2/e4-records.txt.n2" | grep -c -E '^[<>] ' || true)
if [ "$n1" = 2 ]; then echo "  want [P1: e4 differs in 2 diff lines, one per side]: yes ($n1)"
else echo "  want [P1: e4 differs in 2 diff lines, one per side]: NO ($n1)"; ok=0; fi
# P3 alone: totals lines equal, past line 1 one line differs on each side
t0=$(sed -n 's/^  totals line, verify-close.txt: //p' "$O")
t1=$(sed -n 's/^  totals line, now: *//p' "$O")
n3=$(diff -- "$S2/verify-close.past1" "$S2/verify.past1" | grep -c -E '^[<>] ' || true)
if [ -n "$t0" ] && [ "$t0" = "$t1" ] && [ "$n3" = 2 ]; then
  echo "  want [P3: totals lines equal, 2 diff lines past line 1]: yes ($n3)"
else
  echo "  want [P3: totals lines equal, 2 diff lines past line 1]: NO (totals [$t0] [$t1], $n3)"; ok=0
fi
if [ "$ok" = 1 ]; then echo "seed=PASS"; else echo "seed=FAIL"; fi

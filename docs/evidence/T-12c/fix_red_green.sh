#!/bin/bash
# fix_red_green.sh: throwaway, not product code (T-12c; R415: "Each: red first on Codex's own case (copied into a
# host test), green, a mutant caught"; CLAUDE.md: every fix red first, then green, from clean builds). Three scratch
# clones under build/t12c/fix-rg/ (removed first), each a `git clone --shared` of this repository:
#   RED     the swap commit (BASE below: the checker before R415's fix) with the fix's test files copied in from
#           this repository's index and staged there: the six test modules; wanted: the run fails with Codex's three
#           cases among its failures (tags T12C-F1-codex, T12C-F2-codex, T12C-F3-codex);
#   GREEN   this repository's index (the fix staged, or committed: then HEAD's tree): the same six modules; wanted:
#           PASS;
#   OLD     the index's tree with the swap commit's copies of the two test files whose late-cycle input R415 item 3
#           made this card change (tests/host/test_t12b_timing.py, tests/host/test_t12b_reader.py): the three modules
#           that use them; a fact for the lead: which existing tests the fixed checker refuses when their input stays
#           as it was (a CYCLE line's wall_ns changed alone), each with the row gate's new line.
#   bash --norc docs/evidence/T-12c/fix_red_green.sh
# It then runs fix_mutants.py on the GREEN clone, and prints fix_facts.py's lines from the GREEN clone. Children
# get env -i with PATH, HOME (made under the scratch folder), LANG and TMPDIR. Prints result lines only; last line
# RED_GREEN=PASS (exit 0) or RED_GREEN=FAIL (exit 1).
set -u
[ -f docs/tasks/T-12c.md ] && [ -e .git ] || { echo "fix_red_green: run it from the repository root" >&2; exit 1; }
BASE=c51554ec465c8d2bbcc38a3a810f6435675b9770
T=docs/evidence/T-12c
B=build/t12c/fix-rg
MODS="tests/host/test_t12b_tie.py tests/host/test_t12b_k8.py tests/host/test_t12c_r415.py tests/host/test_t12b_timing.py tests/host/test_t12b_pipeline.py tests/host/test_t12b_reader.py"
NEWTESTS="tests/host/test_t12b_tie.py tests/host/test_t12b_k8.py tests/host/test_t12c_r415.py tests/host/test_t12b_timing.py tests/host/test_t12b_reader.py"
OLDTESTS="tests/host/test_t12b_timing.py tests/host/test_t12b_reader.py"
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
die() { echo "fix_red_green: $*"; echo "RED_GREEN=FAIL"; exit 1; }
g diff --quiet || die "a tracked file differs from the index (the clones get the index's tree)"
g cat-file -e "$BASE^{commit}" || die "no commit $BASE"
[ "$(g log -1 --format=%H "$BASE" -- checker)" = "$BASE" ] || die "$BASE does not change checker/"
rm -rf -- "${B:?}"
mkdir -p -- "$B/home" "$B/tmp" || die "cannot make $B"
BA=$PWD/$B
HM=$BA/home
g config -f "$HM/.gitconfig" user.name fix-red-green || die "git identity"
g config -f "$HM/.gitconfig" user.email fix@invalid || die "git identity"
E=(env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 TMPDIR="${TMPDIR:-/tmp}")
c() { local d=$1; shift; env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 git -C "$BA/$d" "$@"; }
TREE=$(g write-tree) || die "git write-tree"
HEAD_SHA=$(g rev-parse HEAD)
echo "# fix_red_green.sh sha256 $(sha256sum < $T/fix_red_green.sh | cut -c1-64); HEAD $HEAD_SHA; the index's tree $TREE"
echo "# BASE (the swap commit) $BASE; staged paths against HEAD: $(g diff --cached --name-only HEAD | wc -l)"
echo "# checker/ and tests/host paths that differ between BASE and the index:"
g diff --cached --name-status "$BASE" -- checker tests/host docs/checker-rules.md | sed 's/^/#   /'
for k in red green old; do
  g clone -q --shared . "$B/$k" 2> /dev/null || die "clone $k"
done
c red checkout -q --detach "$BASE" || die "checkout BASE"
IDX=$(c green commit-tree "$TREE" -p "$HEAD_SHA" -m "fix_red_green: the index's tree (scratch clone)") || die "commit-tree"
c green checkout -q --detach "$IDX" || die "checkout of the index's tree (green)"
IDX=$(c old commit-tree "$TREE" -p "$HEAD_SHA" -m "fix_red_green: the index's tree (scratch clone)") || die "commit-tree"
c old checkout -q --detach "$IDX" || die "checkout of the index's tree (old)"
for f in $NEWTESTS; do g show ":$f" > "$B/red/$f" || die "copy $f"; done
c red add -- $NEWTESTS || die "git add (red)"
for f in $OLDTESTS; do g show "$BASE:$f" > "$B/old/$f" || die "copy $f (old)"; done
c old add -- $OLDTESTS || die "git add (old)"

summary() {   # summary FILE: the run's last line, its failing tests by module, its tags
  python3 -I -B - "$1" <<'EOF'
import collections, re, sys
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
last = [l for l in t.split("\n") if l.startswith("only: ")]
print("   " + (last[-1][:200] if last else "no result line"))
tests, new_line = collections.Counter(), 0
for part in ("\n" + t).split("\n" + "=" * 70 + "\n")[1:]:
    m = re.match(r"(FAIL|ERROR): (\S+) \((\S+?)\)", part)
    if not m:
        continue
    body = part.split("\n" + "-" * 70 + "\nRan ", 1)[0]
    tests[(m.group(3), m.group(1))] += 1
    new_line += "the section's timing records contradict each other" in body
for (tid, kind), n in sorted(tests.items()):
    print("   %s %s%s" % (kind, tid, "" if n == 1 else " (%d subtests)" % n))
print("   failing tests: %d; failure blocks: %d, of them with the row gate's R415 item 3 line: %d" % (
    len(tests), sum(tests.values()), new_line))
print("   tags: %s" % (" ".join(sorted(set(re.findall(r"^AssertionError: (T12[BC]-[A-Za-z0-9-]*[A-Za-z0-9])", t, re.M)))) or "-"))
EOF
}

echo "== RED: the swap commit's checker with the fix's tests"
( cd "$B/red" && "${E[@]}" timeout 1700 python3 -I tools/loop/suite-par.py --only $MODS ) > "$B/red.txt" 2>&1 < /dev/null
red_rc=$?
echo "   exit=$red_rc"
summary "$B/red.txt" | tee "$B/red-summary.txt"
echo "== GREEN: the index's tree"
( cd "$B/green" && "${E[@]}" timeout 1700 python3 -I tools/loop/suite-par.py --only $MODS ) > "$B/green.txt" 2>&1 < /dev/null
green_rc=$?
echo "   exit=$green_rc"
summary "$B/green.txt" | tee "$B/green-summary.txt"
echo "== OLD: the index's tree with the swap commit's test_t12b_timing.py and test_t12b_reader.py"
( cd "$B/old" && "${E[@]}" timeout 1700 python3 -I tools/loop/suite-par.py --only tests/host/test_t12b_timing.py \
    tests/host/test_t12b_pipeline.py tests/host/test_t12b_reader.py ) > "$B/old.txt" 2>&1 < /dev/null
old_rc=$?
echo "   exit=$old_rc"
summary "$B/old.txt" | tee "$B/old-summary.txt"
echo "== the mutants, on the GREEN clone"
( cd "$B/green" && "${E[@]}" timeout 3000 python3 -I -B $T/fix_mutants.py "$BA/green" "$BA/tmp" ) > "$B/mutants.txt" 2>&1 < /dev/null
mut_rc=$?
cut -c1-260 "$B/mutants.txt" | sed 's/^/   /'
echo "   exit=$mut_rc"
[ -z "$(c green status --porcelain)" ] || { echo "   the GREEN clone is not clean after the mutants"; mut_rc=1; }
echo "== facts on Codex's F2 row, on the GREEN clone (fix_facts.py)"
( cd "$B/green" && "${E[@]}" timeout 600 python3 -I -B $T/fix_facts.py ) > "$B/facts.txt" 2>&1 < /dev/null
facts_rc=$?
cut -c1-400 "$B/facts.txt" | sed 's/^/   /'
echo "   exit=$facts_rc"
ok=yes
[ $red_rc != 0 ] || ok=NO
for tag in T12C-F1-codex T12C-F2-codex T12C-F3-codex; do grep -q -w -- "$tag" "$B/red-summary.txt" || ok=NO; done
[ $green_rc = 0 ] && grep -q '^   only: PASS (' "$B/green-summary.txt" || ok=NO
[ $mut_rc = 0 ] && [ "$(tail -n 1 "$B/mutants.txt")" = "MUTANTS=PASS" ] || ok=NO
[ $facts_rc = 0 ] || ok=NO
if [ $ok = yes ]; then echo "RED_GREEN=PASS"; exit 0; fi
echo "RED_GREEN=FAIL"; exit 1

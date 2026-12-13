#!/bin/bash
# try-red-clone.sh: throwaway, not product code (T-12c, NEXT 136): a try of red_set.py and clone_suite.sh before
# their recorded runs (S-03's lesson: a record's script is tried first; its own fault reads as a finding). This
# repository is not swapped when the try runs, so the try makes a scratch repository R that is: a `git clone
# --shared` of HEAD, one commit with this tree's copies of the files tried (red_set.py, clone_suite.sh), then the
# swap commit made by T-12b's unchanged swap.sh. Everything below runs inside R; nothing here is changed.
#   part 1  the suite in R (suite_par.sh, the parallel form), then red_set.py: wanted RED_SET=SAME, exit 0;
#   part 2  red_set.py on four changed copies of part 1's records, each wanted RED_SET=DIFFERENT, exit 1, with its
#           reason: p1 one red block's tag line changed; p2 one more failure block and result line, of a test that
#           is not named; p3 hero-test's exit line 1; p4 one named test's block and result line taken out;
#   part 3  clone_suite.sh in R (the index is HEAD's: the clone is at R's HEAD itself): wanted CLONE_SUITE=PASS;
#   part 4  clone_suite.sh in R with one more test staged in R, a test that fails (so the clone gets a commit of the
#           index's tree): wanted CLONE_SUITE=FAIL with that test's result line, exit 1;
#   part 5  clone_suite.sh refusals in R, each wanted exit 1 and its line: a tracked file that differs from the
#           index; a tag checker-v8 in R; a run folder that exists already.
#   timeout 3000 bash --norc docs/evidence/T-12c/try-red-clone.sh > build/t12c/try-red-clone.txt 2>&1
# Everything is under build/t12c/try-rc/ (removed first). Prints result lines only; last line TRY=PASS (<n> of <n>
# as wanted) or TRY=FAIL. A try in a scratch repository says nothing about this repository's suite.
set -u
[ -f docs/tasks/T-12c.md ] && [ -d .git ] || { echo "try: run it from the repository root" >&2; exit 1; }
B=build/t12c/try-rc
BA=$PWD/$B
S=docs/evidence/T-12b/swap
T=docs/evidence/T-12c
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
# this card's refs: the tags, plant-2d, master and the remote's; the second builder's branch (R416) and a review
# round's checkpoint refs live in the same repository and move while this runs
refs() { g for-each-ref refs/tags refs/heads/plant-2d refs/heads/master refs/remotes; }
die() { echo "try: $*"; echo "TRY=FAIL"; exit 1; }
rm -rf -- "${B:?}"
mkdir -p -- "$B/home" || die "cannot make $B"
HM=$BA/home
R=$BA/repo
g config -f "$HM/.gitconfig" user.name try-red-clone || die "git identity"
g config -f "$HM/.gitconfig" user.email try@invalid || die "git identity"
E=(env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 TMPDIR="${TMPDIR:-/tmp}")
r() { env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 git -C "$R" "$@"; }
before="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(refs | sha256sum | cut -c1-64)"
echo "# try-red-clone.sh sha256 $(sha256sum < $T/try-red-clone.sh | cut -c1-64); HEAD $(g rev-parse HEAD)"
for f in red_set.py clone_suite.sh suite_par.sh; do echo "#   $(sha256sum < $T/$f | cut -c1-64)  $T/$f"; done
g clone -q --shared . "$R" && r checkout -q --detach "$(g rev-parse HEAD)" || die "clone"
cp -- $T/red_set.py $T/clone_suite.sh "$R/$T/" || die "copy"
r add -- $T/red_set.py $T/clone_suite.sh || die "git add"
if [ -n "$(r diff --cached --name-only)" ]; then
  r commit -q --no-verify -m "try: the files tried (scratch)" || die "commit of the files tried"
fi
env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 bash --norc "$S/swap.sh" "$R" > "$B/swap.txt" 2>&1 < /dev/null ||
  { tail -n 3 "$B/swap.txt"; die "swap.sh failed"; }
echo "R: the swap commit made by T-12b's swap.sh: $(grep -c '^swap: applied ' "$B/swap.txt") patches, tree $(r rev-parse 'HEAD^{tree}')"
n_ok=0; n_all=0
want() {   # want LABEL WANTED_EXIT GOT_EXIT WANTED_TEXT FILE
  n_all=$((n_all + 1))
  if [ "$2" = "$3" ] && grep -q -F -- "$4" "$5"; then n_ok=$((n_ok + 1)); echo "as wanted: $1 (exit $3; $4)"
  else echo "NOT AS WANTED: $1: exit $3 (wanted $2), wanted text: $4"; tail -n 3 "$5" | cut -c1-300 | sed 's/^/   | /'; fi
}

echo "== part 1: the suite in R, then red_set.py"
mkdir -p -- "$R/build/t12c" || die "mkdir"
( cd "$R" && sha256sum $T/red_set.py $T/clone_suite.sh > build/t12c/try1-files.sha256 )
( cd "$R" && "${E[@]}" timeout 3700 bash --norc $T/suite_par.sh try1 ) > "$B/suite-try1.txt" 2>&1 < /dev/null
echo "suite_par.sh try1 in R: exit=$? $(grep '^host-test: ' "$R/build/t12c/suite-try1-host.txt" | cut -c1-200)"
( cd "$R" && "${E[@]}" python3 -I -B $T/red_set.py try1 ) > "$B/red-try1.txt" 2>&1 < /dev/null
rc=$?
grep -c '^RED ' "$B/red-try1.txt" | sed 's/^/red_set.py try1: RED lines: /'
grep -E '^(result lines|suite line|tests run|exit lines|hash list|RED_SET)' "$B/red-try1.txt" | cut -c1-300 | sed 's/^/   /'
want "part 1 the named red set" 0 $rc "RED_SET=SAME (38 red = the 38 named" "$B/red-try1.txt"

echo "== part 2: red_set.py on changed copies of part 1's records"
python3 -I -B - "$R/build/t12c" <<'EOF'
import os, re, sys
b = sys.argv[1]
rd = lambda k: open(os.path.join(b, "suite-try1-%s.txt" % k), encoding="utf-8", errors="replace").read()
host, hero, times = rd("host"), rd("hero"), rd("times")
def wr(name, h=host, e=hero, t=times):
    for k, v in (("host", h), ("hero", e), ("times", t)):
        with open(os.path.join(b, "suite-%s-%s.txt" % (name, k)), "w", encoding="utf-8") as f:
            f.write(v)
line = "verify.sh: the tag checker-v8 is not in this clone (git fetch --tags)"
assert line in host
wr("p1", h=host.replace(line, "verify.sh: the tag checker-v8 is here", 1))
bar, dash = "=" * 70, "-" * 70
plant = ("%s\nFAIL: test_planted (test_planted_mod.Planted.test_planted)\n%s\nTraceback (most recent call last):\n"
         "AssertionError: planted\n\n" % (bar, dash))
i = host.index(bar + "\nFAIL: ")
wr("p2", h="test_planted (test_planted_mod.Planted.test_planted) ... FAIL\n" + host[:i] + plant + host[i:])
assert "hero-test exit=0" in hero
wr("p3", e=hero.replace("hero-test exit=0", "hero-test exit=1"))
m = re.search(r"\n" + re.escape(bar) + r"\nFAIL: (\S+) \((\S+?)\)\n", host)
j = host.index("\n" + bar + "\n", m.end() - 1) if ("\n" + bar + "\n") in host[m.end() - 1:] else None
assert j is not None
cut = host[:m.start()] + host[j:]
res = re.search(r"^.*\(%s\).* \.\.\. FAIL\n" % re.escape(m.group(2)), cut, re.M)
assert res
wr("p4", h=cut[:res.start()] + cut[res.end():])
print("planted: p1 a changed tag line; p2 a test that is not named; p3 hero exit 1; p4 %s taken out" % m.group(2))
EOF
[ $? = 0 ] || die "the planting script failed"
for p in "p1:no tag line in its block" "p2:red and not named: test_planted_mod.Planted.test_planted" \
         "p3:hero-test did not pass" "p4:named and not red"; do
  k=${p%%:*}
  ( cd "$R" && "${E[@]}" python3 -I -B $T/red_set.py "$k" ) > "$B/red-$k.txt" 2>&1 < /dev/null
  rc=$?
  grep -q '^RED_SET=DIFFERENT (' "$B/red-$k.txt" || rc="$rc (no RED_SET=DIFFERENT line)"
  want "part 2 $k" 1 "$rc" "${p#*:}" "$B/red-$k.txt"
done

echo "== part 3: clone_suite.sh in R (the index is HEAD's)"
( cd "$R" && "${E[@]}" timeout 3700 bash --norc $T/clone_suite.sh try1 ) > "$B/clone-try1.txt" 2>&1 < /dev/null
rc=$?
sed -e "s#$BA#<try>#g" "$B/clone-try1.txt" | cut -c1-300 | sed 's/^/   /'
want "part 3 the clone's suite" 0 $rc "CLONE_SUITE=PASS" "$B/clone-try1.txt"
grep -q "the clone is at this repository's HEAD itself" "$B/clone-try1.txt"; want "part 3 the same commit" 0 $? "the same commit" "$B/clone-try1.txt"

echo "== part 4: clone_suite.sh in R with a failing test staged in R"
cat > "$R/tests/host/test_try_planted_red.py" <<'EOF'
import unittest


class Planted(unittest.TestCase):
    def test_planted_red(self):
        self.fail("planted by the try")
EOF
r add -- tests/host/test_try_planted_red.py || die "git add (part 4)"
( cd "$R" && "${E[@]}" timeout 3700 bash --norc $T/clone_suite.sh try4 ) > "$B/clone-try4.txt" 2>&1 < /dev/null
rc=$?
grep -E "^the clone holds|^host suite|^   host-test: |result lines|test_planted_red|^CLONE_SUITE" "$B/clone-try4.txt" | cut -c1-300 | sed 's/^/   /'
want "part 4 a red test in the clone" 1 $rc "test_planted_red (test_try_planted_red.Planted.test_planted_red) ... FAIL" "$B/clone-try4.txt"
grep -q '^CLONE_SUITE=FAIL$' "$B/clone-try4.txt"; want "part 4 its last line" 0 $? "CLONE_SUITE=FAIL" "$B/clone-try4.txt"
grep -q "one commit of the index's tree on top of HEAD" "$B/clone-try4.txt"; want "part 4 the index's tree" 0 $? "1 staged path(s)" "$B/clone-try4.txt"
r rm -q -f --cached -- tests/host/test_try_planted_red.py || die "unstage (part 4)"
f=$R/tests/host/test_try_planted_red.py; rm -f -- "${f:?}"

echo "== part 5: clone_suite.sh's refusals in R"
echo "# try" >> "$R/docs/verify-runs.txt"
( cd "$R" && "${E[@]}" bash --norc $T/clone_suite.sh try5a ) > "$B/clone-try5a.txt" 2>&1 < /dev/null
want "part 5 a tracked file that differs from the index" 1 $? "a tracked file differs from the index" "$B/clone-try5a.txt"
r checkout -q -- docs/verify-runs.txt || die "restore (part 5)"
r tag checker-v8 HEAD || die "tag in R"
( cd "$R" && "${E[@]}" bash --norc $T/clone_suite.sh try5b ) > "$B/clone-try5b.txt" 2>&1 < /dev/null
want "part 5 a tag checker-v8 in the repository" 1 $? "this repository has a tag checker-v8" "$B/clone-try5b.txt"
r tag -d checker-v8 > /dev/null || die "tag -d in R"
( cd "$R" && "${E[@]}" bash --norc $T/clone_suite.sh try1 ) > "$B/clone-try5c.txt" 2>&1 < /dev/null
want "part 5 a run folder that exists" 1 $? "exists already: build/t12c/clone-try1" "$B/clone-try5c.txt"

after="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(refs | sha256sum | cut -c1-64)"
same=yes; [ "$before" = "$after" ] && [ -z "$(g tag -l checker-v8)" ] || same=NO
echo "this repository's tracked status and its tags, plant-2d, master and remote refs before and after: same=$same; tag checker-v8 here: $(g tag -l checker-v8 | wc -l)"
if [ "$n_ok" = "$n_all" ] && [ $same = yes ]; then echo "TRY=PASS ($n_ok of $n_all as wanted)"; exit 0; fi
echo "TRY=FAIL ($n_ok of $n_all as wanted)"; exit 1

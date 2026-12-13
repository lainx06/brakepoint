#!/bin/bash
# tag_facts.sh: throwaway, not product code (T-12c stop at the swap commit; NEXT 135). Facts for the lead: what the
# suite needs on the swap commit beside the swap itself. On the staged swap in this repository 38 tests of four
# modules fail, each with verify.sh's line "the tag checker-v8 is not in this clone" (step1/suite-swap-facts.txt).
# This script repeats that on a scratch clone and then adds, one at a time and IN THE CLONE ONLY (R411 item 2's
# form: never in this repository, never pushed), what the freeze brings later:
#   state 0  the swap commit alone (T-12b's swap.sh, unchanged, on a `git clone --shared` of HEAD);
#   state 1  + the tag checker-v8 at the clone's swap commit;
#   state 2  + docs/verify-v8/<run>/ for every run of docs/verify-runs.txt (checker/check.py matrix, as
#            docs/evidence/T-12b/swap/dryrun.sh's stand-in makes them), committed in the clone on top of the tag;
#   state 3  a second clone, another order: the same records inside the swap commit itself (the clone's one commit
#            amended, the clone only), first without a tag, then with the tag checker-v8 on that commit.
# In each state the four modules run (the clone's own tools/loop/suite-par.py --only); in state 2 the whole suite
# runs too (suite-par.py, then make hero-test). No baseline is made: tests/baseline/verdicts.json stays
# checker-v7's, as it will be on the swap commit until the owner's baseline step.
#   timeout 3000 bash --norc docs/evidence/T-12c/tag_facts.sh > docs/evidence/T-12c/step1/tag-facts.txt 2>&1
# Everything is under build/t12c/tagfacts/ (removed first); the run's HOME is made there with a made-up git
# identity (T-12b dry run 1's lesson); children get env -i with PATH, HOME, LANG and TMPDIR. This repository's
# status of tracked files (untracked files are left out: the builder writes records beside this run), refs and
# tags are compared before and after. Prints facts only; exit 0 when it ran to its end.
set -u
[ -f docs/tasks/T-12c.md ] && [ -d .git ] || { echo "tag_facts: run it from the repository root" >&2; exit 1; }
B=build/t12c/tagfacts
BA=$PWD/$B
S=docs/evidence/T-12b/swap
MODS="tests/host/test_t01f_scrub.py tests/host/test_t04e_verify_reports.py tests/host/test_t04g_verify.py tests/host/test_verify_sh.py"
g() { env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 git "$@"; }
die() { echo "tag_facts: $*"; exit 1; }
[ -z "$(g tag -l checker-v8)" ] || die "this repository has a tag checker-v8"
rm -rf -- "${B:?}"
mkdir -p -- "$B/home" || die "cannot make $B"
before="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(g for-each-ref | sha256sum | cut -c1-64)"
HM=$PWD/$B/home
g config -f "$HM/.gitconfig" user.name tag-facts || die "git identity"
g config -f "$HM/.gitconfig" user.email tag-facts@invalid || die "git identity"
CL=$PWD/$B/clone
E=(env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 TMPDIR="${TMPDIR:-/tmp}")
HEAD_SHA=$(g rev-parse HEAD)
echo "# tag_facts.sh sha256 $(sha256sum < docs/evidence/T-12c/tag_facts.sh | cut -c1-64); HEAD $HEAD_SHA"
g clone -q --shared . "$CL" && g -C "$CL" checkout -q --detach "$HEAD_SHA" || die "clone"
env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 bash --norc "$S/swap.sh" "$CL" > "$B/swap.txt" 2>&1 < /dev/null ||
  { tail -n 3 "$B/swap.txt"; die "swap.sh failed"; }
SWAP=$(g -C "$CL" rev-parse HEAD)
echo "the clone's swap commit: tree $(g -C "$CL" rev-parse 'HEAD^{tree}'), $(grep -c '^swap: applied ' "$B/swap.txt") patches"

four() {   # four STATE: the four modules in the clone; prints the result line and the failures by module and text
  ( cd "$CL" && "${E[@]}" timeout 1500 python3 -I tools/loop/suite-par.py --only $MODS ) > "$B/four-$1.txt" 2>&1 \
    < /dev/null
  echo "state $1: the four modules: exit=$? $(tail -n 1 "$B/four-$1.txt" | cut -c1-200)"
  python3 -I -B - "$B/four-$1.txt" "$CL" <<'EOF'
import collections, re, sys
t = open(sys.argv[1], encoding="utf-8", errors="replace").read().replace(sys.argv[2], "<clone>")
kinds = collections.Counter()
for b in re.split(r"\n={70}\n", t):
    m = re.match(r"(FAIL|ERROR): (\S+) \((\S+?)\)", b)
    if not m:
        continue
    mod = m.group(3).split(".")[0]
    if "the tag checker-v8 is not in this clone" in b:
        why = "verify.sh: the tag checker-v8 is not in this clone"
    else:
        lines = [l for l in b.split("\n") if l.startswith("verify.sh: ")]
        if not lines:
            lines = [l for l in b.split("\n") if l.startswith("AssertionError: ")]
        why = lines[0][:170] if lines else "another text (read the record)"
    kinds[(mod, why)] += 1
for (mod, why), n in sorted(kinds.items()):
    print("   %2d  %s: %s" % (n, mod, why))
print("   failures and errors in all: %d" % sum(kinds.values()))
EOF
}

echo "== state 0: the swap commit alone"
four 0
echo "== state 1: + the tag checker-v8 at the clone's swap commit (the clone only)"
g -C "$CL" tag checker-v8 "$SWAP" || die "tag in the clone"
four 1
echo "== state 2: + docs/verify-v8/<run>/ for every run of docs/verify-runs.txt, committed in the clone"
n=0
while read -r run rows rest; do
  case $run in ''|'#'*) continue ;; esac
  ( cd "$CL" && "${E[@]}" python3 -I -B checker/check.py matrix "$run" --rows "$rows" \
      --out "docs/verify-v8/${run##*/}" > "$BA/v8-${run##*/}.txt" 2>&1 < /dev/null )
  rc=$?
  [ $rc -eq 0 ] || [ $rc -eq 3 ] || die "check.py matrix on $run: exit $rc"
  n=$((n + 1))
done < "$CL/docs/verify-runs.txt"
g -C "$CL" add -- docs/verify-v8 || die "git add"
g -C "$CL" -c user.name=tag-facts -c user.email=tag-facts@invalid commit -q --no-verify \
  -m "tag facts: stand-in docs/verify-v8 records (scratch clone)" || die "commit"
echo "verify-v8 records made: $n; the clone's HEAD is one commit after its tag checker-v8"
four 2
echo "== state 2: the whole suite in the clone (suite-par.py, then make hero-test)"
( cd "$CL" && "${E[@]}" timeout 1800 python3 -I tools/loop/suite-par.py ) > "$B/suite-2.txt" 2>&1 < /dev/null
echo "state 2: suite-par.py exit=$? $(grep '^host-test: ' "$B/suite-2.txt" | cut -c1-300)"
grep -E '\.\.\. (FAIL|ERROR)$' "$B/suite-2.txt" | cut -c1-200 | sed 's/^/   /'
( cd "$CL" && "${E[@]}" timeout --kill-after=30 600 make hero-test ) > "$B/hero-2.txt" 2>&1 < /dev/null
echo "state 2: make hero-test exit=$? $(grep '^hero-test: PASS\|^hero-test: FAIL' "$B/hero-2.txt" | cut -c1-200)"
echo "state 2: ./verify.sh --evidence-only in the clone:"
( cd "$CL" && "${E[@]}" timeout --kill-after=30 1800 bash verify.sh --evidence-only ) > "$B/verify-2.txt" 2>&1 < /dev/null
echo "   exit=$?; run lines ending verdicts EQUAL  replay SAME: $(grep -c '  verdicts EQUAL  replay SAME$' "$B/verify-2.txt")"
grep '  planted edit \|  planted cut ' "$B/verify-2.txt" | cut -c1-200 | sed 's/^/   /'
echo "== state 3: a second clone: the verify-v8 records inside the swap commit itself; the tag on that commit"
CL=$PWD/$B/clone3
g clone -q --shared . "$CL" && g -C "$CL" checkout -q --detach "$HEAD_SHA" || die "clone 3"
env -i PATH=/usr/bin:/bin HOME="$HM" LANG=C.UTF-8 bash --norc "$S/swap.sh" "$CL" > "$B/swap3.txt" 2>&1 < /dev/null ||
  { tail -n 3 "$B/swap3.txt"; die "swap.sh failed (clone 3)"; }
n=0
while read -r run rows rest; do
  case $run in ''|'#'*) continue ;; esac
  ( cd "$CL" && "${E[@]}" python3 -I -B checker/check.py matrix "$run" --rows "$rows" \
      --out "docs/verify-v8/${run##*/}" > "$BA/v8c-${run##*/}.txt" 2>&1 < /dev/null )
  rc=$?
  [ $rc -eq 0 ] || [ $rc -eq 3 ] || die "check.py matrix on $run (clone 3): exit $rc"
  n=$((n + 1))
done < "$CL/docs/verify-runs.txt"
g -C "$CL" add -- docs/verify-v8 || die "git add (clone 3)"
g -C "$CL" -c user.name=tag-facts -c user.email=tag-facts@invalid commit -q --no-verify --amend --no-edit ||
  die "amend (clone 3)"
echo "verify-v8 records made: $n, inside the clone's one swap commit (tree $(g -C "$CL" rev-parse 'HEAD^{tree}')); no tag yet"
four 3a
g -C "$CL" tag checker-v8 HEAD || die "tag (clone 3)"
echo "the tag checker-v8 on that commit (the clone only)"
four 3b
echo "state 3b: ./verify.sh --evidence-only in the clone:"
( cd "$CL" && "${E[@]}" timeout --kill-after=30 1800 bash verify.sh --evidence-only ) > "$B/verify-3.txt" 2>&1 < /dev/null
echo "   exit=$?; run lines ending verdicts EQUAL  replay SAME: $(grep -c '  verdicts EQUAL  replay SAME$' "$B/verify-3.txt")"
echo "   (the whole suite was not run in state 3: UNVERIFIED there)"
after="$(g status --porcelain --untracked-files=no | sha256sum | cut -c1-64) $(g for-each-ref | sha256sum | cut -c1-64)"
same=yes; [ "$before" = "$after" ] && [ -z "$(g tag -l checker-v8)" ] || same=NO
echo "this repository's tracked status and refs before and after: same=$same; tag checker-v8 here: $(g tag -l checker-v8 | wc -l)"
echo "TAG_FACTS=DONE"

#!/bin/bash --norc
# run-tries.sh: throwaway, not product code (S-02 NEXT 48, R312). Makes the records of R312's change to
# docs/evidence/S-02/q3/build-q3.sh, each into docs/evidence/S-02/q3b/ with its command line and exit status:
#   build-q3.diff          GNU diff -U0 of HEAD's build-q3.sh against the change (GNU diff, not git diff: T-01f)
#   compare-try.txt        compare-try.sh on the change, with the replay of the owner's ~/s02-scratch/q3 (read in place)
#   compare-try-head.txt   compare-try.sh --head on HEAD's build-q3.sh, with the same replay (wanted: the owner's DIFFERS)
#   mutants.diff, mutant-m1.txt ... mutant-m5.txt, mutants.txt
#                          each of R312's five guards taken out of the decision, one mutant each (python3 str.replace
#                          of the one place, refused unless found exactly once), compare-try.sh run on each (no
#                          replay), and the summary: a mutant is caught when compare-try fails and a case that wants
#                          trial=DIFFERS gives trial=SAME
#   try-scripts-r312.txt, try-scripts-r312.diff
#                          the whole-script try with fake SDP tools, and its diff against q3/try-scripts.sh
#   nofield2-seed.txt      nofield2.py on made-up shadow files: a planted part is found, a clean file passes, a short
#                          part is refused
# Scratch under build/s02/q3b-run/ (and compare-try's build/s02/q3b-try*/, try-scripts-r312's build/s02/q3b/try/).
# No QEMU, no network, no SDP tool. Run from the repository root: bash --norc docs/evidence/S-02/q3b/run-tries.sh
set -uo pipefail
Q=docs/evidence/S-02/q3b
B=docs/evidence/S-02/q3/build-q3.sh
RD=$HOME/s02-scratch/q3
SCR=build/s02/q3b-run
[ -f "$Q/run-tries.sh" ] && [ -f "$B" ] || { echo "run-tries: run me from the repository root"; exit 2; }
[ -d "$RD" ] || { echo "run-tries: ~/s02-scratch/q3 is missing"; exit 2; }
rm -rf -- "${SCR:?}"
mkdir -p -- "$SCR"
now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
hdr() { echo "# S-02 NEXT 48 (R312): $1, repository root, $(now); exit status on the last line"; }
sha() { sha256sum -- "$1" | cut -d' ' -f1; }
headrev=$(git rev-parse --short=7 HEAD)
git show "HEAD:$B" > "$SCR/build-q3.head.sh"
[ -s "$SCR/build-q3.head.sh" ] || { echo "run-tries: HEAD's build-q3.sh is empty"; exit 1; }
echo "run-tries: HEAD $headrev; HEAD's build-q3.sh sha256 $(sha "$SCR/build-q3.head.sh"); the change's $(sha "$B")"

# ---- 1. the change's diff
{ echo "# S-02 NEXT 48 (R312): GNU diff -U0 of $B at HEAD $headrev (sha256 $(sha "$SCR/build-q3.head.sh")) against this change (sha256 $(sha "$B"))"
  echo "# \$ diff -U0 --label build-q3.sh@$headrev --label build-q3.sh@R312 <HEAD's copy> $B"
  /usr/bin/diff -U0 --label "build-q3.sh@$headrev" --label build-q3.sh@R312 "$SCR/build-q3.head.sh" "$B"
  echo "# diff exit=$?"
} > "$Q/build-q3.diff"
echo "run-tries: build-q3.diff: $(tail -n 1 "$Q/build-q3.diff")"

# ---- 2. the change, with the replay
{ hdr "bash $Q/compare-try.sh $B ~/s02-scratch/q3 (the owner's first build at 46f87e3, read in place)"
  bash "$Q/compare-try.sh" "$B" "$RD" < /dev/null
  echo "exit=$?"
} > "$Q/compare-try.txt" 2>&1
echo "run-tries: compare-try.txt: $(grep -E '^compare-try=' "$Q/compare-try.txt") $(tail -n 1 "$Q/compare-try.txt")"

# ---- 3. HEAD's script, with the replay
{ hdr "bash $Q/compare-try.sh --head $SCR/build-q3.head.sh ~/s02-scratch/q3 (HEAD $headrev's build-q3.sh, from git show)"
  bash "$Q/compare-try.sh" --head "$SCR/build-q3.head.sh" "$RD" < /dev/null
  echo "exit=$?"
} > "$Q/compare-try-head.txt" 2>&1
echo "run-tries: compare-try-head.txt: $(grep -E '^compare-try=' "$Q/compare-try-head.txt") $(tail -n 1 "$Q/compare-try-head.txt")"

# ---- 4. the mutants
mutant() {   # mutant NAME OLD NEW: the change with OLD (found exactly once) replaced by NEW, at $SCR/NAME/build-q3.sh
  mkdir -p -- "$SCR/$1"
  python3 -I -c 'import sys
src, out, old, new = sys.argv[1:5]
d = open(src).read()
n = d.count(old)
if n != 1:
    print("run-tries: mutant text found %d times, not once: %r" % (n, old))
    sys.exit(1)
open(out, "w").write(d.replace(old, new))' "$B" "$SCR/$1/build-q3.sh" "$2" "$3"
}
mutant m1 'sys.exit(0 if g1 and g2 and g3 else 1)' 'sys.exit(0 if g2 and g3 else 1)' || exit 1
mutant m2 'sys.exit(0 if g1 and g2 and g3 else 1)' 'sys.exit(0 if g1 and g3 else 1)' || exit 1
mutant m3 'sys.exit(0 if g1 and g2 and g3 else 1)' 'sys.exit(0 if g1 and g2 else 1)' || exit 1
mutant m4 '[ "$ns_c $ns_t" = "1 1" ] || g3=failed
' '' || exit 1
mutant m5 ' && [ "$g3" = ok ]; then' '; then' || exit 1
what() {
  case $1 in
    m1) echo "guard 1 (lines and field counts) taken out of shadowf's exit status" ;;
    m2) echo "guard 2 (field 1 and the fields after the third equal) taken out of shadowf's exit status" ;;
    m3) echo "guard 3 (field 2's and field 3's forms) taken out of shadowf's exit status" ;;
    m4) echo "guard 4 (./shadow the one line left out of each list) taken out: its count line removed" ;;
    m5) echo "guard 5 (trial=SAME needs the shadow guards) taken out: g3 removed from the decision" ;;
  esac
}
{ echo "# S-02 NEXT 48 (R312): the five mutants of $B (sha256 $(sha "$B")) that q3b/mutant-m1.txt ... mutant-m5.txt try, each made by python3 str.replace of its one occurrence; GNU diff -U0"
  for m in m1 m2 m3 m4 m5; do
    echo "# mutant $m: $(what $m) (sha256 $(sha "$SCR/$m/build-q3.sh"))"
    /usr/bin/diff -U0 --label build-q3.sh@R312 --label "build-q3.sh@mutant-$m" "$B" "$SCR/$m/build-q3.sh"
    echo "# diff exit=$?"
  done
} > "$Q/mutants.diff"
caught_all=yes
{ echo "# S-02 NEXT 48 (R312): the mutants' summary, made by $Q/run-tries.sh from q3b/mutant-m1.txt ... mutant-m5.txt, $(now)"
  for m in m1 m2 m3 m4 m5; do
    { hdr "Q3B_TRY_DIR=q3b-try-$m bash $Q/compare-try.sh $SCR/$m/build-q3.sh (mutant $m: $(what $m))"
      Q3B_TRY_DIR=q3b-try-$m bash "$Q/compare-try.sh" "$SCR/$m/build-q3.sh" < /dev/null
      echo "exit=$?"
    } > "$Q/mutant-$m.txt" 2>&1
    rc=$(sed -n 's/^exit=//p' "$Q/mutant-$m.txt" | tail -n 1)
    notw=$(awk '/^case /{n=$2; sub(":$","",n); g=""} /^  out: build-q3: trial=/{g=$3} /^  result: NOT AS WANTED; want: build-q3: /{printf "%s ", n}' "$Q/mutant-$m.txt")
    flips=$(awk '/^case /{n=$2; sub(":$","",n); g=""} /^  out: build-q3: trial=/{g=$3} /^  result: NOT AS WANTED; want: build-q3: /{if (g == "trial=SAME" && $7 == "trial=DIFFERS") printf "%s ", n}' "$Q/mutant-$m.txt")
    if [ "$rc" != 0 ] && [ -n "$flips" ]; then c=yes; else c=no; caught_all=no; fi
    echo "mutant $m: $(what $m)"
    echo "  compare-try: $(grep -E '^compare-try=' "$Q/mutant-$m.txt") exit=$rc"
    echo "  cases not as wanted: ${notw:-none}"
    echo "  of them, wanting trial=DIFFERS but giving trial=SAME: ${flips:-none}"
    echo "  caught: $c"
  done
  echo "mutants=$([ "$caught_all" = yes ] && echo PASS || echo FAIL)"
} > "$Q/mutants.txt"
echo "run-tries: mutants.txt: $(tail -n 1 "$Q/mutants.txt")"

# ---- 5. the whole-script try with fake SDP tools
/usr/bin/diff -U0 --label q3/try-scripts.sh --label q3b/try-scripts-r312.sh docs/evidence/S-02/q3/try-scripts.sh \
  "$Q/try-scripts-r312.sh" > "$SCR/ts.diff"
rc=$?
{ echo "# S-02 NEXT 48 (R312): GNU diff -U0 of docs/evidence/S-02/q3/try-scripts.sh (sha256 $(sha docs/evidence/S-02/q3/try-scripts.sh)) against $Q/try-scripts-r312.sh (sha256 $(sha "$Q/try-scripts-r312.sh"))"
  cat -- "$SCR/ts.diff"
  echo "# diff exit=$rc"
} > "$Q/try-scripts-r312.diff"
{ hdr "timeout 900 bash --norc $Q/try-scripts-r312.sh"
  timeout 900 bash --norc "$Q/try-scripts-r312.sh" < /dev/null
  echo "exit=$?"
} > "$Q/try-scripts-r312.txt" 2>&1
echo "run-tries: try-scripts-r312.txt: $(tail -n 1 "$Q/try-scripts-r312.txt")"

# ---- 6. nofield2.py on made-up shadow files (no real hash)
SD=$SCR/seed
mkdir -p -- "$SD/scan"
printf 'u1:@S@FAKEseedHASHone1@FAKEseedSALTone1:1:0\nu2:@S@FAKEseedHASHtwo2@FAKEseedSALTtwo2:1:0\n' > "$SD/a"
printf 'u1:@S@FAKEseedHASHone3@FAKEseedSALTone3:2:0\nu2:@S@FAKEseedHASHtwo2@FAKEseedSALTtwo2:1:0\n' > "$SD/b"
printf 'u1:@S@FAKE@FAKEseedSALTone1:1:0\n' > "$SD/short"
printf 'nothing here\n' > "$SD/scan/clean.txt"
{ hdr "python3 -I -B $Q/nofield2.py on made-up shadow files under $SCR/seed"
  for c in clean planted-part planted-value short; do
    case $c in
      clean) rm -f -- "$SD/scan/planted.txt" ;;
      planted-part) printf 'a line with FAKEseedSALTone3 in it\n' > "$SD/scan/planted.txt" ;;
      planted-value) printf 'x @S@FAKEseedHASHtwo2@FAKEseedSALTtwo2 x\n' > "$SD/scan/planted.txt" ;;
      short) rm -f -- "$SD/scan/planted.txt" ;;
    esac
    second=$SD/b
    [ "$c" = short ] && second=$SD/short
    echo "== seed $c"
    python3 -I -B "$Q/nofield2.py" --shadow "$SD/a" --shadow "$second" "$SD/scan" < /dev/null
    echo "rc=$?"
  done
  echo "exit=0"
} > "$Q/nofield2-seed.txt" 2>&1
echo "run-tries: nofield2-seed.txt: $(grep -E '^nofield2=' "$Q/nofield2-seed.txt" | tr '\n' ' ')"
echo "run-tries: done"

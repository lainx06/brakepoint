#!/bin/bash
# docs/evidence/S-02/recheck/recheck.sh: S-02 NEXT 44 (R306), the lead's re-checks 1, 2 and 4 (R305 rule 3), after
# the owner turned EXPO off and the full suite's run 4 was clean (suite-q1c2*.txt). Run from the repository root, in
# the builder's sandbox, with a clean tree:
#   bash docs/evidence/S-02/recheck/recheck.sh > docs/evidence/S-02/recheck/recheck.txt
# It writes its standard output, seven records in docs/evidence/S-02/recheck/ (fsck.txt, verify.txt, e4-records.txt,
# e2h.txt, e6-readout.txt, e6-redgreen.txt, e7-join.txt) and scratch under build/s02/recheck/; e6_redgreen.py
# itself remakes build/s02/e6-redgreen/red and green, as at stop H. It changes no tracked file.
#   1. git fsck --full: PASS when it exits 0 and prints no line but "dangling commit|tree|blob <id>".
#   2. ./verify.sh --evidence-only, with T-04f's command (docs/evidence/T-04f/report.md, "verify-close.txt"): PASS
#      when it exits 0, its totals line equals verify-close.txt's (PASS 117, FAIL 10, INCONCLUSIVE 0), and the record
#      equals verify-close.txt byte for byte past line 1 (the commit verify.sh ran at, set aside).
#   4. S-02's records re-made by their committed scripts at --rev d2e41d9 (E4, E2h, E6's readout and red/green) and
#      E7's join on the owner's decode in build/ktrace/lab-20261119T173829Z (INCONCLUSIVE if it is gone), each compared
#      byte for byte with its committed record (git's blob at HEAD) past line 1 (the header line: command, HEAD and
#      UTC time). Lines that report a run's own duration are named below (MASKS), set aside on both sides, and
#      printed. PASS when every record is SAME.
# Re-check 3 (the baseline gate at fbc7860) is the owner's: this script only prints its command, made from T-01d's
# B4 line in docs/evidence/T-01d/report.md with B=$(git rev-parse HEAD) replaced by fbc7860's full hash, and checks
# that the replacement is the only change. Every git call runs with an environment built for it (env -i, R282); the
# repository is printed as <repo> and the home folder never.
set -uo pipefail
[ -f docs/tasks/S-02.md ] && [ -d .git ] || { echo "recheck: run it from the repository root" >&2; exit 1; }
root=$(pwd -P)
E=docs/evidence/S-02
R=$E/recheck
S=build/s02/recheck
REV=d2e41d9
DEC=build/ktrace/lab-20261119T173829Z
FBC=fbc7860d4ed33a72640e1a640c97d865e23f1854
dangling='^dangling (commit|tree|blob) [0-9a-f]{40}$'
g() { env -i PATH=/usr/bin:/bin LC_ALL=C git -C "$root" "$@" < /dev/null; }
py() { env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B "$@" < /dev/null; }
sha() { sha256sum < "$1" | cut -c1-64; }
[ -d "$R" ] || { echo "recheck: no folder $R" >&2; exit 1; }
# a clean tree: no tracked file changed, and nothing untracked outside $R but the harness's own
# .claude/settings.local.json (never committed; git lists it only when the session's git settings are left out)
[ -z "$(g status --porcelain=v1 --untracked-files=all -- . ':!'"$R" ':!.claude/settings.local.json')" ] \
  || { echo "recheck: the tree is not clean outside $R" >&2; exit 1; }
for f in "$R"/*.txt; do
  [ -e "$f" ] || continue
  [ "$f" = "$R/recheck.txt" ] && continue
  echo "recheck: exists already: $f" >&2; exit 1
done
mkdir -p -- "$S"
head_full=$(g rev-parse HEAD)

echo "# S-02 NEXT 44 (R306): re-checks 1, 2 and 4 of R306, written by $R/recheck.sh (sha256 $(sha "$R/recheck.sh"))" \
     "at $(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD $head_full, in the builder's sandbox; $(g --version | head -1)," \
     "python3 $(py -c 'import sys; print(sys.version.split()[0])') (/usr/bin/python3.12 sha256 $(sha /usr/bin/python3.12))"

# ---- 1
echo "## Re-check 1: git fsck --full (R306: no line but \"dangling\")"
echo "\$ env -i PATH=/usr/bin:/bin LC_ALL=C timeout 900 git -C <repo> fsck --full --no-progress > $R/fsck.txt 2>&1"
env -i PATH=/usr/bin:/bin LC_ALL=C timeout 900 git -C "$root" fsck --full --no-progress > "$R/fsck.txt" 2>&1 < /dev/null
rc=$?
n=$(wc -l < "$R/fsck.txt")
other=$(grep -c -v -E "$dangling" "$R/fsck.txt" || true)
echo "  rc=$rc; $n lines, $other of another form than 'dangling commit|tree|blob <id>'"
if [ "$rc" = 0 ] && [ "$other" = 0 ]; then r1=PASS; else r1=FAIL; fi
echo "recheck1=$r1"

# ---- 2
echo "## Re-check 2: ./verify.sh --evidence-only against docs/evidence/T-04f/verify-close.txt"
V0=docs/evidence/T-04f/verify-close.txt
echo "\$ { git rev-parse HEAD; env -i HOME=<home> PATH=/usr/bin:/bin TMPDIR=<sandbox tmp> LANG=C.UTF-8 timeout 3000" \
     "./verify.sh --evidence-only; echo \"verify.sh exit=\$?\"; } > $R/verify.txt 2>&1   (T-04f's command, with timeout)"
{
  g rev-parse HEAD
  env -i HOME="$HOME" PATH=/usr/bin:/bin TMPDIR="$TMPDIR" LANG=C.UTF-8 timeout 3000 ./verify.sh --evidence-only < /dev/null
  echo "verify.sh exit=$?"
} > "$S/verify.raw" 2>&1
# the record keeps the run's text as written, but the home folder (none expected) as ~ (str.replace, as data)
py -c 'import sys; h = sys.argv[1]; d = open(sys.argv[2], "rb").read(); n = d.count(h.encode()); open(sys.argv[3], "wb").write(d.replace(h.encode(), b"~")); print(n)' \
   "$HOME" "$S/verify.raw" "$R/verify.txt" > "$S/verify.home"
echo "  home folder occurrences written as ~: $(cat -- "$S/verify.home")"
vexit=$(tail -n 1 "$R/verify.txt")
echo "  last line: $vexit"
tot_re='^the SAME plant trace\. The checker'"'"'s verdicts, as recorded: PASS [0-9]+, FAIL [0-9]+, INCONCLUSIVE [0-9]+ \(does not$'
t0=$(grep -E "$tot_re" "$V0" || true)
t1=$(grep -E "$tot_re" "$R/verify.txt" || true)
echo "  totals line, verify-close.txt: $t0"
echo "  totals line, now:              $t1"
for f in "$V0" "$R/verify.txt"; do
  echo "  $f: $(wc -l < "$f") lines, $(wc -c < "$f") bytes, line 1 $(head -n 1 "$f")"
done
tail -n +2 "$V0" > "$S/verify-close.past1"
tail -n +2 "$R/verify.txt" > "$S/verify.past1"
if [ -s "$S/verify-close.past1" ] && [ -s "$S/verify.past1" ] && cmp -s "$S/verify-close.past1" "$S/verify.past1"; then
  same2=SAME
else
  same2=DIFFERENT
  echo "\$ diff verify-close.txt verify.txt (past line 1)"
  diff -- "$S/verify-close.past1" "$S/verify.past1" | head -n 40 | sed 's/^/  /'
fi
echo "  past line 1: $same2"
if [ "$vexit" = "verify.sh exit=0" ] && [ -n "$t0" ] && [ "$t0" = "$t1" ] \
   && [ "$t0" = "the SAME plant trace. The checker's verdicts, as recorded: PASS 117, FAIL 10, INCONCLUSIVE 0 (does not" ] \
   && [ "$same2" = SAME ]; then r2=PASS; else r2=FAIL; fi
echo "recheck2=$r2"

# ---- 4
echo "## Re-check 4: S-02's records re-made at --rev $REV, compared with the committed records past line 1"
# MASKS: lines that report a run's own duration (unittest's "Ran N tests in S.SSSs", which e6_redgreen.py prints as
# a result line); each is replaced by <duration line> on both sides, and both sides' values are printed.
mask_re='^   Ran [0-9]+ tests in [0-9]+\.[0-9]+s$'
echo "  set aside on both sides: line 1 (the header: command, HEAD, UTC time), and lines matching: $mask_re"
r4=PASS
remake() {  # remake <record path under $E> <record name in $R> <script under $E/scratch> [header extra]
  local rec=$1 name=$2 script=$3 extra=${4:-}
  local cmd="python3 -I -B $E/scratch/$script --rev $REV"
  local out=$R/$name
  {
    echo "# S-02 R306 re-check 4 (NEXT 44): $cmd (repository root, HEAD $head_full, $(date -u +%Y-%m-%dT%H:%M:%SZ))$extra; exit status on the last line"
    python3 -I -B "$E/scratch/$script" --rev "$REV" < /dev/null 2> "$S/$name.err"
    echo "exit=$?"
  } > "$out"
  local crc
  g show "HEAD:$E/$rec" > "$S/$name.committed"
  crc=$?
  local cb nb
  cb=$(wc -c < "$S/$name.committed"); nb=$(wc -c < "$out")
  echo "\$ $cmd   (stdout into $R/$name; stderr into $S/$name.err)"
  [ "$crc" = 0 ] || echo "  the committed record $E/$rec was not read from HEAD (git show exit $crc)"
  echo "  committed $E/$rec (blob $(g rev-parse "HEAD:$E/$rec" | cut -c1-12)): $(wc -l < "$S/$name.committed") lines, $cb bytes;" \
       "re-made: $(wc -l < "$out") lines, $nb bytes; stderr $(wc -c < "$S/$name.err") bytes; last line $(tail -n 1 "$out")"
  tail -n +2 "$S/$name.committed" > "$S/$name.c1"
  tail -n +2 "$out" > "$S/$name.n1"
  local mc mn
  mc=$(grep -c -E "$mask_re" "$S/$name.c1" || true)
  mn=$(grep -c -E "$mask_re" "$S/$name.n1" || true)
  if [ "$mc" != 0 ] || [ "$mn" != 0 ]; then
    echo "  duration lines set aside: committed $mc ($(grep -E "$mask_re" "$S/$name.c1" | sed 's/^ *//' | paste -sd'|')), re-made $mn ($(grep -E "$mask_re" "$S/$name.n1" | sed 's/^ *//' | paste -sd'|'))"
  fi
  sed -E "s/$mask_re/<duration line>/" "$S/$name.c1" > "$S/$name.c2"
  sed -E "s/$mask_re/<duration line>/" "$S/$name.n1" > "$S/$name.n2"
  local verdict
  if [ "$crc" = 0 ] && [ "$cb" -gt 1000 ] && [ "$nb" -gt 1000 ] && [ "$mc" = "$mn" ] \
     && cmp -s "$S/$name.c2" "$S/$name.n2"; then
    verdict=SAME
  else
    verdict=DIFFERENT
    echo "\$ diff (committed, re-made), past line 1, duration lines set aside"
    diff -- "$S/$name.c2" "$S/$name.n2" | head -n 40 | sed 's/^/  /'
    r4=FAIL
  fi
  echo "  $name: $verdict"
}
remake e4/records.txt e4-records.txt e4_records.py
remake e2/e2h.txt e2h.txt e2h_rows.py
remake e6/readout.txt e6-readout.txt e6_readout.py
remake e6/redgreen.txt e6-redgreen.txt e6_redgreen.py
if [ -s "$DEC/decode.txt" ] && [ -s "$DEC/C7.txt" ]; then
  echo "  E7's inputs outside git: $DEC/decode.txt sha256 $(sha "$DEC/decode.txt") $(wc -c < "$DEC/decode.txt") bytes" \
       "(time $(date -r "$DEC/decode.txt" '+%Y-%m-%d %H:%M:%S %Z')); $DEC/C7.txt sha256 $(sha "$DEC/C7.txt")" \
       "$(wc -c < "$DEC/C7.txt") bytes"
  remake e7/join.txt e7-join.txt e7_join.py \
    "; on the owner's decode in $DEC (decode.txt dated $(date -r "$DEC/decode.txt" '+%Y-%m-%d %H:%M:%S') local time)"
else
  echo "  E7: $DEC/decode.txt or C7.txt is missing or empty: the join is not re-made (INCONCLUSIVE)"
  [ "$r4" = PASS ] && r4=INCONCLUSIVE
fi
echo "recheck4=$r4"

# ---- 3 (the owner's; printed, not run)
echo "## Re-check 3 (the owner's): T-01d's B4 command with the baseline commit fbc7860 (printed, not run)"
B4SRC=docs/evidence/T-01d/report.md
b4py='
import sys
src, fbc, out_b4, out_r3 = sys.argv[1:]
lines = open(src, encoding="utf-8").read().split("\n")
at = [i for i, l in enumerate(lines) if l.startswith("- **B4** its gate")]
if len(at) != 1:
    sys.exit("recheck: the B4 heading is not found once in " + src)
fence = chr(96) * 3
if lines[at[0] + 1].strip() != fence or lines[at[0] + 3].strip() != fence:
    sys.exit("recheck: the B4 command is not one line inside a code fence")
cmd = lines[at[0] + 2].strip()
old = "B=$(git rev-parse HEAD);"
if cmd.count(old) != 1 or not cmd.startswith(old):
    sys.exit("recheck: the B4 command does not start with its one " + old)
new = cmd.replace(old, "B=" + fbc + ";", 1)
open(out_b4, "w").write(cmd + "\n")
open(out_r3, "w").write(new + "\n")
print("  B4 read from %s, line %d: %d bytes, %d --previous records" % (src, at[0] + 3, len(cmd), cmd.count("--previous ")))
'
py -c "$b4py" "$B4SRC" "$FBC" "$S/b4.cmd" "$S/r3.cmd"
rc=$?
if [ "$rc" = 0 ]; then
  echo "\$ git diff --no-index --word-diff=plain -- <B4 as in T-01d's report> <re-check 3's command>"
  g diff --no-index --word-diff=plain -- "$S/b4.cmd" "$S/r3.cmd" | sed -n '/^@@/,$p' | sed 's/^/  /' | cut -c1-200
  echo "  re-check 3's command (for stop-q1c.md's last section):"
  sed 's/^/  /' "$S/r3.cmd"
else
  echo "  re-check 3's command: NOT MADE (rc=$rc)"
fi
echo "summary: recheck1=$r1 recheck2=$r2 recheck4=$r4 (re-check 3 is the owner's)"

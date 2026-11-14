#!/bin/bash
# T-05 (card acceptance A1-A7; rulings R65-R83): the mechanical checks, on the runs this card names:
#   capture trial 2, docs/evidence/T-05/runs/lab-20261114T043339Z (rows C7 and C6 under tracelogger; the demo run),
#   and the regression run docs/evidence/T-05/runs/sim-20261114T054220Z (U3). Trial 1 (lab-20261114T041215Z) is kept
#   as the record of the first capture attempt and is only listed.
# - A1: the traced run: COMPLETE under TCG, the evidence check and a6 PASS, 12/12, both trace files dumped and
#       hashed (the committed files have the recorded sizes and hashes), no sign of lost events.
# - A2: the cross-check run again here on the committed filtered trace text: its report is the committed one, byte
#       for byte; it says AGREE and A2 PASS for both rows. "Failing on an edited copy": tests/host/test_ktrace.py.
# - A3: the page written twice here and from a clone of HEAD made here: each identical to the committed page; the
#       generator's tests (verdicts as the checker's JSON says, the opening cycle is the K2 break, no claim word);
#       the page's script under nodejs (make hero-test); the committed red/green record of R83 (and R82's, counted).
# - A4: C7's block covers the checker's K2 break; C6 has no wait over one tick (from the reports written here).
# - A5: the baseline gate on the owner's baseline (exit 0); the checker's files equal the tag checker-v1; the lab
#       run 12/12 and the sim run 21/21.
# - A6: system-profiler.md, the owner's result block, the screenshot.
# - A7: report.md is there.
# - Also: make host-test and make hero-test.
# What it does not run again: QEMU, and QNX's traceprinter (the decode of the two .kev files into text needs the
# SDP's host tool; its record is timeline/<run>/decode.txt, and the filtered text's hashes are checked here).
# Host only. No network. Runs in the sandbox or in a plain shell: temporary files go where `mktemp -d` puts them, and
# no sandbox-only variable is used. It writes nothing in the repository except what make host-test builds under
# build/. In what it prints, its temporary folder is shown as $D.
# Usage, from anywhere:  docs/evidence/T-05/acceptance-checks.sh
# Prints each command's result; exit 0 only if every check gave its expected result.
set -uo pipefail
cd "$(dirname "$0")/../../.." || exit 2
[ $# -eq 0 ] || { echo "usage: $0"; exit 2; }
# R42/R43: the lab's evidence check refuses to run with any GIT_* variable set; everything below runs without them.
removed=$(compgen -e | grep '^GIT_' | tr '\n' ' ')
for v in $removed; do unset "$v"; done
echo "GIT_* variables removed: ${removed:-none}"

E=docs/evidence/T-05
RUNNAME=lab-20261114T043339Z
LAB=$E/runs/$RUNNAME
SIM=$E/runs/sim-20261114T054220Z
TL=$E/timeline/$RUNNAME
VER=$E/verdicts/$RUNNAME
PAGE=$E/hero/hero.html
BASE_COMMIT=52c59b589a0f793f8f2ba525e8605e473d955ce2    # the owner's baseline commit (T-04a R64)
D=$(mktemp -d) || exit 2
trap 'rm -rf -- "${D:?}"' EXIT
shown() { sed -e "s#$D#\$D#g"; }
bad=0
expect() { if [ "$1" = "$2" ]; then echo "CHECK PASS  $3"; else echo "CHECK FAIL  $3 (got '$1', expected '$2')" | shown; bad=1; fi; }
sha() { sha256sum "$1" | cut -d' ' -f1; }
count() { grep -c -- "$1" "$2" || true; }                 # grep -c prints 0 and exits 1 when nothing matches
lines() { tr -d '\r' < "$1/serial.log"; }                 # serial logs keep CRLF line ends
field() { tr ' ' '\n' < "$2" | sed -n "s/^$1=//p"; }      # field NAME FILE: every value of NAME= in FILE
test_ok() {   # test_ok NAME FILE: how often unittest -v reports NAME as ok (on the name's line, or on the docstring line after it)
  awk -v t="$1 (" 'index($0, t) == 1 { if ($0 ~ / \.\.\. ok$/) n++; else pending = 1; next }
                   pending { if ($0 ~ / \.\.\. ok$/) n++; pending = 0 } END { print n + 0 }' "$2"
}
gen() {   # gen OUT: the page from the committed evidence, as the card's commands wrote it
  python3 -I host/hero_page.py --run "$LAB" --rows C7,C6 --verdicts "$VER" --timeline "$TL" --checker-label checker-v1 --out "$1"
}

echo "commit: $(git rev-parse HEAD) (tracked files changed since: $(git status --porcelain --untracked-files=no | wc -l))"
for f in $E/acceptance-checks.sh host/hero_page.py host/ktrace.py host/evidence.py host/a6_check.py host/baseline_gate.py \
         tests/hero/hero_frames.js tests/hero/test_hero_frames.py tests/host/test_hero_page.py tests/host/test_ktrace.py \
         "$LAB/serial.log" "$LAB/ktrace.txt" "$LAB/env.txt" "$LAB/deploy-manifest.txt" "$VER/C7.json" "$VER/C6.json" \
         "$TL/C7.align.json" "$TL/C6.align.json" "$TL/C7.filtered.txt" "$TL/C6.filtered.txt" "$TL/decode.txt" "$PAGE"; do
  echo "sha256 $(sha "$f")  $(wc -c < "$f") B  $f"
done
python3 --version
node=$(command -v nodejs || command -v node || true)
echo "nodejs: $([ -n "$node" ] && "$node" --version || echo MISSING)"
grep -E '^(accelerator|qemu_version|sdp_version_owner)=' "$LAB/env.txt"
ls $E/runs

echo; echo "## A1: the traced lab run (capture trial 2)"
expect "$(find "$LAB" -maxdepth 1 -type f | wc -l)/$(find "$LAB" -maxdepth 1 -type f -size 0 | sed 's#.*/##' | tr '\n' ' ')" "12/qemu.stdout " \
       "the run folder holds 12 files; the only empty one is qemu.stdout"
grep -E '^(status|reason)=' "$LAB/result.txt"
expect "$(sed -n 's/^status=//p' "$LAB/result.txt")" COMPLETE "the lab run is COMPLETE"
expect "$(sed -n 's/^accelerator=//p' "$LAB/env.txt")" tcg "it ran under TCG (env.txt)"
expect "$(sed -n 's/^mutant=//p' "$LAB/deploy-manifest.txt")" none "no mutant"
o=$(python3 -I host/evidence.py check-run "$LAB"); rc=$?
echo "\$ python3 -I host/evidence.py check-run $LAB   ->   $(printf '%s\n' "$o" | tail -1)"
expect "$rc/$(printf '%s\n' "$o" | tail -1)" "0/PASS run=$RUNNAME (0 problem(s))" "the evidence check on the lab run: exit 0, PASS, 0 problems"
a6=$(python3 -I host/a6_check.py $E/runs); rc=$?
echo "\$ python3 -I host/a6_check.py $E/runs"; echo "$a6"
expect "$rc" 0 "a6_check on the card's runs: exit 0"
expect "$(printf '%s\n' "$a6" | grep -c "^A6 PASS run=$RUNNAME (acceptance)$")" 1 "a6 PASS on the lab run as an acceptance run (its simd sections replayed)"
lines "$LAB" | grep -E '^(TEST C[67]|TESTS) ' | cut -c1-150
expect "$(lines "$LAB" | grep -E '^TESTS ')" "TESTS total=12 pass=12 fail=0 inconclusive=0" "TESTS 12/12 PASS"
expect "$(lines "$LAB" | grep -cE '^TEST C6 PASS logblock_F1_no_contact ')/$(lines "$LAB" | grep -cE '^TEST C7 PASS logblock_F5_contact_while_log_blocked ')" "1/1" \
       "rows C6 and C7: the runner's expected plant facts held (C7's is the contact while the log is blocked)"
cat "$LAB/ktrace.txt"
expect "$(sed -n 's/^ktrace_rows=//p' "$LAB/ktrace.txt")/$(sed -n 's/^overall=//p' "$LAB/ktrace.txt")" "C6 C7/OK" "ktrace.txt: rows C6 and C7, overall OK"
for row in C6 C7; do
  grep "^row=$row " "$LAB/ktrace.txt" > "$D/kt-$row.txt"
  expect "$(field state "$D/kt-$row.txt")/$(field tracelogger_exit "$D/kt-$row.txt")/$(field match "$D/kt-$row.txt")/$(field tracelogger_match "$D/kt-$row.txt")/$(field logger_lines "$D/kt-$row.txt")/$(field usable "$D/kt-$row.txt")" \
         "ok/0/yes/yes/0/yes" "$row: tracelogger ended with 0, the dump matches the guest's file, the guest's tracelogger is the SDP's, no logger message, usable"
  expect "$([ -s "$LAB/ktrace/$row.kev" ] && echo "$(wc -c < "$LAB/ktrace/$row.kev")/$(sha "$LAB/ktrace/$row.kev")")" \
         "$(field kev_bytes "$D/kt-$row.txt")/$(field kev_sha256 "$D/kt-$row.txt")" "$row: the committed .kev has the recorded size and SHA-256"
done

echo; echo "## A2 and A4: alignment and the cross-check, run again on the committed filtered text"
mkdir "$D/tl"
for row in C7 C6; do
  expect "$([ -s "$TL/$row.filtered.txt" ] && sha "$TL/$row.filtered.txt")/$(wc -c < "$TL/$row.filtered.txt")" \
         "$(field filtered_text_sha256 "$TL/$row.filter.txt")/$(field filtered_text_bytes "$TL/$row.filter.txt")" \
         "$row: the committed filtered text has the size and SHA-256 its filter record names"
  python3 -I host/ktrace.py check "$LAB" --row $row --text "$TL/$row.filtered.txt" --verdict "$VER/$row.json" --out "$D/tl" > "$D/$row.check.out" 2>&1; rc=$?
  echo "\$ python3 -I host/ktrace.py check $LAB --row $row --text $TL/$row.filtered.txt --verdict $VER/$row.json --out \$D/tl   (exit $rc)"
  grep -E '^(trace|alignment|crosscheck|A2|A4|send not delivered|tolerated)' "$D/tl/$row.crosscheck.txt" | cut -c1-230
  expect "$rc" 0 "$row: ktrace.py check exit 0"
  for f in $row.crosscheck.txt $row.align.json; do
    if [ -s "$D/tl/$f" ] && [ -s "$TL/$f" ] && cmp -s "$D/tl/$f" "$TL/$f"; then same=yes; else same=no; fi
    expect "$same/$(wc -c < "$D/tl/$f")" "yes/$(wc -c < "$TL/$f")" "$f written now is the committed one, byte for byte (the page reads both)"
  done
  expect "$(grep -c '^trace: COMPLETE (buffer numbers consecutive on every CPU' "$D/tl/$row.crosscheck.txt")" 1 "$row: the trace is complete (no lost buffer on any CPU; every kernel-call entry has its exit; every tick found)"
  expect "$(grep -c '^alignment: every one of the 700 ticks is named by simd.s TimerSettime deadline' "$D/tl/$row.crosscheck.txt")" 1 "$row: every one of the 700 ticks is found in the kernel trace"
  expect "$(grep -cx 'crosscheck: AGREE' "$D/tl/$row.crosscheck.txt")/$(grep -c '^A2 PASS: ' "$D/tl/$row.crosscheck.txt")" "1/1" "$row: AGREE, A2 PASS"
  expect "$(grep -c '^write [0-9]*: .*: agree$' "$D/tl/$row.crosscheck.txt")/$(grep -c '^write [0-9]*: ' "$D/tl/$row.crosscheck.txt")/$(grep -c '(difference 0), reply tick .*(difference 0): agree$' "$D/tl/$row.crosscheck.txt")" \
         "8/8/8" "$row: 8 log writes, each agrees, every tick difference 0"
done
expect "$(grep -c '^A4 PASS block_covers_break: the checker.s K2 first break is tick 510: the control thread.s write of 53 bytes waits from tick 506 to tick 514 in the kernel trace (simd: 506 to 514), which covers it$' "$D/tl/C7.crosscheck.txt")" 1 \
       "A4, C7: the control thread's 53-byte log write waits from tick 506 to tick 514 and covers the checker's K2 break, tick 510"
expect "$(grep -c '^A4 PASS no_block: .* the longest wait spans 0 tick(s) (at most 1 allowed)$' "$D/tl/C6.crosscheck.txt")" 1 "A4, C6: no wait of the control thread on the log over one tick"
expect "$(grep -c '^send not delivered, tolerated (R74): ' "$D/tl/C7.crosscheck.txt")/$(grep -c '^send not delivered, tolerated (R74): ' "$D/tl/C6.crosscheck.txt")" "1/1" \
       "R74: in each row one send at the run's last tick never reached simd; it is listed, and tolerated only there"
python3 -I -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p test_ktrace.py > "$D/ktrace-tests.txt" 2>&1; rc=$?
grep '^Ran \|^OK\|^FAILED' "$D/ktrace-tests.txt"
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/ktrace-tests.txt")/$(count ' \.\.\. ok$' "$D/ktrace-tests.txt")" "0/32/32" \
       "A2 on edited copies (a missing tick, a shifted block, lost events, ...): test_ktrace.py exit 0, 32 tests, 32 ok"

echo; echo "## A3: the hero page"
expect "$([ -s "$PAGE" ] && git ls-files --error-unmatch "$PAGE" > /dev/null 2>&1 && echo tracked)" tracked "the committed page is there, non-empty and tracked ($(wc -c < "$PAGE") B)"
mkdir "$D/a" "$D/b"
gen "$D/a/hero.html" | shown; gen "$D/b/hero.html" | shown
git clone -q . "$D/clone" && git -C "$D/clone" checkout -q --detach "$(git rev-parse HEAD)"
expect "$(git -C "$D/clone" rev-parse HEAD)/$(git -C "$D/clone" status --porcelain | wc -l)" "$(git rev-parse HEAD)/0" "a clone of HEAD in another folder, clean"
( cd "$D/clone" && gen hero-clone.html )
for f in "$D/a/hero.html" "$D/b/hero.html" "$D/clone/hero-clone.html"; do
  if [ -s "$f" ] && [ -s "$PAGE" ] && [ "$(wc -c < "$f")" = "$(wc -c < "$PAGE")" ] && cmp -s "$f" "$PAGE"; then same=yes; else same=no; fi
  expect "$same" yes "identical to the committed page, same size: $(echo "$f" | shown)"
done
python3 -I -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p test_hero_page.py > "$D/page-tests.txt" 2>&1; rc=$?
grep '^Ran \|^OK\|^FAILED' "$D/page-tests.txt"
expect "$rc/$(sed -n 's/^Ran \([0-9]*\) tests.*/\1/p' "$D/page-tests.txt")/$(count ' \.\.\. ok$' "$D/page-tests.txt")" "0/36/36" "test_hero_page.py: exit 0, 36 tests, 36 ok"
for t in test_the_verdicts_are_the_checkers test_only_the_three_verdict_words test_no_claim_word test_r83_the_run_selector_is_one_group \
         test_the_jump_and_the_stopping_line_come_from_the_checkers_numbers test_the_committed_page_is_what_the_program_writes \
         test_no_clock_no_path_no_network_no_library test_a_disagreement test_an_incomplete_trace; do
  expect "$(test_ok "$t" "$D/page-tests.txt")" 1 "generator test $t: ok"
done
python3 -I - "$PAGE" "$VER" > "$D/words.txt" <<'PY'
import json, re, sys
page = open(sys.argv[1], encoding="utf-8").read()
data = json.loads(re.search(r"(?s)<script>var DATA=(.*?);</script>", page).group(1).replace("<\\/", "</"))
for r in data["rows"]:
    with open("%s/%s.json" % (sys.argv[2], r["row"]), encoding="utf-8") as f:
        v = json.load(f)
    words = [q["verdict"] for q in v["rules"] if q["verdict"]]          # a rule that does not apply has no verdict
    worst = "FAIL" if "FAIL" in words else "INCONCLUSIVE" if "INCONCLUSIVE" in words else "PASS"
    print("%s page=%s checker=%s rules=%s" % (r["row"], r["result"]["word"], worst, ",".join("%s:%s" % (q["rule"], q["verdict"] or "does-not-apply") for q in v["rules"])))
k2 = [q for q in json.load(open(sys.argv[2] + "/C7.json", encoding="utf-8"))["rules"] if q["rule"] == "K2"][0]
print("opens row=%s cycle=%s k2_first_break=%s" % (data["rows"][0]["row"], data["rows"][0]["jump"], k2["facts"]["first_break_tick"]))
PY
rc=$?; cat "$D/words.txt"
expect "$rc/$(grep -c '^C7 page=FAIL checker=FAIL ' "$D/words.txt")/$(grep -c '^C6 page=PASS checker=PASS ' "$D/words.txt")" "0/1/1" \
       "the page's whole-run words are the checker's: C7 FAIL, C6 PASS (read here from the page's data block and the checker's JSON)"
expect "$(grep -cx 'opens row=C7 cycle=510 k2_first_break=510' "$D/words.txt")" 1 "the page opens on row C7 at the checker's K2 first break, cycle 510"
expect "$(grep -ciwE 'proven|verified|safe|secure|guaranteed|certified|real-time' "$PAGE")" 0 "no claim word in the committed page (whole words, any case)"
expect "$(grep -cE 'https?://|src=|href=|@import|url\(' "$PAGE")" 0 "the page loads nothing: no address, no src, no href, no import"
# R83 changed the generator after R82's record: the record that covers today's page is R83's (it runs R82's and
# R81's mutants again). R82's stays as the record of that round and is only counted.
R83=$E/r83-redgreen.txt
R83_HEAD=$(sed -n 's/^commit under test: \([0-9a-f]*\);.*/\1/p' "$R83")
echo "the committed red/green record of R83 ran on ${R83_HEAD:-?}"
expect "$(git diff --name-only "$R83_HEAD" HEAD -- host/hero_page.py tests/hero tests/host/test_hero_page.py "$PAGE" | wc -l)" 0 \
       "the generator, its two test files, the harness and the page are unchanged since that record"
expect "$(count '^CHECK PASS' "$R83")/$(count '^CHECK FAIL' "$R83")/$(grep -cx 'r83 red/green: ALL PASS' "$R83")" "100/0/1" \
       "r83-redgreen.txt: 100 CHECK PASS, 0 CHECK FAIL, ALL PASS"
expect "$(grep -c '^CHECK PASS RED ' "$R83")/$(grep -c '^CHECK PASS GREEN ' "$R83")/$(grep -c '^CHECK PASS [pqr]m[0-9]* caught' "$R83")/$(grep -c '^CHECK PASS identical to the committed page: ' "$R83")" \
       "14/14/68/3" "of them: 14 red, 14 green, 68 mutants caught (25 of R83, R82's 16 and R81's 27 again), the page identical 3 times (and 1: the working tree's page is the commit's)"
R82=$E/r82-redgreen.txt
expect "$(count '^CHECK PASS' "$R82")/$(count '^CHECK FAIL' "$R82")/$(grep -cx 'r82 red/green: ALL PASS' "$R82")" "61/0/1" \
       "r82-redgreen.txt (the record of R82's round, on $(sed -n 's/^commit under test: \([0-9a-f]*\);.*/\1/p' "$R82")): 61 CHECK PASS, 0 CHECK FAIL, ALL PASS"

echo; echo "## A5: no regression"
mkdir "$D/gate"            # the gate refuses to run from inside the tree it checks: a copy from the baseline's commit
git show "$BASE_COMMIT:host/baseline_gate.py" > "$D/gate/baseline_gate.py"
expect "$([ -s "$D/gate/baseline_gate.py" ] && echo yes)" yes "a copy of host/baseline_gate.py from the baseline's commit ${BASE_COMMIT:0:12}, outside the tree"
python3 -I "$D/gate/baseline_gate.py" --repo . --baseline-commit "$BASE_COMMIT" > "$D/gate.txt" 2>&1; rc=$?
echo "\$ python3 -I \$D/gate/baseline_gate.py --repo . --baseline-commit $BASE_COMMIT   (exit $rc)"; shown < "$D/gate.txt"
expect "$rc/$(grep -c '^baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)$' "$D/gate.txt")" "0/1" \
       "the baseline gate on the owner's baseline: exit 0, PASS"
expect "$(git log -1 --format=%H -- tests/baseline/verdicts.json)" "$BASE_COMMIT" "the last commit that touched the baseline is the owner's ${BASE_COMMIT:0:12}"
git diff --quiet checker-v1 HEAD -- checker/ docs/checker-rules.md host/a6_check.py host/evidence.py; rc=$?
expect "$rc" 0 "the checker's files, its rules document, a6_check.py and evidence.py at HEAD equal the tag checker-v1 (R66; the page's label)"
grep -E '^(status|reason)=' "$SIM/result.txt"
expect "$(sed -n 's/^status=//p' "$SIM/result.txt")" COMPLETE "the sim run is COMPLETE"
expect "$(lines "$SIM" | grep -E '^TESTS ')" "TESTS total=21 pass=21 fail=0 inconclusive=0" "make sim 21/21 PASS"
o=$(python3 -I host/evidence.py check-run "$SIM"); rc=$?
expect "$rc/$(printf '%s\n' "$o" | tail -1)" "0/PASS run=$(basename "$SIM") (0 problem(s))" "the evidence check on the sim run: exit 0, PASS, 0 problems"
expect "$(printf '%s\n' "$a6" | grep -c "^A6 PASS run=$(basename "$SIM") (acceptance)$")" 1 "a6 PASS on the sim run as an acceptance run"
expect "$(printf '%s\n' "$a6" | grep -c '^A6 FAIL')" 0 "a6 refuses none of the card's runs"

echo; echo "## A6: the owner's System Profiler step"
SP=$E/system-profiler.md
expect "$([ -s "$SP" ] && echo yes)" yes "system-profiler.md is there"
grep -E '^(Momentics IDE version|SHA-256 of the file opened|Opened in System Profiler|Screenshot committed|Date)' "$SP"
expect "$(grep -c '^Opened in System Profiler: yes ' "$SP")" 1 "the owner's result: opened in System Profiler"
expect "$(sed -n 's/^SHA-256 of the file opened (sha256sum): //p' "$SP")" "$(sha "$LAB/ktrace/C7.kev")" "the file the owner opened has the SHA-256 of the committed C7.kev"
expect "$(grep -c '^Same interval as the hero page (5190.685 ms to 5268.585 ms, 77.900 ms): yes\.' "$SP")" 1 "the owner found the same interval as the page"
expect "$([ -s $E/system-profiler-C7.png ] && git ls-files --error-unmatch $E/system-profiler-C7.png > /dev/null 2>&1 && echo tracked)" tracked \
       "the owner's screenshot is committed ($(wc -c < $E/system-profiler-C7.png) B)"

echo; echo "## A7: the report"
expect "$([ -s $E/report.md ] && echo yes)" yes "report.md is there"
expect "$(grep -c '^## T-05 report' $E/report.md)" 1 "it is the T-05 report"

echo; echo "## The host tests and the page's script"
make host-test > "$D/host-test.txt" 2>&1; rc=$?
tail -1 "$D/host-test.txt"
expect "$rc/$(tail -1 "$D/host-test.txt")" "0/host-test: PASS (842 tests, 0 skipped)" "make host-test: exit 0, 842 tests, 0 skipped"
make hero-test > "$D/hero-test.txt" 2>&1; rc=$?
head -1 "$D/hero-test.txt"; tail -1 "$D/hero-test.txt"
expect "$rc/$(tail -1 "$D/hero-test.txt")" "0/hero-test: PASS (56 tests, 0 skipped)" "make hero-test: exit 0, 56 tests, 0 skipped (the page's script under nodejs)"

echo
if [ "$bad" = 0 ]; then echo "T-05 acceptance checks: ALL PASS"; else echo "T-05 acceptance checks: FAILED"; fi
exit "$bad"

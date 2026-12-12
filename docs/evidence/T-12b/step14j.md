# T-12b step 14j: checker-v8-pre's run-gate tie, and the two differences explained (NEXT 131; R409 items 1-2)

Engineering output, not published (R187). checker-v8-pre is a working name: not a tag, not frozen.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `7baa091` (the owner's R409 commit). NEXT 131 copied as
  `next-131.txt` (sha256 8279c85b). R409 item 3 (A6 with `V8_RUN_GATE`) is the next commit (step 14k), with the suite,
  as the NEXT's "each item committed with the suite" asks; step 15 after it.
- Compaction: one, automatic, at 2026-12-12T18:10:22Z, after NEXT 131 was printed and before any R409 work
  (`step14j/compactions.txt`, from the session's transcript by `docs/evidence/T-16/compactions.py`). After it:
  `next-131.txt`, R409 in `docs/tasks/T-12b.md` and the resume note's NOW section were read again before the first
  step (R339).
- R405 item 1: this commit changes `checker8/`, as R409 item 1 rules it; no other stop case arose.

## 1. The tie (R409 item 1)

**The change** (`step14j/evidence_in.diff`, GNU `diff -U0` against HEAD's blob): `checker8/evidence_in.py` gate_run()
took the line after the run gate's `A6 PASS run=<run> (acceptance)` only when it started `  rule 9: replay driver `
(HEAD's line 656). It now takes it when `RULE9_RE` matches it at its start:

    RULE9_RE = re.compile(r"  rule 9(?: \((?:[A-Za-z0-9-]{1,24})?(?: [A-Za-z0-9-]{1,24})*\))?: replay driver ")

that is, exactly the gate's two forms: `host/a6_check.py:448`'s `  rule 9: replay driver ...` (committed-form
sections) and `host/a6_forms8.py:439`'s `  rule 9 (<labels>): replay driver ...` (T-07-form and 2D sections), where
`<labels>` is a6_forms8's own list: each new-form section's name without `simd.`, sorted, joined by one space. A name is
a simd section name as `host/evidence.py:83` takes it (`simd(?:\.[A-Za-z0-9-]{1,24})?`; simd's own `label_ok()`,
`target/sim/simd.c:1019-1031`, the same characters), so a label is `[A-Za-z0-9-]{1,24}`, or empty for a section named
`simd` alone (simd run without `--label`), which sorts first: `rule 9 (): ...` or `rule 9 ( C1 C2): ...`. The ancestry
line a6_forms8 prints after it is read as before. Nothing else in checker8 changed.

**The test** `tests/host/test_t12b_tie.py` (6 tests; checker8's evidence_in.py loaded by path, sys.path restored; its
subprocess call stood in for, so the gate's output is given):
- the committed form taken; block L's two real new-form lines taken (L1's `rule 9 (C1 C2 C3 C4 C5 C6 C7 C7-replay C8 C9
  I1 I2 L1 L2 L3)`, L2's `rule 9 (M1 M2 M3 M4 M5)`, from `step14i/rule9-forms.txt`); every label list the gate can
  print, built by a6_forms8's own expression (one label, five, `simd` alone, `simd` with two others, a 24-character
  label, `C7-replay` beside `C7`);
- 23 other lines refused with the tie's own reason (a missing or doubled space, `( )`, `(C1 )`, a comma, `/`, `[ ]`,
  `_` and `.` in a label, a 25-character label, `rule 99`, one or three leading spaces, `drivers`, no space after
  `driver`, the ancestry line, an empty line, the summary line); no line after the PASS line refused;
- block L's committed L1 copy (`docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z`, `serial-log.txt` as `serial.log`
  in a scratch copy) judged by `checker8/check.py matrix`: exit 0, `evidence.run_gate` empty (HEAD: one problem, "the
  run gate accepted run lab-20261212T170149Z without its rule 9 replay line"), and every cell of its 15 rows the one
  `step14i/v8-tie-probe-l1.txt` gave with the condition widened in memory.

**Red, green and mutants** (`step14j/step14j_record.sh` sha256 6d3f6178, record `step14j/record.txt`; each a fresh
clone of `7baa091` under `build/t12b/step14j/clones/`, the test copied in):

    bash --norc docs/evidence/T-12b/step14j/step14j_record.sh > docs/evidence/T-12b/step14j/record.txt 2>&1

| clone | checker8/evidence_in.py | result | failing tags |
|---|---|---|---|
| red | HEAD's (7a364501) | exit 1, `FAILED (failures=9)` (as wanted) | T12B-TIE-l1-gate T12B-TIE-new T12B-TIE-new-l2 T12B-TIE-new-labels |
| green | the tree's (470274cf) | exit 0, `Ran 6 tests`, `OK` | none |
| m-old | green with HEAD's condition back (R409's mutant) | exit 1, `failures=9` (caught) | T12B-TIE-l1-gate T12B-TIE-new T12B-TIE-new-l2 T12B-TIE-new-labels |
| m-loose | green taking any line starting `  rule 9` | exit 1, `failures=17` (caught) | T12B-TIE-other |
| m-draft | green with this step's first draft of RULE9_RE (labels `[A-Za-z0-9_.-]+`, none empty) | exit 1, `failures=5` (caught) | T12B-TIE-new-labels T12B-TIE-other |

unittest counts each failing subTest as a failure. Last line: `STEP14J_TIE=PASS (red, green, 3 mutants; 0 not as
wanted)`.

**A4 again** (`step14j/a4_again.sh` sha256 1fc26ae9, record `step14j/a4.txt`): `docs/evidence/T-12b/a4_v8b.py`
(a4bf1504) against the committed v8b list (453a8df4), as step 11b's green, with `--v8-root` a fresh clone of `7baa091`
holding the tree's `checker8/evidence_in.py` and `--v7-root` a clone at the tag `checker-v7` (d416d11e):

    timeout 14400 bash --norc docs/evidence/T-12b/step14j/a4_again.sh > docs/evidence/T-12b/step14j/a4.txt 2>&1

Its last lines: `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204 UNSEEN=0`, `# exit 0`: the
expected `DIFF=0 LISTED=204` (109 + 95, step 11b's form). No committed accepted run is in the new form, so A4 still
cannot show the tie; the test's L1 case and step 14k's readout do.

## 2. The two differences, from the reports (R409 item 2)

`step14j/differences.py` (sha256 188e5962, record `step14j/differences.txt`) runs `checker8/check.py matrix` (with this
step's tie) on block L's two runs, read as `readout_l.py` remakes them under `build/t12b/readout-l/`, and on the
committed T-04d runs the readout compares them with (`docs/evidence/T-04d/runs/lab-20261119T173829Z`,
`matrix-reference-20261119T175128Z`), and lists every cell whose verdict differs, each with its records' lines in the
runs' serial logs:

    env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B docs/evidence/T-12b/step14j/differences.py

All four runs: exit 0, `run_gate_problems=0`. Last lines: `EXPLAINED C1:K6 C2:K6 C3:K6 C4:K6 C5:K6 C6:K6 C7:K6 C8:K6
C9:K4 C9:K6 I1:K6 I2:K6 M1:K6 M2:K6 M3:K6 M4:K6 M5:K6` and `DIFFERENCES cells=17 traced=17 untraced=0`. Every other
cell of the 20 rows is the same on both sides (L1, L2, L3 and D1 INCONCLUSIVE on both, as in `step14i/
v8-tie-probe-l1.txt`).

**K6, "-" on the committed runs, PASS on block L (16 cells: C1-C9, I1, I2, M1-M5).** The named difference: the new
section carries a LAUNCH line, and its SUMMARY a `reject_total=` field; the committed section has neither.
`host/evidence8.py` section_form() (`:113-120`) calls a section without a LAUNCH line one of the committed form, and
`checker8/rules.py` k6() (`:1027-1029`) gives it "does not apply" with "a section of a committed form: no REJECT record
exists before the new form (D3.5 (a))". In the new form, k6() reads `reject_total` (`:1031`): 0 on every block L row
and no REJECT line, so PASS. For example, C1: committed SUMMARY at `lab-20261119T173829Z/serial.log:1001` (`...
max_lateness_ns=475943 lost=0 complete=1`, no reject_total), no LAUNCH line in the section; new LAUNCH at
`lab-20261212T170149Z` serial line 200 (`LAUNCH prefix=/dev/sim contract=4 plant=1d`), SUMMARY at line 1410 (`...
max_lateness_ns=427737 reject_total=0 lost=0 complete=1`); M1: committed SUMMARY `matrix-reference-20261119T175128Z`
line 898, new LAUNCH line 93 and SUMMARY line 1303. Every row's lines are in the record.

**C9's K4, INCONCLUSIVE on the committed run, PASS on block L.** The committed cell's reason is the timing gate's: "the
plant ran late: cycle 327 was 14.365 ms after its deadline (limit 5 ms), in emulation, under the assumptions below."
The named difference is in the timing records:
- committed C9 (committed form, no CYCLE lines; the gate rebuilds the deadline from TRACE's `wall_ns`,
  `checker8/gates.py:68-76`): TRACE 326 at line 12077 (`wall_ns` 135652258931) and TRACE 327 at line 12079
  (135676330790), 24.07 ms apart, so cycle 327 is 14365473 ns after its rebuilt deadline; the section's own SUMMARY
  (line 12226) says `max_lateness_ns=14071859` (measure 1, the gap less one tick, `docs/trace-format.md:87`: the same
  late cycle);
- block L C9 (new form): CYCLE 327 at line 18435 (`deadline_ns=124008073756 wall_ns=124009276409
  done_ns=124009297920`, 1202653 ns late); over the 400 judged cycles the largest lateness is 1966365 ns and the
  largest overrun 1988241 ns, none over the 5 ms limit; SUMMARY at line 18655 `max_lateness_ns=1379662`.
- As information: the committed form's rebuilt deadline applied to both sections gives 14365473 ns at cycle 327 (1
  cycle over) on the committed section and 1966365 ns at cycle 136 (0 over) on block L's. So the cell differs because
  the committed run had a late cycle and block L's run did not, not because of the change of measure; on the
  committed run the timing gate withheld K4's PASS for that cycle (its reason above; D4.4).

## 3. Before the commit

- **Lists search** (R388 item 2): `python3 -I -B docs/evidence/T-12/lists_search.py build/t12b/step14j-paths.txt` on
  the 16 staged files, record `step14j/lists.txt`. The listings are those step 14i read (`step14i/lists.txt`); only
  `host/a5-check.sh:76` takes this step's files (all 16, its text checks). The runs/ walkers (`host/baseline_gate.py:386`,
  `tests/host/test_markers.py:138`, `test_t12b_doubts.py:76`) and the evidence-folder walkers
  (`test_t04b_r141.py:332`, `test_t04d_r165.py:243`, `test_t04d_r166_decoder.py:265`) key on `runs/`, which this step
  has none of; the pattern callers (`test_t12_readers.py` `*serial.log`, `runs/*/serial.log`, `serial-excerpt.txt`,
  `*.scn`; `test_t12b_witness.py` `runs/*/serial.log`, `*.scn`, `*excerpt*`) take none of them.
- **Words** (`docs/evidence/T-12b/words_search.py`, record `step14j/words.txt`): `SEARCH_TOTAL hits=0`.
- **A5 in the sandbox** (record `step14j/a5-sandbox.txt`, on the staged tree): PASS for the LICENSE line, build/ and
  trace placement, no absolute paths, login name or git e-mail in tracked files, none in trace files read as bytes,
  and no license or key file names; FAIL for `git status` empty and every file equal to HEAD's blob (the files are
  staged, not committed) and for the SDP comparison (`QNX_HOST not set`: the owner's `make a5-check` covers it).
- **Fast set** (record `step14j/fast-set.txt`; every `test_t12b_*`, every `test_t12_*`, `test_a5_check`,
  `test_t04c_r147`, run from tests/host with `-f`): its first run stopped at its first failure, T12-I-holds (note 5);
  the record is the run after the fix. Then the full suite: `suite-step14j*.txt`.

## Notes for the lead

1. **The tie takes the empty label.** a6_forms8 prints the label list of a run with a section named `simd` alone as
   `rule 9 ()` or `rule 9 ( C1 ...)`. R409 item 1 asks for "exactly the run gate's two rule-9 line forms", so the tie
   takes those as the gate prints them, and refuses `_`, `.` and labels over 24 characters, which the gate cannot print
   (the draft did the reverse: `m-draft` in the table). `git grep` finds no committed serial log with a bare
   `=== CRASHLAB BEGIN simd` line; the lab's runs give every simd a `--label`.
2. **K4's tracing names a run difference, not a form difference.** R409 item 2's example kinds are a record one form
   carries and the other does not. C9's K4 is traced to the timing records' values (a 24 ms gap in the committed run),
   with the form difference beside it (no CYCLE lines, so the deadline is rebuilt). The rebuilt measure applied to
   block L's own TRACE lines gives no late cycle either, so the measure is not the cause.
3. **SUMMARY's `max_lateness_ns` is not the gate's measure.** It is measure 1 (`docs/trace-format.md:87`; on block L
   1379662 ns, against the largest CYCLE lateness of 1966365 ns). differences.py uses it only as a consistency check.
4. **R409 item 3 is the next commit.** This commit keeps `readout_l.py` and `readout/readout-l.txt` as HEAD has them
   (`V8_RUN_GATE l1=refused l2=refused`, from the old tie); step 14k changes the readout, remakes readout-l.txt and adds
   the planted refusal. Its files were made beside this step's and are held under `build/t12b/step14k-held/` until
   then.
5. **The fast set caught my first comment.** The first version of the comment above `RULE9_RE` named the v7 run gate's
   file, and `tests/host/test_t12_independence.py:112` refuses a checker8 file that names it anywhere (T12-I-holds;
   the fast set's first run, `FAILED (failures=1)` after 86 tests). The comment now says "the line the gate keeps from
   checker-v7's gate"; `checker8/evidence_in.py` went from ef43deeb to 470274cf, and the record, the differences and
   A4 were made again on 470274cf (the results above are those runs').

# T-12b step 14k: A6 with checker-v8-pre's run gate and cells (NEXT 131; R409 item 3)

Engineering output, not published (R187). checker-v8-pre is a working name: not a tag, not frozen.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `dbbc579` (step 14j, R409 items 1-2). This is R409
  item 3, committed on its own with the suite (the NEXT: "each item committed with the suite").
- Compactions: the one of step 14j (2026-12-12T18:10:22Z); none since (`step14k/compactions.txt`).
- R405 item 1: no stop case. Nothing under target/, checker/, checker8/ or tools/loop/ changes here.

## 1. The readout (R409 item 3)

`docs/evidence/T-12b/readout_l.py` (from 8b3f0027 to ec033587). A6 now also requires, for each boot:
- `V8_RUN_GATE <m>=accepted`: checker-v8-pre's own run gate tie accepted the run (its matrix.json's
  `evidence.run_gate` empty); a refusal is the A6 reason `<m> V8_RUN_GATE refused`;
- `V8CHECK <m> as expected`: every row's eight cells are EXPECTED_V8, the cells `step14i/v8-tie-probe-l1.txt` and
  `-l2.txt` gave with the tie widened in memory (the cells R409 item 1's tie now gives, step 14j's L1 test), and the
  cells that differ from checker-v8-pre's cells on the committed T-04d run are exactly EXPLAINED_V8, the 17 cells step
  14j traced (`step14j/differences.txt`'s EXPLAINED line). One `V8DIFF <row> <rule> committed=<v> new=<v>
  explained=<yes|no>` line per differing cell. A cell not as expected, a difference not explained, an explained
  difference that did not occur, or a row not read on both runs is an A6 reason.
The V8_RUN_GATE line now says "an A6 condition from R409 item 3". Five selftest cases cover v8_problems() (16 in all).

**The readout** (record `readout/readout-l.txt`, the committed copies, the command of stop-14i.md section 3):

    env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B docs/evidence/T-12b/readout_l.py \
      --l1 docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z \
      --l2 docs/evidence/T-12b/block-l/l2/matrix-reference-20261212T171023Z \
      --decode-l1 docs/evidence/T-12b/block-l/l1/records/decode-l1.txt \
      --decode-l2 docs/evidence/T-12b/block-l/l2/records/decode-l2.txt \
      --records-l1 docs/evidence/T-12b/block-l/l1/records --records-l2 docs/evidence/T-12b/block-l/l2/records

Exit 0. Its last lines: `A6=PASS malformed=0 inconclusive=0 differs=0` and `V8_RUN_GATE l1=accepted l2=accepted
(checker-v8-pre's own tie to the run gate; an A6 condition from R409 item 3)`, with `V8 l1 exit 0 run
lab-20261212T170149Z run_gate_problems=0`, `V8 l2 exit 0 run matrix-reference-20261212T171023Z run_gate_problems=0`,
`V8CHECK l1 as expected`, `V8CHECK l2 as expected`, and 17 `V8DIFF ... explained=yes` lines (C1-C9, I1, I2, M1-M5 K6;
C9 K4), none `explained=no`. Against HEAD's readout-l.txt (`git diff`, 39 lines added, 20 removed) only the script
line, the two `V8` lines, the 16 `v8` row lines (all INCONCLUSIVE before, the probe's cells now) and the
`V8_RUN_GATE` line changed, and the `V8DIFF` and `V8CHECK` lines are new: every REMADE, TIE, NOTE, RUNGATE, LABROW,
TESTS, MALFORMED and DECODE line is as step 14i's.

## 2. The try plants the refusal (R409 item 3)

`step14k/readout_red.sh` (sha256 7c0f7079, record `step14k/readout-red.txt`): the tree's readout_l.py in a fresh
clone of HEAD whose `checker8/evidence_in.py` has gate_run()'s condition before step 14j planted back (the diff is in
the record), on the committed copies with the same command.

    bash --norc docs/evidence/T-12b/step14k/readout_red.sh > docs/evidence/T-12b/step14k/readout-red.txt 2>&1

The plant, as the record shows it: `-    if not after or not RULE9_RE.match(after[0]):` /
`+    if not after or not after[0].startswith("  rule 9: replay driver "):` (HEAD's file 470274cf, the clone's
f6f0baab). The readout there: `V8 l1 exit 0 ... run_gate_problems=1 (the run gate accepted run lab-20261212T170149Z
without its rule 9 replay line)`, the same for l2, both `V8CHECK` lines naming the cells not as expected and the
differences not explained, `A6=FAIL (l1 V8_RUN_GATE refused; ...)`, `V8_RUN_GATE l1=refused l2=refused`; exit 1. Last
lines: `RESULT exit=1 A6=FAIL V8_RUN_GATE l1=refused l2=refused wanted=exit 1, A6=FAIL, both refusals named
as_wanted=yes` and `READOUT_RED=PASS`.

Also: the readout's selftest (`step14k/readout-selftest.txt`) and step 14i's two TIE reds (`step14i/readout_reds.sh`,
unchanged, bd3326ba) on this readout (`step14k/readout-reds-again.txt`).

`SELFTEST 16 of 16 as expected` (`# exit 0`); `READOUT_REDS=PASS (2 planted, 2 caught by their own TIE line)`.

## 3. Before the commit

- **Lists search** (R388 item 2; record `step14k/lists.txt`, the 12 staged files): the listings are step 14j's; only
  `host/a5-check.sh:76` takes them (all 12, its text checks). No file of this step is under a `runs/` folder or named
  `*serial.log`, `*excerpt*` or `*.scn`.
- **Words** (`step14k/words.txt`): `SEARCH_TOTAL hits=0`.
- **A5 in the sandbox** (`step14k/a5-sandbox.txt`, the staged tree): as step 14j's, PASS for the LICENSE line, build/
  and trace placement, no absolute paths, login name or git e-mail, none in trace files, no license or key file
  names; FAIL for `git status` empty and the HEAD blobs (staged, not committed) and the SDP comparison (`QNX_HOST`
  not set in the sandbox).
- **Fast set** (`step14k/fast-set.txt`; step 14j's set, from tests/host with `-f`): `Ran 382 tests`, `OK`. No test
  runs readout_l.py. Then the full suite: `suite-step14k*.txt`.

## Notes for the lead

1. **The try plants the refusal itself.** Step 14j put the fix in HEAD, so a clone of HEAD no longer refuses; the red
   restores gate_run()'s condition before step 14j in its clone by exact text (refused unless the text is in one
   place) and prints the plant as a diff. The first version of this script (made beside step 14j, before its commit)
   took HEAD's file instead; it was not committed.
2. **EXPECTED_V8 pins block L's 20 rows' cells.** From this commit, a checker8 change that moves any of those cells
   makes the readout's A6 FAIL until EXPECTED_V8 (and EXPLAINED_V8, with step 14j's tracing) is changed with its
   reason. That is R409 item 3's condition as I read it; the readout is an evidence script, not a test, so the suite
   does not run it.
3. **The readout now runs checker-v8-pre four times** (each boot's run and its committed T-04d run); A6's other
   conditions are unchanged.

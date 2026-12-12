# T-12b stop 14i: block L's copies and readout (A6=PASS); checker-v8-pre refuses every run in the new form

NEXT 130 (copy `docs/evidence/T-12b/next-130.txt`, sha256 a44ebb38); R402 item 1, R407 items 3-4, R408. Branch
plant-2d, master 2ac2596, HEAD 05b798a (the owner's R408 commit). Nothing under `target/`, `checker/`, `checker8/`,
`tools/loop/` or `tests/` changed. This is engineering output, not published (R187).

NEXT 130's first item is done: block L's copies and its readout, `A6=PASS`. It is committed with this note. Step 15 is
not started. This is a stop under R405 item 1 ("anything under ... `checker8/`"): the readout found that checker-v8-pre
cannot judge a run whose simd sections are all in the new form, and the fix is a change to `checker8/`. Every run
HEAD's simd makes is such a run. Step 15 copies `checker8/` into the swap, so the ruling comes first.

## 1. Block L as it ran (from the block's records, copied under `block-l/<m>/records/`)

| | L1 (lab) | L2 (reference matrix) |
|---|---|---|
| build | `build-t12b-l1.txt`: 17:01:37Z-17:01:49Z, commit 05b798a, `build_t12b_l1=OK` | `build-t12b-l2.txt`: to 17:10:23Z, commit 05b798a, `build_t12b_l2=OK`, reference blob 5c510674 |
| run | `lab-20261212T170149Z`, 17:01:49Z-17:09:30Z | `matrix-reference-20261212T171023Z`, 17:10:23Z-17:14:05Z |
| result | `qemu_run_rc=0`, `status=COMPLETE`, `stopped_by=guest`, image checks OK | the same |
| decode | `decode=OK`, rows C6 C7 (the lock's), both passes identical | `decode=OK`, row M5 (the lock's) |

No commit was made between L1's build and L2's end: `git log` shows 05b798a, 17:01:26Z, as the last commit.

**The repeat of L1's build command (the lead's note with NEXT 130).** At 17:09:47Z, after L1's run had ended, the L1
build command started again. It stopped at its first check: the scratch folder existed, so nothing was built. Two
things changed:
- The owner's console `build/t12b/l1-build.txt` now holds only the repeat's line. The first build's console was
  overwritten.
- The build script's `stop()` (`build-t12b-l.sh:49`) appends its STOPPED line to an existing record. So the record
  gained one line: `build_t12b_l1=STOPPED ~/t12b-scratch/block-l1 exists already (rename it to repeat)`.

The record is now sha256 8ee4a0d4. Its lines up to and including `build_t12b_l1=OK` hash to fe3ef989. That is the
sha256 the lead's note gives, and the one the run record names (`build_record_sha256=fe3ef989...`). The copy keeps the
file as it is, and the readout ties it as `build_record=prefix` with a NOTE line saying why. The script is committed
and its hash is in the block's records, so I have not changed it.

## 2. The copies (R407 item 4)

`docs/evidence/T-12b/copy_runs_l.py` copies 48 files byte for byte into `docs/evidence/T-12b/block-l/`. Each input is
pinned by sha256 and size, and each copy is checked for home or temporary paths and the login name.
- **Record:** `readout/copy-l.txt` ends `copy_runs=OK (48 files)`.
- **Check:** `--check` reads every input again; `readout/copy-l-check.txt` ends `copy_check=PASS (48 files)`.

**Layout:**
- `block-l/<m>/<run id>/`: the whole run folder, with its own names, except that `serial.log` is copied as
  `serial-log.txt` (see below). The readout rebuilds the folder under `build/t12b/readout-l/<m>/<run id>/` with
  `serial.log`, each file the copy's bytes, and prints a `REMADE` line. The run gate and checker-v8-pre then read it as
  the lab's run.
- `block-l/<m>/records/`: the block's records and the decode recipe's `decode.txt` (as `ktrace-decode.txt`).
- `block-l/<m>/console/`: the owner's two consoles.

**Left out:**
- each `make-image.txt` build log: line 27 names the SDP's folder under the home folder, and the build record gives
  its exit status, `rc make-image=0`;
- the raw serial log (`serial-raw.sha256` names it);
- the decoded trace texts, about 20 MB each (the decode records name their sha256).

**Why this form, not block C's** (a note, R405 item 1): block C's copies were renamed files under `runs/`. Here the
run gate and the checker need the run folder whole, with its own names. So the copies sit outside any folder named
`runs`, where none of the six walkers looks: each globs or lists `docs/evidence/<card>/runs/<name>`. No path here has
a `runs` part, because git's pathspec `*` also crosses `/`, so `docs/evidence/*/runs/*/serial.log` would take one.

**A seventh listing, and why `serial.log` is renamed.** The lists search (`step14i/lists.txt`) found two more calls:
`tests/host/test_t12_readers.py:173` and `:480` take every `docs/evidence/*serial.log`, at any depth. My first copy
kept the name `serial.log`. With it staged, I ran the two tests:
- `T12-A3-v8-committed` (`:182`) FAILED. v7's reader refuses the new-form sections that v8 reads, and the test wants
  the two readers to agree on every committed section.
- The other test (`:478`) passed.

So the result of a walker would change. Instead of a stop, I used block C's form for that one file (`serial-log.txt`,
no `serial.log` name), which is what R407 item 4 asks. I removed the first copy and made the copy again. With the
renamed copy staged, both tests pass (section "Lists, words, A5, tests").

**A5:** A5's item 3 accepts a `.kev` only under `docs/evidence/T-xx/runs/<run>/ktrace/`, or by an exact-path line. So
`host/a5-exemptions.txt` gains three `3 trace 1` lines, one per copied trace (C6, C7, M5). T-04f's `a7/run` traces are
the precedent.

## 3. The readout (`readout/readout-l.txt`, `docs/evidence/T-12b/readout_l.py` sha256 8b3f0027)

Command (repository root):

    env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B docs/evidence/T-12b/readout_l.py \
      --l1 docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z \
      --l2 docs/evidence/T-12b/block-l/l2/matrix-reference-20261212T171023Z \
      --decode-l1 docs/evidence/T-12b/block-l/l1/records/decode-l1.txt \
      --decode-l2 docs/evidence/T-12b/block-l/l2/records/decode-l2.txt \
      --records-l1 docs/evidence/T-12b/block-l/l1/records --records-l2 docs/evidence/T-12b/block-l/l2/records

Exit 0. It reads the committed copies only, through the remade folders (`REMADE l1 ...: 13 files`, `REMADE l2 ...:
12 files`, each `serial-log.txt as serial.log, each the copy's bytes`). Its lines:
- **First lines:** they name the lab's own trace rows (R402 item 1), and that block L ran outside run-block.sh's guard
  by R408 (R408 item 2).
- **Run gate:** `RUNGATE l1 a6=PASS` and `RUNGATE l2 a6=PASS` (host/a6_forms8.py).
- **Lab rows:** 20 `LABROW` lines, each `same=1` against the T-04d committed runs. `TESTS l1 total=15 pass=15 fail=0
  inconclusive=0` and `TESTS l2 total=5 pass=5 fail=0 inconclusive=0`, each equal to the TEST lines counted.
  `MALFORMED l1 0` and `MALFORMED l2 0`. lab_test's reader (`sim_trace_read.h`, step 12) read every new-form row on
  the target.
- **Ties:** every `TIE` line is yes (`TIE l1 all=yes`, `TIE l2 all=yes`). L1's `build_record=prefix` has its NOTE
  line.
- **Decode:** `DECODE=PASS` for both.
- **A6 line:** `A6=PASS malformed=0 inconclusive=0 differs=0`.
- **Last line:** `V8_RUN_GATE l1=refused l2=refused`. This is section 4's finding.

**What changed in readout_l.py** (from cf8b0596):
- R408 item 2's line.
- The REMADE step for a committed copy.
- `--records-<m>` and the TIE lines. These are stricter than the plan: a TIE that is not yes fails A6.
- The NOTE line for a prefix build record.
- The `V8_RUN_GATE` line. It does not decide A6, because plan section 7's A6 is about the lab-side readers' rows.

**Tests of the readout:**
- **Selftest:** `step14i/readout-selftest.txt`, 11 of 11 (six new build-record tie cases).
- **Reds:** `step14i/readout_reds.sh`, record `step14i/readout-reds.txt`. Two planted record copies (a run record
  naming another run, and a build record with a non-STOPPED line after its OK line). Each is caught by its own TIE
  line with `A6=FAIL`: `READOUT_REDS=PASS (2 planted, 2 caught by their own TIE line)`.

## 4. The finding: checker-v8-pre's run-gate tie refuses every all-new-form run

**Facts:**
- `checker8/evidence_in.py:656` (`gate_run()`, from T-12 step 2, aa4fba8) checks the run gate's line after `A6 PASS
  run=<run> (acceptance)`. It takes that line only when it starts with `  rule 9: replay driver `. That is
  `host/a6_check.py`'s line for committed-form sections.
- `host/a6_forms8.py:439` prints `rule 9 (<labels>): replay driver ...` for T-07-form and 2D sections, and
  `tests/host/test_t12_rule9.py:156` pins that line.
- A run with only new-form sections gets only the second line. checker8 then puts `the run gate accepted run <run>
  without its rule 9 replay line` in `run_gate`, and every cell of every row is INCONCLUSIVE. That is what block L's
  two runs got (readout lines `V8 l1`, `V8 l2`).

**Which runs it touches** (`step14i/rule9_forms.py`, record `step14i/rule9-forms.txt`): the gate on every committed
`lab-` or `matrix-` run (48) and on block L's two gives `FORMS committed=24 new=2 other=24 runs=50`.
- The 24 "other" are runs the gate already refuses (T-03a, T-03b and T-03c runs and mutant runs; exit 1).
- The two "new" are block L's. So no committed run that A4 judges is touched, which is why A4 never showed this.
- Every run made by HEAD's simd is all new form. That includes the freeze's verify runs, step 16's report run and any
  graded run.

**What checker-v8-pre would give** (`step14i/v8_tie_probe.py`, on the remade folders, records
`step14i/v8-tie-probe-l1.txt` and `-l2.txt`;
information only, never a verdict of record): the script runs checker8's own `main()` with only this condition widened
in memory to take either line. Nothing under `checker8/` is written. With the change, `run_gate_problems=0` and:

| Rows | K1 | K2 | K3 | K4 | K5 | K6 |
|---|---|---|---|---|---|---|
| C1, M1 | - | - | - | PASS | - | PASS |
| C2, C6, C8, M2, M5 | PASS | PASS | - | PASS | - | PASS |
| C3, C7 | FAIL | FAIL | - | PASS | - | PASS |
| C4, C5, M3, M4 | PASS | PASS | PASS | PASS | - | PASS |
| C9 | - | - | - | PASS | PASS | PASS |
| I1 | - | - | - | FAIL | - | PASS |
| I2 | PASS | PASS | PASS | FAIL | - | PASS |
| L1, L2, L3, D1 | INCONCLUSIVE (all eight) | | | | | |

K7 and K8 are "-" on every row but L1-L3 and D1.

Against the same readout on the committed T-04d runs (`step14h/try-t12b-l.txt:306-344`), every cell is the same but
two kinds:
- K6 is PASS here and "-" there, on every row checker8 reads.
- C9's K4 is PASS here and INCONCLUSIVE there.

Why these two differ is UNVERIFIED: I have not read the rows' reports. L1-L3 and D1 are INCONCLUSIVE on both runs.
checker8 does not read those rows.

### Q-14i-1: the tie

- **(a) Recommended.** `gate_run()` takes either of a6_forms8's two rule-9 line forms as the line after the PASS line,
  the probe's condition. The fix goes in one commit before step 15:
  - Red first: a host test with the gate's new-form line, red on HEAD; and block L's committed L1 copy judged, red as
    `run_gate_problems=1` with every cell INCONCLUSIVE.
  - A mutant that restores the old condition, caught.
  - A4 again. The expected result is `DIFF=0 LISTED=204` unchanged, because no committed accepted run is in the new
    form (rule9-forms.txt).
  - `readout-l.txt` made again, with `V8_RUN_GATE l1=accepted l2=accepted` and the probe's cells.
- **(b)** a6_forms8 prints the committed-form line for new-form runs too. This changes a line T-12 pins
  (`test_t12_rule9.py:156`) and the gate's output, which records name. Not recommended.
- **(c)** No change. checker-v8-pre then judges no run HEAD's simd makes, so it cannot be swapped in for the freeze.

### Q-14i-2: does A6 include checker-v8-pre judging block L?

Plan section 5 says "checker-v8-pre judges it", but plan section 7's A6 line names only the lab-side readers. I
recommend that, after (a), the readout's A6 also requires `V8_RUN_GATE` accepted for both boots. This is stricter, and
the try's red would plant the refusal.

## Notes for the lead (R405 item 1)

1. **The copy layout** is outside `runs/`, with `serial.log` renamed `serial-log.txt` (block C's form for that one
   file), because a seventh listing (`test_t12_readers.py:173`, `:480`) would take it and one of its tests failed
   with it (section 2). It comes with three A5 trace exemption lines.
2. **Files left out of the copies:** the two `make-image.txt` logs (home path), the raw serial log and the decoded
   texts.
3. **L1's build record:** the lead's note gives fe3ef989, but the file is 8ee4a0d4. The repeat appended one line
   (section 1). Lesson: a guard that refuses a repeat should refuse without writing to the earlier record.
4. **The readout's TIE lines decide A6.** This is stricter than the plan; its reds are in section 3.
5. **The decode is printed and does not decide A6**, as in stop-14h note 4.
6. **The probe and the forms listing are information.** No verdict of record rests on them.

## Lists, words, A5, tests, compactions

Records are in `step14i/`:
- **Lists:** `docs/evidence/T-12/lists_search.py` over the step's files, record `lists.txt` (R388 item 2).
- **Words:** `docs/evidence/T-12b/words_search.py`, record `words.txt`.
- **A5 in the sandbox:** `host/a5-check.sh` under `env -i`, record `a5-sandbox.txt`.
- **Fast set, then the full suite:** `suite-stop14i*.txt`.

The commit message gives each result from its record.

Compactions this session: 0 (`step14i/compactions.txt`, `docs/evidence/T-16/compactions.py`).

# T-04c stop 2: R156 done, milestone 2 done (the run report), two sample reports for the lead

Builder: Opus 5.5 (session at xhigh). Nothing is pushed or tagged. No QEMU ran. The owner ran traceprinter
(`owner-decode.md`); the builder ran only `ntox86_64-gcc` inside the sandbox, for the QNX-path comparison.

**The two sample reports for the lead:**
- `reports/matrix-logblock-20261117T223608Z/report.md` (and `report.json`);
- `reports/lab-20261116T222413Z/report.md` (the T-03c lab run; and `report.json`).

## Commits
| Commit | What |
|---|---|
| `6a4ab59` | R156 recorded verbatim (plan.md section 11): OI-6 (a) answered, (b) the probe's Linux scan fixed, with tests |
| `0939642` | R156's records; checker-v6's verdicts on the eight runs; `make ktrace-decode RUN_DIR=`; `host/replay.py`; `host/run_report.py`; `subjects.json`; `test_t04c_report.py`; `owner-decode.md` |
| `8adc314` | the decoded kernel traces' filtered texts and checks (`timeline/`); the eight reports; `make_reports.sh`; the A3/A4 and mutation scripts |
| this commit | `r150-checks.txt`, `r150-mutants*.txt` and the fixed mutation harness, this file |

Every commit came after `make host-test` and `make hero-test` passed and were read (last: host-test 1274, tools 42,
hero-test 56; 0 skipped).

## R156 (OI-6)
- **(a) No finding.** The probe's QNX scan asks `ConnectServerInfo()` for the next connection the process has, until
  there is none or it reaches a side channel. No count or soft limit bounds it (plan.md 11.1, from the source and the
  QNX page it cites; not run on the target).
- **(b) The fix: `boundary_probe.c`, host branch only.**
  - The scan lists `/proc/self/fd`. A list it cannot read is reported as `fd_scan rc=-1`, the failed-scan form
    `lab_judge.h` already makes INCONCLUSIVE; `lab_judge.h` is unchanged.
  - **Red then green, both from clean clones:** `redgreen-r156.txt`, exit 0, every CHECK passed. With fd 1000
    inherited above a soft limit of 64, the old probe gave `VERDICT PASS fds_open=0` (a false PASS on the host). The
    fixed probe gives `FAIL inherited_descriptor fd=1000`.
  - **The QNX code is unchanged:** `qnx-path-check-2.txt`, 14 CHECK PASS. The probe's QNX text and stripped object
    are byte-identical, and a seeded QNX-side change is seen.
  - **Two committed tests changed, each with its stated reason:**
    - T-03b's "no `/proc` in the probe" guard is now exact: only the one host `#define` may hold `/proc`;
    - `test_t04b_r141.py`'s blind-probe mutant moved to the new code, its expectation unchanged.
  - Because `target/` changed, `make lab` at the card's end runs the new probe on QNX (scope 4).

## Milestone 2: the run report (R150, R151, R153)
- **checker-v6's verdicts** on the eight runs (`verdicts/`): every cell equals the run's earlier record
  (`verdicts/compare.txt`): T-03c 55/55, T-05 8/8 (its K5 was not in checker-v1's record), and six T-04b runs 25/25.
- **Kernel traces:**
  - the owner decoded logblock's M5 and T-03c's C6 and C7, two identical passes each;
  - `ktrace.py filter` and `check`, inside the sandbox, into `timeline/<run>/`;
  - both FAIL rows are COMPLETE, their cross-checks AGREE, and A4's `block_covers_break` passes: M5's control-thread
    write waits over cycles 506-514 and covers K2's first break at 510; T-03c C7's waits over 507-515 and covers 511.
- **The reports:** `reports/<run>/report.md` and `report.json` for the eight runs of scope 2 (`make_reports.sh`):
  - T-03c's lab run;
  - T-05's run;
  - T-04b's reference, logblock, ai-patch-1 (its LAB_FREEZE 2 run), ai-patch-2, contract-only-1 and ai-patch-3
    matrix runs. ai-patch-3's first line is "Not counted: invalid, R145".
- **A3 and A4: `r150-checks.txt`, exit 0, 105 CHECK PASS:**
  - made twice in a second clone at another path, every report.md and report.json equals the committed file byte for
    byte;
  - every report has the V7 fields;
  - every checker sentence is verbatim in both files;
  - each report has exactly one replay command, and running it prints SAME for every row;
  - there is no claim word, and no "tick" in the report's own words;
  - the three kernel facts (T-03c C7, T-05 C7, logblock M5) are the cross-check's own write, within one cycle (0
    here).
- **The generator's tests:** `test_t04c_report.py`, 20 tests. Among them: an interval shifted by 2 cycles prints the
  disagreement and leaves the fact out; one shifted by 1 still agrees; a FAIL row with no trace says "No kernel trace
  recorded for this row."
- **Mutants: `r150-mutants.txt` (run 2), 14 of 14 caught by their named tests.** Each named test passes on the
  unmutated generator first.

## Choices in the reports the lead may want to change (each is one place in `host/run_report.py`)
- **The first lines.** They list every FAIL row with the checker's first FAIL sentence, quoted. In the T-03c run, I1
  and I2 count among the four FAILs: their K4 "no progress" FAIL is the expected one of test programs that do not
  drive. The lines name each row's controller, and "What was tested" gives its plain words (`subjects.json`), but the
  line does not single those rows out.
- **The kernel fact's wording.** "Evidence of where the control thread waited, not of why the row failed: the control
  thread was waiting for the log device's reply in cycles 506-514, REPLY-blocked on its 53-byte write to /dev/sim/log,
  which covers K2's first break at cycle 510. simd's own record of that write: accepted in cycle 506, replied in cycle
  514."
- **The failing cycle.** It is K2's first break, or K1's contact when K2 does not FAIL. A FAIL with neither (K4 only)
  gets no kernel fact.
- **The checker's "tick".** It stays inside its quoted sentences, with one note line saying a tick is one 10 ms
  control cycle (Q5).
- **The replay command names the report's own `report.json`.** So a report made into another folder differs in that
  one line; the determinism checks use the same `--out` path.

## Mistakes this round
- **The mutation script's run 1 tested nothing.** It ran `python3 -I` with a `PYTHONPATH`, which `-I` ignores, so the
  test module never imported: the unmutated check failed, and every mutant looked caught. Run 2 uses `discover` with
  `-k`, checks that each named test runs and passes on the unmutated code first, and refuses an import error as a
  catch. Run 1 is kept (`r150-mutants-run1.txt`).
- **Two faults in the generator, found by reading its first T-05 report before any commit:**
  - the kernel fact compared two separately built tuples with `is`, so it said "disagree" for equal intervals;
  - a doubled full stop after a quoted sentence.
- **One more in my own code, found while reading the T-03c sample:** the short situation wrote "at cycle 250" instead
  of the row's recorded cycle. Every F2/F3 row here is at 250, but the words now come from the record.
- **The first `ktrace-decode RUN_DIR` tests failed** because the Makefile already defines `RUN :=`, the QEMU command.
  The both-given check now uses `$(origin RUN)`.
- **Two faults in my report tests:**
  - an edit meant for `simd.C7` landed in `simd.C7-replay` (the memory note's trap, a CRLF log);
  - a determinism test compared reports made into different folders.

  Both were fixed before the commit.
- **The trial T-05 report folder `reports/` was left uncommitted** in the tree when the owner decoded, as the owner
  noted. It was remade and committed in `8adc314`.

## The owner's next step
None needed before milestone 3, unless the lead changes a report choice above. Milestone 3 (`verify.sh`
evidence-only) runs inside the sandbox. Its clean-clone record and the card's `make lab` and `make sim` (scope 4,
outside the sandbox) come after it.

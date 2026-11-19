# T-04d R199: the trial run -- pre-run record

**Trial, not evidence of any verdict.** R199: "After the owner's checker-v7 tag and before LAB_FREEZE 3: one `make lab`
plus decode, labelled 'trial, not evidence of any verdict'." It shows on QNX what milestone 1 could test only on the
host. Its verdicts are compared with T-04c's records, but they count for nothing in this card's acceptance. Scope 2's
runs come after LAB_FREEZE 3.

This record and `trial_report.py` are committed before the run. The owner runs it outside the sandbox (QEMU cannot
start inside it), once, with the SDP environment sourced, the PC idle, and nothing else started by the builder while it
runs; no push. No tracked file is edited between this commit and the end of the decode (CLAUDE.md, T-03a U1 and T-03c
run 1). The run lands in `docs/evidence/T-04d/runs/lab-<UTC>/` (`locks/card` is `T-04d`). It is named by its id in every
record, and this card's acceptance names its own runs, never "every folder" (T-01b lesson).

## Before
- **Checker:** the owner's checker-v7 baseline `d416d11` and its annotated tag `checker-v7`.
  `python3 -I -B host/freeze_check.py . T-04d` (GIT_* removed) prints `lab_freeze=none`, `lab_freeze_changed_files=none`,
  `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909` and `checker_v7_changed_files=0`, exit 0. No LAB_FREEZE 3 yet:
  the freeze comes after the trial.
- **Machine:** free disk 926G (`df -h --output=avail .`). Memory 19 GiB total, 17 GiB available (`free -g`); QEMU uses
  1 GiB; QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG.
- **Traced rows:** `locks/ktrace` is `C6 C7`, as in T-03c's, T-04b's and T-04c's lab runs.
- **What changed on the target since T-04c's lab run:** `target/sim/simd.c` (R166's markers; `target/include/sim_marks.h`
  is new). The core `sim_core.h`, lab_test, the runner, the controllers, the fixtures and the policy are unchanged, so
  simd's binary differs from T-04c's and the others should be the same.

## The commands (the owner, in a plain shell at the repository root, outside the sandbox, on a clean tree)
```
. ~/qnx800/qnxsdp-env.sh
mkdir -p build/console
timeout --kill-after=30 1500 make lab > build/console/t04d-trial-lab.txt 2>&1; echo "make lab exit $?"
grep -o 'lab-[0-9]\{8\}T[0-9]\{6\}Z' build/console/t04d-trial-lab.txt | tail -n 1
timeout --kill-after=30 900 make ktrace-decode RUN=<the run id printed above> > build/console/t04d-trial-decode.txt 2>&1; echo "make ktrace-decode exit $?"
```
Then the owner gives the builder the run id and both exit lines. The decode writes only under `build/ktrace/<run id>/`.
`RUN=` is the form for a lab run of the current card, so the run folder need not be committed first.

## Afterwards (the builder, inside the sandbox)
```
mkdir -p docs/evidence/T-04d/trial/<run id>
python3 -I -B docs/evidence/T-04d/trial/trial_report.py docs/evidence/T-04d/runs/<run id> build/ktrace/<run id> \
    docs/evidence/T-04d/trial/<run id> > docs/evidence/T-04d/trial/<run id>/trial-report.txt
```
It reports, as R199 asks:
- whether tracelogger recorded the User class;
- how traceprinter prints a user event (raw lines, and whether a pid or tid is printed on them);
- the marker count per cycle;
- dropped buffers, with tracing on;
- the checker-v7 verdicts against the baseline and against T-04c's lab run record, and each TEST line against T-04c's;
- `host/ktrace.py`'s filter and check on C6 and C7;
- (information) R198's B1.

The run folder, the make outputs (the home folder written as `~`) and the trial's records are then committed, and the
builder stops for the lead.

## Stop conditions (R199), decided by `trial_report.py`
Either one ends the trial with "R199: STOP before the freeze":
- **a dropped buffer:** a gap in any CPU's CONTROL BUFFER numbers, or a capture state that is not ok;
- **a verdict that differs from T-04c's records:** a cell against the baseline or T-04c's lab run, or a TEST line.

## Expected, stated before the run
- **The run:** COMPLETE; `TESTS total=15 pass=15 fail=0 inconclusive=0`; a6 PASS (acceptance), rule 9 included. Its
  checker-v7 verdicts equal the baseline's 55 cells and T-04c's lab run record.
- **The markers:** not known before the run, which is the reason for the trial. Two things are UNVERIFIED: whether
  tracelogger's `-E` records the User class, and how traceprinter 1.02 prints a user event.
  - If the decoder refuses the printed form, the report still shows the raw lines, and any change to `host/ktrace.py`
    (or to the capture in `lab_ktrace.h`) is a lab change for the lead to rule on, before the freeze.
  - If the User class is not recorded, the trial says so, and I stop.
- **Known before the trial: a decoder limit, not a marker problem** (`try-t03c-lab.txt`, this script's try on T-03c's
  lab run).
  - What it shows: `host/ktrace.py check` gives that run's C6 trace INCONCLUSIVE, "KER_EXIT MSG_SENDV by thread
    933911/1, whose last state is THREPLY". In the trace, the controller's thread 1 is made RUNNING on CPU 0; a later
    REPLY state for it is recorded on CPU 1; then its kernel-call exit follows on CPU 0, with no RUNNING in between.
    Every CPU's buffer numbers are consecutive, so no event was lost; the decoder's thread-state rule refuses the
    order.
  - Where it has been seen: one of the two C6 traces decoded so far (T-05's C6 is COMPLETE).
  - What it would mean: if it happens to a trial or scope-2 row, that row gets no marker check. A2 asks for the marker
    check on every traced row, so that would be for the lead. It is not one of R199's stop conditions. I change
    nothing about it unless ruled.
- **Any other difference** is a finding, reported as it is. Nothing is re-run to make it agree.

## What this run does not show
It is one run, in emulation (QEMU TCG on this laptop), under the scenarios' assumptions: one control cycle is 10 ms of
simulated time; lidar latency 2 cycles; log latency 8 cycles in f5.scn; braking limit 2000 mm/s^2; lease 10 cycles;
the thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run. As a trial, it is
evidence of no verdict of this card.

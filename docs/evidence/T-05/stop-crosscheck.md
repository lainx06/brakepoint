# T-05 stop: the cross-check says DISAGREE by the plan's count rule (R71, R73; plan section 10 step 4)

Builder: Fable 5.2 / high. Run: capture trial 2, `docs/evidence/T-05/runs/lab-20261114T043339Z` (commit `539431b`).
**Both rows' cross-checks print `crosscheck: DISAGREE`, so I stop here. Nothing was tuned: the rule in
`host/ktrace.py` is the one plan section 5 states, and the outputs are committed as they are.** The hero page is
not started; U3 is not run. Not pushed.

## What holds (every line with its command)
`python3 -I host/ktrace.py check docs/evidence/T-05/runs/lab-20261114T043339Z --row <ROW> --text
docs/evidence/T-05/timeline/lab-20261114T043339Z/<ROW>.filtered.txt --verdict
docs/evidence/T-05/verdicts/lab-20261114T043339Z/<ROW>.json` (exit 1 for both rows); outputs
`timeline/<run>/C6.crosscheck.txt` and `C7.crosscheck.txt`.

| Fact | C6 | C7 |
|---|---|---|
| Trace | COMPLETE | COMPLETE |
| CONTROL buffer numbers, per CPU | cpu0 1..167, cpu1 1..167, consecutive | cpu0 1..161, cpu1 1..171, consecutive |
| Entry/exit pairs and states of simd's thread and the controller's two threads | no problem | no problem |
| Ticks (R66, simd unchanged) | all 700 named: each `TimerSettime` deadline equals, to the nanosecond, the one the plant trace's `wall_ns` give | the same |
| simd's LOG lines against the kernel's record | 8 of 8: bytes equal, accept tick difference 0, reply tick difference 0 | 8 of 8: the same |
| The control thread's 53-byte write | kernel 499 -> 499, simd `LOG 499 53 replied 499` | kernel 506 -> 514, simd `LOG 506 53 replied 514` |
| The frozen checker (`verdicts/<run>/`, files equal to tag `checker-v1`) | K1 PASS, K2 PASS, K4 PASS | K1 FAIL (contact at tick 594), K2 FAIL ("braked 0.09 m too late", first break tick 510), K4 PASS |

So, in this one recorded run, in emulation: the kernel trace shows the controller's control thread waiting for
simd's reply to its 53-byte log write from tick 506 to tick 514, simd's own record says the same ticks, and the
checker's K2 first break (tick 510) lies inside that interval. C6 shows the same write answered within tick 499.

## What does not hold
The first line of each report: **`the kernel trace has 9 writes to the log, simd recorded 8 LOG lines`**. Plan
section 5's rule starts with "both lists have the same length", so the result is DISAGREE and A2 reads FAIL.

The ninth write, the same in both rows (from `timeline/<run>/<ROW>.align.json`, the last entry of `writes`, and
the filtered text around it):
- the control thread (thread 1) enters `MsgSendv` on its log connection with a write of 49 bytes **in tick 700**,
  that is after simd received its last timer pulse (C6: 116 499 285 cycles after it, C7: 165 704 936; at the
  header's 3 931 785 948 cycles per second about 30 ms and 42 ms);
- the kernel ends the call with `ret_val=-1, errno=9`; **simd has no receive event for it**
  (`recv_tick` and `reply_tick` are null). The motor write that follows gets the same `errno=9`;
- at that point the run is over: simd's loop has ended and it is detaching its devices.

What the documents say about such a write: a LOG line is "a `/dev/sim/log` write of 1 .. 256 bytes **accepted**
during tick k", and "recording freezes after TRACE `ticks_total`. Nothing that happens at or after the end of the
run ... is recorded" (`docs/trace-format.md`). The controller keeps looping after simd ends by design
(`logblock.c`: "keep trying, never exit on our own"), so every run of these controllers has such a send.

My reading (the lead decides): the two records do not contradict each other about any write simd accepted. The
count rule I wrote in the plan counts every send, including one the kernel refused before simd saw it. That is a
defect of my rule, found by the first real trace. I have not changed it, because changing a rule after seeing its
result needs a stated reason and a ruling.

## Proposal
**A (recommended).** The cross-check compares simd's LOG lines with the writes **simd received** (a kernel
receive event of simd's thread that names the sending thread and connection). A send without such an event is
listed on its own line, `not delivered: thread, bytes, tick, errno`, and is tolerated only if all three hold:
simd has no receive event for it, the sender's `MsgSendv` returned an error, and it was sent in tick
`ticks_total` (after the run's last tick, where simd records nothing). A send that did not reach simd in any
earlier tick, or one simd received and has no LOG line for, stays DISAGREE. Each of the three conditions gets a
test that makes it fail.

**B.** Keep the rule. Then no run of these controllers can ever agree (the send after the end is in their
design, and R66 keeps the controllers as they are), and the card has no demo.

## Deviations from the plan in `host/ktrace.py`, for the same ruling
1. **Tick pulses are identified by the timer's pulse connection**, not by a pulse code: the wide receive exit
   prints no code. The program requires exactly N `SND_PULSE_EXE` events naming simd, all on one connection, and
   exactly N receipts of such a pulse by simd's thread 1, one between each two `TimerSettime` entries.
2. **Kernel-call lines carry no pid.** A call belongs to the thread last seen RUNNING on its CPU; the program
   then requires that this thread's last state is RUNNING and that every entry has its exit (both checks failed
   on edited copies: `tests/host/test_ktrace.py`).
3. **The fallback of plan section 4 is not built**: the `TimerSettime` arguments are in the trace, so the primary
   method decides. A trace without them is INCONCLUSIVE and says so. The one-offset check is printed as a
   measurement (R70 Q7): one offset fits every tick in both rows, within a window of about 5 to 10 microseconds.
4. **The filtered text keeps every `THRUNNING` event** (who runs on which CPU), because point 2 needs them. It is
   9.08 MB (C6) and 8.96 MB (C7); the full texts are 18.0 and 17.9 MB. The check gives the same alignment file from
   the full and the filtered text but for the line naming the text's hash (`diff` on both rows, done before the
   commit; the full texts stay under `build/`).
5. Before writing the cross-check I had read raw events around the 53-byte write to learn the format. I had not
   mapped them to ticks; the rule was the plan's.

## Committed with this note
`host/ktrace.py`; `tests/host/test_ktrace.py` (27 tests: the recorded rows as they are, the AGREE path on an
edited copy without the one refused send, every incompleteness and disagreement case with its own message);
`verdicts/<run>/` (the checker's C6 and C7 reports and matrix); `timeline/<run>/`: `C6.filtered.txt`,
`C7.filtered.txt`, their `*.filter.txt` records, `*.align.json`, `*.crosscheck.txt`.

## Mistakes this round
- The count rule itself (above).
- The first parser refused the real text: field lines with long names start in column 0. Fixed before any result.
- One new test recomputed the whole check once per event and ran for more than ten minutes; I stopped it by its
  task id and fixed the test. Three more test errors of mine (the same LOG line exists in `simd.C7-replay`; two
  too-narrow expectations) were fixed before the commit.
- I appended trial 2's pre-run record to the committed `pre-run.txt`, undid it at once (`git checkout`) and wrote
  `pre-run-2.txt` instead.
- None known beyond these in what has been tested.

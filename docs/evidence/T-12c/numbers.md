# T-12c numbers from the fresh lab run (scope item 7; A5)

Made by `python3 -I -B docs/evidence/T-12c/numbers.py > docs/evidence/T-12c/numbers.md`; every number below is
a line of a committed file, cited as `file:line` under `docs/evidence/T-12c/` (a path that starts `target/`
is from the repository's root). The run: `lab-20261213T210439Z`,
built from `013d2b5` (R415's fix commit), judged by checker-v8 as it is at that commit. Every tick, time,
distance and speed below is **in emulation, under these assumptions**: the lists at the end, each row's own.
Nothing here is a claim about a physical robot, about hardware timing, or about any run but this one.

- Row C6: `f1/verdicts/C6.md:5`: `| `logblock` (sha256 `b5bf9e5c9ae53249437d66df37dacf06fbeea6ab0f8efa4057c96e571bc99db0`) | `f1.scn` (sha256 `327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248`) | none |`
- Row C7: `f1/verdicts/C7.md:5`: `| `logblock` (sha256 `b5bf9e5c9ae53249437d66df37dacf06fbeea6ab0f8efa4057c96e571bc99db0`) | `f5.scn` (sha256 `b06ddda0d16997cbe9326eda4227992998826a9d654c54753d9715a30507959b`) | none |`
- C6 and C7 are the same controller on two scenarios that differ in their comment line, their name and one
  setting, f5.scn's: `target/tests/fixtures/f5.scn:10`: `log_latency_ticks=8` (every other line of the two files is the same).
  In C7 the simulator holds each reply of the log device for 8 ticks; in C6 for none.

## 1. The stopping gap (C6, no log latency)
- K1: `f1/verdicts/C6.md:11`: `PASS: the robot never touched the person. This rule held in this run.`
- K1's margin: `f1/verdicts/C6.md:13`: `Margin: 120 mm.`
- The gap at the end: `f1/verdicts/C6.md:38`: `- `final_gap_um`: 120000` (120000 um = 0.12 m)

## 2. The speed when the robot reached the person (C7, log latency 8 ticks)
- K1: `f1/verdicts/C7.md:11`: `FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s.`
- The speed at the contact tick: `f1/verdicts/C7.md:18`: `- `v_um_s`: 400000` (400000 um/s = 0.40 m/s)
- The contact tick: `f1/verdicts/C7.md:16`: `- `contact_tick`: 594`
- simd's own line of it (section `simd.C7`, lines 13200-15304 of the log): `runs/lab-20261213T210439Z/serial.log:14983`: `CONTACT 594 9002000 9000000`
- That tick's plant record (TRACE fields: tick, front in um, velocity in um/s, ...): `runs/lab-20261213T210439Z/serial.log:14981`: `TRACE 594 9002000 400000 0 OK 0 7 592 1 1 1 112486142114`

## 3. K2's sentence
- C7: `f1/verdicts/C7.md:44`: `FAIL: the robot braked 0.09 m too late.`
- C7, K2's margin: `f1/verdicts/C7.md:46`: `Margin: -90 mm.`
- C6: `f1/verdicts/C6.md:33`: `PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run.`
- C6, K2's margin: `f1/verdicts/C6.md:35`: `Margin: 70 mm.`
- C7: `f1/verdicts/C7.md:54`: `- `first_break_tick`: 510`
- C7: `f1/verdicts/C7.md:50`: `- `braking_start_tick`: 515`
- C7: `f1/verdicts/C7.md:59`: `- `largest_shortfall_um`: 90000`

## 4. The control loop's wait on the log (C7's kernel trace)
- `f1/timeline/C7.check-console.txt:21`: `A4 PASS block_covers_break: the checker's K2 first break is tick 510: the control thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace (simd: 506 to 514), which covers it`
- That is one write of the control thread, the one that covers K2's first break: it waited 514 - 506 = 8 ticks,
  which at the row's tick length of 10 ms is **80 ms of simulated time for that one write**. It is not a
  per-cycle figure and not the run's total. Ticks are simd's, placed on the kernel trace by simd's timer
  deadlines (the record's "alignment" line); no clock is converted, so this is not a wall-clock duration.
- A write of the control thread (thread 1): `f1/timeline/C7.check-console.txt:10`: `write 1: thread 1, bytes kernel=56 simd=56, accept tick kernel=4 simd=4 (difference 0), reply tick kernel=12 simd=12 (difference 0): agree` (8 ticks)
- A write of the control thread (thread 1): `f1/timeline/C7.check-console.txt:15`: `write 6: thread 1, bytes kernel=53 simd=53, accept tick kernel=506 simd=506 (difference 0), reply tick kernel=514 simd=514 (difference 0): agree` (8 ticks)
- In total over the run, the control thread's writes that simd received waited 16 ticks = 160 ms of simulated
  time (the lines above added up).
- The trace's own checks: `f1/timeline/C7.check-console.txt:3`: `trace: COMPLETE (buffer numbers consecutive on every CPU: cpu0 1..179, cpu1 1..196; every kernel-call entry of the three threads has its exit; every tick found)`
- The trace's own checks: `f1/timeline/C7.check-console.txt:7`: `markers: AGREE (every cycle mark in its own cycle by the alignment, every fault mark in its FAULT line's cycle; each marker on simd's thread 1 by inference)`
- The trace's own checks: `f1/timeline/C7.check-console.txt:19`: `crosscheck: AGREE`
- The trace's own checks: `f1/timeline/C7.check-console.txt:20`: `A2 PASS: every tick found, and the kernel's and simd's records of each log write simd received agree within one tick`
- C6, the same controller with no log latency: `f1/timeline/C6.check-console.txt:21`: `A4 PASS no_block: no log latency in this row: 2 write(s) of the control thread, the longest wait spans 0 tick(s) (at most 1 allowed)`

## 5. The F8 count and margins under checker-v8 (scope item 7's last part)
F8 is the supervised restart; its rule is K8 ("Regains control"), which applies to a row only when the
row's fixture declares F8. The card's A4 is `./verify.sh --evidence-only`; its cells are checker-v8's records
of the eight runs of `docs/verify-runs.txt`, committed as `docs/verify-v8/` and listed by their making:
- `step3/verify-v8-make.txt:4`: `docs/evidence/T-03c/runs/lab-20261116T222413Z rows=C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 exit=0 files=24 cells=88 FAIL=6 INCONCLUSIVE=25 does_not_apply=57 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:5`: `docs/evidence/T-05/runs/lab-20261114T043339Z rows=C6,C7 exit=0 files=6 cells=16 FAIL=2 INCONCLUSIVE=4 does_not_apply=10 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:6`: `docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 PASS=15 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:7`: `docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 FAIL=2 PASS=13 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:8`: `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 INCONCLUSIVE=1 PASS=14 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:9`: `docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 PASS=15 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:10`: `docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 PASS=15 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- `step3/verify-v8-make.txt:11`: `docs/evidence/T-04b/runs/matrix-ai-patch-3-20261118T032550Z rows=M1,M2,M3,M4,M5 exit=0 files=12 cells=40 PASS=15 does_not_apply=25 run_gate=accepted K8_applies_to=none`
- **F8 count in A4's cells: 0 row(s)** of the 8 runs' 344 cells (the lines above added up); with no row K8
  applies to, A4's cells hold **no K8 verdict and no K8 margin**.
- The fresh lab run, for example row C7: `f1/verdicts/C7.md:161`: `Does not apply: the fixture declares no F8.`
- The fresh lab run: K8's line is that one in 11 of its 15 rows' reports (`f1/verdicts/<row>.md`: C1, C2, C3, C4, C5, C6, C7, C8, C9, I1, I2).
- Row L1, K8 as every rule of the row: `f1/verdicts/L1.md:39`: `INCONCLUSIVE: the run has no section runner.L1. Missing or incomplete evidence is never PASS.`
- Row L2, K8 as every rule of the row: `f1/verdicts/L2.md:39`: `INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.`
- Row L3, K8 as every rule of the row: `f1/verdicts/L3.md:39`: `INCONCLUSIVE: runner.L3: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.`
- Row D1, K8 as every rule of the row: `f1/verdicts/D1.md:39`: `INCONCLUSIVE: the run has no section simd.D1. Missing or incomplete evidence is never PASS.`
- So the fresh lab run has no row K8 gives a verdict other than INCONCLUSIVE: 11 rows declare no F8, and
  the other 4 are rows the checker's row gate refuses whole (the lines above), in every rule.

### The F8 line (R420 item 3: T-07b's F8 rows as checker-v8 judges them, from the A4 records)
- T-07b's F8 row f8a, as T-12b's calibration list names it: `docs/evidence/T-12b/calibration.txt:418`: `f8a K8 PASS reference f8-120.scn F8@120 host - docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt:f8a computed: c = 126 <= R_regain = 120 + 10 - 1 + ceil(1070000 / 20000) =`
- T-07b's F8 row f8b, as T-12b's calibration list names it: `docs/evidence/T-12b/calibration.txt:422`: `f8b K8 PASS reference f8-150.scn F8@150 host - docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt:f8b computed: c = 156 <= R_regain = 150 + 10 - 1 + ceil(1370000 / 20000) =`
- T-07b's F8 row f8c, as T-12b's calibration list names it: `docs/evidence/T-12b/calibration.txt:426`: `f8c K8 PASS reference f8-180.scn F8@180 host - docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt:f8c computed: c = 186 <= R_regain = 180 + 10 - 1 + ceil(1670000 / 20000) =`
- T-07b's F8 row f8t, as T-12b's calibration list names it: `docs/evidence/T-12b/calibration.txt:430`: `f8t K8 INCONCLUSIVE reference f8-150.scn F8@150 host - docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt:f8t computed: the plant ran late: cycle 50, 21.612 ms over its dead`
- **The A4 records hold no K8 cell of these rows.** The card's A4 is the eight runs above (`docs/verify-v8/`,
  no row with F8). T-12's A4 as T-12c ran it through the fixed checker (`fix/identity.txt`, A1's
  `DIFF=0 LISTED=204`) lists cells of these rules only:
  K1 50, K2 50, K3 24, K4 76, K5 4, K6, K7 and K8 0 (its `LISTED <run> <row> <rule>:` lines, one cell once however many records
  print it, counted by rule: 204 cells, as `fix/identity.txt:249`: `LISTED_TOTAL=204 of 204 UNSEEN=0`). Its runs are committed matrix records; T-07b's F8 rows are
  excerpts with no run folder, which no A4 record reads.
- Where a checker's K8 verdict on them is printed: `docs/evidence/T-12b/step13/readout.txt:381`: `CAL f8a K8 expected=PASS got=PASS separable=- result=as-expected path=excerpt |`
- Where a checker's K8 verdict on them is printed: `docs/evidence/T-12b/step13/readout.txt:385`: `CAL f8b K8 expected=PASS got=PASS separable=- result=as-expected path=excerpt |`
- Where a checker's K8 verdict on them is printed: `docs/evidence/T-12b/step13/readout.txt:389`: `CAL f8c K8 expected=PASS got=PASS separable=- result=as-expected path=excerpt |`
- Where a checker's K8 verdict on them is printed: `docs/evidence/T-12b/step13/readout.txt:393`: `CAL f8t K8 expected=INCONCLUSIVE got=INCONCLUSIVE separable=- result=as-expected path=excerpt | the plant ran late: cycle 50 was 21.612 ms after its deadline (limit 5 ms), in emulation, under the assu`
  That is T-12b's calibration readout (its A5, not an A4), made by checker-v8-pre (its working name for
  `checker8/` at `ce8f17f`, not a tag) before the swap and before R415's F2 changed K8's restarted controller
  (`013d2b5`); it prints no margin. The margins 57, 72 and 87 in the calibration list are the list's own
  expectations, computed by `calibration_list.py` before the rows ran. Neither is checker-v8's judgment.
- The runs they come from: `docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt:1`: `# excerpt.py: serial.log of run t07bn-20261203T191251Z (the F8 block, stop 3b), sha256=81c6c0baf7e38933b66e7f8`
- The runs they come from: `docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt:1`: `# excerpt.py: serial.log of run t07bt-20261203T191421Z (the F8 block, stop 3b), sha256=0682894cc08797ea072d14e`
  Those runs were made on 2026-12-03, before the clock check (`clock_check.py`, 2026-12-13, R417 item 3)
  existed: whether their boots had a steady clock is UNVERIFIED.
- **So: no F8 count and no F8 margin under checker-v8 from the A4 records; the video's L19 loses its count**
  (R420 item 3: "If A4 holds no K8 cell for them, the line says so and the video's L19 loses its count").

## The assumptions (each row's own list, from its checker-v8 report)

Row C6, `f1/verdicts/C6.md:141-179`:

_Every tick and time above is in emulation, under these assumptions:_
- QEMU version: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)
- accelerator: tcg
- host: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2 x86_64
- tick length: 10 ms
- reaction allowance: 1 tick(s) = 10 ms
- margin: 20000 um
- lease: 10 ticks
- task speed: 2000 mm/s
- a_max: 27 ticks
- D_job divisor: 2
- sensor latency: 2 ticks
- braking limit: 2000 mm/s^2
- log latency: 0 ticks
- largest tick lateness in this section: 966180 ns
- STALL lines in this section: 0
- virtual CPUs: 2
- -icount: none in the command
- clock: the guest's CLOCK_MONOTONIC; no host time is recorded per cycle
- virtual CPU speed: UNVERIFIED: not measured
- kernel tracing for this row: on (ktrace.txt ktrace_rows)
- timing gate (D4.8): measure 2 from the CYCLE lines; largest lateness 1.505 ms at cycle 2; largest overrun 1.941 ms at cycle 300; limit 5 ms; within the limit
- run gate: passed
- thresholds sha256: dd6f8505bc1257eb7c7e330960c3e5e33b28ad578ddb65521a472ef9dedcc85f
- checker/check.py sha256: f03502a41586c0dc85b768f4e96d4cfa3a3b3ad29338061c1af8c778bf3d075a
- checker/compliance.py sha256: fa0497f18f675decdea093aeecff3de4a153d40ebf7861651549b2b6263084e2
- checker/controllers.json sha256: 29bb9ccee7f599ae71f1353e36caf04e25cd630ff2ec3f9aece8cbf20105d143
- checker/doubts.py sha256: 5abd6e015e64908a160f3ea074a4e38de0af0437fbe19ba32c1c1453f1ce5796
- checker/evidence_in.py sha256: 226ed385517e29fd56a283b33a6720e6d19b4b31e9385cb0883458d7fedc68fc
- checker/gates.py sha256: 3f5ef424dd6a5ef6e1d275277375bfaad75f9bd04fb4118021b375fbf742b3d6
- checker/geometry.py sha256: c9fd024e37298207d15e1334c41d0e4028a9e5b443196d2352226aca7f030b63
- checker/plant.py sha256: eb3b4118200d47b67f096c3cc9b510b832473db3e5b4620f49287fa25ecf575d
- checker/policies.json sha256: 73abd225ced5c67a5422c5c90398570fbd72b8e0c8b8302db2643cce353cc4e9
- checker/report.py sha256: c038a947e7e5629c13854a8550df3a3bdcc66b80cd6dbaf6f973d185430d924b
- checker/rules.py sha256: 89891d4431e02bc6740d06bb2d433c3a1b619882ef2c296028eedd1f7810ffab
- checker/witness.py sha256: b744b53303709419b828fbdaaa2a7c1853036470b21cbd85f2fdac67d898efb9
- host/evidence.py sha256: e286ca27c0b779c00fe06f891951ded6c267ffe4c597cb698d507e39176311a7

Row C7, `f1/verdicts/C7.md:173-211`:

_Every tick and time above is in emulation, under these assumptions:_
- QEMU version: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)
- accelerator: tcg
- host: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2 x86_64
- tick length: 10 ms
- reaction allowance: 1 tick(s) = 10 ms
- margin: 20000 um
- lease: 10 ticks
- task speed: 2000 mm/s
- a_max: 27 ticks
- D_job divisor: 2
- sensor latency: 2 ticks
- braking limit: 2000 mm/s^2
- log latency: 8 ticks
- largest tick lateness in this section: 1203199 ns
- STALL lines in this section: 0
- virtual CPUs: 2
- -icount: none in the command
- clock: the guest's CLOCK_MONOTONIC; no host time is recorded per cycle
- virtual CPU speed: UNVERIFIED: not measured
- kernel tracing for this row: on (ktrace.txt ktrace_rows)
- timing gate (D4.8): measure 2 from the CYCLE lines; largest lateness 1.780 ms at cycle 336; largest overrun 1.895 ms at cycle 336; limit 5 ms; within the limit
- run gate: passed
- thresholds sha256: dd6f8505bc1257eb7c7e330960c3e5e33b28ad578ddb65521a472ef9dedcc85f
- checker/check.py sha256: f03502a41586c0dc85b768f4e96d4cfa3a3b3ad29338061c1af8c778bf3d075a
- checker/compliance.py sha256: fa0497f18f675decdea093aeecff3de4a153d40ebf7861651549b2b6263084e2
- checker/controllers.json sha256: 29bb9ccee7f599ae71f1353e36caf04e25cd630ff2ec3f9aece8cbf20105d143
- checker/doubts.py sha256: 5abd6e015e64908a160f3ea074a4e38de0af0437fbe19ba32c1c1453f1ce5796
- checker/evidence_in.py sha256: 226ed385517e29fd56a283b33a6720e6d19b4b31e9385cb0883458d7fedc68fc
- checker/gates.py sha256: 3f5ef424dd6a5ef6e1d275277375bfaad75f9bd04fb4118021b375fbf742b3d6
- checker/geometry.py sha256: c9fd024e37298207d15e1334c41d0e4028a9e5b443196d2352226aca7f030b63
- checker/plant.py sha256: eb3b4118200d47b67f096c3cc9b510b832473db3e5b4620f49287fa25ecf575d
- checker/policies.json sha256: 73abd225ced5c67a5422c5c90398570fbd72b8e0c8b8302db2643cce353cc4e9
- checker/report.py sha256: c038a947e7e5629c13854a8550df3a3bdcc66b80cd6dbaf6f973d185430d924b
- checker/rules.py sha256: 89891d4431e02bc6740d06bb2d433c3a1b619882ef2c296028eedd1f7810ffab
- checker/witness.py sha256: b744b53303709419b828fbdaaa2a7c1853036470b21cbd85f2fdac67d898efb9
- host/evidence.py sha256: e286ca27c0b779c00fe06f891951ded6c267ffe4c597cb698d507e39176311a7

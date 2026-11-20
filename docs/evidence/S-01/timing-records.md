# S-01 part 3: what simd records today about its own cycle timing (A3)

Reading only; nothing implemented. Sources: `docs/trace-format.md`, `docs/scenario-format.md`, simd's code at HEAD,
and one committed run. Every number below comes from the command shown under "The committed run".

## The records (field names from `docs/trace-format.md`)
| Record | Where specified | What it holds | Written for |
|---|---|---|---|
| TRACE `wall_ns` (last field) | `docs/trace-format.md:35`, `:70` | `CLOCK_MONOTONIC` when tick k started (tick 0: when the timer was armed). "Recorded only; never used by a plant rule" | every cycle, 0 .. `ticks_total` |
| STALL `<tick> <gap_ms>` | `:34`, `:62` | the wall time from tick k−1 to tick k, ms with three decimals | only a cycle whose gap exceeds 30 ms (three nominal ticks) |
| SUMMARY `max_lateness_ns` | `:48`, `:83` | the largest tick lateness of the run, signed | once per run |
| SUMMARY `stall`, `lost`, `complete` | `:48`, `:81`, `:84-85` | the number of STALL lines; records dropped because a buffer was full; 1 when every tick ran and nothing was lost | once per run |
| (definition) tick lateness | `:87-89` | `lateness_k = (wall_k − wall_(k−1)) − 10 ms`, k ≥ 1: measured from the previous tick, not from the timer's start (R32 Q12) | derived |
| (definition) 10-tick window | `:91-93` | `window_k = wall_(k+10) − wall_k`; S5's thresholds: every lateness ≤ 5 ms, every window ≤ 105 ms (R33a) | derived |

`docs/scenario-format.md:63-64` (step 1 of every tick): "record the wall time (`CLOCK_MONOTONIC`; recorded, never used by
a rule below), and a STALL record if it is more than 30 ms after tick k−1's".

## How the code takes these values (HEAD)
- `target/sim/simd.c:608-625`, `on_tick`. `now = now_ns()` is read once, when simd's single dispatch thread handles
  the timer pulse. The same `now` goes to `sim_tick(&S, now)`, which stamps it as `wall_ns`
  (`target/include/sim_core.h:906-919`), and to `arm_next(now)`.
- `target/include/sim_core.h:871-892`, `sim_note_wall`: the gap from the previous cycle's wall time gives
  `max_lateness_ns` and a STALL record when the gap exceeds `SIM_STALL_NS` (3 × 10 ms, `sim_core.h:40`). STALL
  records are capped at 4096 (`SIM_STALL_CAP`, `:43`); more count as `lost`.
- `target/sim/simd.c:597-606`, `arm_next`, and `target/include/sim_core.h:711-716`, `sim_next_deadline`: the next
  deadline is the previous deadline + 10 ms, or `now` + 10 ms when that is not in the future. The deadline is a
  static variable (`simd.c:88`, `deadline_ns`) and is **not recorded**.
- Records are kept in memory and printed after the last tick (`docs/trace-format.md:21-23`). A simd killed before
  its end prints nothing: there are then no timing records at all.

## The committed run
`docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/serial.log` (COMPLETE, `result.txt`), section `simd.M5`
(the logblock controller on `f5.scn`, the row with the known FAIL), lines 4241-5642 of the file. The same image is
used in part 1. Command (read only; `scripts/timing_records.py`, stdlib; CRLF stripped):

```
python3 -I -B docs/evidence/S-01/scripts/timing_records.py docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/serial.log M5 M1 M2 M3 M4
```

Output, M5 (the other four rows are in `timing-records.txt`):

```
== M5: cycles 0..700 (701 TRACE lines), STALL lines 0, SUMMARY max_lateness_ns=719767 complete=1
lateness_k = wall_k - wall_(k-1) - 10 ms, k=1..700: min -0.375 ms, median -0.005 ms, p99 0.329 ms, max 0.720 ms (at cycle 1)
cycles with lateness > 5 ms (S5 threshold): 0; > 1 ms: 0; < -1 ms (early): 0
window_k = wall_(k+10) - wall_k, k=0..690: min 99.434 ms, max 100.675 ms; windows > 105 ms (S5 threshold): 0
wall_k - deadline_k (deadline reconstructed with sim_next_deadline): min 0.560 ms, median 0.709 ms, max 1.229 ms (at cycle 217); negative (pulse handled before its deadline): 0
recomputed max lateness == SUMMARY max_lateness_ns: True; recomputed STALL cycles == STALL lines: True
the five latest cycles (k: lateness, wall - deadline): 1: 0.720 ms, 0.720 ms; 217: 0.547 ms, 1.229 ms; 415: 0.453 ms, 1.076 ms; 456: 0.420 ms, 1.043 ms; 624: 0.405 ms, 1.048 ms
```

The script recomputes simd's own `max_lateness_ns` and STALL set from the TRACE wall times, and both agree in all five
rows. These figures describe this one run in emulation (QEMU 8.2.2 TCG, `-smp 2`, on the owner's laptop under WSL2,
kernel tracing on for M5), under the assumptions listed at the end. They are not a timing claim about QNX.

## The answer
**Can a late cycle be identified per cycle from what is recorded today? Yes, in two ways, with limits.**
1. **Against the previous cycle (recorded data, the documented measure):** every TRACE line carries `wall_ns`, so
   `lateness_k` and `window_k` exist for every cycle of every complete run. This is what S5 judges.
2. **Against the deadline simd armed (derived, not recorded):** simd computes each deadline from the recorded wall
   times alone (`d_1 = wall_0 + 10 ms`; `d_(k+1) = d_k + 10 ms` if that is after `wall_k`, else `wall_k + 10 ms`). So
   `wall_k − d_k` can be recomputed exactly from the trace, **provided** the trace came from this code, which the
   binary's hash in the run record ties down. This is an inference from the code; the armed values themselves were
   never recorded. They have not been compared with the kernel's record of the armed timer (UNVERIFIED; a traced row's TimerSettime events, `docs/trace-format.md:409`, are where they would show).

The two measures differ in a way that matters for a timing gate (R176, R184). Measure 1 reads a single late cycle as
a late cycle followed by an early one. In M4 of the same run, cycle 202 came 12.920 ms after cycle 201 and cycle 203
came 6.948 ms after 202 (lateness +2.920 ms, then −3.052 ms; command below). Measure 2 shows one late cycle (3.258 ms
after its deadline) and no early one, since the deadline grid did not move. Measure 2 also shows the steady offset
between a deadline and the moment simd handles the pulse (M5: 0.560 to 1.229 ms). Measure 1 cancels that offset out.

```
tr -d '\r' < docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/serial.log | awk '/^=== CRASHLAB BEGIN simd.M4$/{p=1;next} /^=== CRASHLAB END simd.M4 /{p=0} p&&$1=="TRACE"&&$2>=200&&$2<=205{print $2, $NF}' | awk 'NR>1{printf "cycle %d gap %.3f ms\n",$1,($2-prev)/1e6} {prev=$2}'
cycle 201 gap 10.034 ms
cycle 202 gap 12.920 ms
cycle 203 gap 6.948 ms
cycle 204 gap 9.996 ms
cycle 205 gap 10.000 ms
```

## What is missing for a plant-timing gate (inputs for the spec, R184; no implementation here)
1. **The armed deadline itself.** It is recomputable (above), but only through the code's rule. A recorded deadline
   per cycle, or the timer expiry from the kernel, would make the gate read a record, not an inference.
2. **When a cycle's work ended.** Only its start is stamped. Nothing records when the tick's rules, the F2/F3
   delivery and the due log replies (step 10) were done, or how long simd then spent on client messages before the
   next pulse.
3. **Why a cycle was late.** `wall_ns` is taken when simd handles the pulse. That includes the pulse's delivery and
   any messages simd's single dispatch thread handled first. The plant records can't tell a preempted simd from a
   busy one (the kernel trace can, where one was taken).
4. **Wall times of events inside a cycle.** ACCEPT, LOG, WRITER and FAULT lines carry the tick only. So "the
   command landed late in its cycle" is invisible, and the lease's nominal 90-100 ms wall window
   (`docs/device-contract.md:121`) is not recorded per command. The motor's events devctl has `t_ns` per event, but
   it is a 64-event ring outside the trace.
5. **The clock is the guest's.** Every value is the guest's `CLOCK_MONOTONIC`. Under TCG without instruction counting
   it is expected to follow host time, so a host stall of the whole VM would show as late cycles. Under `-icount`
   (part 1) guest time is virtual time (QEMU 8.2.2 invocation docs, `-icount`), and a host stall would not show.
   Both are expectations, UNVERIFIED here; part 1's normal and recorded runs give the first comparison. Nothing records host time per cycle, so a gate built on these
   fields judges guest time only.
6. **Tick 0's `wall_ns` is when the timer was armed, not a pulse.** So `lateness_1` measures the first pulse against
   the arm time. In this run, cycle 1 is the latest cycle by measure 1 in four of the five rows.
7. **No per-cycle flag.** STALL is printed only above 30 ms, and SUMMARY keeps only the maximum. A gate needs a
   threshold and a policy (what one late cycle invalidates), which R184 assigns to the spec.
8. **A run that doesn't end has no timing records** (they are printed at the end). A plant-timing gate then has no
   evidence: INCONCLUSIVE by the existing rule, never PASS.

## Assumptions these figures depend on
QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG, `-smp 2`, `-m 1G`, the owner's laptop under WSL2 (run of 2026-11-19);
QNX SDP 8.0 (8.0.5 by the owner's reading); a nominal tick of 10 ms; the run's simd binary (SHA-256 `3fa1ffb720d425926a04fb51db08af822d04aa43296e851d896bea475f72f5e2`, from
that run's `serial.log` `LAB` line, line 46); kernel tracing on for row M5 only (`locks/ktrace-matrix`).

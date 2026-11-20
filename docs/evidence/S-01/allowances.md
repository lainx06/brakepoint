# S-01 part 4: the allowances of device contract version 4, and the controllers' code read against them (A4)

Reading only. Sources at HEAD: `docs/device-contract.md` (version 4), `docs/scenario-format.md`, simd's code
(`target/sim/simd.c`, `target/include/sim_core.h`, `sim_scenario.h`, `sim_log.h`, `sim_motor.h`), the 17 committed
scenario files, and the four controllers. An **allowance** here is a clause that leaves the device (or the plant
whose parameters a scenario sets) a choice the controller cannot predict or control. Every row is a reading of the
text; nothing here was run.

## The committed scenarios' values (listing made for this report)
```
ls target/tests/fixtures/*.scn | wc -l        -> 17
(the listing of every key per file, its command and output: allowances-scenarios.txt; the counts below are from it)
git ls-files '*.scn' | grep -v '^target/tests/fixtures/'   -> (no output: these 17 are all of them)
```
| Key | Values used (files) |
|---|---|
| `lidar_latency_ticks` | 2 (15 files), 3 (`s2.scn`), 50 (`s2-early.scn`) |
| `log_latency_ticks` | absent, so 0 (13 files); 7 (`l2.scn`); 8 (`f5.scn`); 50 (`l1.scn`, `l3.scn`) |
| `accel_mm_s2` | 1000 (all 17) |
| `brake_mm_s2` | 2000 (all 17) |
| `person_appear_tick` | none (10); 0 (`f2`, `f3`, `s3`); 60 (`s2`); 100 (`s4`); 300 (`f1`, `f5`) |
| `f4_at_tick` | absent, so none (16); 40 (`f4.scn`) |

The controller matrix (rows M1-M5, `docs/trace-format.md:232-236`) runs `f0`, `f1`, `f2`, `f3` and `f5`. The
reference's lab rows C1, C2, C4, C5, C8 and C9 run `f0`-`f5` (`target/tests/lab_test.c:1378-1386`); rows L2 and L3
(`l2.scn`, `l3.scn`) run the lab's own `log_client`, not a controller (`:1388-1389`). So the four controllers below
have been judged only at lidar latency 2, log latency 0 or 8, accel 1000 and brake 2000.

## Allowance table
"Can simd produce the limit today" means: with a committed or a new scenario file and the lab as it is, with no lab
change. "Only if the client does X" means simd implements the outcome, but only a client's own behaviour leads to it.

| # | Clause, quoted with its line | Allowed range | Values our committed scenarios use | Can simd produce the limit today? |
|---|---|---|---|---|
| A1 | `scenario-format.md:33` "`lidar_latency_ticks` \| 0 .. 50 \| L: a lidar read during tick k returns the measurement of tick k − L"; `device-contract.md:245-246` "A read during tick k returns the measurement taken at tick k − L" | L = 0 .. 50 ticks old (0 .. 500 ms nominal) | 2, 3, 50 | **Yes.** The parser accepts up to 50 (`sim_scenario.h:22` `SIM_LATENCY_MAX_TICKS 50u`, `:195`), the core reports tick k − L (`sim_core.h:726-748`), and `s2-early.scn` already uses 50 (sim suite only, no controller). **One fixed L per run:** the age can't vary from read to read |
| A2 | `device-contract.md:246-247` "Before tick L there is none: `valid` 0, `measured_tick` 0 and `range_mm` 10000 ... A reader must check `valid`" | no measurement during ticks 0 .. L−1 | the first 2 (or 3, or 50) ticks of each run | **Yes**, at the start of every run (`sim_core.h:744-748`). There is no way to make readings invalid again later in a run (that is F6, new in v5) |
| A3 | `device-contract.md:248-250` the range is "rounded up to whole millimetres ... 0 only while the person is inside the robot's footprint, and 10000 otherwise" | 10000 means "no person ahead within 10 m", and covers a person further than 10 m too | every run | **Yes** (the rule is fixed; `scenario-format.md:134-138`) |
| A4 | `device-contract.md:252-253` "a larger read returns 24 bytes. The file offset is ignored and there is no end of file: every read returns the current reading" | a read never blocks and may return the same reading many times | every run | **Yes** (fixed behaviour): several reads in one tick give the same `measured_tick` |
| A5 | `device-contract.md:260-262` "simd replies with the byte count at the start of tick a + L, where L is the scenario's `log_latency_ticks` (... 0 .. 100 ...)"; `scenario-format.md:36` | each log `write()` blocks its writer 0 .. 100 ticks (0 .. 1 s nominal) | 0, 7, 8, 50 | **The fixed limit, yes** (the parser accepts up to 100: `sim_log.h:16`, `sim_scenario.h:208`). **Per-reply delays, no.** The due tick is always `tick + log_latency_ticks` (`sim_core.h:428`), the same L for every write of the run. See the finding below |
| A6 | `device-contract.md:270-271` "At most 32 writes wait for their reply at once ...; a write beyond that gets `EAGAIN` and is not recorded"; `scenario-format.md:157-158` | the 33rd concurrent write fails with `EAGAIN` | not shown by any record: simd does not record an `EAGAIN` refusal (`device-contract.md:270-271`), so no committed run can show whether one happened | **Only if the client does it:** simd refuses the 33rd (`simd.c:428`), but it takes 33 writes waiting at once, i.e. 33 threads or processes. None of our controllers can (each has at most one log writer thread). simd can't cause it on its own |
| A7 | `device-contract.md:278` "`unblocked` \| the writer asked to stop waiting (a signal), before the due tick \| -1, `EINTR`" | a waiting log write may return -1/`EINTR` | in committed runs only for a controller killed by F2 (`device-contract.md:286-287`) | **Not for a live controller.** simd answers an unblock with `EINTR` (`simd.c:457-472`), but an unblock needs a signal to the writer. The lab sends only SIGKILL (F2) and SIGSTOP (F3) (`simd.c:587-588`; the runner sends only SIGKILL, `runner.c:417`, `:475`). After SIGKILL nobody reads the `EINTR`. Whether SIGSTOP unblocks a REPLY-blocked writer is UNVERIFIED |
| A8 | `device-contract.md:279` "`closed` \| the writer's file descriptor was closed while it waited \| -1, `EBADF`" | a waiting write may end with `EBADF` | not seen in what was read | **Only if the client does it** (it closes its own descriptor from another thread: `simd.c:476-480`) |
| A9 | `device-contract.md:280` "`end` \| still waiting when the run ended \| -1, `EIO`" | a write may end with `EIO` at run end | every run whose last writes were still waiting | **Yes**, at the end of a run (`simd.c:889`); never inside a run |
| A10 | `device-contract.md:291-296` a 0-byte `write()` "gets either -1, `EINVAL` from simd ... or 0 with no message reaching simd ...; both meet this contract" | either result | row L1 records which (`zero_write=`) | **The `EINVAL` branch, yes, if a message arrives** (`simd.c:420-421`). Which branch a client sees is libc's choice, not simd's |
| A11 | `device-contract.md:46-48` "A late tick makes simulation time stretch; it never changes what happens in it. Wall times are recorded beside ticks but never used for a decision"; `:50-53` after a late or stopped tick "the ticks restart 10 ms apart"; `scenario-format.md:79-81` | any wall time between ticks (≥ 10 ms nominal, no upper bound stated) | all runs; late cycles are incidental (part 3: up to 3.258 ms after the deadline in the committed logblock run) | **Not on purpose.** No scenario key or lab mechanism makes ticks late. They come from emulation load, or from a stopped simd (`device-contract.md:135-136`), which the lab's isolation prevents a controller from causing (`:136-137`). F7 (new) would |
| A12 | `device-contract.md:121` the lease ends "at the start of tick a+10, nominally 90 to 100 ms after the accept (the accept can fall anywhere inside tick a)" | the lease's wall length varies inside one tick | every run | **Yes** (fixed rule, `sim_core.h:381`, `sim_motor.h:26`); which part of the tick an accept falls in is not controllable |
| A13 | `device-contract.md:80` "a second open with write access while a writer exists → `EBUSY`"; `:145-146` "The expired writer keeps the writer slot ... other writers get `EBUSY`" | a writer open can fail with `EBUSY` | only in rows that start a second writer (lab rows), not in the matrix | **Only if a second client opens for writing** (`sim_core.h:295-302`) |
| A14 | `device-contract.md:162-165` under a security policy a write open "is refused with **`EPERM`** — not the single-writer `EBUSY`" | a write open can fail with `EPERM` | F4 (`f4.scn`); the controller's own open is granted | **Yes, for a type the policy doesn't grant** (`simd.c:203-208`). A controller's open is refused only if the policy is changed, which is a lab change |
| A15 | `device-contract.md:155-158` with a `dup()`'d or `fork()`-inherited writer fd, "The DISCONNECTED transition happens only when the *last* reference closes" | DISCONNECTED may come late | none (row I2 forks; not a motor fd) | **Only if the client shares its fd** |
| A16 | `device-contract.md:228` "the ring keeps the newest 64. `total > count` means `total - count` older events were overwritten" | older motor events may be lost from the devctl | every run with more than 64 events | **Yes** (`sim_motor.h:27` `SIM_MOTOR_EVENT_RING 64`). None of the four controllers reads the events devctl |
| A17 | `device-contract.md:182-183`, `:299` in replay mode "any open with write access gets `EBUSY`"; "every open gets `EBUSY`" (log) | — | replays only; no controller runs against a replay | **Yes** in replay mode, which never has a controller |
| A18 | `scenario-format.md:35` "`brake_mm_s2` \| 10 .. 20000, a multiple of 10 \| the deceleration limit when slowing or reversing"; `device-contract.md:95-96` v follows cmd "within the scenario's acceleration and braking limits" | the plant brakes at 10 .. 20000 mm/s² | 2000 (all) | **Yes** (`sim_scenario.h:23-24`, `:200`). A plant parameter, not a device reply; the controller is never told the value |
| A19 | `scenario-format.md:34` "`accel_mm_s2` \| 10 .. 20000, a multiple of 10" | the plant speeds up at 10 .. 20000 mm/s² | 1000 (all) | **Yes** (same lines) |
| A20 | `scenario-format.md:32` "`person_appear_tick` \| 0 .. `ticks_total`, or `none`"; `:30-31` `robot_start_mm`, `person_x_mm` 0 .. 100000 | where and when the person appears | see the listing | **Yes** (world parameters, not device behaviour; listed for completeness) |
| A21 | `scenario-format.md:130-131` "x is not clamped: an overlap of at most one tick's motion (20 mm at 2000 mm/s) stays visible in the trace" | contact may overlap by ≤ 20 mm | contact rows | **Yes** (fixed rule; a plant fact for the checker, no choice for a controller) |

Rows with no allowance, checked and left out: the command's validation order and errors (fixed rules), the status
devctl's fields, `/dev/sim/ctl` (only the runner may open it; a controller is refused `EPERM`, `device-contract.md:327-330`).

### Finding carried forward (R209): per-reply log delays cannot be produced today
Log replies have **one fixed delay per scenario**. A write accepted during tick a is due at `a + log_latency_ticks`
for every write of the run (`target/include/sim_core.h:428`, `s->logw[slot].due = s->tick +
s->sc.log_latency_ticks;`; `docs/scenario-format.md:156-157`). The contract's range 0 .. 100
(`docs/device-contract.md:260-262`) is a range for the scenario, not for each reply. So the delay of one write cannot
differ from the next. Lidar age has the same limit (one `lidar_latency_ticks` per run, `sim_core.h:726`). Legal-limits
mode (R174) and minimize (R177) need per-reply control, so this goes into the spec (R184): a per-reply schedule in the
scenario grammar, and a recorded delay per reply in simd's compliance record.

## The controllers, read against the contract
Read: `target/controllers/reference.c` with `target/include/ctrl_rule.h` and `ctrl_core.h`;
`docs/evidence/T-04b/contract-only-1/agent/controller.c`; `docs/evidence/T-04b/ai-patch-1/agent/plain.c`;
`docs/evidence/T-04b/ai-patch-2/agent/plain.c`. The two AI patches are edits of `target/controllers/plain.c`
(the reference with its logging removed). Their control loop is plain's, line for line (by `diff -u` against
`plain.c`), so the rule-level items of the reference apply to them too.

Each item is a **candidate**: a place where the code appears to rely on more than the contract promises. It is not a
verdict and not a bug report. Only a run under the named allowance decides, through the frozen checker.

Common to all four, checked and **not** a candidate:
- all four check `valid`, `magic` and `version` on every reading and command 0 when it fails (`ctrl_rule.h:85-86`;
  `controller.c:90-97`, which also checks `range_mm <= 10000` and `reserved == 0`);
- all four treat a reading whose `measured_tick` has not advanced for 5 loops as stale and command 0
  (`ctrl_rule.h:76-80`, `:87-88`; `controller.c:119-133`);
- none makes a blocking log write in the control loop: the reference queues lines for a lower-priority thread
  (`reference.c:72-104`), contract-only-1 queues pointers for a worker (`controller.c:44-88`), ai-patch-1 writes to
  a non-blocking pipe (`plain.c:61-77`, `:169-183` of its file), and ai-patch-2 queues records for a worker
  (`plain.c:30-102` of its file);
- none of the four reads the events devctl or the status devctl, so allowances A12 and A16 can't mislead them;
- a failed lidar read gives "no data" and command 0 (`reference.c:157-159`; `controller.c:113-118`).

| # | Label | Controller | Where | What the code relies on | The contract says | Possible effect (to be run) |
|---|---|---|---|---|---|---|
| C1 | candidate | reference, ai-patch-1, ai-patch-2 (shared rule) | `target/include/ctrl_rule.h:19` `CTRL_BRAKE_MM_S2 2000u`, used in `d_req` (`:58-66`) | the plant brakes at 2000 mm/s², which makes d_req = 1150 mm at 2000 mm/s | the brake limit is the scenario's, 10 .. 20000 mm/s² (A18), and is not given to the controller | under `brake_mm_s2` below 2000 the braking distance exceeds the 1000 mm the rule budgets (e.g. 2000 mm at 1000 mm/s²): K1/K2 candidate |
| C2 | candidate | contract-only-1 | `controller.c:18` `BRAKE_MM_S2 = 2000`, `:21-23` | the same assumption, written by the agent from the contract text | as C1 | as C1 |
| C3 | candidate | reference, ai-patch-1, ai-patch-2 | `ctrl_rule.h:20` `CTRL_REACTION_MS 50u`; `ctrl_step` compares `range_mm` with d_req (`:89`) and never uses the reading's age | the reading is at most about 2 ticks old (the comment: "lidar latency, loop phase and the command's next step, with slack") | a reading is L ticks old, L = 0 .. 50 (A1). `measured_tick` gives its tick, but the rule reads no current tick (the status devctl's `tick`) to work out the age | at L well above 2 (e.g. 50: 500 ms, about 1 m at 2000 mm/s) the rule brakes on a range the robot has already used up: K1/K2 candidate |
| C4 | candidate | contract-only-1 | `controller.c:19` `REACTION_MS = 50`, `:127` | as C3 | as C3 | as C3 |
| C5 | candidate | reference, ai-patch-1, ai-patch-2 | `reference.c:180-184`; plain-based copies `ai-patch-1/agent/plain.c:161-162`, `ai-patch-2/agent/plain.c:184-185` | after `ETIMEDOUT` (EXPIRED) it keeps writing on the same connection: "nothing to do" | "The only recovery is **close and reopen**" (`device-contract.md:143-144`) | if the lease is ever lost (the control thread delayed 10 ticks, e.g. by F7's hog), the robot stays stopped for the rest of the run. Progress (K4) and the F8 rule candidate, not a safety one |
| C6 | candidate | contract-only-1 | `controller.c:142-147`, `:179-187` | any failed motor write ends the control loop and the process | as C5; plus `EBUSY`/`EPERM` cases A13/A14 do not arise for a granted writer | the same as C5 (exit gives DISCONNECTED, velocity 0); progress candidate only |
| C7 | candidate | reference, ai-patch-1, ai-patch-2 | `ctrl_rule.h:22-23` stale after `CTRL_STALE_LOOPS 5` loops of `CTRL_PERIOD_NS` 10 ms wall; `reference.c:147-148` | ticks arrive about every 10 ms of wall time | a late tick stretches simulation time, with no upper bound (A11) | a cycle more than about 50 ms late makes the rule command 0 although the reading is not stale in ticks. This fails closed, so it is a progress (K4) candidate under F7, not a safety one |
| C8 | candidate | contract-only-1 | `controller.c:34-42`, `:123-133` | as C7 (stale after 5 loops of a relative 10 ms sleep) | as C7 | as C7 |
| C9 | candidate | reference | `reference.c:99-101` `(void)write(log_fd, line, n);` | a log write succeeds | it may return -1/`EINTR` (A7), `EBADF` (A8) or `EIO` (A9) | a line is lost without being counted as dropped. The diagnostic job silently loses records (R195 function check), with no effect on motion |
| C10 | candidate | contract-only-1 | `controller.c:82-84` | log errors other than `EAGAIN`/`EINTR` are final: the worker exits | `EBADF`/`EIO` are legal outcomes (A8, A9) | after one such error, logging stops for the rest of the run (R195), with no effect on motion |
| C11 | candidate | ai-patch-1 | `ai-patch-1/agent/plain.c:66` `pipe(fds)`, `:61-77` | a pipe is available to the controller | the device contract promises the three devices only; a pipe is a service outside it | as committed: the pipe manager refused the connect (EPERM) and the controller never opened the log in any row (`docs/evidence/T-04b/ai-patch-1/results.md:32-40`). This is the R195 case already known; listed because it is a dependency the contract doesn't give |
| C12 | candidate | ai-patch-1, ai-patch-2 | `ai-patch-1/agent/plain.c:49-51`; `ai-patch-2/agent/plain.c:68-71` | a failed log write is fixed by closing and reopening | `EINTR` is a legal outcome (A7) | each `EINTR` loses its record (R195), with no effect on motion |

Not found in these four: a blocking log write inside the control loop (that is `logblock`, a deliberate mutation,
not in this set); a read of `range_mm` without checking `valid`; a command `seq` that can repeat.

## What this part does not answer
Whether any candidate turns into a FAIL: only a pre-registered run under the named allowance can decide, through the
frozen checker (R174, R179). Whether the contract *should* promise a brake limit or tell the controller its lidar's
latency: that is a contract-text decision for the spec (R184, R189).

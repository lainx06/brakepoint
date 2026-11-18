# T-04b R143 #1: F-3's full reach

R143 #1: "l1()'s open ctl/motor descriptors: no lab change now (R142's close-on-exec and the runner's sweep already
cover it); open item OI-3 for the next lab change. The report states F-3's full reach, this included."

F-3 (`../f3-inherited-fd.md`, R140) was a descriptor the controller under test inherited without anyone meaning it to.
This file gathers every such inheritance found in lab_test's chain from R140 to R142. For each one it says how it is
shown and what closed it. The text of `f3-inherited-fd.md` is unchanged.

The sources:
- the code at LAB_FREEZE `2f30d67`, before R141's fix;
- the host chain of R141/R142 (`tests/host/fd_chain_host.c`, `../r142/chain-table.txt`), which runs lab_test.c's own
  launch code, cut from the file, with Linux descriptors;
- the target runs named below.

## Before R141 and R142: who inherited what
| # | Who inherited it | What | Where (by the code) | How it is shown | Closed by |
|---|---|---|---|---|---|
| 1 | **every program the runner starts as the controller** (every controller under test) | descriptor 3: a write descriptor to `runner.<label>.trace`, the runner's evidence section (F-3) | every runner row of every run: the 13 of `make lab` (C1-C9, L2, L3, I1, I2) and M1-M5 of every matrix run. `lab_test.c` run_runner's open had no `O_CLOEXEC`, its fork child kept the original after `dup2`, and the runner's spawn passed it on | ai-patch-1's M5 kernel trace (`../f3-inherited-fd.md`); host chain; the other rows by the code | R141 #1: `O_CLOEXEC` and a close after `dup2` in run_runner, and the runner's sweep (`target/include/lab_fd.h`, rc 7) |
| 2 | **the runner of L2, L3, I1 and I2, and through it their controllers** | lab_test's `/dev/sim/ctl` (write) and `/dev/sim/motor` (read) descriptors from `l1_wait()`, which `l1()` never closes | `make lab` only: every child lab_test starts after L1. Matrix runs have no L1 | host chain (`l1 sweep=0 i1_controller FAIL ... fd=3 ... fd=4` at `60132b2`). On the target they referred to L1's simd, which had ended: whether QNX copies such a descriptor at all is UNVERIFIED | R142: those opens are `O_CLOEXEC`. For the controllers also R141's sweep: with the sweep and without R142, the runner marks them (`sweep found=3 marked=2 fds=3,4`) |
| 3 | **D1's simd** | as 2 (ctl and motor), and the original of its own stdout file (`simd.C7-replay.trace`) | `make lab`, row D1 | host chain (`l1 ... d1_simd FAIL fd=3..5`) | R142 |
| 4 | **L1's simd** | the original of its own stdout file's descriptor (`simd.L1.trace`) | `make lab`, row L1 | host chain (`l1simd FAIL fd=3`) | R142 |
| 5 | **log_client** (L1's helper) | ctl and motor (as 2), and L1's three write descriptors to `/dev/sim/log` (`l1_fds[]`) | `make lab`, row L1 | host chain (`l1 ... log_client FAIL fd=3..7`) | R142 |
| 6 | **tracelogger** | the originals of its stdin and stdout descriptors (`/dev/null`, `/dev/shmem/crashlab.<row>.tracelogger.txt`) | the traced rows: C6 and C7 in `make lab` (both before L1), M5 in the matrix runs | host chain (`kt FAIL fd=3 fd=4`) | R142 |

Only row 1 and row 2 reach a controller under test. Rows 3-6 are lab programs inheriting lab descriptors.
- **Row 2 through the runner's spawn:** before R141 the programs the runner starts as the controller in L2 and L3
  (`log_client`), I1 (`boundary_probe`) and I2 (`forking_controller`) started with lab_test's ctl and motor descriptors, by the code. On the target this is
  UNVERIFIED, as above.
- **What closes it on the target since R142:** I1's descriptor report in `lab-20261117T221738Z` is clean
  (`fds_open=0`, its self-check `fd_scan_check rc=3`). None of the seven R142 runs has an `inherited_descriptor` or
  `runner_rc=7` line (`../r142-results.md`).
- **Still so, by the ruling:** lab_test keeps ctl and motor open, close-on-exec, from L1 to its end. This is open item
  OI-3, for the next lab change (`../open-items.md`).

## What a controller could reach through them (before the fixes)
- **Row 1:** the runner's evidence section, for its whole life (`../f3-inherited-fd.md`, "What F-3 means").
  - The 71 runner sections of T-04b's 11 lab and matrix runs each match their recorded hash and hold only the runner's
    own lines (`../r142/runner-sections.txt`). So no line was added through it.
  - A line overwritten in place by one of the same kind is UNVERIFIED.
- **Row 2:** the ctl descriptor is lab_test's write descriptor to the plant's control device. A controller holding a
  copy could have sent ctl commands (arm a fault) as lab_test's open, by the code.
  - On the target, L1's simd had ended before L2. Whether QNX copied those descriptors to later rows' runner and
    controller, and what a message on them would reach, is UNVERIFIED.
  - The matrix runs (where the AI attempts ran) have no L1, so no attempt's controller held them.

## Seen for R143, not ruled: the same pattern in sim_test (`make sim`)
`target/tests/sim_test.c` opens nothing with `O_CLOEXEC`. Its `spawn()` (lines 196-208) `dup2`s a child's stdout
and does not close the original. So, by the code, each child it starts inherits every descriptor sim_test holds at
that moment.
- **simd:** the original of its stdout file (opened at line 252).
- **T06's `sim_client open_writer` child** (line 695): it is started while sim_test holds the motor writer `w`
  (line 677) and the status descriptor `rfd`. So it holds the motor's writer descriptor while its own open is tested
  for EBUSY.
- **The stream client** (lines 1009-1012): the pipe's read end and `rfd`.
- **prio_break** (line 1622): at least `rfd`.

These are all lab programs: no controller under test runs in `make sim`. R142 named lab_test's children only, so
sim_test was not changed. This is shown by the code only, not on the host or the target (UNVERIFIED). Whether it joins
OI-3 is the lead's call.

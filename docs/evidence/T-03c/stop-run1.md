# T-03c R129: stopped after run 1 (`make lab`): I1 INCONCLUSIVE on a CLIENT line with no access value

R129: "Stop right after make lab, without spending the other runs, if it is not 15/15 COMPLETE with a6 PASS ... report
the lines and change nothing: the lead rules first." The run is not 15/15; the other four runs were not made; nothing in
the code, tests or expectations was changed. Pre-run record: `lab-prerun.md` (`98463ac`).

## The run
`. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03c-lab.txt 2>&1` (outside the
sandbox) -> exit 0, `qemu-run: COMPLETE ... evidence in docs/evidence/T-03c/runs/lab-20261116T212748Z`.
`result.txt`: `status=COMPLETE`, `qemu_exit=0`, `dump_check_rc=0`; `python3 -I host/evidence.py check-run <run>` -> `PASS
(0 problem(s))`.
- `TESTS total=15 pass=14 fail=0 inconclusive=1`, `=== CRASHLAB DONE rc=1`.
- `TEST I1 INCONCLUSIVE boundary_probe_isolation_refused I1_trace_malformed_line_14`; every other row PASS.
- a6 (`python3 -I host/a6_check.py docs/evidence/T-03c/runs --only lab-20261116T212748Z`, GIT_* removed) -> `A6 FAIL`:
  ```
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=15 pass=14 fail=0 inconclusive=1
  - acceptance run needs DONE rc=0, has DONE rc=1
  - simd.I1: CLIENT line 'CLIENT 4 device=log access=? pid=1126422 uid=1000 gid=1000 t' is not in the documented form
  - I1: no boundary_probe.I1 section: the probe's report is not in the evidence (R113)
  ```

## The line, and why
simd.I1, serial.log lines 12224, 12225, 12227 and 12228 (CR stripped; 12226 is tick 4's TRACE line; the last is the
section's line 14, where the reader stopped):
```
WRITER 3 open uid=1000 gid=1000 type=default__ctl
CLIENT 3 device=motor access=w pid=1126422 uid=1000 gid=1000 type=default__ctl
DENIED 4 device=ctl pid=1126422 type=default__ctl result=EPERM writer_held=0
CLIENT 4 device=log access=? pid=1126422 uid=1000 gid=1000 type=default__ctl
```
pid 1126422 is row I1's controller (the boundary_probe; SPAWN's `controller_pid`). At tick 4 the probe tries
`open_ctl` (refused: the DENIED line) and then `stat("/dev/sim/log")` (`stat_log`). simd's log handler grants that
connect: it refuses only a connect asking for read (`_IO_FLAG_RD`), and a stat asks for neither read nor write -- which
is why `stat_log` works (T-03b R103, measured). R115's `witness_open` records every open the handler grants, so it
recorded this one too, with its access bits 0, and the printer has no value for 0: it printed `?`. The documented
CLIENT form allows `r`, `w` or `rw` only, so lab_test's trace reader refused simd.I1 at that line (`trace_malformed`,
INCONCLUSIVE), row I1 stopped before writing its probe section, and a6 refuses both. The guards failed closed: the row
is INCONCLUSIVE, never PASS.

**Builder's mistake.** The CLIENT line's access field was designed for read and write opens only. A granted connect
with no access was known to happen on `/dev/sim/log` (T-03b's measured `stat_log rc=0`, recorded in the builder's notes
as "stat(/dev/sim/log) works"), and no test covered it: sim_host's `client` op cannot express it, and no host test
records a stat-like open.

## What the rest of the run shows (facts, for the lead's ruling; nothing judged from them here)
- **The lab's own clients (R125 Q3a):** every CLIENT line that is not a controller's is `uid=0 gid=0 type=default`
  (14 motor `r`, 14 lidar `r`, 17 log `w`); no `unknown_client`. The assumption in `stop-m2.md` item 1 held.
- **Controllers' witnesses (R115):** 11 motor `w`, 11 lidar `r`, 12 log `w` and the one log `?`, all `uid=1000
  gid=1000 type=default__ctl` (80 CLIENT lines in all).
- **I2 (R114, Q3b):** PASS. EXIT `escaped_pid=1150999 escaped_pgid=1150999 escaped_pgid_errno=0
  controller_pgid_seen=1150998 escaped_gone=1`; SPAWN `controller_pgid=1150998`. The runner's `getpgid` read of the
  child worked and the groups differ. `forking_controller.I2`: `lidar_open who=parent rc=0`, `escaped_child_pid=1150999`,
  `setpgid rc=0 errno=0 pid=1150999 pgid=1150999`, `lidar_open who=child rc=0`, two `running` lines,
  `unparsed_lines=0`; TEST I2 carries `fork_section_sha256`.
- **Every EXIT:** `controller_pgid_seen` equals SPAWN's group on all 13 rows; `timeout=0` on all.
- **The user probe (R128 #6, recorded only):** `user_probe_rc=0 user_probe_errno=0` on all 13 rows: after the
  cleanup, the helper's `kill(-1, 0)` found a process it could signal. Whether that is the helper itself (QNX counting
  the caller) or another process of `ctl_user` is UNVERIFIED; no row judges it.
- **C9:** `denied=32 held0=16 held1=16 denied_ctl=0`; PASS.
- checker-v3 was not run against the owner's cells (a6 refuses the run, so its run gate would make every cell
  INCONCLUSIVE); the milestone-2 evidence mutants on a real run wait for an accepted run.

## For the lead to rule (builder's options; nothing done)
1. **Record it with a fourth access value** (builder's recommendation): a granted connect that asks for neither read
   nor write is printed `access=none` (trace-format.md first), and the printer, both readers, a6 and the checker's row
   gate accept it; tests red first (a stat-like open, a new sim_host op form), then green; then the five runs from
   `make lab`. It keeps the kernel's record that the probe's `stat_log` reached simd as the controller.
2. **Record no CLIENT line for such a connect** (it opens no read or write channel). Smaller, but loses that record.
In either case the run of `make lab` is made again from the start (R129's order).

## Evidence
The run folder `docs/evidence/T-03c/runs/lab-20261116T212748Z` (committed as it came, by explicit path); this file.

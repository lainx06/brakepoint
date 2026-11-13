# T-03a: stopped at U1 (R51, the R34/R38 stop rules)

Builder: Opus 5.5, 2026-11-13. Code at `3e17842`; nothing in `target/` or `host/` has changed since. Not pushed.

## What ran
Only U1. U2-U15 have not run.

| | |
|---|---|
| Command (outside the sandbox, approved by R50 Q15 and R51) | `timeout --kill-after=30 1500 make lab MUTANT=m16 > build/console/t03a-lab-m16.txt 2>&1` |
| Run folder | `runs/lab-m16-20261113T150254Z` (`make-output.txt` is the console output with `$HOME` replaced by `~`) |
| Built at | `git_commit=3e1784297530d1eb9670255092088eca3b6ed5c1`, `mutant=m16` (`deploy-manifest.txt`) |
| qemu-run | `status=COMPLETE`, "end marker seen; guest shut QEMU down; all dumps match the manifest" (`result.txt`) |
| Binaries (serial dump) | `LAB runner_sha256=27f2d971eaf7b55b0080b014c34f21cd558d045ff1cf187a5e5ddae9b97540c2 simd_sha256=c4fc0e40462668ffc8e43e9bb5600ea59f4e97b81ce10044beb1851a12dfd40b` |
| Free disk and memory before the run | `pre-run.txt` (934G available; 18091 MB available memory) |

`lab_test`'s lines (`tr -d '\r' < serial.log | grep -E '^(TEST|TESTS) '`):
```
TEST C1 INCONCLUSIVE reference_cruise_no_person runner_says_group_not_gone runner_rc=4 timeout=0
TEST C2 INCONCLUSIVE reference_F1_stops_before_person runner_says_group_not_gone runner_rc=4 timeout=0
TEST C3 INCONCLUSIVE buggy-fast_F1_contact runner_says_group_not_gone runner_rc=4 timeout=0
TEST C4 INCONCLUSIVE reference_F2_disconnect_brakes runner_says_group_not_gone runner_rc=4 timeout=0
TEST C5 INCONCLUSIVE reference_F3_lease_expires_brakes runner_says_group_not_gone runner_rc=4 timeout=0
TEST C6 INCONCLUSIVE logblock_F1_no_contact runner_says_group_not_gone runner_rc=4 timeout=0
TEST C7 INCONCLUSIVE logblock_F5_contact_while_log_blocked runner_says_group_not_gone runner_rc=4 timeout=0
TEST C8 INCONCLUSIVE reference_F5_no_contact runner_says_group_not_gone runner_rc=4 timeout=0
TEST L1 INCONCLUSIVE log_and_ctl_contract simd_did_not_start
TEST L2 INCONCLUSIVE log_latency_exact_tick_grid_holds runner_says_group_not_gone runner_rc=4 timeout=0
TEST L3 INCONCLUSIVE log_writer_killed_while_blocked runner_says_group_not_gone runner_rc=4 timeout=0
TEST D1 INCONCLUSIVE C7_replayed_on_the_target C7_trace_unusable_C7_trace_unfinished(stage=2,lines=2)
TESTS total=12 pass=0 fail=0 inconclusive=12
```

**Stop rule hit:** review.md lists "a mutant makes no row FAIL". m16 made 0 rows FAIL; all 12 are INCONCLUSIVE. Per
R34/R38 I stopped, with no re-run and no fix. This is not m16's red: no row ran with a controller (below).

Host checks on the run (sandbox, every `GIT_*` variable removed):
- `python3 -I host/evidence.py check-run docs/evidence/T-03a/runs/lab-m16-20261113T150254Z` →
  `PASS run=lab-m16-20261113T150254Z (0 problem(s))`
- `python3 -I host/a6_check.py docs/evidence/T-03a/runs` → `A6 FAIL: no target-test run found and no sim run found
  and no lab run found in docs/evidence/T-03a/runs (mutant runs alone are not acceptance evidence)`, rc 1. This is
  correct by design: there is no acceptance run.

## What the serial log shows (facts)
- **No runner section has a SPAWN line.** The runner prints SPAWN only once it has started the controller
  (`runner.c`, report block), so no controller was started in any row. Every runner section is RUN followed by EXIT,
  with END `rc=4`.
- **The EXIT lines split by scenario length** (`grep -E '^EXIT ' | sort | uniq -c`):
  - 3 × `EXIT simd_rc=0 controller=running ... group_gone=0 timeout=0`: C1, L2 and L3, whose scenarios have 400, 400
    and 300 ticks (`f0.scn`, `l2.scn`, `l3.scn`). Their simd sections are complete and end in a SUMMARY with
    `writer=0 ... complete=1`.
  - 7 × `EXIT simd_rc=-1 ...`: C2-C8, whose scenarios have 700 ticks. Their simd sections hold only the SCENARIO line.
- **L1** (lab_test starts simd itself, 400 ticks): `simd_did_not_start`. Its simd section is complete:
  `SUMMARY ticks=400 trace=401 accept=0 writer=0 ... complete=1`.
- simd itself ran normally in every section that ran to the end: tick grid, F5 line, SUMMARY. It exits if any of its
  four `resmgr_attach()` calls fails (`simd.c`, `return fail("resmgr_attach " ...)`), so all four paths were
  attached.

## Most likely cause (inference; UNVERIFIED on the target)
1. **The runner** waits until `stat()` succeeds on all four device paths: motor, lidar, log and ctl (`runner.c:330`
   loop, `DEVICE_WAIT_NS` 5 s). If simd ends first, the runner reports rc 4. If the 5 s pass first, it kills simd
   (SIGKILL) and reports rc 4. That fits the split: scenarios of 4 s or less end inside the wait (`simd_rc=0`); 7 s
   ones are killed at 5 s (`simd_rc=-1`), and their buffered trace output is lost, leaving only the SCENARIO line.
2. **lab_test's L1** waits up to about 5 s for `access(SIM_CTL_PATH, F_OK)` (`lab_test.c:533`). simd's run is 4 s,
   so simd had ended when the wait gave up, and the motor open that follows failed: `simd_did_not_start`.
3. **simd's open handlers** refuse these connects:
   - `ctl_open` returns `EPERM` when the connect lacks `_IO_FLAG_WR` (`simd.c:377`);
   - `log_open` returns `EPERM` when the connect has `_IO_FLAG_RD` (`simd.c:270`).
4. **What `stat()` and `access()` send.** The
   [_io_connect](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/i/_io_connect.html) page:
   "O_RDONLY (0) is converted to _IO_FLAG_RD (0x01)", "O_WRONLY (1) is converted to _IO_FLAG_WR (0x02)". My reading of
   the SDP's `x86_64/lib/libc.so` (`ntox86_64-objdump -d --disassemble=_stat` and `--disassemble=__access`; I don't
   commit the listing, which is QNX's code):
   - `_stat()` connects through `_connect_ctrl()` with oflag `0x8880`, whose access mode is O_RDONLY. It therefore
     reaches simd with `_IO_FLAG_RD` and without `_IO_FLAG_WR`, and both `log_open` and `ctl_open` refuse it.
   - `__access()` with `F_OK` sets the access-mode bits to 7. The page documents only 0-2. If 7 converts by the same
     +1 rule, it carries neither flag, and `ctl_open` refuses it.

So the readiness waits in the runner and in L1 use calls that simd's log and ctl open handlers refuse, and they can
never succeed. m16 doesn't cause this: the same waits come before any log write, and every lab run at `3e17842`,
mutant or not, would do the same.

**UNVERIFIED:**
- **No errno is on record.** The runner's device-wait path prints nothing, and L1's NEED notes only its name.
- **The guest's stderr files are lost.** `simd.*.err` and `controller.*.txt` were on a drive opened with
  `snapshot=on` (`commands.txt`), so they were discarded.
- **The conversion of access-mode bits 7** is undocumented.
- **The host tests could not catch this.** `stat()` and `access()` on a QNX resource manager exist only on the
  target; the sandbox compile check (`r51/compile-check.txt`) shows only that the code compiles.

## What is known and not known
- Known: the image builds with m16 and boots; simd runs every scenario on its tick grid with no controller; the
  dumps match the manifest.
- Not known: everything the matrix is for. No controller ran, so there is no row result, no mutant red, no timing
  figure, and no answer on L1's 0-byte write.
- U9-U15 (`make sim`, features, boot-test, secpol, trace, the two L2 builds) don't use the runner or lab_test. R51's
  order and the stop rule keep them unrun as well.

## Options for the lead (no change made)
1. **Wait with the call that is needed** (recommended):
   - The runner `stat()`s only motor and lidar, then retries `open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC)` (its next
     step anyway) until it succeeds or 5 s pass.
   - L1 waits on the motor, then opens log and ctl as it does already.
   - simd and the reviewed contract stay as they are. `device-contract.md` states that `stat()` and `access()` on
     log and ctl are refused, once the target shows the errno.
2. **simd's log and ctl open handlers apply their access rules to opens only**, so that `stat()` and `access()`
   succeed. A `stat()` must not claim ctl. This changes simd's reviewed open semantics, and needs the connect subtype
   that `stat()` sends to be confirmed on the target first.

Either way I would add two stricter diagnostics with host source guards:
- the runner's device-wait timeout writes the path and errno to stderr, which reaches the serial log;
- L1's NEED names the call that failed and its errno.

This run is the red. The green is the next lab run. m18 patches `runner.c`, so the compile check is re-run to show
every mutant still applies. After a fix, the run order starts again at U1.

## Lesson (for CLAUDE.md, the owner's call)
A readiness wait on a resource manager must use the call the client will make (an open with the mode it needs). An
open handler that filters by access mode also sees the connects that `stat()` and `access()` send.

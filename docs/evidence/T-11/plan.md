# T-11 plan: contract version 5's devices on QNX (NEXT 95; R365)

Builder: Opus 5.5 / xhigh. Branch `plant-2d`, HEAD `e7e3210` (the owner's commit of the card), `master` at `2ac2596`.
Written 2026-12-04 for NEXT 95 step 3. No code is written before the plan ruling (R366). Every file and line below
was read at `e7e3210` unless it says otherwise; anything not checked is marked UNVERIFIED. Compaction: one automatic
compaction happened during step 2 (reading); facts below were re-read from the files after it (R339).

## 0. Facts checked for this plan
```
$ git branch --show-current            -> plant-2d
$ git rev-parse --short=7 master       -> 2ac2596
$ git rev-parse --short=7 HEAD         -> e7e3210
$ compgen -e | grep -c '^QNX_'         -> 0
$ git log --format='%h %ad %s' --date=short -3 -- docs/device-contract.md
e5e22b8 2026-12-02 T-07b M3 (NEXT 79, R346): HAM in the lab image, the launcher, the policy part, the docs
b4932ed 2026-12-01 T-07 close (NEXT 63 step 4): F7's wording (R326 item 6, F7.m2=KEPT), A7's path check, ...
1a0c8c1 2026-12-01 T-07 M2 (NEXT 62, R329): the v5 grammar, F6 and the runner's D7.2 refusal (scopes 3, 4, 6), ...
```
- **The v4 text's commit is `1dd684d`** (2026-11-26, T-04f QF2), the last commit to change `docs/device-contract.md`
  before any v5 text: `git diff 1dd684d e7e3210 -- docs/device-contract.md` adds lines 366-414 (T-07's F6 and F7,
  T-07b's F8) and changes no line of 1-365.
- The 2D fixtures (`target/tests/fixtures2d/`): `d-aisle.scn` 3000 ticks, `d-contact.scn` 50, `d-turn.scn` 900 (and
  `d-turn.accept`), `d-max.scn` 60000 with F4, F6, F7 and F8 all declared at tick 59999 (its every field at its widest).
- The 6.A controllers' sources at HEAD are the blobs their committed T-04b runs record (`matrix_ctl_src_blob` in each
  `deploy-manifest.txt`): reference `5c51067`, logblock `2a455d5`, contract-only-1 `432f875`, ai-patch-1 `74e7fa0`,
  ai-patch-2 `eaba194` (`git rev-parse HEAD:<path>` printed the same five).

## Q-P1 The contract text (D6.1 (a), R365 item 2)
**Form.** `docs/device-contract.md` becomes version 5 in place:
1. Lines 1-365 stay version 4's text at `1dd684d`, byte for byte, except two lines, each changed clause labelled
   "new in v5": line 1 (the title names five devices and version 5) and the last sentence of line 41 ("This document
   is contract version 4." becomes the version-5 sentence below). The v4 text's citations of `target/sim/simd.c`
   (805-814, 202, 824, 837, 847) and of `target/secpol/lab-policy.txt` 482 are true at `1dd684d` (checked:
   `git show 1dd684d:` line 202 of simd.c is the motor's F4 check, 805-814 its attach, 824/837/847 the other three
   attaches, and line 482 of the policy is its mount_point comment). At HEAD the policy's 482 is the same line, and
   simd.c's are stale (the attaches are at 938-979); the new "Contract version 5" section says the v4 text's line
   numbers are those of `1dd684d`, so no v4 word changes.
2. Lines 366-414 (T-07, T-07b) stay, with line 396 (the F7 paragraph, 268 characters) rewrapped, words unchanged
   (R331 N1).
3. T-11's sections are appended after line 414, so no cited line of the file moves (`docs/spec-v1.md` cites lines
   up to 307; `checker/thresholds.json` quotes the sections "The command", "Lease and command expiry" and "Control",
   which keep their headings and words: a new heading never starts with an old heading's text).
4. The constants move (R365 item 2, R357 item 3): `SIM_MOTOR_WMAX` (2000) and `SIM_MOTOR_REASON_YAW` (7) leave
   `target/include/sim_core.h:79` and `:81` for `target/include/sim_motor.h` with their comments' words (YAW joins
   `enum sim_motor_reason` as `SIM_MOTOR_REASON_YAW = 7`); `sim_core.h:80`'s `_Static_assert` stays where it is.

**A2's check** (`docs/evidence/T-11/contract_check.py`, committed with step 1): it reads
`git show 1dd684d:docs/device-contract.md` and the working file; lines 1-365 must be equal except lines 1 and 41,
each holding "new in v5"; lines 366-414 of `e7e3210` must be equal word for word (whitespace folded) to the file's
T-07/T-07b part; each clause the ruling names (list below) must be found under its heading with "new in v5" in
it; no line over 120 characters except those Q-L1 names. Red on today's file (no v5 clause), shown with a planted
copy for each failure kind.

**The draft text.** Changed line 1:
```
# Device contract, version 5 (T-11; new in v5): `/dev/sim/motor`, `lidar`, `log`, `ctl` and `scan`
```
Changed line 41 (its first words unchanged):
```
  `version` `1`. This document is contract version 5 (new in v5: "Contract version 5", below).
```
Appended after line 414 (each `##` section below is a clause list for A2; text as it would be committed):

```
## Contract version 5 (T-11; spec D6.1 (a), R253, R365; new in v5)
- This document is contract version 5. Version 4's text is this file at commit `1dd684d`; lines 1-365 here are that
  text word for word except two lines, each labelled "new in v5": the title and the version sentence (line 41). The
  line numbers of `target/sim/simd.c` and `target/secpol/lab-policy.txt` that version 4's text cites are those of
  commit `1dd684d`. The sections "Faults new in v5" (T-07, T-07b) and those below are version 5's additions.
- A run is under the contract its scenario names (`docs/scenario-format.md`, "Keys new in v5"): with no
  `contract_version`, or `contract_version=4`, it is a contract-4 run; with `contract_version=5`, a contract-5 run.
  simd records the version on its LAUNCH line (`docs/trace-format.md`).
- **A contract-4 run** is exactly version 4: simd attaches the four devices of version 4 under `/dev/sim`, with
  version 4's layouts, replies and errors (spec Requirement 6.A). A 16-byte `write()` is refused `SIZE` as any write
  that is not 12 bytes; the two new DCMDs get `ENOTTY` as any unknown `devctl`; there is no `/dev/sim/scan`.
- **A contract-5 run** keeps every rule of version 4's text and adds the sections below; each names the version-4
  clause it extends. F6 and F8 ("Faults new in v5") exist only in a contract-5 run.
- **The plant form.** A contract-5 run is of the 1D form (its scenario has no 2D key) or the 2D form (any 2D key;
  `docs/scenario-format.md`, "The 2D plant (new in v5)"). The run's **yaw limit** is `SIM_MOTOR_WMAX`, 2000 mrad/s,
  in the 2D form and 0 in the 1D form (spec D1.11, D1.13 (a)). A contract-4 run is of the 1D form.

## Motor command version 2 (T-11; spec D6.4 (a); new in v5)
In a contract-5 run, each `write()` to `/dev/sim/motor` carries one command of either version: version 1, exactly as
"The command" above (12 bytes, `struct sim_motor_cmd`), which is a command with yaw rate 0; or version 2, **16 bytes**
(`struct sim_motor_cmd2`):

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | must be `0x4D53` (`SIM_MOTOR_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | must be `2` (`SIM_MOTOR_VERSION2`) |
| 4 | 4 | `uint32_t` | `seq` | as in version 1 |
| 8 | 4 | `int32_t` | `velocity_mm_s` | as in version 1: -2000 .. 2000 inclusive |
| 12 | 4 | `int32_t` | `yaw_rate_mrad_s` | at most the run's yaw limit in magnitude (`SIM_MOTOR_WMAX` or 0) |

The yaw rate is in milliradians per second, counter-clockwise positive. The plant turns toward it within the
scenario's yaw acceleration (`docs/scenario-format.md`, "Yaw").

**Validation order in a contract-5 run** (it replaces the table of "Validation order and error codes" in a
contract-5 run only; the motor stops at the first failure and `write()` returns -1 with `errno`):

| # | Condition | `errno` | `last_reject_reason` |
|---|---|---|---|
| 1 | the connection is EXPIRED | `ETIMEDOUT` | 6 `EXPIRED` |
| 2 | the write is neither 12 nor 16 bytes | `EMSGSIZE` | 1 `SIZE` |
| 3 | `magic != 0x4D53` | `EPROTO` | 2 `MAGIC` |
| 4 | 12 bytes with `version != 1`, or 16 bytes with `version != 2` | `EPROTO` | 3 `VERSION` |
| 5 | `velocity_mm_s > 2000` or `< -2000` | `EINVAL` | 4 `VELOCITY` |
| 6 | 16 bytes with `yaw_rate_mrad_s` above the run's yaw limit in magnitude | `EINVAL` | 7 `YAW` |
| 7 | `seq <=` the last accepted `seq` on this connection | `EINVAL` | 5 `SEQ` |

- `SIM_MOTOR_REASON_YAW` (7) and `SIM_MOTOR_WMAX` (2000) are in `target/include/sim_motor.h`.
- "A rejected command changes nothing" holds for both versions as written; the REJECT event's `seq` is 0 for
  `EXPIRED` and `SIZE` and the command's otherwise.
- An accepted command of either version does everything "An accepted command" says, and sets the commanded yaw rate
  (**cmd_w**) to its yaw rate (0 for version 1), in the same step.
- The lease is unchanged (10 ticks). Its expiry sets both cmd and cmd_w to 0; a new writer's open and the writer's
  close set cmd_w to 0 with cmd.
- In the 1D form the yaw limit is 0: a version-2 command with a nonzero yaw rate is refused `YAW` (spec D1.13 (a)).
  The refusal shows in the status, the events and the counters below; its record in the plant trace is a later
  card's (T-11b).
- The version-2 status ("Status devctl") of a contract-5 run can show `last_reject_reason` 7.

## Status version 3 (T-11; spec D6.4 (a), D6.8 (d); new in v5)
`DCMD_SIM_MOTOR_STATUS3 = __DIOF(_DCMD_MISC, 0x03, struct sim_motor_status3)`: read-only, allowed on any fd of the
motor, in a contract-5 run only. Reply: **152 bytes**. Bytes 0-103 are the version-2 status's fields at their
offsets ("Status devctl"), with `struct_version` 3; then:

| Offset | Type | Field |
|---|---|---|
| 104 | `int32_t` | `cmd_w_mrad_s` (the commanded yaw rate after the tick's lease check) |
| 108 | `int32_t` | `w` (the plant's yaw rate in binary-angle units per second, as TRACE's `w`) |
| 112 | `uint32_t` | `heading` (the plant's heading, a binary angle: 2^32 units per turn, counter-clockwise) |
| 116 | `uint32_t` | `plant` (0 the 1D form, 1 the 2D form) |
| 120 | `int64_t` | `y_um` (the front centre's y, as TRACE's `y_um`) |
| 128 | `int32_t` | `wmax_mrad_s` (the run's yaw limit: 2000 in the 2D form, 0 in the 1D form) |
| 132 | `uint32_t` | `accel_mm_s2` (the scenario's) |
| 136 | `uint32_t` | `brake_mm_s2` (the scenario's) |
| 140 | `uint32_t` | `age_max_ticks` (the largest age, tick - `measured_tick`, a valid reading can have in this run) |
| 144 | `uint32_t` | `yaw_accel_mrad_s2` (the scenario's; 0 in the 1D form) |
| 148 | `uint32_t` | `reserved` (0) |

- The plant fields (`w`, `heading`, `y_um`) are the state at the end of tick `tick`'s rules: the values that tick's
  TRACE line records. In the 1D form they are 0.
- `age_max_ticks` is the scenario's `lidar_latency_ticks` while the reading's age is fixed (it is the age bound of
  spec D6.3 when a later card makes the age vary).

## Events version 3 (T-11; spec D6.4 (a); new in v5)
`DCMD_SIM_MOTOR_EVENTS3 = __DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)`: read-only, any fd of the motor, in a
contract-5 run only. Reply: **2576 bytes** = 16-byte header (`total`, `count`, `struct_version` 3, at the offsets of
"Events devctl") + 64 events of **40 bytes**: the version-2 event's six fields at their offsets, then
`int32_t yaw_rate_mrad_s` at 32 (the commanded yaw rate after the event, as `velocity_mm_s` is the commanded velocity
after it; an ACCEPT's is the accepted command's yaw rate, 0 for version 1) and `uint32_t reserved` at 36 (0). It is
the same ring as version 2's (the newest 64 events), with the same lost-events rule; the version-2 DCMD keeps
returning the same events without the yaw rate.

## Scan: `/dev/sim/scan` (T-11; spec D6.5 (a), D1.3 (b); new in v5)
A read-only device, attached only in a contract-5 run of the 2D form (Q-L2). Any number of readers. Reads never
change the plant, the motor or the trace. It is not guarded by the security policy, like the lidar.

`read()` returns one `struct sim_scan_reading`, **160 bytes**:

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | `0x5353` (`SIM_SCAN_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | `1` (`SIM_SCAN_VERSION`) |
| 4 | 4 | `uint32_t` | `valid` | 1 = a measurement; 0 = none yet (before tick `lidar_latency_ticks`) |
| 8 | 8 | `uint64_t` | `measured_tick` | the tick the scan was taken at; 0 when `valid` is 0 |
| 16 | 2 | `uint16_t` | `beams` | 33 (`SIM_SCAN_BEAMS`) |
| 18 | 2 | `uint16_t` | `reserved` | 0 |
| 20 | 4 | `int32_t` | `bearing0` | beam 0's bearing from the heading: -536870912 (-16 x 2^25, 45 degrees right) |
| 24 | 4 | `int32_t` | `step` | 33554432 (2^25, a 128th of a turn, counter-clockwise) between beams |
| 28 | 132 | `uint32_t[33]` | `range_mm` | beam i's range, 0 .. 10000; every range 10000 when `valid` is 0 |

- A read during tick k returns the reported scan of tick k (`docs/scenario-format.md`, "The scan"): valid from tick
  L = `lidar_latency_ticks`, measured at tick k - L, the true scan of that tick. Beam 16 is bearing 0: its range,
  `valid` and `measured_tick` equal the `/dev/sim/lidar` reading of the same tick.
- Under F6 the scan is the reported scan of tick `f6_at_tick - 1`, as the lidar's reading is; variant b holds the
  scan's reads as it holds the lidar's (Q-L3).
- Errors, as the lidar's: an open with write access → `EPERM`; `write()` on a read-only fd → `EBADF`; `read()` with
  fewer than 160 bytes → `EMSGSIZE`; a larger read returns 160 bytes; the offset is ignored and there is no end of
  file; an unknown `devctl` → `ENOTTY`. In replay mode it works as in live mode.

## The mount prefix (T-11; spec D6.6 (a); new in v5)
- simd attaches its devices under a prefix P, a launch parameter (`simd --prefix P`), `/dev/sim` when not given: the
  paths are P`/motor`, P`/lidar`, P`/log`, P`/ctl` and, in a contract-5 run of the 2D form, P`/scan`. This document's
  `/dev/sim/...` names are those paths under the default prefix.
- P is 2 to 48 characters: `/`, then one to four parts of a lower-case letter and up to 15 lower-case letters, digits
  or `_`, joined by `/`. A contract-4 run is refused (simd exits 2 before attaching anything) unless P is `/dev/sim`.
- simd records P on its LAUNCH line (`prefix=`), and the runner on its RUN line (`prefix=`).
- The lab's security policy names the default prefix's paths only. Under the enforcing policy simd cannot attach
  under another prefix until the policy names it (a later card, with spec D9.1's `/dev/lab`).
```

The clause list A2 checks (heading, then the clause's first words): the two changed lines; "Contract version 5": its
five bullets; "Motor command version 2": the layout table, the 7-row table, its six bullets; "Status version 3": the
table, two bullets; "Events version 3": the paragraph; "Scan": the table, three bullets; "The mount prefix": four
bullets.

Other documents T-11 changes (each change labelled "new in v5" or a rewrap with words unchanged):
- `docs/scenario-format.md`: "File format" gains one bullet after line 15: "A contract-5 file may be up to 16384 bytes;
  the 120-character line limit and every line rule above are kept (spec D7.4 (a), OR12; new in v5)." Line 312 (the
  F7 paragraph, 268 characters; R331 N1's "line 227" at T-07, moved by later insertions) is rewrapped, words
  unchanged.
- `docs/trace-format.md`: LAUNCH's `prefix` row (line 453: "a launch parameter is a later card's") says the prefix
  is simd's `--prefix`; RUN gains `prefix=<path>` at its end; the runner's exit code 9 and `restarted_pid=overflow`
  (Q-P5); CLIENT's `device` gains `scan`; the 2D ACCEPT bullet "the only kind a controller can send before the motor
  command of T-11" gains a sentence that a version-2 command's yaw rate is the one recorded. The "Memory and serial
  cost" paragraph stays an estimate; the measured values go to this card's readout and report.
- `docs/isolation.md`: the scan is not guarded, like the lidar; the policy's T-11 part (Q-P4).
- Not changed: `docs/controller-guide.md` (no shipped controller uses version 5 yet; R365 item 4).

Tests that pin today's text and change with a stated reason: `tests/host/test_contract_doc.py:196` asserts "This
document is contract version 4." (the changed clause of line 41; D6.1 (a)); it will assert the new sentence and that
`git show 1dd684d` holds the old one. Every other assertion of that file stays. UNVERIFIED: whether any other suite
test pins lines 1 or 41 or the moved defines' text; step 1 lists the anchored literals of `sim_core.h`,
`sim_motor.h` and the contract doc by script before it edits them (T-16 lesson), and the list goes in the step's notes.

## Q-P2 The new structs and their checks
- `struct sim_motor_cmd2` (`sim_motor.h`), 16 bytes: magic 0, version 2, seq 4, velocity_mm_s 8,
  yaw_rate_mrad_s 12.
- `struct sim_motor_status3` (`sim_motor.h`), 152 bytes: the 17 fields of `struct sim_motor_status` at their offsets
  0-100, then cmd_w_mrad_s 104, w 108, heading 112, plant 116, y_um 120, wmax_mrad_s 128, accel_mm_s2 132,
  brake_mm_s2 136, age_max_ticks 140, yaw_accel_mrad_s2 144, reserved 148.
- `struct sim_motor_event3` (`sim_motor.h`), 40 bytes: t_ns 0, tick 8, type 16, seq 20, velocity_mm_s 24, reason 28,
  yaw_rate_mrad_s 32, reserved 36.
- `struct sim_motor_events3` (`sim_motor.h`), 2576 bytes: total 0, count 8, struct_version 12, ev 16 (64 x 40).
- `struct sim_scan_reading` (new `target/include/sim_scan.h`), 160 bytes: magic 0, version 2, valid 4,
  measured_tick 8, beams 16, reserved 18, bearing0 20, step 24, range_mm 28 (33 x 4).

Checks:
- `sim_motor_status3` embeds the version-2 layout by field, not by a nested struct, so `offsetof` checks name each
  field; a `_Static_assert` per field pins offsets 0-100 equal to `sim_motor_status`'s.
- Every header keeps the house form (`sim_motor.h` today): `_Static_assert` on each size and offset, the
  little-endian check, the DCMDs under `#if defined(__QNX__)`. New constants: `SIM_MOTOR_VERSION2 2u`,
  `SIM_MOTOR_STRUCT_VERSION3 3u`, `SIM_MOTOR_WMAX 2000`, `SIM_SCAN_PATH "/dev/sim/scan"`, `SIM_SCAN_MAGIC 0x5353u`,
  `SIM_SCAN_VERSION 1u`, `SIM_SCAN_BEAMS 33u`, `SIM_SCAN_BEARING0 (-536870912)`, `SIM_SCAN_STEP 33554432`. The
  scan's magic is my choice ("SS"), distinct from the motor's `0x4D53`, the lidar's `0x4C53` and the arm's `0x4353`.
- `sim_core.h:82-83`'s `SIM_BEAMS` and `SIM_BEAM_STEP` stay (the core's own); a `_Static_assert` in `sim_core.h`
  ties them to `SIM_SCAN_BEAMS` and `SIM_SCAN_STEP`.
- **A3, host:** a new `tests/host/contract_layout5.c` (printing `offsetof` and `sizeof` of each new struct, as
  `tests/host/contract_layout.c` does for version 4, which stays unchanged) and a new
  `tests/host/test_contract_v5.py` that compiles it with `gcc -std=c11 -Wall -Wextra -Werror` and checks each table
  of the draft against it (offsets, sizes, the 7-row reason table against the enum, the constants against the doc).
- **A3, QNX build:** the `_Static_assert`s compile in every QNX program that includes the headers (simd, the runner,
  `steer_probe`); the owner's `make target` exiting 0 is that check. Red first: the new tests fail on step 1's base
  (no such structs: the layout program does not compile; the doc has no such tables).

## Q-P3 simd: the write path, the scan's read rules, a contract-4 run's attaches
**Write path** (`target/sim/simd.c:280` `motor_write`, today: `sim_rule_cmd_precheck` at `sim_core.h:748`, then
`resmgr_msgget` of 12 bytes and `sim_cmd_apply` at `sim_core.h:1145`, version 1 only):
- A contract-4 run takes today's code unchanged: the same functions, called in the same order (Requirement 6.A). A
  source test pins that branch's calls.
- A contract-5 run takes a new branch, through three new core functions (the old ones are not edited, so
  `tests/host/sim_replay.c` and the identity scripts build and replay as today):
  1. `sim_rule_cmd_precheck5(s, nbytes)`: EXPIRED (as today), then SIZE when nbytes is neither 12 nor 16 (REJECT seq
     0: the payload is not read).
  2. `resmgr_msgget` of nbytes (12 or 16).
  3. 12 bytes: `sim_rule_cmd_apply_yaw(s, &c, 0)` (`sim_core.h:789`, T-16's rule, unchanged): MAGIC, VERSION (must be
     1), VELOCITY, SEQ; yaw 0 is never refused. 16 bytes: `sim_rule_cmd_apply2(s, &c2)`, which hands
     `sim_rule_cmd_apply_yaw` a version-1 view of the command whose `version` is 1 exactly when `c2.version` is 2
     (else 0, which VERSION refuses), with `c2.yaw_rate_mrad_s` as w. So the order is MAGIC, VERSION, VELOCITY, YAW,
     SEQ (R357 item 3) and one copy of the rules decides both versions.
- The yaw limit is `sim_rule_cmd_apply_yaw`'s own: `SIM_MOTOR_WMAX` in the 2D form, 0 in the 1D form (D1.13 (a)).
- **Status v3 and events v3** (`motor_devctl`, `simd.c:323`): two new DCMD cases, answered in a contract-5 run and
  falling to today's `ENOTTY` in a contract-4 run; a buffer smaller than the reply gets `EINVAL` as today. The events
  reply needs each event's commanded yaw rate after it: the core gains a parallel ring `ev_cmd_w[64]`, written by
  `sim_record` at the event's slot (the version-2 events and every printed line stay as they are). The replies are
  2576 and 152 bytes; today's 2064-byte events reply is already above `rattr.msg_max_size = 2048`, so a reply's size
  is not bound by it (UNVERIFIED for 2576 until the block).
- **A4, host:** a new driver `tests/host/t11_motor_host.c` (the core only, as `tests/host/sim_core2d_host.c` does) and
  `tests/host/test_t11_motor.py`: for each of 1D and 2D contract-5 runs, and 12- and 16-byte writes, one case per
  reason in order (EXPIRED, SIZE with 11, 13, 15 and 17 bytes, MAGIC, VERSION both ways, VELOCITY, YAW at 2001 and
  -2001 in 2D and at 1 in 1D, SEQ), each case also breaking every later rule (so the first failure is the one
  reported), plus accepts (yaw 2000, -2000, 0), the REJECT seq rule, cmd_w after accept, lease expiry, open and close,
  the v3 status's fields, the v3 events' yaw; and for a contract-4 run, a 16-byte write → SIZE with seq 0 and the
  status and events bytes equal to today's code's. Red on step 1's commit (the functions do not exist; the driver
  does not build), then green.

**The scan device:**
- Attached (`simd.c` after the ctl attach, `:979` today) only when `sc.contract_version == 5` and `sc.plant_2d`,
  with `resmgr_attach` at P`/scan`, its own connect and io functions, the lidar's open rule (write access → EPERM)
  and a CLIENT line per granted open (`device=scan`).
- Its read is a new core function `sim_scan_read(s, &reading)` beside `sim_lidar_read` (`sim_core.h:1176`): the
  reported scan of the current tick from `rec2d[tick].rep_mm` with the tick record's valid and measured tick (the
  2D sample rule at `sim_core.h:1206` fills both; F6's freeze is already in it).
- `simd.c`'s read handler: fewer than 160 bytes → `EMSGSIZE`; otherwise 160 bytes; offset ignored. F6 variant b:
  the scan's reads are held and released with the lidar's (`release_held_reads` in `on_tick`), per Q-L3.
- **A4, host (the read rules):** `sim_scan_read` before tick L (invalid, 10000s, measured 0), from tick L (valid,
  the true scan of k - L), beam 16 equal to `sim_lidar_read` on every tick of each 2D fixture, under F6 (the held
  scan). The resmgr handler's size and open errors are QNX code: a source test pins them (as T-03c's tests pin the
  lidar's), and they are UNVERIFIED on QNX (Q-L7).

**What a contract-4 run attaches:** today's four paths at `/dev/sim` with today's code (`simd.c:938-979`); the scan's
attach is skipped, the new DCMD cases fall through to `ENOTTY`, the write path is today's. A host test of the
attach decision (`sim_scan_attached(&sc)`: 1 only for contract 5 and the 2D form) and a source test of the
contract-4 branch.

**D7.4, OR12, OR13 in simd's reader** (`sim_scenario.h:245`, `simd.c:868`): simd reads up to 16384 bytes
(`SIM_SCENARIO_V5_MAX_BYTES`); the parser refuses over 16384 ("the file is over 16384 bytes"), then over 4096 unless
a line is exactly `contract_version=5` ("the file is over 4096 bytes", today's text), before today's checks in
today's order; the 120-character limit and the line rules are unchanged (OR12); OR13 is already the parser's
(`sim_scenario.h` case `SIM_K_CONTRACT`, "is not 4 or 5 (bad_contract_version, OR13)"). For a version-4 file over
4096 bytes simd's stderr line changes from `read_file`'s "read error or over 4096 bytes" to the parser's "the file
is over 4096 bytes", exit 2 both (Q-L6). Host tests: 4096, 4097 bytes in v4 and v5 files, 16384 and 16385 in a v5
file, a `contract_version=5` inside a comment not counted.

## Q-P4 The prefix
- **simd:** a new argument `--prefix P` (`simd.c` usage line and argument loop, `:815` on), checked by a new
  portable `sim_prefix_ok()` (grammar as in the draft); the five paths are built from it once, before any attach.
  The core's `struct sim` gains `prefix`, set by simd (default `SIM_DEV_PREFIX`, `sim_core.h:74`), and
  `sim_print_launch` (`sim_core.h:1747`) prints it in place of the constant. A contract-4 scenario with any P other
  than `/dev/sim` is refused (exit 2) before any attach (Q-L5).
- **The runner:** a new optional `--prefix P` (`runner.c` argument loop, `:858-877`), checked with the same rule; its
  device wait and its three opens use P's paths (today `SIM_CTL_PATH`, `SIM_LOG_PATH`, `SIM_MOTOR_PATH`,
  `SIM_LIDAR_PATH` at `runner.c:1004-1036`); it passes `--prefix P` to simd only when given (simd's argv for a run
  without it stays today's); its RUN line ends ` prefix=<P>` on every run (`runner.c:1388`).
- **What the policy names** (`target/secpol/lab-policy.txt:80-85`): `allow_attach default { /dev/sim/motor
  /dev/sim/lidar /dev/sim/log /dev/sim/ctl };` names paths, not types only (the open question of spec D6.6 is
  answered: paths). QNX's language page says `allow_attach` gives the paths a type may attach
  (`~/qnx800/target/qnx/usr/help/eclipse/plugins/com.qnx.doc.security.system/topic/manual/secpol_language.html`,
  "Allow a process to attach one of its channels to a path"). So:
  - **The one right added:** `allow_attach default { /dev/sim/scan };`, in a new part appended after the policy's
    last line (so lines 80-85, 89-91, 105-114 and 482, which documents cite, keep their numbers, as T-07 and T-07b
    appended theirs), with a comment naming R365 item 6. Type `default` is simd's (the type of lines 80-85). No class,
    permission or other type changes: the scan is not guarded, and its readers reach simd over the channel they
    already connect to for the lidar.
  - No right for any other prefix: T-11 runs no QNX row under another prefix; that prefix's rights come with the
    adapter card (spec D9.1's `/dev/lab`).
  - UNVERIFIED: whether QNX's policy compiler accepts a second `allow_attach` statement for `default` (the owner's
    image build compiles it; if refused, I stop and bring the alternative, the path added inside lines 80-85 with
    every citation of a later line updated, to the lead).
- A host test checks the policy's `allow_attach default` statements name exactly the five default-prefix paths
  built by `sim_prefix` (four at lines 80-85, the scan in the T-11 part).

## Q-P5 The runner's reading (R333 A1, A2; R352 B1-B4, D, E1)
The runner never includes simd's rules (`tests/host/test_runner_source.py:4`, its include check at `:46-48`), so its
reader stays its own (`target/include/run_faults.h`), extended to every file-level rule and every F6, F7 and F8 key
rule of `sim_scenario_parse`, in the parser's order and with the parser's reason text, plus the value grammar of
`ticks_total` and `contract_version` that those rules need. Its key list is a copy of `sim_key_names`; a host test
compares the two lists (the test may include both headers). Rules simd has that the runner lacks today:

| # | Rule (simd's reason, `sim_scenario.h`) | Runner today (`run_faults.h`, `runner.c`) | Test file |
|---|---|---|---|
| F1 | empty file: "the file is empty" (`:258`) | "the scenario has no ticks_total" | `empty.scn` |
| F2 | over 4096 bytes in a v4 file, 16384 in a v5 file (D7.4) | reads up to 16 MiB (`runner.c:128, 273`) | B2 |
| F3 | "the last line does not end with \n" | not checked | B3 |
| F4 | "line N: carriage return (\r)" | not checked | `cr.scn` |
| F5 | "line N: byte 0x.. is not printable ASCII" | stops at a NUL (`strchr` on a C string) | B1 (NUL), 0x7f, 0x80 |
| F6 | "line N: longer than 120 characters" (OR12) | not checked | 121 characters |
| F7 | "line N: a space (none allowed outside comments)" | not checked | `f7_ticks= 5` |
| F8 | "line N: not key=value" | not checked | `garbage` |
| F9 | "line N: unknown key '...'" | not checked | A1: unknown key after F7's |
| F10 | "line N: duplicate key '...' (first on line M)" | own text for 6 keys, others not checked | `name` twice |
| F11 | "missing key '...' (every key but ...)" | only ticks_total | no `brake_mm_s2` |
| F12 | `contract_version` not 4 or 5 (OR13) | any number read | `contract_version=6` |
| F13 | an F6/F7/F8 key in a v4 file (OR8) | F8 only, own text; F6, F7 not | F6 key, F7 key in v4 |
| K1-K5 | F6's five rules (below) | none read | one per rule |
| K6-K12 | F7's seven rules (below) | grammar only; own all-or-none text | one per rule |
| K13-K14 | F8: `f8_at_tick` >= 1, before `ticks_total` | grammar only | B4: 0 and = ticks_total |
| T1 | `ticks_total` malformed (its grammar, for the spans) | `strtol` | `ticks_total=x` |

- F2's files: B2 (4097 bytes, version 4) and a version-5 file of 16385 bytes; a version-5 file of 16384 bytes and a
  version-4 file of 4096 bytes are accepted by both readers.
- K1-K5 (F6; `sim_scenario.h`'s `SIM_K_F6_*` cases and the checks at `:560` and `:569`): `f6_at_tick` a tick of 1 or
  more; `f6_variant` `a` or `b`; `f6_ticks` 1 or more or `none`; the span fits in `ticks_total` (OR4); the three keys
  all or none (OR6). The reasons end `(f6_out_of_range, OR4)` and `(incomplete_fault_keys, OR6)`.
- K6-K12 (F7; the `SIM_K_F7_*` cases and `:560`, `:574`): `f7_at_tick` 1 or more; `f7_ticks` 1 or more or `none`;
  `f7_priority` 1 .. 63; not 30, 35 or 40 (`f7_priority_excluded`; R333 A1's `f7_priority=35`); `f7_threads` 1 or
  2; the span fits (OR5); the four keys all or none (OR6).
- K13-K14 (F8; the `SIM_K_F8_AT` case and `:579`): `f8_at_tick` 1 or more; before `ticks_total`
  (`f8_out_of_range`; B4: 0, and equal to `ticks_total`).

- **Same reason:** the runner prints `runner: scenario refused: <reason>` and exits 2, where `<reason>` is the text
  `sim_scenario_parse` gives for the same file. The host test (`tests/host/test_t11_reader.py`, a new driver
  `tests/host/run_reader_host.c`, and `tests/host/sim_host.c` for simd's side) runs both readers on every file of
  the table, each file breaking exactly one rule, and asserts equal text. A file whose only fault is in a key the
  runner does not read (a 2D key, an obstacle) is accepted by the runner and refused by simd before any device is
  attached (the row ends rc 4, as today); the test lists that set too.
- R352's B1-B4 and R333 A1's four files (an unknown key after the F7 set, `f7_priority=35`, 4097 bytes, a NUL
  line) are built by the test from their descriptions in `docs/evidence/T-07b/triage-T-07b-r1r2.md:13` and
  `docs/evidence/T-07/triage-T-07-r2.md:11` (no attack file is committed). Red: on step 2's commit the runner's
  reader accepts each of them.
- **The snapshot (R333 A2, "one read, two readers"):** the runner reads the scenario once (its own read of at most
  16385 bytes; the binaries keep `hash_file`'s 16 MiB), parses those bytes, and writes them to
  `<out>/snap.<label>/<basename>`: the folder made with `mkdir(0700)` (refused if it exists), the file opened
  `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC`, mode 0400,
  written, `fsync`ed, closed, then read back and compared byte for byte with what was parsed (any difference exits
  1). simd is started with `--scenario <out>/snap.<label>/<basename>`, so its SCENARIO line's `file=` keeps the
  basename and its `sha256=` must equal RUN's `scenario_sha256` (the readout checks every row; the checker's check is
  T-12's). `<out>` is `/data/crashlab/out`, made uid 0, mode 755 (`Makefile:521`), and the folder is root's 0700;
  the controller runs as uid 1000 (`ctl_user`). The code is a new portable header
  `target/include/run_snapshot.h` (POSIX calls only), host-tested by `tests/host/test_t11_snapshot.py` (modes, an
  existing folder or a link refused, bytes equal); a source test pins that simd's argv uses the snapshot path (red
  on today's `runner.c:984`, which passes `scen`).
- **R352 D, the spawn read-back** (`target/include/lab_spawn.h:104`, `:139-140`):
  - Flags compared exactly: `xf` without `POSIX_SPAWN_SETTYPEID` must equal the flags set (any other bit refuses,
    `xflags`); `POSIX_SPAWN_SETTYPEID` must be present when a type was asked for and the image enforces a policy, and
    absent when no type was asked for. When a type was asked for and the image does not enforce one, the bit may be
    either: `secpol_posix_spawnattr_settypeid` "does nothing" without a policy in force (secpol.h), and whether a
    policy is in force in the open-mode (learning) image is UNVERIFIED.
  - The type id must equal the id of the type asked for, looked up before the spawn with
    `secpol_resolve_name(NULL, name, 0)` (secpol.h: with flags 0 both it and `settypeid` select the type "based on
    the process' current type and the name passed in") and not `SECPOL_INVALID_TYPE`, when the image enforces a
    policy; `lab_spawn_want` gains the type's name. Its callers (the runner's three spawns, `ham_setup`) pass it.
  - Host test: `lab_spawn.h` is QNX code; a test-only stub of `spawn.h` and `secpol/secpol.h`
    (`tests/host/stub_qnx/`, first on the include path) lets `tests/host/test_t11_spawn.py` drive
    `lab_spawn_readback` with planted attribute values: an extra flag, a missing `SETTYPEID`, a different nonzero
    type id, `SECPOL_INVALID_TYPE`. Red on today's header (extra flag and other id accepted), then green. The stub
    covers only the getters the header calls; the QNX build and the blocks' spawns are the target's check.
- **R352 E1, the launcher records** (`runner.c:624-647`, callers `:1156`, `:1289-1305`): first a commit that moves
  `launch_list` and the restarted-set loop, unchanged, into a portable header `target/include/run_launch.h`
  (`dirent.h` only); then a host test with 65 earlier records plus one new one, red on the moved code (the new record
  is dropped: no restarted pid), then the fix: when either listing counts more than `LAUNCH_MAX` (64), the HAM line
  prints `restarted_pid=overflow restarted_killed=<0|1>`, EXIT prints `restarted_pid=overflow restarted_gone=<0|1>`,
  the records it kept are still killed, and the runner exits **9** (new: "the launcher's records overflowed the kept
  list; the cleanup is incomplete"), documented in `docs/trace-format.md`'s exit-code list. Q-L8 asks whether 9 or
  an existing code.

## Q-P6 `steer_probe` and the 2D fixtures
- **What it is** (R365 item 4): a fresh lab test program, `target/tests/steer_probe.c` (built by `make target` with
  the `tests` group; not in `target/controllers/`, never a matrix controller), written from the contract only.
- **What it does** (fixed, no arguments, deterministic for a given run): opens `/dev/sim/motor` for writing and
  `/dev/sim/scan` for reading; every 5 ticks (the tick read with the status-3 DCMD on its motor fd, polled with a
  1 ms sleep between polls) it reads the scan and sends one version-2 command with the next seq:
  - speed 1000 mm/s while beams 14-18 all read more than 1500 mm and the scan is valid, else 0;
  - yaw rate +1000 mrad/s from its first tick >= 100 to tick 199, -1000 from 300 to 399, else 0 (a scripted S-turn,
    so every 2D run shows a heading change whatever the scene; 1 rad each way at the plant's own yaw acceleration);
  - it ends when a write fails with anything but `EINVAL` or the run ends (the device's `EIO`/close), exiting 0.
  Its own output (seq, errors) goes to `controller.<label>.txt`, never printed (R50 Q16); the evidence is simd's
  record (TRACE `heading`, `w`, `cmd_w_mrad_s`, ACCEPT's yaw rate).
- **The fixtures in the image** (R362 item 8): `target/tests/fixtures2d/*` staged as `fixtures2d/` in the T-11 image
  (Q-P7). Rows: `d-aisle`, `d-contact`, `d-turn`, each with `reference` (version-1 commands: every ACCEPT's yaw 0, the
  plant goes straight) and with `steer_probe`. `d-max` is not run as a row: it declares F4, F6, F7 and F8 at tick
  59999, so a row needs the hog, HAM and F4's client (Q-L4).
- **D8.2's longest run:** a new fixture `target/tests/fixtures2d/d-long.scn` (an added file; no committed fixture is
  edited): d-aisle's scene with `ticks_total=60000` and no fault key, run with `reference`. Q-L4 offers d-max
  instead.

## Q-P7 The blocks, the measurement and the readout
**Builds (no QEMU):** after steps 1-4 are committed, the owner's `make target` at that commit (A6's first clause; the
headers' `_Static_assert`s), then `make image PROFILE=lab` (the policy compiles with its T-11 part). Each is one
command, recorded by a committed script as T-17's compile record was.

**Block `block-t11-6a.sh` (Requirement 6.A; R365 item 5):** five `make matrix` runs at the commit, the same make
target that made the committed runs, `CTRL` and `NAME` as their manifests record (section 0's five): `reference`,
`logblock`, `contract-only-1`, `ai-patch-1`, `ai-patch-2`. Each is one QEMU boot of the matrix image (two virtual
CPUs, 1 GiB, TCG, the enforcing lab policy), `lab_test`'s rows M1-M5 on the committed fixtures, M5 kernel-traced as
`locks/ktrace-matrix` says, QEMU `--timeout 1200` (make matrix's own); runs in `docs/evidence/T-11/runs/`. Block
timeout 7800 s (5 x 1200 s plus the builds; UNVERIFIED: a matrix boot's time at this commit; T-04b's took minutes,
`docs/evidence/T-04b/runs/*/result.txt`). No verdict: `make matrix-judge` is not run (checker-v7 refuses the T-07
form; T-12).

**Block `block-t11-2d.sh` (the first 2D runs; R365 item 5):** `docs/evidence/T-11/build-t11.sh` makes a scratch image
from a clone at the commit, as `docs/evidence/T-07b/build-t07b.sh` did: `make target`, `make image PROFILE=lab`,
then the stage's `autorun.sh` replaced by `docs/evidence/T-11/t11_autorun.sh` and `fixtures2d/` (with `d-long.scn`)
added, the image remade, its manifest checked against the clone (the product's `target/image/autorun.sh` and
Makefile are not changed). One boot, two virtual CPUs, 1 GiB, TCG, the enforcing lab policy, no kernel trace, QEMU
timeout 3600 s. Rows, each `runner --simd ... --controller ... --scenario fixtures2d/<f> --label <L> --out out`:
`a-ref`, `a-stp`, `c-ref`, `c-stp`, `t-ref`, `t-stp` (d-aisle, d-contact, d-turn x reference, steer_probe), then
`long` (d-long x reference), each section dumped as autorun dumps the lab's today.
- **The measurement (D8.2, R253)** on `long`, in emulation:
  - record memory: while the run goes, the autorun samples `pidin -p <simd's pid> mem` every 5 s (the pid from the
    runner's background start and `pidin`'s process list) and keeps every raw output; the readout reports the
    largest data figure, read by a parser written from the real output after the run (T-04d lesson; R307), beside
    T-17's arithmetic (296 bytes a tick more; `docs/trace-format.md`, "Memory and serial cost"). UNVERIFIED: which
    `pidin` view gives a process's heap; the raw output decides, and if no view does, the figure is reported as
    not measured (R363: no placeholder value).
  - serial dump time: a new 15-line lab program `target/tests/mono_ns.c` prints `CLOCK_MONOTONIC` in ns; the autorun
    prints it before and after `cat`ing the long run's trace to the console; the difference is the guest's dump time,
    with the trace's size in bytes. The host's start and end times of the boot are recorded too.
  - Assumptions to be listed with every figure: QEMU version and options as recorded, TCG, two virtual CPUs, 1 GiB,
    no `-icount`, the serial port to a file, the guest's `CLOCK_MONOTONIC`, one run on one boot.
- **The readout** (`docs/evidence/T-11/readout.py`, in the sandbox, from the runs' serial logs only):
  - per 2D row: simd and runner rc; RUN's `prefix` and `scenario_sha256` against simd's SCENARIO `sha256` (the
    snapshot); LAUNCH (`prefix=/dev/sim contract=5 plant=2d`); ticks recorded; the contact tick and each CONTACT line;
    the goal's first tick or none; the heading change (largest minus smallest unwrapped `heading`, in binary-angle
    units and degrees) and the largest `|w|`; ACCEPT lines with a nonzero yaw rate; for `long`, the memory figure and
    the dump time with their assumptions.
  - per 6.A row (each M row of the five matrices): the recorded plant lines (SCENARIO, TRACE without `wall_ns`,
    CONTACT, ACCEPT, WRITER, LOG, FAULT, SUMMARY without its timing fields) beside the same lines of the committed
    T-04b run(s) of that controller (both runs where two exist), as equal or the first difference. Information, no
    verdict (T-12). Also the rebuilt controller's code section against the committed run's binary dump, as
    information (T-01 M4 lesson; UNVERIFIED: that the committed serial logs hold the controllers' dumps).
- **Not run in T-11:** a non-default prefix on QNX; the scan's error rules on QNX (Q-L7); d-max as a row (Q-L4).

## Steps after the ruling (each red then green from a clean build; suite before each commit; commit by path)
1. Contract text, headers, layout tests, `contract_check.py` (A2, A3 host). Includes the constants' move.
2. Core and simd: the v5 write path, status 3, events 3, the scan, the prefix, D7.4 (A4).
3. Runner: 3a the verbatim move of `launch_list` (no behaviour change); 3b the reader table, snapshot, R352 D, E1
   (A5).
4. `steer_probe`, `mono_ns`, `d-long.scn`, the policy part, the doc changes, the build and block scripts (tried in
   the sandbox where they can be; their QEMU steps UNVERIFIED).
5. Stop: the owner's `make target` and `make image PROFILE=lab`; hand-off. Then the lead lists the blocks in
   `_lead/APPROVED.txt`, the owner runs them, the readout, the close: A7 (T-15's and T-16's identities), A8
   (`paths_check.py` from this plan, the baseline gate at `fbc7860`), report.md.

## Questions for the lead (Q-L)
- **Q-L1 (A2's 120 characters).** Version 4's lines 1-365 hold 13 lines over 120 characters (175, 207, 212, 294,
  296, 301, 330, 342, 355, 357, 359, 361, 363; listed by `git show 1dd684d:docs/device-contract.md | awk` on
  `length > 120`) and T-07's F6 table two (383: 137, 386: 121); a Markdown table row cannot wrap.
  Proposed: A2's limit covers every line T-07, T-07b and T-11 wrote except Markdown table rows, which the script
  lists by line; version 4's lines stay byte for byte as D6.1 (a) carries them. Alternative: rewrap v4's prose
  lines too (words unchanged), table rows still excepted.
- **Q-L2 (the scan in the 1D form).** D6.5 says "attached only in a contract-5 run". Proposed: attached in a
  contract-5 run of the 2D form only; a contract-5 1D run attaches the four version-4 devices (its full scan is not
  computed today: `simd.c:896` allocates the 2D records only for a 2D file). Alternative: every contract-5 run, the
  1D form computing the full scan of the 1D special case (`docs/scenario-format.md:467-476`), which adds the 2D
  records to 1D contract-5 runs.
- **Q-L3 (F6 variant b and the scan).** Proposed: the scan's reads are held as the lidar's are (the sensor goes
  silent for every reader). Alternative: the scan answers at once with the held scan.
- **Q-L4 (the longest 2D run).** Proposed: the new `d-long.scn` (60000 ticks, no fault). Alternative: `d-max` as a
  row with F4, F7 and F8 at tick 59999 (the hog, HAM and the unapproved client in the row).
- **Q-L5 (the prefix in a contract-4 run).** Proposed: refused unless `/dev/sim` (Requirement 6.A: "v4's paths").
  Alternative: allowed in any run.
- **Q-L6 (simd's message for a version-4 file over 4096 bytes).** Proposed: the parser's "the file is over 4096
  bytes" (exit 2 as today), so both readers give one reason. Alternative: keep `read_file`'s line for that case.
- **Q-L7 (the scan's and the v2 path's device errors on QNX).** Proposed: host tests of the core and source tests of
  the handlers in T-11; the QNX check of `EMSGSIZE`, `EPERM` and `ENOTTY` on the scan, and of the motor's v2 path at
  the resmgr layer, is UNVERIFIED until `sim_test` gains version-5 rows (a later card, or T-11 if the lead adds a
  `sim` profile boot and a v5 fixture to `target/tests/fixtures/`).
- **Q-L8 (exit code for the launcher overflow).** Proposed: a new code 9. Alternative: 1 ("a system call failed").
- **Q-L9 (status 3's fields).** The draft follows D6.4's list (`cmd_w`, `w`, `heading`, `y`; no `x`, as the version-2
  status has no position) and D6.8's three limits, and adds `yaw_accel_mrad_s2`, the 2D file's turning limit. Strike
  it, and offset 144 becomes `reserved`.
- **Q-L10 (the scan's magic).** `0x5353` is my choice; any value distinct from the other three.

## UNVERIFIED in this plan
- The policy compiler's acceptance of a second `allow_attach default` statement (Q-P4).
- A 2576-byte devctl reply (Q-P3), the 2D rows' run times and the long run's dump time, `pidin`'s output form (Q-P7).
- That no suite test besides `test_contract_doc.py:196` pins the changed lines or the moved defines (step 1 lists
  them by script first).
- The committed T-04b serial logs' controller dumps (the readout's code-section line).
- Anything about real robots or real hardware timing: every figure is in emulation, under the listed assumptions.

## Files this card will not touch (R365 "Don't")
CHECKER_PATHS (`checker/`, `docs/checker-rules.md`, `host/evidence.py`, `host/a6_check.py`), `host/freeze_check.py`,
`tests/baseline/`, `checker/thresholds.json`, `target/include/lab_judge.h`, `target/include/sim_trace_read.h`,
`tests/host/sim_replay.c`, committed fixtures and runs (`d-long.scn` is added, none edited), other cards' evidence,
`docs/spec-v1.md`, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `CLAUDE.md`, `.claude/`. The 2D plant's rules (T-15) and the
core's 2D rules (T-16, T-17) are called, never edited: the new core functions are beside them.

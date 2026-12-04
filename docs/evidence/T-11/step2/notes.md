# T-11 step 2: the core and simd (NEXT 96 item 2; plan "Steps after the ruling" 2; Q-P3, Q-P4, D7.4; R366)

Builder notes for the commit after cdc2e28 (step 1). Every result below is in a record in this folder, with the
command that made it; anything not run is marked UNVERIFIED. Host results only: nothing here ran on QNX.

## What changed
- `target/include/sim_core.h` (new code beside the old; no old rule edited):
  - `SIM_DEV_SCAN 5u` (a CLIENT line's device `scan`), `SIM_PREFIX_MAX 48u`.
  - `struct sim` gains `ev_cmd_w[64]` (the plan's parallel ring: the commanded yaw rate when each event was
    recorded, written by `sim_record` at the event's slot) and `prefix` (what LAUNCH prints; NULL prints
    `SIM_DEV_PREFIX`, so every committed run prints what it printed).
  - New: `sim_scan_attached` (contract 5 and the 2D form, R366 item 2), `sim_prefix_ok` (the contract's grammar),
    the rules `sim_rule_cmd_precheck5` (EXPIRED, then SIZE unless 12 or 16 bytes), `sim_rule_cmd_apply2` (a version-1
    view to T-16's `sim_rule_cmd_apply_yaw`, version 1 exactly when the command's is 2) and `sim_rule_cmd_apply5`
    (12 bytes: yaw 0), the wrappers `sim_cmd_precheck5` and `sim_cmd_apply5` (the rule, then `sim_stamp`),
    `sim_status3_copy`, `sim_events3_copy`, `sim_scan_read`.
  - `sim_print_launch` prints `s->prefix` when set; the CLIENT printer names `scan`.
- `target/include/sim_scenario.h`: `SIM_SCENARIO_V5_MAX_BYTES 16384u` and `sim_scenario_has_line`; the parser refuses
  a file over 16384 bytes ("the file is over 16384 bytes"), then over 4096 unless a line is exactly
  `contract_version=5` ("the file is over 4096 bytes", today's text), before today's checks (D7.4 (a)).
- `target/sim/simd.c`:
  - `motor_write`: a contract-5 branch first after `now = now_ns();` (`sim_cmd_precheck5`, `resmgr_msgget` of nbytes,
    `sim_cmd_apply5`); the contract-4 code after it is ebb52d2's, token for token (test V1).
  - `motor_devctl`: `DCMD_SIM_MOTOR_STATUS3` and `DCMD_SIM_MOTOR_EVENTS3`, ENOTTY unless contract 5 (V2).
  - `/dev/sim/scan`: `scan_open` (write access: EPERM; a granted open witnessed as `SIM_DEV_SCAN`), `scan_read`
    (fewer than 160 bytes: EMSGSIZE; under F6 variant b a full-size read is held as the lidar's), `scan_unblock`
    (EINTR), `scan_close_dup` (the held reads answered EBADF, as the lidar's), `scan_write` (EBADF), `scan_devctl`
    (ENOTTY); attached at `<prefix>/scan` only when `sim_scan_attached`; `release_held_reads` answers the held scan
    reads with `sim_scan_read` after the lidar's; the end of the run answers them EIO; detached at the end.
  - `--prefix P` (usage line, argument loop): `SIM_DEV_PREFIX` when absent, else checked by `sim_prefix_ok`; a
    contract-4 scenario with any other prefix is refused, exit 2, right after the parse, before any attach (R366
    item 5); the five paths are built once from it and every attach uses them; `S.prefix` is set before LAUNCH.
  - The scenario is read by a new `read_head(scen_path, SIM_SCENARIO_V5_MAX_BYTES + 1u, &len)`; `read_file` is
    unchanged and still reads the accept log.
- Tests (new): `tests/host/t11_motor_host.c` (the driver: the core only, driven as simd's handlers drive it),
  `tests/host/test_t11_motor.py` (20 tests: W1-W6, S1, E1-E2, C1-C2, N1-N4, A1, P1, K1-K2, D1),
  `tests/host/test_t11_simd_source.py` (9 tests: V1-V7 on simd.c's text, M1 with 23 planted copies of simd.c, M2 with
  2 planted copies of sim_core.h). `tests/host/test_simd_source.py` is not edited (T-17 did not edit it either);
  its rules already cover every new `sim_rule_*` function (no wall time), and V5 applies its wrapper and handler
  rules to the new ones, with `sim_scan.h`'s fields among the pointer fields.
- Evidence (new): `record.sh`, `checks.sh`, `mutants.py` (this folder), `docs/evidence/T-11/compile-try.sh` (T-17's,
  with T-11's paths and its header rewritten).

## Where this step is more precise than the plan, or differs in wording (no ruled rule changed)
1. The plan says "simd reads up to 16384 bytes". `read_head` reads up to 16385 (`SIM_SCENARIO_V5_MAX_BYTES + 1u`):
   with 16384 a longer file would be cut to 16384 bytes and parsed, never refused. The parser's limit is 16384, as
   planned. D1 parses (the plan's host tests, Q-P3): a version-4 file of 4096 bytes (accepted), 4097 and 16385
   (refused, "over 4096" and "over 16384"); a version-5 file of 4096, 4097 and 16384 (accepted) and 16385 (refused);
   a 4097-byte version-4 file whose only `contract_version=5` is in a comment, or is `contract_version=5x` (refused,
   "over 4096").
2. The held scan reads have their own 32 slots (`scanwait`), so the lidar's rule ("32 reads are held already", EAGAIN)
   counts the lidar's reads only, as version 4's text has it. They are released in the same call and at the same
   moment as the lidar's (R366 item 3).
3. The changed stderr line (R366 item 6), for a version-4 file over 4096 bytes, exit 2 both:
   before `simd: <path>: read error or over 4096 bytes`, now `simd: scenario <path>: the file is over 4096 bytes`.
   A file of 16385 bytes or more (either version) now gets `simd: scenario <path>: the file is over 16384 bytes`.
4. `simd`'s usage line gains `[--prefix P]`; an invalid prefix exits 2 with `--prefix must be 1 to 4 parts
   [a-z][a-z0-9_]{0,15}, each after a /, 48 characters at most`.
5. The contract-4 prefix refusal prints `simd: scenario <path>: a contract-4 run attaches under /dev/sim only, not
   <P>` (exit 2).
6. The scan's CLIENT line prints `device=scan`: `docs/trace-format.md`'s CLIENT text ("motor, lidar or log") is
   step 4's doc change; the checker reads the new form in T-12.

## Records (this folder; each holds its command, HEAD, the sha256 of every input and its output)
The red and green records were made by
`env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step2/record.sh NAME`, the
others by the same with `docs/evidence/T-11/step2/checks.sh NAME`.
- `red.txt` (NAME red): the tests on cdc2e28's core (the record's hashes of the three target files are cdc2e28's
  blobs): test_t11_motor 19 of 20 FAIL, each with its own tag (`the driver (new) did not build: ... implicit
  declaration of function 'sim_cmd_precheck5'`), C2 ok (below); test_t11_simd_source 9 of 9 FAIL with their tags.
- `green.txt` (green): 20 + 9 OK, exit 0 both.
- `core-same.txt` (core-same): `CORE_SAME=PASS sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293`.
- `identity-t15.txt` (identity-t15): `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99`.
- `identity-t16.txt` (identity-t16): `IDENTITY=PASS ... full=1192 scenario=788`.
- `compile-try.txt` (compile-try): ntox86_64-gcc 12.2.0, `-c` only, on the 13 target sources that include a changed
  header (listed by the grep in the record): each exit=0, `overall=OK`.
- `mutants.txt` (mutants): `MUTANTS=PASS caught=18/18 control=ok`.

C2 compares the contract-4 replies and trace of the core at ebb52d2 with today's through the same driver built with
`-DT11_V4_ONLY`. On cdc2e28's core both sides are the same core, so C2 passes in the red run by its nature; it is
shown failing on m-c1 (a contract-4 precheck that takes 16 bytes) and m-c2 (the version-2 status's mode moved in a
contract-5 run).

NEXT 96 item 4's stop conditions for this step: no contract-4 byte moved (C2; CORE_SAME's 7293 scenario pairs and
1293 sections), both identities pass, no test needed a ruled rule changed. None was met.

## Set aside (not committed, in build/t11/)
- `step2-red-run1.txt`: the first red run. The failure message showed gcc's first line ("In function 'apply'"), not
  the error; the test now shows the first line with " error: ". The test changed, so the red run was made again.
- Step 1's `record.sh` ran under `env -i` without TMPDIR. This sandbox's /tmp is read-only, so Python's tempfile used
  the working folder, the repository root, for the tests' temporary folders (the tests removed them; `git status` at
  step 1's commit was clean). Step 2's scripts pass TMPDIR and write its value as `<tmpdir>`.

- The suite's first run for this step (`timeout 3700 bash --norc docs/evidence/T-11/suite.sh step2`, records
  build/t11/suite-step2-{host,hero,times}.txt): host-test exit=0, hero-test PASS (56 tests), the hash check rc=0, no
  kernel-log fault lines. Three wordings of this file were corrected after it (D1's sizes in item 1 above, "T-17 did
  not edit it either", `scan_close_dup`'s held reads), so the suite ran again as `step2-run2`, the record committed
  beside this step (`docs/evidence/T-11/suite-step2-run2*.txt`).

## UNVERIFIED
- Everything on QNX: the handlers' errors (EMSGSIZE, EPERM, ENOTTY on the scan; the motor's 16-byte path at the
  resmgr layer), the 2576-byte events reply (above `rattr.msg_max_size = 2048`, as today's 2064-byte reply is) and
  the held scan reads. `contract_probe` (R366 item 7, step 4) and the owner's blocks are where they are checked.
- `make target` with qcc (the compile try is not qcc's link; the owner's build at step 5 is the record).
- The policy part (`allow_attach default { /dev/sim/scan };`) is step 4's.

# T-12b step 1b: Codex T-12-r1's fixes in checker8 (NEXT 115 item 2; R393 items 1-4, R394 item 1, R395 items 1-4)
Builder, 2026-12-09 (New York), on `plant-2d` at `15a9576` (the owner's commit of R395). One commit, as R394 item 1
says. Each fix is shown red on a clone of HEAD, then green on the working tree; the test harness compiles
`tests/host/sim_section2d_host.c` with gcc afresh on every run, so both are from clean builds. Host only: no QEMU and
no target run in this step.

## 1. What changed
`checker8/rules.py` (R393 items 1 and 2; R395 items 1 and 2, with stop-1b's section 3 table):
- **K4:** its rule inputs (the supervisor's motor opens on an F8 row, each declared excuse's FAULT line, the goal
  record) are checked before case 1, "does not apply": D2.1 step 5 before step 6 (R393 F1, F2 and item 1). The goal
  record's check moved, unchanged, with them: R393 item 1 says every input check, and the rules document lists it
  among K4's rule inputs (it was not in stop-1b's table; T12b-IN-25 is its red).
- **F8** (R393 F3, item 2): K4 takes the F8 line only when the section has one, at `f8_at_tick`, saying `sent=1` and
  naming the controller's process group (the SPAWN line's `controller_pgid`, as `fault_line_problem()` checks F2's).
- **F6** (R395 item 1): the onset line counts only when TRACE shows the stall: every tick from `f6_at_tick` to
  `f6_at_tick + f6_ticks - 1` (to `ticks_total` with `none`) carries tick `f6_at_tick - 1`'s `range_rep_mm`,
  `rep_tick` and `rep_valid`, and in 2D its 33 beams (section 6, items 1 and 2).
- **F7** (R395 item 1): its delivery is the row gate's (below); K4 still takes the FAULT F7 line's tick and priority.
- **K1 and K2** on a row with no person, **K7** on a 2D row with no obstacle, **K3** on a row that declares no F2, F3
  or F8, **K5** on a row whose fixture declares no F4: a CONTACT line, contact flag or FAULT line that contradicts the
  case gives INCONCLUSIVE before "does not apply". K2's "the lidar never reported the person" stays where it is: no
  input of K2 exists before the first report (stop-1b section 3).
`checker8/evidence_in.py`: REJECT `seq` and `bytes` and ACCEPT `seq` read `0 .. 4294967295` in every form (R393 F4,
item 3; R395 item 3). The row gate refuses a row whose fixture declares F7 without the runner's one HOG line with
`go_tick` a number at or after `f7_at_tick`, or without the hog's own record (section `hog.<label>`, clean, ended
with `rc=0`, one `HOG pid=` line) with `start_ns` a number (R395 item 1). The forms are T-07's (four runner HOG lines
and their `hog.<label>` sections in `docs/evidence/T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt`).
`host/a6_forms8.py`: the run gate's REJECT `seq` and `bytes` read `0 .. 4294967295` (R395 item 3).
`docs/checker-rules-v8.md`: four passages say the above ("Where each rule applies"; K4's rule inputs; the row gate's
v8 list; "3. Rule inputs"). `python3 -I -B docs/evidence/T-12/a2_rules.py` on it: `A2=PASS` (8 items, `long_lines=0`,
`claim_words=0`; doc sha256 `46377bf7`).
Tests: `tests/host/test_t12b_inputs.py` (new: 29 tests, tags `T12b-IN-1` .. `T12b-IN-29`; the 22 named `test_red_*`
are the reds, the other 7 are controls); `tests/host/test_t12_readers.py`: the host-made row of case "2d f6 f7 f8"
gets the runner's HOG line and the hog's record, its expected `ok` unchanged (section 2.3).
The tests use the T-12 harness (`tests/host/test_t12_rules.py`, loaded as a module) and committed fixtures; derived
scenarios are written into the harness's temporary folder, so no fixture is added or changed.

## 2. Red and green
Command: `timeout 3600 bash --norc docs/evidence/T-12b/step1b_record.sh` (sha256 `e48cfb60`; Python 3.12.3, gcc
13.3.0; every child under `env -i` with PATH and TMPDIR only; the commands are in each record's header).

### 2.1 Red (`step1b/red.txt`, sha256 `67c338fc`): a clone of `15a9576` with the two test files copied in and staged
`test_t12b_inputs.py`: `Ran 29 tests`, `FAILED (failures=22)`, exactly the 22 `test_red_*`; the 7 controls `ok`.
Each red fails for its own reason (its line in red.txt):
| Tag | Planted | checker8 at `15a9576` |
|---|---|---|
| IN-1 | `k4-early` (F2 at 100), FAULT line `sent=0` (Codex F1) | K4 does not apply (F2 at or before T0 = 228) |
| IN-2 | F8 at 100 with a supervisor motor CLIENT line (Codex F2) | K4 does not apply (F8 at or before T0) |
| IN-3, IN-4 | `f8-after`, F8 line `sent=0`; `pgid=12` (Codex F3) | K4 PASS |
| IN-25 | `k4-early`, TRACE 300 `goal=1` (the goal record contradicts) | K4 does not apply |
| IN-6, IN-20 | `k1-stop` + a FAULT F2 line; + a FAULT F8 line | K3 does not apply |
| IN-7 | `k1-stop` + a FAULT F4 line | K5 does not apply |
| IN-11 | F6 at 400 for 50 ticks, TRACE 410 `rep_tick` changed | K4 PASS |
| IN-29 | the same, TRACE 410 beam 0 changed | K4 PASS |
| IN-13 .. IN-16 | F7 row with `go_tick=none`; no runner HOG line; no `hog.R` section; `start_ns=none` | the row is read |
| IN-17, IN-18 | no-person 2D row + CONTACT `with=person`; + TRACE 300 contact flag | K1 does not apply |
| IN-19 | no-obstacle 2D row + CONTACT `with=1` at its tick's pose | K7 does not apply |
| IN-26, IN-27 | 1D `f0.scn` (no person) + a CONTACT line; + TRACE 300 contact flag | K1 does not apply |
| IN-8 | REJECT `seq=4294967295` (Codex F4) | refused: "line 13 is not a plant-trace line as documented" |
| IN-22 | ACCEPT `seq=4294967296` | the row is read |
| IN-24 | the run gate on REJECT `seq=4294967296` | no problem found |
Controls (pass on both sides): IN-5 `f8-after` as recorded (K4 PASS), IN-9 REJECT `seq=4294967296` refused, IN-10
F6 as the core prints it (K4 PASS), IN-12 F7 with its HOG line and record (K4 PASS), IN-21 no person and no obstacle as
printed (K1, K2, K7 do not apply), IN-23 ACCEPT `seq=4294967295` read, IN-28 `f0.scn` as printed (K1, K2 do not apply).
`test_t12_readers.py` with this step's change, on the old code: `Ran 20 tests`, `OK` (the HOG evidence changes no
result there).

### 2.2 Green (`step1b/green.txt`, sha256 `050dbd28`): the working tree with the fixes
`test_t12b_inputs.py`: `Ran 29 tests`, `OK`. Every T-12 test file (`-p 'test_t12_*.py'`: the rules with
`tests/host/fixtures-t12/EXPECTED.txt` unchanged, the readers, independence, aisle, cross, geometry, thresholds, rules
document and rule-9 tests): `Ran 114 tests`, `OK`. No expected value of T-12 changed.

### 2.3 Why the readers test's case changed (`step1b/readers-old.txt`, sha256 `bbdbac62`)
HEAD's own `tests/host/test_t12_readers.py` on a clone with the fixed files: `Ran 20 tests`, `FAILED (failures=1)`:
`T12-A3-v8-row 2d f6 f7 f8: runner.R: the fixture d-f678.scn declares F7 at tick 30, but the runner has 0 HOG lines (one
needed) (R395 item 1)`. The case's row is made by the test (`row_log`), and the lab's runner prints a HOG line and the
hog its record for every F7 row; R395 item 1 makes them part of an F7 row's evidence. So the case's made-up row gets
both, in T-07's form (`go_tick=30` = its `f7_at_tick`, `start_ns` a number), and its expected result stays `ok`; the
refusal itself is tested by IN-13 .. IN-16. No other case of the file changed.

## 3. A4 again (R393 item 4)
Command: `timeout 7200 bash --norc docs/evidence/T-12b/step1b_a4_record.sh` (sha256 `1f153790`), which runs T-12's
`docs/evidence/T-12/a4_compare.py` (sha256 `3c3c050c`, unchanged) with checker-v7 from a clone at the tag
`checker-v7` (`d416d11e`) and checker-v8-pre from the working tree with the fixes. `step1b/a4-green.txt` (sha256
`6488a13e`): `INPUTS records=30 recorded_runs=19 run_folders=48 unrecorded_runs=29 problems=0`, `CELLS recorded=1024
unrecorded=2394`, `DIFF=0 LISTED=0`, `DIFF_V7=0`, `exit=0`: the same inputs and cell counts as T-12's R389 run
(`docs/evidence/T-12/step7/a4-r389-green.txt`). No committed run declares F6 or F7, so their checks cannot move A4;
the input-order, contact, stray-fault and uint32_t checks could, and moved no cell.

## 4. The uint32_t search and `reject_total` (R393 item 3, R395 item 3)
`bash --norc docs/evidence/T-12b/step1b_u32_search.sh > docs/evidence/T-12b/step1b/u32-search.txt` (script sha256
`e330c156`, record sha256 `8757a2b4`): every trace line format of `target/include/sim_core.h` with an unsigned field,
the types behind them, and every reading pattern in `checker8/evidence_in.py`, `host/evidence8.py` and
`host/a6_forms8.py`, after the fixes. checker8 reads TRACE, LOG, FAULT and SUMMARY numbers with `number()` (any
length), so only the nine-digit `NUMBER_RE` could refuse a `uint32_t` value: the REJECT and ACCEPT fields above, now
`is_u32()`. The other `NUMBER_RE` uses read scenario values, CONTACT ids (1-16), RUN's `at_tick`, the new F7
`go_tick` (a tick, compared with `f7_at_tick`) and `reject_total`.
**`reject_total`:** `uint64_t reject_total;` (`target/include/sim_core.h:249`), printed `reject_total=%llu` (`:2274`);
checker8 reads it with `NUMBER_RE` (`checker8/evidence_in.py:583`), at most nine digits. Left as it is (R395 item 3).
A section whose `reject_total` has ten or more digits would be refused as "line N is not a plant-trace line as
documented": a reader's capacity limit worded as a malformed line (the T-03a F-1/F-2 lesson). Not changed without a
ruling; noted for the lead (section 6, item 5).

## 5. A5 at the owner's machine (R395 item 4)
`build/a5/a5.txt` (640 bytes, sha256 `cacb9f73`) is copied unchanged to `docs/evidence/T-12b/step1/a5-owner.txt`:
eight items PASS and `A5 PASS`. The output names no commit. Its file time is 2026-12-08 22:47:28 -0500, eight seconds
after R395's commit (`15a9576`, 22:47:20 -0500), and it says `git status --porcelain is empty` and
`tracked_blob_files=7093` (7093 files at both `0f8a20e` and `15a9576`, `git ls-tree -r --name-only <c> | wc -l`). So
it ran at `15a9576` by its time; that it ran at that commit is not shown by its content.

## 6. Readings and points for the lead
1. **F6's span** is the contract's, `f6_at_tick .. f6_at_tick + f6_ticks - 1` ("From tick `f6_at_tick + f6_ticks` the
   readings are as above again", `docs/device-contract.md`, "Faults new in v5"). stop-1b section 2 wrote "to the end
   line's tick", one tick too long. A probe of the core's own section (F6 at 400 for 50 ticks, not committed) showed
   TRACE 400 .. 449 holding tick 399's `rep_tick` 397 and TRACE 450 fresh (`rep_tick` 448).
2. **F6 in 2D also compares the 33 beams:** R395 says "the reading of tick `f6_at_tick - 1`", and the contract says
   "Under F6 the scan is the reported scan of tick `f6_at_tick - 1`, as the lidar's reading is" (`/dev/sim/scan`).
   stop-1b named only the three fields; the beams make the check stricter (IN-29). If the lead reads "the reading" as
   the three fields only, the beam comparison is one `if` in `f6_problem()` to remove.
3. **K7's no-obstacle case also checks the contact flags** (and SUMMARY's `contact=`) against the person's own
   contact, as K1's does against the obstacles; stop-1b's table named only the CONTACT line for K7. Stricter (IN-18).
4. **Not checked (outside the accepted table):** a FAULT line of a fault the row does not declare when it declares
   another (for example a FAULT F8 line on a row whose RUN declares F2). No rule takes such a line as an excuse.
5. **`reject_total`** (section 4): a ten-digit count is refused with a "malformed" wording. In a run of the lab's
   lengths it is not reachable, but the wording is wrong for a capacity limit; a later step can say "more than the
   reader takes" if the lead wants it.
6. **A5's output names no commit** (section 5): a later `make a5-check` could print `git rev-parse HEAD`;
   `host/a5-check.sh` is not changed here.

## 7. Files, index and suite
Committed by path (the hash list `docs/evidence/T-12b/step1b-files.sha256`): `checker8/rules.py`,
`checker8/evidence_in.py`, `host/a6_forms8.py`, `docs/checker-rules-v8.md`, `tests/host/test_t12b_inputs.py`,
`tests/host/test_t12_readers.py`, this file, `next-115.txt` (NEXT 115 verbatim, sha256 `5d66444b`, R317 item 3), the
three scripts, the five records in `step1b/`, `step1/a5-owner.txt`, and `step1b/lists.txt` (T-12's lists search over
the staged files, R388 item 2). The index check and the suite's summary are in `index-step1b.txt` and
`suite-step1b.txt` beside them.

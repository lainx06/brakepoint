# T-11 step 1: the contract text, the headers, the layout tests, A2 (NEXT 96 item 2; R365, R366)

Plan: `docs/evidence/T-11/plan.md`, "Steps after the ruling" 1, Q-P1 and Q-P2, as R366 rules them (item 1: version
4's lines byte for byte, A2's 120 characters over every line T-07, T-07b and T-11 wrote but Markdown table rows; items
2, 3, 5, 9 and 10 in the text). Base: `ebb52d2` (the owner's commit of R366) on `plant-2d`; `master` at `2ac2596`.
Builder session as in NEXT 96; gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), Python 3.12.3 (from `green.txt`).

## What changed
- `docs/device-contract.md`: version 5 in place. Lines 1 and 41 are the two changed version-4 lines, each labelled
  "new in v5"; line 396 (T-07's F7 paragraph, 268 characters) is rewrapped into three lines, words unchanged; the
  sections "Contract version 5", "Motor command version 2", "Status version 3", "Events version 3", "Scan:
  `/dev/sim/scan`" and "The mount prefix" are appended after line 414 (the plan's draft, with "(Q-L2)" and "(Q-L3)"
  replaced by R366's items 2 and 3 and their words: the scan is in the 2D form only, a controller tells the form from
  the status's `plant`, F6 variant b holds the scan's reads with the lidar's; item 5's reference added to the
  prefix rule, item 9's to `yaw_accel_mrad_s2`).
- `target/include/sim_motor.h`: `SIM_MOTOR_REASON_YAW = 7` joins `enum sim_motor_reason` (the line before it gains a
  comma); `SIM_MOTOR_WMAX`, `SIM_MOTOR_VERSION2`, `SIM_MOTOR_STRUCT_VERSION3`; `struct sim_motor_cmd2`,
  `sim_motor_status3`, `sim_motor_event3`, `sim_motor_events3` with a `_Static_assert` for every size and offset
  (each of status 3's first 17 fields against `struct sim_motor_status`'s offset); the two DCMDs 0x03 and 0x04 under
  `#if defined(__QNX__)`. Version 4's structs and defines are unchanged.
- `target/include/sim_scan.h` (new): `struct sim_scan_reading`, 160 bytes, and its constants (magic `0x5353`, R366
  item 10), in the house form (byte-order check, include guard, `_Static_assert`s).
- `target/include/sim_core.h`: the two defines leave (R365 item 2); T-17's `_Static_assert(SIM_MOTOR_WMAX ==
  SIM_SCENARIO_WMAX_MRAD_S, ...)` stays where it was; it includes `sim_scan.h` and two `_Static_assert`s tie
  `SIM_BEAMS` and `SIM_BEAM_STEP` to the scan's constants. No function changed.
- `tests/host/contract_layout5.c`, `tests/host/test_contract_v5.py` (new, A3 on the host: 10 tests, tags L1, C1, C2,
  S1, S2, E1, N1-N3, K1, K2); `tests/host/contract_layout.c` unchanged.
- `tests/host/test_contract_doc.py`: its line 196 asserted version 4's sentence of line 41, one of the two lines D6.1
  (a) changes. Reason stated in the test: it now asserts the version-5 sentence, and that `git show
  1dd684d:docs/device-contract.md` holds version 4's. Shown failing on the new document first (`pin.txt`).
- `docs/evidence/T-11/contract_check.py` (A2): the checks V4, T07, CLAUSE, WIDTH and the `--planted` run.

## Anchors listed before the edit (plan Q-P1; CLAUDE.md T-16 lesson)
`$ env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11/step1/anchors.py` at `ebb52d2` (it reads
HEAD's blobs) printed `files=165`, `anchors=185` (`anchors.txt`). Read by line: the one literal that is a clause of a
changed line is `tests/host/test_contract_doc.py:196` ("This document is contract version 4.", changed above). The
others are words or prefixes that occur in the lines and elsewhere: "evidence", "control", "controller", "version",
"device", "command", "define", "/dev/sim", "/dev/sim/log", "f7_threads", "EXPIRED", "ETIMEDOUT", "docs/evidence",
"SIM_MOTOR_", "SIM_MOTOR_REASON_" (test_contract_doc's `enum_values` prefixes: the enum gains YAW, and the reason test
compares only version 4's table's names), and "SIM_MOTOR_WMAX" (`tests/host/test_sim_model_2d.py:373`, which looks
for the name in `tests/host/sim_model.py`, unchanged). The full suite is the check that none of them breaks.

## Records (each with its commands, inputs' sha256, exit codes)
- `red.txt`: `record.sh red` on `ebb52d2`'s headers and document with the new tests: test_contract_v5 10 of 10 FAIL,
  each "L1: tests/host/contract_layout5.c does not compile: ... sim_scan.h: No such file or directory" (no such
  structs, the plan's red); test_contract_doc 25 OK; contract_check `CONTRACT=FAIL` (V4: lines 1 and 41 unlabelled;
  T07: no T-11 heading; CLAUSE: 6 headings missing; WIDTH: line 396, 268 characters).
- `pin.txt`: after the headers and the document, before line 196's change: test_contract_v5 OK (10), test_contract_doc
  1 FAIL of 25 (`test_log_and_ctl_paths_and_magic`, version 4's sentence not found), `CONTRACT=PASS`.
- `green.txt`: test_contract_v5 OK (10), test_contract_doc OK (25), the layout program's output, `CONTRACT=PASS`,
  and `--planted`: the clean copy passes all four checks and each planted copy (v4word, v41, t07word, clause,
  heading, width) fails exactly its own check, `PLANTED=PASS`.
- `core-same.txt` (stricter, added): T-17's `docs/evidence/T-17/core_same.py` (unedited) against step 1's headers:
  `CORE_SAME=PASS sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293`, differing runs 0: the constants' move
  and the new includes change no 1D or 2D output of the core.
- The tests compile with `gcc` in a fresh temporary folder each run; the layout program is built fresh under
  `build/t11/step1-<name>/` (the clean build of each record).

## Record runs that were not kept (the harness's faults, not findings)
Four earlier `red` runs were made and set aside under `build/t11/` (not committed), each for a fault of the record
or the test, fixed before the kept run:
1. `python3 -I -m unittest -v test_contract_v5` from `tests/host`: `-I` leaves the current folder off `sys.path`, so
   both modules failed to import (ModuleNotFoundError); the record now uses `unittest discover -s tests/host -t
   tests/host`.
2. gcc's error text in the test's message named the source by its absolute path; the test now compiles from the
   repository root with relative paths.
3. unittest's tracebacks name the test file by its absolute path; the record now writes the repository's path as
   `<repo>`, replaced as data by Python (T-16's records do the same), keeping the raw output in `build/t11/`.
4. `record.sh` had a line over 120 characters; it was rewrapped before the kept runs (CLAUDE.md T-17: reformat a
   script before its recorded run, never after).

## Not checked here
- The QNX build of the new headers (`_Static_assert`s in every program that includes them): the owner's `make
  target` at step 5 (plan Q-P2, A3 on QNX). UNVERIFIED until then.
- The device behaviour the new text describes (the v5 write path, status 3, events 3, the scan, the prefix): steps 2
  to 4, and on QNX `contract_probe`'s rows (R366 item 7). The text alone is checked here.

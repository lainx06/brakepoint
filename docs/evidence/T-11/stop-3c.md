# T-11 stop 3c: R367's RUN field against R346 Q-D3 (NEXT 97 item 3)

Builder stop note. Step 3c is not applied to the working tree. R367 puts both of its changes in one commit, and one
of them cannot be made green without changing a ruled rule. Nothing below was run on QNX. The trial named here ran in
a clone at `3f96ce8` under `build/t11/`. Its record is `stop-3c/trial.txt`, made by `stop-3c/trial.sh` (command and
inputs' sha256 in its head). Every other claim names the file and line it was read from, at `337b556`.

## What differs
1. **R367** (`docs/tasks/T-11.md:154-159`): "the RUN line ends ` prefix=<the folder of SIM_CTL_PATH>` on every run,
   with a host test that this folder equals `SIM_DEV_PREFIX`".
2. **R346 Q-D3, an older ruling with a test.** `tests/host/test_t07b_runner_report.py:6-10` quotes it: "every non-F8
   row's runner output stays byte for byte". `TestNonF8RowsUnchanged.test_each_case_byte_for_byte` compares the
   runner section of seven non-F8 rows (F2, F2 refused, F7 twice, plain, early, escaped) with the record
   `tests/host/t07b_report_base.txt`. That record was made from `3e72e29`'s runner by
   `docs/evidence/T-07b/m2/qd3_base.py`. runner.c's own comment says the same (`target/runner/runner.c:63`: "every
   other row's section is as before").
3. **The trial** (`stop-3c/trial.txt`, part A; runner.c's RUN printf edited in the clone by `stop-3c/edit_run.py`):
   - **A1, R367's words** (`strrchr(SIM_CTL_PATH, '/')` where RUN is printed): the test's harness does not build:
     `error: 'SIM_CTL_PATH' undeclared`. The harness compiles the report with `run_faults.h` and not `sim_ctl.h`.
     All 8 of its tests fail (QD3-build, QD3-plain-build, QD3-f8-build, QD3-seed-build).
   - **A2, a literal the harness can build** (`prefix=/dev/sim`): QD3-same fails on all 7 non-F8 cases. Their RUN
     line ends `args=0 prefix=/dev/sim`, where the record's ends `args=0`.

   No form of a field on every run passes without changing that test or its record. A record of another card's
   ruling is not mine to re-make, so this is NEXT 97 item 3's "any other difference from the plan is a stop".
4. **My stop-3 note was wrong on this test.** Item 3 of `stop-3.md` listed it among the things that do not conflict,
   citing only its line 263. That claim was marked UNVERIFIED there, and it did not hold: I had not read the test's
   byte comparison.

## The overflow half: no conflict found (trial part B)
`stop-3c/patch_3c_overflow.py` makes this change in the clone only.
- **The header.** `run_launch.h` gains `launch_signalled(nrestarted, overflow)`: 0 in an overflow, otherwise the set.
- **runner.c gains two lines.** `nrestarted = launch_signalled(nrestarted, launch_overflow);` comes right after the
  overflow line, so neither the SIGKILL loop nor the `kill(pid, 0)` confirm loop touches a record pid. Then, after the
  confirm loop, `restarted_gone = restarted_gone && !launch_overflow;`.
- **What an overflow then prints and keeps.** HAM's `restarted_killed=0`, EXIT's `restarted_gone=0`, and on an F8 row
  `user_gone` is 0. `reap_user` and exit 9 are unchanged. Every line the T-07b tests anchor on stays as it is.
- **The tests.** `stop-3c/test_t11_launch.py` and `stop-3c/run_launch_host.c`:
  - The driver prints an `S` line, the set runner.c signals.
  - Every behaviour case gains its `S` line, and an overflow's is `S 0`.
  - L3 now ends at the overflow line. A new E3 pins `launch_signalled`'s line and the `restarted_gone` line, M3 plants
    copies against E3, and E2 counts `launch_overflow` 7 times.
- **The trial's results:**
  - **B1, red on `3f96ce8`'s code:** 8 failures, each with its tag. The two overflow cases from R367 signal a record
    pid: `['N0 65', 'N1 66', 'R 1 4000', 'O 1', 'S 1 4000']` and the reordered case's `S 1 3064`.
  - **B2, after the patch:** test_t11_launch 19 OK. The 18 other host test modules whose files name runner.c
    (`grep -l`; only two name run_launch.h) are all OK, test_ham_conf is OK, and the compile try of runner.c exits
    0.
- **One choice R367 does not make.** In an overflow I print 0 for `restarted_killed` and `restarted_gone`: none was
  signalled, none was confirmed. That makes `user_gone` 0 on such a row, which is stricter than 3f96ce8.

## Options for the lead (the RUN field)
- **(a) R367 as written: the field on every run.** This needs leave to change `test_t07b_runner_report.py`: its harness
  includes `sim_ctl.h`, and QD3-same requires ` prefix=/dev/sim` once, at the end of RUN, and removes it before
  comparing every other byte with the unchanged record. R346 Q-D3 then reads "byte for byte but RUN's last field".
- **(b) Recommended: the field on contract-5 runs only.** A contract-4 run's runner section stays byte for byte.
  - It keeps R346 Q-D3 and Requirement 6.A: the 6.A rows are contract-4 runs, compared with committed runs.
  - The readout needs the field on the 2D rows only (`plan.md:474`), and every 2D fixture is contract 5. Each
    `target/tests/fixtures2d/*.scn` has `contract_version=5`, and no `target/tests/fixtures/*.scn` has it.
  - The runner already reads the version (`run_faults.h:34`, `f7.contract`).
  - The folder text is made before `report:` by a small function in `run_faults.h`, with no new include. A new host
    test checks that function's result for `SIM_CTL_PATH` against `SIM_DEV_PREFIX`, as R367 asks. A second new test
    builds the report with test_t07b_runner_report's own functions (imported, not edited) and shows the field on a
    contract-5 case and its absence on the seven cases. test_t07b_runner_report and its record stay as they are.
- **(c) Not offered:** re-making `t07b_report_base.txt`, which is T-07b's record of R346 Q-D3.

## After the ruling
Step 3c as ruled, in one commit: red then green from a clean build, the suite. Then the plan's step 4 and step 5's
stop, as NEXT 97 item 3 says.

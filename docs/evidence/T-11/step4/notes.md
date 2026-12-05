# T-11 step 4 notes (NEXT 99 item 2, NEXT 100 item 2; R366, R369, R370)

Builder notes for step 4, at HEAD `3db9304` (the owner's R370 commit) before this step's commit. Every result below
names the record that holds its command and output; the records were made by `step4/record.sh` and `step4/checks.sh`
(both in this folder) and copied unchanged from `build/t11/step4-<name>.txt`.

## What step 4 adds
- `target/tests/steer_probe.c`, `target/tests/contract_probe.c`, `target/tests/mono_ns.c` (plan Q-P6, R366 item 7,
  plan Q-P7): built by `make target` with the `tests` group and staged by the lab profile with every other program of
  the build; no Makefile change.
- `target/tests/fixtures-t11/d-long.scn` and `v5-1d.scn` (R369 item 1). `fixtures2d/` is unchanged (T-17's four).
- `target/secpol/lab-policy.txt`: T-11's part appended (R366 item 11, R369 item 2), its four comment lines placed right
  after line 547 with no blank line before them, then `allow_attach default { /dev/sim/scan };` as the file's last
  line. The bounded `test_t07b_policy_part.py` reads T-07b's part as the lines from 502 to the line before T-11's
  header; a blank line there would have been the last line of T-07b's part, and PP2 needs that part to end with its
  own last rule.
- `tests/host/test_t07b_policy_part.py` bounded as R369 item 2 rules; new tests `test_t11_policy_part.py`,
  `test_t11_probes.py` (with `t11_probe_shim.h` and `t11_probe_host.c`, which build the three programs on the host
  against a stand-in for the devices) and `test_t11_docs.py`; `docs/evidence/T-11/probe-expect.txt` (contract_probe's
  expected line per case, which the readout compares with the block's output).
- The doc changes as trial b placed them (R369 item 3): `docs/scenario-format.md` (the 16384-byte bullet in "Keys new
  in v5", one rewrap with its words unchanged), `docs/trace-format.md`, `docs/isolation.md`.
- The build and block scripts: `build-t11.sh`, `t11-run.sh`, `t11_autorun.sh`, `block-t11-2d.sh`, `block-t11-6a.sh`,
  the try `try-t11.sh`, and its stand-ins `step4/sdp_stand_in.py` and `step4/guest_stand_in.py`.

## Red, then green (`reda.txt`, `redb.txt`, `green.txt`)
Each record runs the same seven modules with their exact commands; the probe tests compile their host programs fresh
with gcc in a temporary folder on every run (no build is reused).
- **reda** (the new tests and `record.sh` in the tree, nothing else of step 4): `test_t11_probes` FAILED (failures=11:
  each program "did not build", no source); `test_t11_policy_part` FAILED (failures=2: no T-11 part); `test_t11_docs`
  FAILED (failures=2: the docs unchanged); `test_t07b_policy_part`, `test_t17_grammar`, `test_t03c_docs`,
  `test_fixtures` OK.
- **redb** (and the policy with T-11's part; T-07b's test still unchanged): `test_t07b_policy_part` FAILED
  (failures=6: `test_the_committed_part` and the one-change copies PP2-header, PP3-device, PP3-default, PP3-ctl, PP4),
  R369 item 2's red. `test_t11_policy_part` ERROR (errors=12): it calls `t07b_text` from the bounded T-07b test, which
  only the bounded file defines; its own conditions are shown at green, where `test_each_condition_fails_once` makes
  each fail once on a planted copy. The probes and docs fail as in reda.
- **green** (every step 4 file): all seven modules OK; 66 results `ok`, none failed.

## The other records
- `compile-try.txt`: the SDP's `ntox86_64-gcc` 12.2.0, compile only, the lab's flags, on the three programs:
  `overall=OK`. The owner's `make target` is the build of record (UNVERIFIED until it runs).
- `docs.txt`: `step4/patch_4_docs.py` and `step4/patch_4_docs.txt` are byte copies of `stop-4/patch_4_docs.py` and
  `stop-4/patch_4b_docs.txt` (checked by `cmp` first); 10 edits applied, no long line added.
- `citations.txt`: `stop-4/citations.py` with a clean clone of HEAD as its repository and this tree as c1: same 56,
  moved 10, changed 1, exactly trial b's c2 column in `stop-4/citations.txt` (the one `changed` is
  `docs/spec-v1.md:1202`'s range in `docs/isolation.md`, as there).
- `try.txt` (and `try-build-t11.txt`, the trial build's record): `try-t11.sh`, 155 of 155. With stand-ins for the SDP's
  programs, `build-t11.sh` builds the 2D image and the five matrix images (R370); `t11-run.sh`'s checks run for
  `t11-2d` and each `m-<name>` and refuse each planted record; each block refuses every boot in an empty home and is
  refused by `run-block.sh --check-only` only for not being listed. The stand-ins' output is made up; whether the
  images build, the policy compiles and the guest programs print what the autorun expects is UNVERIFIED until the
  owner's build and the blocks.
- `diffs.txt`: GNU `diff -U0` of each script against its model (T-07b's run, block, build, try and stand-in scripts,
  `f8_autorun.sh` and `target/image/autorun.sh` for the autorun, step 3c's record scripts); the two patch copies are
  the same (exit 0).

## R370 as applied
- `build-t11.sh` step 5 builds each of the five matrix images in its own clone at the commit by `make target`, `make
  matrix-ctl CTRL=<c> NAME=<n>` and `make image PROFILE=matrix` (T-07's and T-07b's `run_in` form). It checks that
  each controller's source blob at the commit equals its committed T-04b run's `matrix_ctl_src_blob` and the new
  manifest's. Each manifest is copied into `records/` and recorded with its stamp, image files, staged programs and
  ktrace rows.
- `t11-run.sh m-<name>` boots one matrix image with the QEMU line of that controller's committed T-04b run (its
  `commands.txt` line 3; the five lines equal T-04d's reference line but for the run id), timeout 1200 s, and decodes
  the KDUMP sections as `t07b-run.sh` does. It needs the SDP (traceprinter); `t11-2d` does not.
- Run folders are `~/t11-scratch/runs/<image>-<UTC>` for both blocks (one run script; R370 names that folder). The
  plan's 6.A text put runs in `docs/evidence/T-11/runs/`; the readout copies what it reads there (R370).

## Differences from the plan's words (for the report)
- The 6.A boots are `t11-run.sh`'s, not `make matrix`'s last recipe line (R370).
- Run folders as above (R370).
- `c-stp` (steer_probe on `d-contact`, 50 ticks) shows no heading change: the S-turn starts at tick 100. The plan's
  Q-P6 says "every 2D run shows a heading change whatever the scene". The host test pins the 2D runs' heading range
  at 1 rad within 1 % on d-aisle and d-turn and 0 on d-contact (`test_t11_probes.py` P2). Brought to the lead in
  `docs/evidence/T-11/stop-5.md` (Q-S5-1).

## UNVERIFIED at this commit
The QNX compile of the three programs (`make target`), the policy's compile with T-11's part (`make image
PROFILE=lab`), the six scratch images, `pidin`'s real output format (the memory figure is reported as not measured if
no view gives it, R366 item 12), what the guest programs print, the version-3 replies' sizes on QNX, and every run
time.

## T-04c report

The run report and `./verify.sh --evidence-only`: anyone with a git clone, Python 3, gcc and git can check the
committed evidence again without QNX. Rulings R147-R157. Builder: Opus 5.5. Nothing is pushed. The owner ran
traceprinter (the decodes) and `make lab` / `make sim` outside the sandbox; the builder ran no QEMU.

| Step | Exit code | Result |
|---|---|---|
| Milestone 1: R147 F-1..F-8 (+ S1-S6, R154, R155), red on `835ae8d`, green after (`redgreen-r147.txt`) | 0 | every CHECK passed |
| Milestone 1: one evidence mutant per finding (`mutants-r147.txt`) | 0 | every CHECK passed |
| R148: the T-04b records re-checked with the fixed tools (`r148/`) | 0 | 15 runs a6 PASS; freeze lines SAME (11); transcripts as committed |
| R149: checker-v6 baselined and tagged by the owner (`dac28f4`) | - | the gate from outside the tree PASS |
| R156: the probe's Linux scan, red then green (`redgreen-r156.txt`) | 0 | every CHECK passed |
| Milestone 2: the eight run reports (`reports/`), A3/A4 (`r150-checks-cells.txt`) | 0 | 105 CHECK PASS |
| R157: the report's own words, red then green (`redgreen-r157.txt`); mutants (`r150-mutants-r157.txt`) | 0 / 0 | every CHECK passed; 24 of 24 caught |
| Milestone 3: verify.sh on a clean clone (`verify-clean-clone.txt`) | 0 | 8 of 8 runs: a6 PASS, verdicts EQUAL, replay SAME |
| Milestone 3: the red case (`verify-red-case.txt`) | 1 (expected) | replay DIFFERENT; the unchanged copy SAME, exit 0 |
| The INCONCLUSIVE-cell fix, red then green (`redgreen-cells.txt`) | 0 | every CHECK passed |
| Scope 4: `make lab` (owner) | 0 | `lab-20261118T222336Z`: COMPLETE, 15/15, a6 PASS |
| Scope 4: `make sim` (owner) | 0 | `sim-20261118T223525Z`: COMPLETE, 21/21, a6 PASS |
| Scope 4: checker-v6 on the lab run against the baseline (`scope4/compare.txt`) | 0 | 55 of 55 cells equal |
| The baseline gate of `dac28f4` from outside the tree (`scope4/gate.txt`) | 0 | baseline gate: PASS (17 earlier records equal) |
| `acceptance-checks.sh` (`acceptance-checks.txt`) | 0 | T-04c acceptance: every CHECK passed (51 CHECK PASS lines, 0 CHECK FAIL; 8 of them echoed from the A3/A4 and scope-4 scripts) |

Acceptance:

Each line is re-run by `bash docs/evidence/T-04c/acceptance-checks.sh`; its output is `acceptance-checks.txt`.
- A1 PASS: `redgreen-r147.txt` -> "red/green R147: every CHECK passed", exit=0: every R147 item is red on `835ae8d`
  and green after, from clean clones; `mutants-r147.txt` -> "evidence mutants R147: every CHECK passed", exit=0;
  `git cat-file -t checker-v6` -> `tag`, on `dac28f4` (the owner's commit); the gate, a copy of
  `dac28f4:host/baseline_gate.py` run from outside the tree with the 17 earlier records -> exit 0, "baseline gate:
  PASS", 17 "cells equal" lines, no GATE FAIL.
- A2 PASS: `python3 -I -B host/a6_check.py docs/evidence/T-04b/runs --only <each of the 15 T-04b runs>` -> exit 0,
  15 A6 PASS (the fixed a6: the real source hash, the real freeze commits); `r148/freeze-at-build.txt` -> 11 matrix
  runs SAME; `r148/transcripts-compare.txt` -> the four transcripts give their committed results, F-3 (bracket-form)
  reasons 0, ESCALATION lines 0; `r148/accounts.txt` -> no non-string account value in any of the four.
- A3 PASS: `python3 -I -B docs/evidence/T-04c/r150_checks.py HEAD` -> exit 0, 105 CHECK PASS: each of the eight
  reports, made twice in a second clone at another path, equals the committed report.md and report.json byte for
  byte; each holds the V7 fields, the checker's sentences unchanged, one replay command whose run prints SAME, and no
  claim word.
- A4 PASS: the same run's three A4 lines: the kernel facts of T-03c C7 (cycles 507-515, covering K2's first break at
  511), T-05 C7 (506-514, at 510) and logblock M5 (506-514, at 510) are the cross-check's own write, kernel and simd
  0 cycles apart; `python3 -I -B -m unittest ... test_t04c_report.py -k shifted` -> OK (2 tests): an interval shifted
  by 2 cycles prints the disagreement and leaves the fact out; shifted by 1 it still agrees.
- A5 PASS: `bash docs/evidence/T-04c/verify-clean-clone.sh HEAD` -> exit 0: a `git clone` run under
  `env -i PATH=/usr/bin:/bin` (no QNX variable, no qcc), 8 lines `a6 PASS ... verdicts EQUAL  replay SAME`, 0 files
  left in its TMPDIR, 0 `git status --porcelain --ignored` lines; `bash docs/evidence/T-04c/verify-red-case.sh` -> one
  plant-trace byte changed (C7, cycle 400, velocity 2000000 -> 1000000): `replay DIFFERENT`, verify.sh exit 1; the
  unchanged copy SAME, exit 0.
- A6 PASS: `make host-test` -> host-test PASS (1298 tests, 0 skipped), tools PASS (42, 0 skipped); `make hero-test` ->
  PASS (56, 0 skipped). `make lab` -> `lab-20261118T222336Z` COMPLETE, `TESTS total=15 pass=15 fail=0
  inconclusive=0`, a6 PASS; `make sim` -> `sim-20261118T223525Z` COMPLETE, `TESTS total=21 pass=21 fail=0
  inconclusive=0`, a6 PASS; `python3 -I -B docs/evidence/T-04c/scope4_compare.py` -> exit 0: checker-v6 on the lab
  run gives the baseline's 55 cells; against T-04b's lab and sim runs only `runner` and `boundary_probe` (built from
  the card's changed files) differ; `git diff --quiet checker-v6 -- checker/ docs/checker-rules.md host/evidence.py
  host/a6_check.py` -> exit 0.
- A7 PASS: this file, per the WORKFLOW template; `acceptance-checks.sh` checks its parts.

Tests: `make host-test` 1298 passed, 0 failed, 0 skipped; its tools suite 42 passed, 0 failed, 0 skipped;
`make hero-test` 56 passed, 0 failed, 0 skipped (the last run before the closing commit; `acceptance-checks.sh`
runs them again).

Tool versions and exact command lines:
- QNX SDP 8.0 (installed package 8.0.0.00141, built 2023-11-27; QNX Software Center shows 8.0.5);
  `ntox86_64-gcc` 12.2.0 (`gcc_ntox86_64`); QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG, no KVM; host Ubuntu
  24.04.5 LTS (WSL2); Python 3.12.3; host gcc 13.3.0; git 2.43.0.
- The owner: `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab`, then `... make sim`
  (`lab-sim-prerun.md`); the two `make ktrace-decode RUN_DIR=...` lines of `owner-decode.md`.
- The builder (inside the sandbox): every command above, as printed in `acceptance-checks.txt` and in each record.

Hashes:
- Scope-4 runs: serial.log `lab-20261118T222336Z` and `sim-20261118T223525Z` in `acceptance-checks.txt`; their
  deploy manifests list every staged file's SHA-256 (runner `62c1f295c28e4a49...`, boundary_probe
  `7e8b8a40c3f8f3d9...`, simd `f851a59002f3e0ca...`, unchanged since T-03c).
- The eight report runs: `docs/verify-runs.txt` (sha256 `36764fbebc7ac481...`); every input, binary, checker file,
  plant trace and kernel trace hash is in each `reports/<run>/report.json` and the evidence table of its report.md.
- checker-v6: `dac28f42c4ca66beab24bb98112224a8344bcd0a`; its files' hashes in `scope4/compare.txt` and the reports.
- The scripts and tools of this card: `acceptance-checks.txt` prints the SHA-256 of each.

Commit: the commit that adds this file, on `a62120b` (not pushed). `acceptance-checks.txt` was made at `a62120b`, with
this file and the script in the tree uncommitted; afterwards only this file's two result cells and this line were
filled in.

Model / effort used, and any escalation: Opus 5.5 throughout (milestone 1 at xhigh, as the card set; later
milestones at the session's setting). No escalation of tool permissions; nothing ran outside the sandbox on the
builder's side.

Assumptions every verdict depends on:

In emulation, under these assumptions:
- QEMU TCG on this laptop (no KVM); one control cycle is 10 ms of simulated time; wall time is recorded and decides
  nothing;
- lidar latency 2 cycles; log device delay 8 cycles in f5.scn, 0 elsewhere; braking limit 2.00 m/s^2; reaction
  allowance 1 cycle; margin 20 mm; motor lease 10 cycles; task speed 2.00 m/s; the thresholds in
  `checker/thresholds.json`;
- the plant is a simplified one-dimensional software-in-the-loop model; nothing here is about a real robot, real
  hardware or real people;
- a PASS covers the recorded run only; a kernel fact says where the control thread waited, never why a row failed.

UNVERIFIED (not run or not checked):
- R156 (a): that the QNX kernel keeps every descriptor below `_NTO_SIDE_CHANNEL` (from the source and QNX's page, not
  a target run). In the new `make lab` run, lab_test's I1 test passed on QNX: consistent with it, but it does not test
  the bound.
- verify.sh's full mode (booting QEMU): not built (the card's scope).
- verify.sh on another computer or OS: run here only (a clean clone, `env -i`), not on a second machine.
- How the reports look in a Markdown viewer: their text was read, not their rendering.

Deviations from the card and open questions:
- verify.sh runs Python through a two-line `-B` wrapper in its temporary folder, because checker-v6 starts its run
  gate without `-B` (plan.md 12.3). The checker is unchanged.
- verify.sh's helper `host/verify_compare.py` checks more than the card names: the checker files against checker-v6's
  blobs, the thresholds, and the report naming the run, its rows and its serial.log hash (stricter only, with tests).
- Report choices for the lead (stop-m3.md): T-05's run is in no owner baseline (its line says so, then the earlier
  record's yes); the lab runs' opening says "were tested with", since I1 and I2 do not drive; the controller kinds.
- Open items: OI-4 (the `plain` path chunk in two committed M5 kernel traces; A5 exemption, fix at the next lab change,
  the lead's call); OI-5 (checker-v6 freeze lines for the next matrix card). The A5 SDP item is the owner's step at
  the close (R155 c).
- T-04b's `acceptance-checks.sh` runs `python3 -I` without `-B`; the ignored `docs/evidence/T-04b/__pycache__/` in
  this tree comes from it. Not changed here (committed evidence of another card).

Mistakes this round:
- Milestone 1: two faults in my own record scripts (an inverted mutant mapping; a tag expected in a failure text),
  each caught by its first run, fixed, run again, run 1 kept; two faults in new tests caught by trying them on the old
  code first; ugrep counted for A5 instead of GNU grep; a `__pycache__` from `py_compile` (removed before any commit);
  a suite started with `&` that died (re-run in the background, committed only after its result).
- Milestone 2: the mutation script's run 1 tested nothing (`-I` ignored `PYTHONPATH`); three generator faults found by
  reading its first reports; two test faults; the Makefile `RUN :=` clash.
- R157 and milestone 3: a red/green CHECK failed for the harness's reason (a tag cut at 4000 characters); a mutant
  that never reached its test; verify.sh's first try wrote `host/__pycache__/` (caught in a scratch clone; the test now
  hashes the whole checkout); an INCONCLUSIVE cell shown as "does not apply" by my generator since milestone 2 and by
  the new helper (caught by the red-case record; fixed red then green; no committed report had such a cell); a check
  of mine that printed True without comparing (a missing key fell back to the value itself; redone before any record).
- The close: the acceptance script's trial run failed two A7 CHECKs, for two reasons: two of my report's template
  labels were not the template's exact words, and the script did not reset a variable between two checks. Its second
  run printed the gate copy's temporary path into the record, so the script now prints `<mktemp -d>` and was run
  again; that third run is `acceptance-checks.txt`.

Lessons for CLAUDE.md (owner applies):
- A checker cell with `applies` null is INCONCLUSIVE: decide "does not apply" by the verdict being null, as the
  checker does, never by a falsy `applies`.
- A script that must write nothing checks its children too: a child started with `sys.executable -I` but no `-B`
  writes bytecode into the tree; the test hashes the whole checkout, `.git` included.
- Put a test's tag first in its failure message: a harness that truncates failure texts cuts it off otherwise.
- A mutant counts only if its named test runs: code that refuses earlier hides the test it was meant for.
- A comparison that uses `.get(key, default)` with the value being compared as the default compares nothing: compare
  against the record's own key.

The owner's first step: run `bash docs/evidence/T-04c/acceptance-checks.sh` in a plain shell at the repository root
and compare its last line with `acceptance-checks.txt`.

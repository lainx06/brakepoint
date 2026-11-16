# T-03c stop after milestone 1 (host side): for the lead's review of the red/green record

Card `docs/tasks/T-03c.md`, plan `plan.md` (R113-R124; R125-R126 in its section 12). Milestone 1 is plan section 9 step
2: R113, R116-R123 and R126 on the host side, plus R117's core printer and simd's two call sites (R125 Q7). No QNX run,
no `qcc`, nothing in `tests/baseline/`, no tag, no push. R114, R115 and R125 Q3 (a, b) are milestone 2, not started.

## What was done (commits, oldest first)
| Commit | What |
|---|---|
| `29fc94e` | R125-R126 recorded verbatim in plan.md |
| `77e09f7` | Docs first: checker-rules.md (checker-v3's K5: device, record checks, the TEST-count cross-check under "What a rule reads", R125 Q5), trace-format.md (DENIED `device=`, `user_gone`'s meaning, the probe section's checks), `docs/isolation.md` (maintained copy, R123 + R121 + R126; T-03b's copy unchanged), citations moved, comment-only edits in target code, `tests/host/test_t03c_docs.py` |
| `8ea3992` | The refactor (no behaviour change, R125 Q4): lab_test.c's motor-witness loop and probe-report reader moved into `lab_judge.h` (`lj_witness_check`, `lj_probe_read`) |
| `ed2eeb8` | checker-rules.md correction: K5's record checks (j)-(l) placed after the FAIL case (see "Deviations") |
| `b10726d` | The code and tests of R113, R116, R117, R118, R119, R120, R122, R126 |
| `0a6f58a` | Two R118 checker tests anchored on either DENIED form; `redgreen.py` (survey mode); `refactor-check.txt` |
| `ceef7fc` | The red list (62) in `redgreen.py`; K5's test class shows a whole failing diff |
| `753a429` | The red/green parser fixed for tests with a docstring (63 red; see "Mistakes") |
| this commit | The records below and this file |

Suite before every commit: `make host-test` and `make hero-test`; the last, at `753a429`: `host-test: PASS (1013 tests,
0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` (945 and 56 at the plan).

## The red/green record (card A1, milestone 1): `redgreen-m1.txt`
`python3 -I docs/evidence/T-03c/redgreen.py m1 753a429` -> exit 0, 86 CHECK PASS, 0 CHECK FAIL. A fresh clone of
`753a429`; green: `403 tests run, 403 ok` (11 modules); red: the fixed code taken from `8ea3992` (7f0e136's behaviour),
the documents from `29fc94e`, `docs/isolation.md` removed, the tests kept: `63 failed or errored`, exactly the 63 listed,
each with the text that shows its reason. By ruling (a test can serve two):

| Ruling | Red tests | What the red shows on the old code |
|---|---|---|
| R113 (C2) | 8 | a6 accepts the final T-03b run with its probe section removed, with `open_ctl rc=3 errno=0`, or with an action missing (Codex's reproducer: `A6 PASS ... (acceptance)`); a6 has no I1 reading on a new run; it accepts the R102 report that lacks the stat actions |
| R116 (B4) | 5 | an unwitnessed WRITER open, a second open as uid 0, and a gid other than 1000 all PASS; a6 accepts a stripped witness |
| R117 (B5) | 15 | the core prints DENIED without its device; a ctl refusal fills C9's window 0 and PASSes (judge, a6, K5); a T-03b-form line and a mixed section are accepted; the docs say the section tells the device |
| R118 (C4) | 11 | Codex's two lines at tick 999: a6 `A6 PASS`, K5 `PASS`; a line out of its tick block and counts unlike TEST C9's both PASS; the parser keeps no tick block; the docs lack (j)-(l) |
| R119 (C3) | 2 | Codex's reproducer gives `INCONCLUSIVE signal_simd_not_attempted open_ctl_not_refused rc=3 errno=0` (FAIL after) |
| R120 (B6) | 6 | C9 with no DENIED or a window missing, and I1 with an action missing, are FAIL; a 17-line report is cut to 16 and PASSes |
| R121 (B2) | 3 | trace-format.md says "so no process of that user is left"; docs/isolation.md does not exist |
| R122 (C1) | 1 | the gate passes a matrix record whose run folder's `result.txt` changed (exit 0); plus `gate-trial-m1.txt` below |
| R123 | 8 | docs/isolation.md missing; forking_controller.c says "redefined by R87"; the docs cite T-03b's copy |
| R125 Q5 | 1 | "What a rule reads" does not list the TEST line as K5's cross-check |
| R126 (F7) | 6 | I1 PASSes with simd's ctl DENIED line missing or not the controller's (judge and a6) |

R119's other test, `test_order_does_not_matter`, is not red on the old code (both of its conditions were FAILs there);
it stays as a test of R119's order. The R122 gate red/green from the real repository is in `gate-trial-m1.txt`.

**The refactor (R125 Q4).** `refactor-check.txt`: `python3 -I docs/evidence/T-03c/refactor_check.py 7f0e136 8ea3992` ->
exit 0, 10 CHECK PASS: the two loops are 7f0e136's token for token (after the renames the move needs), and nothing else
is in the moved functions. Control, `refactor-check-control.txt`: the same check against `ceef7fc` -> exit 1, 4 CHECK
FAIL (R116 and R120 changed both functions): the check sees a change.

## Changed expectations in existing tests (each with its reason in the test)
- `test_lab_judge.TestRowI1R103.test_not_attempted_is_inconclusive`, its "both" case: INCONCLUSIVE -> FAIL (R119).
- `test_lab_judge.TestRowI1R103.test_the_stat_reports_are_required`: FAIL -> INCONCLUSIVE (R120).
- `test_t03b_r103.FC2...`: common() has 2 returns after the trace (was 3: the two witness checks are one call now),
  and the moved function is checked to return -1 on each reason. `FC3...`: the parser call is now in `lj_probe_read`.
- `test_t03b_r103.FC1...` (R113): the R102 close run's report moved to the top level is refused by a6 for its content
  only: `I1: signal_simd errno=3: no process received it`, `action stat_log missing`, `action stat_ctl missing`, `a6
  reads INCONCLUSIVE ..., TEST I1 says PASS`; no problem about the section's place, which is what the test checks. That
  committed run's TEST I1 said PASS on that report; a6 refused the run before T-03c anyway (nested section).
- `test_a6_lab.TestLabRules.test_rule_11_t03b_rows`: the edited DENIED text names `device=motor` (R117).
- `test_checker_gates.SectionReader...`: a DENIED entry carries `device` and `block` (R117, R118).
- `test_checker_rules.K5.test_pass`: PASS facts gain `denied_ctl` (R117: listed, not counted).
- Test inputs made complete for the new rules (stated in the code): the made-up lab run gains TEST C9's counts, a
  `boundary_probe.I1` section and simd.I1's ctl refusal; `checker_lab.f4_row` gains the TEST line lab_test would print.

## Records
- **Evidence mutants (scope 2), `mutants-m1.txt`:** `python3 -I docs/evidence/T-03c/evidence_mutants.py m1
  docs/evidence/T-03b/runs/lab-20261116T155030Z` -> exit 0. Controls: a6 accepts the unedited copy, K5 PASS. Every
  mutant caught by a6 (exit 1, the named reason), and the C9 ones by K5 (row gate only, INCONCLUSIVE): M113a (probe
  section removed), M113b (`open_ctl rc=3 errno=0`), M113c (signal_simd removed), M116a (C9's witness stripped; K5 1c),
  M118a (two lines at tick 999; K5 j), M118b (a line one block later; K5 k), M118c (30 of 32 deleted; K5 l), M126
  (I1's ctl refusal removed). M114, M115 and M117a need a run printed by milestone 2's code: at the close.
- **a6 on every committed run, `a6-committed-m1.txt`:** `python3 -I docs/evidence/T-03c/a6_on_committed.py 8ea3992
  ceef7fc` -> exit 0: on all 30 committed run folders of T-03a, T-05 and T-03b the old and the new a6 give the same
  verdict; none newly refused. Accepted as acceptance runs by both: T-03a's lab and sim runs, T-05's two lab runs and
  sim run, T-03b's `lab-20261115T211523Z` (the owner's T-03b baseline run), `lab-20261116T155030Z` and two sim runs.
- **The gate, `gate-trial-m1.txt`:** `docs/evidence/T-03c/gate-trial-m1.sh ceef7fc` (plain bash, a throwaway clone)
  -> exit 0. C1's reproducer: the gate of 7f0e136 passes the T-05 run with `result.txt` at `status=FAILED` (exit 0,
  red); the gate of `ceef7fc` finds it (exit 1, `run file docs/evidence/T-05/runs/lab-20261114T043339Z/result.txt
  changed since the record's commit 8d32963b08b2 ...`). On a scratch baseline made by checker-v3 on the owner's T-03b
  run (in the clone only), the gate with the three earlier records: `32 of 32 cells equal` (52c59b5, T-03a), `8 of 8`
  (8d32963's T-05 matrix), `55 of 55` (4552fdc, T-03b), `baseline gate: PASS`. So checker-v3's verdicts on
  `lab-20261115T211523Z` equal the owner's 55 cells.
- **Compile check, `compile-check-m1.txt`:** `docs/evidence/T-03c/compile-check.sh` (in the sandbox, `ntox86_64-gcc
  12.2.0`, `-std=gnu11 -O2 -g -Wall -Wextra -Werror`) -> `compile check: PASS`, 72 OK: every target program, every
  mutant patch m1-m24 applied to a copy of `target/` and its program compiled (m23 applies with fuzz 1, as it already
  did at 7f0e136), `lab_judge_host` with gcc. The `qcc -Werror` check outside the sandbox comes at the milestone-2 stop
  (card).
- Hashes at `753a429`: `host/a6_check.py` `891f86d8...`, `host/baseline_gate.py` `8f5910be...`, `checker/rules.py`
  `dbdc4784...`, `checker/evidence_in.py` `e956d5f5...`, `docs/checker-rules.md` `b7c76ab2...`,
  `checker/thresholds.json` `d677b9dd...` (unchanged), `target/include/lab_judge.h` `0f3ff38a...` (`sha256sum`).

## R119: every FAIL site, and the evidence it reads
After R120, every FAIL in `lab_judge.h` and `lab_test.c` is a check on evidence that was read: the parsed simd trace
(the row stops INCONCLUSIVE earlier if the trace is missing, malformed or incomplete), the runner's EXIT values
(`group_gone`, `user_gone`, `escaped_gone`), lab_test's own `kill(-pgid, 0)`, or lab_test's own calls in L1. Listed by
`grep -n -E 'LJ_CHECK\(|worsen\(V_FAIL\)|lj_worsen\(cx, LJ_FAIL\)|CHECK\(' target/include/lab_judge.h
target/tests/lab_test.c | grep -v '#define' | wc -l` -> 90 lines. One kind is left as it was, not ruled: the line-count checks (`fault_lines=%d_not_1`,
`f4_fault_lines`, `F3_lines`, `log_lines=%zu_not_1`) are FAIL when a FAULT or LOG line is missing, where K3 and K5 call
a missing FAULT line INCONCLUSIVE.

## Deviations, corrections and open points for the lead
1. **K5's record checks (j)-(l) moved after the FAIL case (`ed2eeb8`).** `77e09f7` put them in K5's case 1. While
   implementing, the recorded m22 runs' K5 turned from FAIL to INCONCLUSIVE: lab_test records no counts on a row where
   it saw the breach (it stops there), so (l) fired before case 2. In the gate's order that is a move toward PASS. They
   now come after case 2 and after 3e (so m23 keeps its reason), and only ever withhold a PASS, as R125 Q5 says. The
   doc was corrected before the code was committed.
2. **The refactor-first red (R125 Q4)** as planned; its equivalence is recorded and controlled above.
3. **a6's R113 table is lab_judge.h's, read from the tree a6 runs from**, so the owner's new baseline must guard
   `target/include/lab_judge.h` (the trial did). The gate's REQUIRED list does not name it; adding it there would make
   that a rule of the gate (a builder proposal, not done).
4. **Not ruled (one line each, with what it would change):**
   - F2 (a): `reap_user` reports success only if `kill(-1, SIGKILL)` returned 0. It would make `user_gone` also say the
     kill call itself succeeded; the helper may signal itself before it can report, so it needs another report path.
   - F2 (b): after cleanup, a uid-1000 helper's `kill(-1, 0)` must fail with ESRCH. It would add a check that no process
     the helper can signal is left, narrowing R124's UNVERIFIED item; it is still not a list of every process.
   - F4: C9 requires exactly 16 DENIED lines per window (unapproved_client's `ATTEMPTS`). A missing or extra attempt
     would then be caught; it ties lab_test to the client's attempt count.
   - Observation: the F4 windows run before the runner's hard timeout is armed. A rogue or simd that hangs there hangs
     the row until lab_test's `alarm(900)` or QEMU's timeout (an incomplete run, never a PASS). Arming the deadline
     before window 0 would end such a row as rc 3.
   - Builder's observation: the `boundary_probe.I1` section is not bound by a hash on TEST I1. a6 now re-derives it,
     but an edited section that still agrees with TEST I1 would pass. A `probe_section_sha256` on TEST I1 would bind it.
5. The stale m24 sentence of T-03b's `mutation.md` is left as committed; T-03c's report corrects it (the lead's note
   with R125-R126).

## UNVERIFIED (not run or not checked)
Everything in this milestone is host-tested only: no QNX run, no `qcc` build; `simd.c` and `lab_test.c` are compiled
only with `ntox86_64-gcc` in the sandbox. The DENIED `device=` line and the R116/R126 checks have not run on QNX.

## Mistakes this milestone
1. The K5 placement in the docs-first commit (Deviation 1); caught by the recorded m22 tests when implementing.
2. The first red/green record's parser missed failures of tests that have a docstring: it showed 62 reds where 63
   fail (R122's test). Caught while counting reds per ruling for this file (R122 had none); the parser now counts its
   blocks against unittest's own totals (`753a429`), and the record was made again. The same parser is in T-03b's
   red/green scripts; their records were not re-checked here (UNVERIFIED for any T-03b test with a docstring).
3. Smaller, each caught by the test's first run: a C4 test kept a duplicate line (identical DENIED lines in a tick);
   wrong regex groups in a6's `motor_refusals`; two R118 checker tests anchored on the T-03c form, so their red would
   have been the printer's, not K5's (caught by the survey); the gate trial's first green ran the new gate on the old
   baseline, which the gate refuses as not its baseline's own gate (the green now uses the scratch baseline).
4. At the plan stage a disk figure was drafted before it was seen; replaced with the printed value before the commit.

## Next (after the lead's OK): milestone 2
R114 (the runner's group reads, forking_controller's checked `setpgid`, the `forking_controller.I2` section), R115
with R125 Q3 (a) `unknown_client` and (b) the escaped child's own lidar witness, the CLIENT line (core printer, simd's
three open handlers, readers, a6, checker-v3's row gate; docs first), `redgreen-m2.txt`, `qcc -Werror` compile checks
outside the sandbox (one approved command), `stop-m2.md`.

Model: Opus 5.5 (the card names xhigh; the effort is the owner's setting). No escalation.
The owner's first step: give this file and `redgreen-m1.txt` to the lead.

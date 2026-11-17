# T-03c plan: the review fixes (R113-R124)

Builder: Opus 5.5 (this session), fresh session, card `docs/tasks/T-03c.md`. No Opus safeguard prompt appeared. This is
the plan only: no code, no QNX run, no push. It waits for the lead's OK (the owner relays it).

## 0. Where this starts
- HEAD `7dd5be0` (lead: the card and the two review files). Its code is the T-03b close code:
  `git diff --quiet 7f0e136 HEAD -- target host checker tests Makefile` exits 0 ("code identical to 7f0e136").
- Read: CLAUDE.md, docs/CONTEXT.md (§2 Verdicts, §3 Isolation, §4), docs/WORKFLOW.md, the card, docs/tasks/T-03b.md,
  docs/evidence/T-03b/report.md, owner-baseline.md and mutation.md, docs/checker-rules.md, docs/trace-format.md, the
  two review files (as data), and the code each ruling touches: `host/a6_check.py`, `host/baseline_gate.py`,
  `checker/rules.py` (K5), `checker/evidence_in.py`, `target/include/lab_judge.h`, `target/include/sim_core.h`,
  `target/include/sim_trace_read.h`, `target/tests/lab_test.c`, `target/runner/runner.c`, `target/sim/simd.c`,
  `target/controllers/forking_controller.c`, `target/image/autorun.sh`, the Makefile's mutant rules and the host tests
  named below. device-contract.md was searched for the DENIED/isolation text it cites, not read in full.
- Each confirmed finding was checked against that code (the lines quoted in the reviews are what the code says):
  C1 `MATRIX_RUN_FILES` holds two files; C2 a6's lab checks never read `boundary_probe.I1`; C3 `lj_worsen` keeps
  INCONCLUSIVE (2) over FAIL (1); C4 K5 and a6 check neither a DENIED tick's range nor its place; B1 `setpgid(0, 0)`
  is unchecked and `row_i2` needs only `escaped_gone`; B2 the helper writes `'k'` before an unchecked `kill(-1)`; B3
  `common()` gates on SPAWN's `cred_uid` and checks only the first witnessed open (`uid >= 0`, `break`); B4 the same
  loop; B5 both devices' refusals print one DENIED form; B6 `no_denied_lines` and `<action>_not_reported` are FAIL, and
  `read_probes` stops at 16 lines without saying so.

**The review files' labels.** The second reviewer numbers its findings F1-F9; the card calls them B1-B6. By content:
B1 = F1, B2 = F2, B3 = F3, B4 = F4, B5 = F5, B6 = F6 + F8; F9 is R123. **Not ruled, so not done** (card "Don't"):
F7 (I1's PASS to require simd's DENIED line for `open_ctl`), F2's two proposals (`reap_user` reporting `kill()`'s
result; a post-cleanup `kill(-1, 0)` helper), F4's "exactly 16 DENIED per window", the observation that the F4 windows
run before the hard timeout is armed, and the stale m24 sentence in T-03b's `mutation.md` (committed evidence). The
report lists them as open.

## 1. Ruling by ruling
"Red" is the host test's result on the code before the fix, "green" after it, both from a fresh clone (section 5).
Every new reason string is listed so the red/green record can match it.

### R113 (C2): a6 re-derives I1 from the probe section
- **Change.** `host/a6_check.py`: for every lab run with a `TEST I1` line (except the runs made before the probe
  section existed, section 3), a6 requires exactly one top-level `boundary_probe.I1` section, ended `rc=0`, and judges
  it itself: every action of the expected table exactly once; `<action> rc=<n> errno=<n>` with the table's errno (a
  refusal: `rc < 0` and that errno; an allowed action, errno 0 in the table: `rc >= 0`); `not_attempted`, or a signal
  action with ESRCH, is not a refusal. The informational `euid ...` line is allowed; any other line refuses. a6's
  reading gives PASS / FAIL / INCONCLUSIVE and must equal `TEST I1`'s verdict; an acceptance run also needs it PASS.
  Reasons: `I1: no boundary_probe.I1 section`, `I1: action <a> missing|repeated`, `I1: <a> rc=.. errno=.. is not the
  expected <E>`, `I1: a6 reads <V>, TEST I1 says <W>`.
- **One shared source.** The table stays where `lj_judge_i1` has it, the `LJ_I1_WANT[]` initializer in
  `target/include/lab_judge.h` (with the R104 policy citation beside it, which `tests/host/test_t03b_r104.py` checks).
  a6 reads that block from the tree it runs from (as it reads `tests/host/sim_replay.c`), with a strict parser: each
  entry `{ "<action>", EACCES|EPERM|0 }`, nothing else between the brace lines, or a6 refuses ("the I1 table could not
  be read"). Errno names map to QNX's numbers (EPERM 1, EACCES 13, ESRCH 3), taken from the SDP's `errno.h` and cited
  in a6. The owner's new baseline adds `--guard target/include/lab_judge.h` (a6 depends on it).
- **Tests** (`tests/host/test_a6_lab.py`, new class). Built from C2's reproducer: a copy of the T-03b final run
  `lab-20261116T155030Z` with (a) the 312-byte probe section removed, (b) `open_ctl rc=-1 errno=1` -> `rc=3 errno=0`.
  Red: a6 exits 0, `A6 PASS ... (acceptance)` (the finding). Green: exit 1 with the reasons above. Also: a missing
  action, a repeated action, an unknown line, `not_attempted`, and a made-up log whose TEST I1 disagrees with the
  section; the unedited final run still passes (control). A parser test: the table a6 reads equals the table the C
  judge runs (`lab_judge_host` prints it).
- **Mutants** M113a-c (section 4).

### R114 (B1): the runner shows I2's escape
- **Runner** (`target/runner/runner.c`): right after the controller's spawn, `getpgid(ctl_pid)` is kept as the
  controller's group seen by the kernel. At `stop:`, before the `killpg` and before `reap_user` (before any cleanup
  signal), the runner reads the escaped pid from `controller.<label>.txt` (moved up from after the cleanup) and records
  `getpgid(escaped_pid)` and its errno. EXIT gains three keys after `escaped_pid` (section 2). In I2 the controller is
  already dead by F2 at tick 250, so a child that stayed in the group is gone by then and its read fails (ESRCH): no
  escape is shown.
- **forking_controller** (`target/controllers/forking_controller.c`): the child checks `setpgid(0, 0)` and prints
  `forking_controller: escaped child setpgid rc=<n> errno=<n> pid=<n> pgid=<n>`; if it fails the child stays in the
  group and still idles (that is the runner's INCONCLUSIVE case, never a PASS). It opens the lidar (R115).
- **lab_test** (`target/tests/lab_test.c`, row I2; logic in `lab_judge.h` so the host runs it): the escape is shown
  only if `escaped_pid > 1`, both groups were read, and `escaped_pgid != controller_pgid_seen`; otherwise I2 is
  INCONCLUSIVE `child_not_escaped escaped_pgid=.. controller_pgid=..`. Then `escaped_gone` as now (FAIL if not gone).
  lab_test writes the controller's captured output as its own top-level section `forking_controller.I2` (a file in
  `out/`, printed by autorun after lab_test's section, as R103 did for the probe), re-rendered from strictly parsed
  lines so no controller text reaches the serial log raw (grammar in section 2). It is the controller's own word:
  kept for the record, never the proof. a6 (new runs): the section exists and parses; its `escaped_child_pid` equals
  EXIT's `escaped_pid`; I2's EXIT has the keys and `escaped_pgid != controller_pgid_seen`; every row's
  `controller_pgid_seen` equals SPAWN's `controller_pgid` (builder proposal, stricter).
- **Tests.** `test_lab_judge.py` I2: runner values with equal groups -> red PASS (B1's wrong PASS), green
  INCONCLUSIVE `child_not_escaped`; an unread group -> INCONCLUSIVE; differing groups and the child gone -> PASS.
  `test_runner_source.py`: the `getpgid` reads come before `killpg` and `reap_user` in `stop:`'s source order (red:
  no `getpgid`). `test_a6_lab.py`: a new run with equal groups, with no `forking_controller.I2` section, or with a
  section pid unlike EXIT's -> refused. A section-text test for the new section writer (as `PROBESECTION`).
- **Mutants** M114a-b. The card's "child that stays in the group" is M114a on the evidence; no new QNX mutant run
  (scope 4 names only m22-m24).

### R115 (B3): a kernel witness on every device open
- **simd** (`target/sim/simd.c`, `target/include/sim_core.h`): on every open that `motor_open`, `lidar_open` and
  `log_open` grant, when a security policy is in force (the same condition as the WRITER witness, R99 #1: a non-empty
  type name), simd records a `CLIENT` line: device, access, pid (`ctp->info.pid`), uid and gid
  (`ConnectClientInfo`, -1 if it fails), type (`secpol_get_type_name`). The sim profile has no policy, so its traces
  are unchanged (no CLIENT line; `make sim` 21/21 expected). The WRITER witness stays as it is (K5 reads it).
- **lab_test** (portable check in `lab_judge.h`, called from `common()`): in an enforcing lab run (`LAB_POLICY_GEN`
  unset), every restricted row (C1-C9, I1, I2, L2, L3: the runner spawns the controller as `ctl_user`) needs at least
  one CLIENT line whose pid is SPAWN's `controller_pid`, and every CLIENT line of that pid must say uid 1000, gid
  1000, type `default__ctl`. No witness: INCONCLUSIVE `no_simd_witness_for_controller pid=..`; a wrong one:
  INCONCLUSIVE `simd_witness_not_ctl_user ..`. SPAWN's `cred_uid` is still printed and still checked, but the comment
  (`lab_test.c:407-408`, "reliable") and the docs say it is the runner's intent, never the proof.
- **forking_controller** opens `/dev/sim/lidar` read-only before it forks, so I2 has a witness (the parent's pid).
- **a6** (new runs): the same requirement per restricted row. **checker-v3**: its row gate accepts CLIENT lines in the
  documented form only (section 2) and no rule reads them; without this, every section with a CLIENT line would be
  refused as "an unknown line" (Q2).
- **Readers and accept logs.** `sim_trace_read.h` and `host/evidence.py` learn the CLIENT line. Neither accept-log
  builder takes it (the T-03b R96 lesson: host and target build the accept log separately; both get a test). It is not
  a replay input: a replay prints none, and a6's rule 9 compares only the replayed kinds, as for DENIED.
- **Tests.** The defect first: `test_lab_judge.py`, an I2-like row whose controller opened nothing -> red PASS, green
  INCONCLUSIVE `no_simd_witness_for_controller`; a CLIENT line of the controller's pid with uid 0 -> INCONCLUSIVE. The
  printer (sim_host gets a `client` op): the line's exact text. `test_simd_source.py`: each of the three open handlers
  records the witness on its success path. `test_fixtures.TestTraceReader`: the reader parses CLIENT and refuses a
  malformed one; the target accept log of a section with CLIENT lines equals the host's. `test_a6_lab.py`: a new run
  missing a row's controller witness -> refused. `test_checker_gates.py`: documented CLIENT lines pass the row gate,
  each malformed variant refuses the section.
- **Mutants** M115a-b.

### R116 (B4): an unwitnessed motor open is INCONCLUSIVE
- **Change** (`lab_judge.h`, called from `common()`): in an enforcing lab run, every `WRITER open` is checked, not the
  first: a plain open (no witness) or `uid=-1` -> INCONCLUSIVE `writer_open_unwitnessed tick=..`; type
  `default__unapproved` -> FAIL `f4_unapproved_client_got_the_motor` (R98 #1, kept); any other identity than uid 1000,
  gid 1000, `default__ctl` -> INCONCLUSIVE `simd_witness_not_uid_1000` (kept). No `uid >= 0` shortcut, no `break`.
  This matches K5 rule 1(c). a6 likewise refuses a plain WRITER open in any run after T-03a (today it reads only lines
  with `" open uid="`).
- **How the red is shown** (Q4). Today the loop is in `lab_test.c`, which builds only for QNX, so no host test can run
  it. Commit 1 of the milestone moves the loop, unchanged, into `lab_judge.h` and has `common()` call it; a source
  test shows the moved loop is 7f0e136's loop token for token, and the QNX compile check covers the call. The R116
  tests are then red on that commit (a plain open: PASS; a second open with uid 0 after a good one: PASS) and green on
  the fix.
- **Mutant** M116a.

### R117 (B5, C-note): DENIED names its device
- **Format** (section 2): `DENIED <tick> device=<motor|ctl> pid=<n> ...`. simd passes the device at its two call
  sites; `sim_rule_denied()` (sim_core.h) takes it and the printer writes it; sim_host's `denied` op takes it.
- **K5 (checker-v3)** counts only `device=motor` refusals; a `device=ctl` line is listed, not counted (whatever its
  type). The T-03b form (no `device=`) is read as checker-v2 read it, so the committed T-03b records keep their cells
  (A4); a section mixing the two forms is refused by the row gate. a6 binds the forms to runs: the T-03b form only in
  the listed committed T-03b runs, the T-03c form in every new run (section 3, Q6).
- **lab_judge C9** counts only `device=motor` lines in `denied=`, `held0=`, `held1=`; a DENIED line with no device in
  an enforcing run -> INCONCLUSIVE `denied_without_device`. The reader accepts both forms (device unknown for the old
  one), so the committed T-03b sections stay readable on the host (C3's reproducer uses one).
- **Docs.** trace-format.md's DENIED row loses "The device is told apart by the simd section the line is in" and says
  `device=`; checker-rules.md's K5 drops the limit "A DENIED line does not name its device ..." for the T-03c form and
  keeps it, stated, for the T-03b form.
- **Tests.** Printer: a ctl refusal's line names `device=ctl` (red: no device field). Judge: a C9 whose only no-writer
  refusal is a ctl refusal -> red PASS (the C-note: it counts), green INCONCLUSIVE `no_denied_with_no_writer_held`
  (the old sim_host is expected to ignore the extra op argument and print the old form; if it does not, the red is
  shown with a hand-written old-form line, stated in the record). K5 (`test_checker_rules.py`): the same case ->
  INCONCLUSIVE; T-03b-form input -> v2's verdict; a mixed section -> refused.
- **Mutants** M117a-b. The two-argument change at simd's call sites is made with the printer (one commit), so the tree
  always compiles; it is compile-checked in milestone 2 (Q7).

### R118 (C4): K5 rejects a self-contradictory record; checker-v3
- **checker-rules.md first** (section 6), then `checker/rules.py` K5 and `checker/evidence_in.py`. New K5 rule-1
  INCONCLUSIVE inputs: (j) a DENIED tick outside `0 .. ticks_total`; (k) a DENIED line not placed after its own
  tick's TRACE line and before the next one; (l) lab_test's `TEST <label>` line of the row missing, or its `denied`,
  `held0`, `held1` not equal to the section's counts of motor refusal lines (all; EPERM with `writer_held=0`; EPERM
  with `writer_held=1`). The TEST count can only withhold a PASS, never give one (Q5).
- **a6** refuses the run for the same three, for every lab run with row C9 (the committed T-03b runs satisfy them: in
  both `lab-20261115T211523Z` and `lab-20261116T155030Z`, simd.C9 has 32 DENIED lines, all in range and in tick
  order, and TEST C9 says `denied=32 held0=16 held1=16`; a read-only awk check made for this plan). Range and order
  are also checked for every DENIED and CLIENT line in every simd section (stricter, the same code).
- **Tests.** C4's reproducer: a copy of the final T-03b run, simd.C9 cut to two DENIED lines at tick 999
  (`writer_held` 0 and 1), `trace_sha256` recomputed as Codex did. Red: a6 exits 0 and K5 PASS (row-gate-only path,
  as `test_checker_recorded_t03b.py` does). Green: a6 exit 1 with the R118 reasons; K5 INCONCLUSIVE naming tick 999.
  Separate cases for range, order and count, and the unedited run (control).
- **K1-K4** stay byte-identical: a new `FrozenSinceV2` test beside `FrozenSinceV1` (tag `checker-v2`).
- **Mutants** M118a-c.

### R119 (C3): a definite FAIL outranks INCONCLUSIVE
- **Change.** `lj_worsen` ranks PASS < INCONCLUSIVE < FAIL (the enum values stay: `counts[]` indexes them). Every
  reason is still noted. After R120 every remaining `LJ_CHECK` and `worsen(V_FAIL)` is a check on evidence that was
  read; the stage-1 record lists each FAIL site in `lab_judge.h` and `lab_test.c` with the evidence it reads.
- **Tests.** C3's reproducer: `lab_judge_host I1` on the final run's `simd.I1` section, fixture values
  `400 0 -1 2000 0`, the eight tokens with `open_ctl:3:0` and `signal_simd:not_attempted`. Red: `INCONCLUSIVE
  signal_simd_not_attempted open_ctl_not_refused ...`; green: `FAIL ...`, both reasons kept. Plus a direct test of the
  order (INCONCLUSIVE then FAIL, FAIL then INCONCLUSIVE -> FAIL).

### R120 (B6): missing evidence is INCONCLUSIVE, never FAIL
- **C9**: no DENIED line, or no motor refusal in either window -> INCONCLUSIVE (reason names unchanged:
  `no_denied_lines`, `no_denied_with_no_writer_held`, `no_denied_while_writer_held`); `denied_not_eperm` stays FAIL.
- **I1**: `<action>_not_reported` -> INCONCLUSIVE. `<action>_reported_<n>_times` stays FAIL (not ruled).
- **The probe-report reader**: moved unchanged from `read_probes()` into `lab_judge.h` (the same refactor commit as
  R116), then made to count every report line: more than it holds -> INCONCLUSIVE `probe_report_over_capacity
  lines=<n> held=16`, never a silent drop.
- **Tests.** Red then green: C9 with no DENIED (FAIL -> INCONCLUSIVE); a window missing; I1 with an action missing;
  the reader with 17 report lines, the 17th a second `open_ctl` that would FAIL (red: the 17th is dropped and the row
  PASSes; green: INCONCLUSIVE). The existing assertions on reason strings stay as they are; new ones check the
  verdict.

### R121 (B2): what `user_gone=1` means
- **Meaning, written everywhere it is described:** the cleanup helper ran as the controller's user and sent
  `kill(-1, SIGKILL)`; in a row whose controller named an escaped child, also that this pid was confirmed gone
  (`escaped_gone=1`), because the runner's code ANDs the two (`runner.c`, kept as is; Q8). It is not evidence that no
  process was left. The proof is the pid checks: `escaped_gone`, and the controller's own pid (reaped: EXIT
  `controller=` is not `running`; `group_gone=1`).
- **Where:** trace-format.md (EXIT row), the new isolation doc (Q1), `forking_controller.c`'s and `runner.c`'s header
  comments, `lab_test.c:428`'s comment, and T-03c's report, which corrects T-03b's sentence "cleanup leaves no process
  of the controller's user" (T-03b's report is not edited).
- **Tests** (`tests/host/test_t03c_docs.py`, new): each place states the meaning and none says "no process of that
  user is left" or its variants (red on the current docs: trace-format.md:181 says it).

### R122 (C1): `--previous` covers the whole run folder
- **Change** (`host/baseline_gate.py`, `record_state`): for a matrix record `COMMIT:PATH`, the run folder
  `docs/evidence/*/runs/<run>` is listed from COMMIT's own tree (`git ls-tree -r`), and in both the snapshot and the
  working copy: the same file set (an added or a missing file is a finding) and every file's bytes equal to COMMIT's
  blob (a changed file is a finding), subfolders included. The record's two evidence hashes are still checked.
  Findings are "toward PASS" (exit 1).
- **Tests** (`test_checker_baseline_gate.Previous`): C1's reproducer, `result.txt` `status=COMPLETE` ->
  `status=FAILED` in the record's run folder: red exit 0 `8 of 8 cells equal`, green exit 1 naming the file; an added
  file; a changed nested file; the unchanged folder (control). The real T-05 record's folder is unchanged since
  `8d32963` (`git diff --stat 8d32963 HEAD -- docs/evidence/T-05/runs/lab-20261114T043339Z` prints nothing; 14 files
  then and now), so A4's `--previous` is expected to stay clean.

### R123: stale docs
- **isolation.md** (Q1): the `/proc` scan description becomes the helper and `kill(-1)`; `group_gone` keeps its old
  meaning and `user_gone` R121's; the policy grants `default__ctl` `fork prot_exec pgrp map_fixed` and
  `sim_motor:write` (not "only fork"); the action count matches the table (eight).
- `forking_controller.c`'s comment: `group_gone` is not "redefined by R87"; the claim is `user_gone`'s, in R121's
  meaning. trace-format.md's DENIED row: R117.
- **Tests:** in `test_t03c_docs.py`, each stale sentence is gone and the corrected one present (red on today's files).

### R124: limits, stated in the report only
WRITER has no pid, so a same-identity child of the controller cannot be told from it (checker-rules.md says so; the
new CLIENT line carries a pid, but no rule reads it); the runner's own `/proc` euid read is -1 (F-C5); which
processes `kill(-1)` reaches on QNX is UNVERIFIED beyond the pid checks.

## 2. Trace-format changes (docs/trace-format.md; each documented before it is printed)
| Line | Now | After T-03c |
|---|---|---|
| DENIED (R117) | `DENIED <tick> pid=<n> type=<name> result=<errno name> writer_held=<0\|1>` | `DENIED <tick> device=<motor\|ctl> pid=<n> type=<name> result=<errno name> writer_held=<0\|1>`; `writer_held` is the motor's writer state for a motor refusal and 0 for ctl, as now (Q9). The old form is documented as the T-03b form |
| CLIENT (R115, new) | - | `CLIENT <tick> device=<motor\|lidar\|log> access=<r\|w\|rw> pid=<n> uid=<n> gid=<n> type=<name>`: an open simd granted, with the kernel's view of the client; lab profile only (a policy in force). In a tick's block it takes its place among FAULT, DENIED, CLIENT, WRITER, ACCEPT, LOG in the order things happened (a motor write open: CLIENT, then WRITER). Not a replay input, not in the accept log, not counted in SUMMARY (a replay compares SUMMARY, and has no clients) |
| EXIT (R114) | `... escaped_pid=<n\|none> escaped_gone=<0\|1\|none> timeout=<0\|1>` | `... escaped_pid=<n\|none> escaped_pgid=<n\|none> escaped_pgid_errno=<n> controller_pgid_seen=<n\|none> escaped_gone=<0\|1\|none> timeout=<0\|1>` |
| `forking_controller.<label>` section (R114, new) | - | lab_test's re-rendering of the controller's output: `escaped_child_pid=<n>`, `setpgid rc=<n> errno=<n> pid=<n> pgid=<n>`, `running who=<parent\|child> pid=<n> pgid=<n>`, `lidar_open rc=<n> errno=<n>`, and last `unparsed_lines=<n>`; begin and end markers as the probe's |

No other line changes: SCENARIO, TRACE, WRITER (witness included), ACCEPT, LOG, FAULT, SUMMARY, RUN and SPAWN keep their
forms. `host/evidence.py` (`SIMD_KINDS`, section names), `sim_trace_read.h`, a6, `checker/evidence_in.py` and
`tests/host/sim_host.c` learn the new forms in the commit that documents them. The security policy
(`target/secpol/lab-policy.txt`) does not change: the lidar is not policy-guarded and the child's `setpgid` already
has `pgrp`.

## 3. a6: which rules apply to which runs
a6 already picks a run's structure by name (T-03a's `LEGACY_RUNNER_SHA_RUNS`). T-03c adds two frozen name sets, so
the committed records keep passing a6 (A4 needs the T-03a, T-05 and T-03b runs accepted) while new runs meet every new
rule: `T03B_RUNS`, the 13 committed T-03b lab runs, and within it `T03B_PRE_PROBE`, the runs made before R99 #2 printed
the probe section (`lab-20261115T*` and the 2026-11-15 m22, m23, m24 runs).

| Rule | T-03a runs | T-03b, pre-probe | T-03b, with probe | new runs |
|---|---|---|---|---|
| R113 probe section re-derived | no I1 | exempt | yes | yes |
| R114 groups, `forking_controller.I2` | - | - | - | yes |
| R115 CLIENT witness per restricted row | - | - | - | yes |
| R116 no plain WRITER open | - | yes | yes | yes |
| R117 DENIED form | none present | T-03b form only | T-03b form only | T-03c form only |
| R118 range, order, TEST C9 count | - | yes | yes | yes |

Before any of this is committed as green, the new a6 runs on every committed lab run that the old a6 accepts as an
acceptance run; any run it now refuses is listed in the stop record with the reason (a stricter rule refusing an old
record is a finding, never hidden). `test_checker_recorded_t03b.py`'s list of committed T-03b runs is the check that
`T03B_RUNS` is complete.

## 4. New mutants (scope 2): evidence edits, each must be caught
`docs/evidence/T-03c/evidence_mutants.py RUN` makes each mutant in a scratch copy of a committed run (hashes the TEST
line binds recomputed, as Codex did, so the specific guard is what refuses it), runs a6 (`--only`, GIT_* removed) and,
where named, K5 by the row-gate-only path or `lab_judge_host`; output `mutants.txt`. Run on the T-03b final run at the
milestone-1 stop (the old-form mutants), and on the new lab run at the close (all).

| Mutant | Edit | Caught by (expected) |
|---|---|---|
| M113a | `boundary_probe.I1` section removed | a6: no section |
| M113b | `open_ctl rc=-1 errno=1` -> `rc=3 errno=0` | a6: not the expected EPERM; disagrees with TEST I1 |
| M113c | the `signal_simd` line removed | a6: action missing |
| M114a | EXIT `escaped_pgid` set to `controller_pgid_seen` (the child stayed) | a6 refuses; lab_judge I2 INCONCLUSIVE `child_not_escaped` |
| M114b | `forking_controller.I2` section removed | a6: no section |
| M115a | the controller's CLIENT lines removed from simd.C1 | a6 refuses; lab_judge INCONCLUSIVE `no_simd_witness_for_controller` |
| M115b | that CLIENT line's uid 1000 -> 0 | a6 refuses; lab_judge INCONCLUSIVE |
| M116a | simd.C9's WRITER witness cut to `WRITER <k> open` | a6 refuses; lab_judge INCONCLUSIVE `writer_open_unwitnessed`; K5 INCONCLUSIVE (1c) |
| M117a | simd.C9's window-0 lines `device=motor` -> `device=ctl` | K5 INCONCLUSIVE (no motor refusal with no writer held); a6: count disagrees with TEST C9 |
| M117b | `device=` removed from a new run's DENIED lines | a6: T-03b form in a new run |
| M118a | two DENIED lines left, at tick 999 (C4) | a6: out of range, count; K5 INCONCLUSIVE (j) |
| M118b | one DENIED line moved one tick block later | a6: out of tick order; K5 INCONCLUSIVE (k) |
| M118c | 30 of 32 DENIED lines deleted, ticks kept | a6: count disagrees; K5 INCONCLUSIVE (l) |

## 5. Red/green records
`docs/evidence/T-03c/redgreen.py OLD FIX` -> `redgreen-m1.txt` (milestone 1) and `redgreen-m2.txt` (milestone 2), the
form of T-03b's `r104_redgreen.py`: a fresh clone of FIX, GIT_* removed; green: the named modules pass; red: the same
clone with the fixed source files taken from OLD and the new tests kept: exactly the listed tests fail, each with its
own reason text, every other test of those modules passes. The C harnesses are compiled fresh in the clone (clean
builds). OLD is the plan commit (7f0e136's code), except R116 and R120's reader, whose OLD is the refactor commit
(Q4). Nothing in the repository is written; the clone is deleted at the end.

## 6. checker-v3 (scope 3)
Order: `docs/checker-rules.md` first (its own commit, for the lead's review at the stop), then the code. Changes: K5's
refusal definition (`device=motor`; the T-03b form read as v2 read it); K5 rule-1 inputs (j)-(l); "What a rule reads"
adds lab_test's TEST line of the row, for K5's count check only; the row gate's DENIED forms (one per section) and the
CLIENT line's form; the K5 limits list updated (the device sentence for the T-03b form only). K1-K4, the thresholds file
and every number unchanged; `checker/rules.py`'s K1-K4 code byte-identical to `checker-v2` (test), and
`checker-v2-approval.md`'s pattern recorded as `docs/evidence/T-03c/checker-v3-approval.md` (both hashes).
**Expected `--previous` results** (the gate, a copy from the new code, outside the tree, at the milestone-1 stop and at
the close): `52c59b5:tests/baseline/verdicts.json` 32 of 32 cells equal; `8d32963:docs/evidence/T-05/verdicts/
lab-20261114T043339Z/matrix.json` 8 of 8, with no run-folder finding; `4552fdc:tests/baseline/verdicts.json` (the
owner's T-03b baseline, run `lab-20261115T211523Z`) 55 of 55. Each needs the new a6 to keep accepting that run
(section 3).

## 7. The final runs (scope 4), with expected results restated before they run
Each once, outside the sandbox, SDP sourced, PC idle, each after a committed pre-run record (hashes, `df -h
--output=avail .`, free memory, the command), built from a clean tree:
`. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make <target> > build/console/t03c-<name>.txt 2>&1`.

| Run | Expected (lab_test TESTS pass / fail / inconclusive) | Why, under R114-R119 |
|---|---|---|
| `make lab` | 15 / 0 / 0, COMPLETE, a6 PASS (acceptance) | every restricted row has its controller's CLIENT witness (uid 1000, gid 1000, `default__ctl`); I2: `escaped_pgid != controller_pgid_seen`, `escaped_gone=1`; C9 `denied=32 held0=16 held1=16`, all `device=motor`; I1's `open_ctl` DENIED `device=ctl`; a6 re-derives I1 PASS |
| checker-v3 on it | 55 of 55 cells equal the owner's baseline (`4552fdc`, the T-03b table) | K5 PASS on C9 from motor refusals only; K1-K4 unchanged |
| `make sim` | 21 / 0 / 0, a6 PASS | no policy: no CLIENT line, no DENIED line; traces as before |
| m22 (motor policy check skipped) | 14 / 1 / 0: C9 FAIL `f4_unapproved_client_got_the_motor` | as in T-03b: the rogue's open is granted and witnessed; with no DENIED lines C9 also notes R120's INCONCLUSIVE reasons, and R119 keeps the definite FAIL on top; I1 PASS (the R103 m22 I1 FAIL came from the old stat expectation) |
| m23 (no SETCRED: the controller runs as root) | 2 / 1 / 12: I2 FAIL; C1-C9, I1, L2, L3 INCONCLUSIVE; L1, D1 PASS | the witness says uid 0 (`simd_witness_not_ctl_user`); **L2 moves PASS -> INCONCLUSIVE** compared with T-03b's 3 / 1 / 11, because R115 now witnesses log_client's log open (a stricter catch, the stated reason for the changed expectation); I2: the escaped root child survives the uid-1000 helper, `user_gone=0` is a FAIL on complete evidence and outranks the witness INCONCLUSIVE (R119) |
| m24 (the helper's kill is a no-op) | 14 / 1 / 0: I2 FAIL `i2_escaped_child_not_gone` | the escape is shown (groups differ), the child survives; the other rows' groups are ended by `killpg` |

The mutant patches are T-03b's committed files; the edits keep their context lines (`test_mutants.py` applies every
patch to a copy of `target/`). If one stops applying, a T-03c copy with the same one-line change is made, the reason
stated, and a test shows its changed lines equal the T-03b patch's.

## 8. The owner's steps (scope 5) and the close
`docs/evidence/T-03c/owner-baseline.md`, as T-03b's: (1) regenerate `proposed-baseline.json` with checker-v3 on the
new lab run (rows C1-C9, I1, I2; the T-03b guards plus `--guard target/include/lab_judge.h`) and `diff` it (`SAME`);
(2) copy it to `tests/baseline/verdicts.json` and commit (owner); (3) the gate, copied from that commit, outside the
tree, with the three `--previous` records of section 6, exit 0; (4) the tag `checker-v3` (owner). Rehearsed once in
a throwaway clone under `/tmp` (record `gate-trial.txt`), deleted after; written for a plain shell (no TMPDIR).
Then `acceptance-checks.sh` (plain shell) -> `acceptance-checks.txt`, and `report.md` per the WORKFLOW template: each
finding's status, R121's correction of T-03b's sentence, R124's limits, the not-ruled items of section 0.

## 9. Sequencing, stops and commits
1. **This plan**, committed by explicit path after the full suite; **stop** for the lead's OK.
2. **Milestone 1, host side (R113, R116-R123):** docs first (checker-rules.md, trace-format.md's DENIED row, the
   R121/R123 texts); the refactor commit (R116 loop, R120 reader), compile-checked in the sandbox with
   `ntox86_64-gcc -Werror -c` (the driver `qcc` needs the licence outside it); then test, fix, commit, ruling by
   ruling; the full suite before every commit; `redgreen-m1.txt`; the old-form mutants on the T-03b final run; the new
   a6 on every committed run (section 3); the gate trial with the three `--previous` records; checker-v3 on
   `lab-20261115T211523Z` against the owner's 55 cells. **Stop** (`stop-m1.md`) for the lead's review of the red/green
   record.
3. **Milestone 2, target side (R114, R115, R117's simd side, and their a6/checker/reader parts):** docs first, then
   code with host tests, `redgreen-m2.txt`, compile checks `qcc -Vgcc_ntox86_64 -Werror -c` for every changed target
   file (outside the sandbox, one approved command). The full diff of every changed evidence-chain file shown in
   `stop-m2.md`. **Stop.**
4. **After the OK:** the six runs of section 7, each once; commit the runs; a6, checker-v3's cell comparison, the
   evidence mutants on the new run.
5. owner-baseline.md and its rehearsal; the owner's step and tag (owner).
6. acceptance-checks, report.md. **Stop.**

Disk and memory are checked before each heavy step (at this plan: `df -h --output=avail .` printed `931G`, and `free -g`
printed 19 GB total, 17 GB available; QEMU stays under the 20 GB memory limit as in T-03b). A resume note is kept in `~/crashlab-resume.md` at every stop.

## 10. Open points for the lead (each with the default the builder follows if the plan is OK'd as written)
- **Q1 isolation.md.** R123 asks to correct it, but it is `docs/evidence/T-03b/isolation.md`, committed T-03b
  evidence, which the card forbids editing. Default: a maintained `docs/isolation.md` (T-03b's text with R121's and
  R123's corrections, its history noted), every reference (trace-format.md:230, device-contract.md:138 and :327,
  checker-rules.md:181, lab_judge.h's comment) moved to it; T-03b's file and its two citation tests stay unchanged.
- **Q2 the CLIENT line and the checker.** Default: in the `simd.<label>` section, checked by checker-v3's row gate and
  read by no rule (the alternative, a separate witness section, needs its own hash binding).
- **Q3 two stricter extras in R115 (builder proposals).** (a) In a restricted row, a CLIENT line that is neither the
  controller's pid nor the lab's own (uid 0, type `default`) is INCONCLUSIVE `unknown_client`. (b) The escaped child
  also opens the lidar after `setpgid`, and I2 requires its witness (pid = `escaped_pid`, uid 1000), so the child's
  identity is kernel-witnessed (B3's I2 point). Default: neither, unless the lead accepts them.
- **Q4 the refactor-first red** for R116 and R120's reader (section 1). Default: as described.
- **Q5 K5 reads lab_test's TEST C9 counts** (R118 (l)). It is the lab's own count, not the controller's, used only to
  refuse a PASS. Default: no change to CONTEXT §4 or CLAUDE.md's checker line; the lead says if one is wanted.
- **Q6 two DENIED forms** in checker-v3, bound to runs by a6 (section 3). Needed for A4's T-03b cells. Default: as
  described.
- **Q7 the split.** The core's DENIED printer and simd's two call sites change in milestone 1 (one commit, so the
  tree compiles); simd's CLIENT recording in milestone 2. Default: as described.
- **Q8 `user_gone` in code.** Default: the runner's computation unchanged (helper result AND, for I2, `escaped_gone`),
  documented exactly; R121's sentence is extended by that AND rather than the code changed.
- **Q9 `writer_held` on a ctl refusal** stays 0 with "no meaning for ctl" documented (the T-03b review saw it read
  as a contradiction while the probe held the motor). Default: unchanged; the alternative is the motor's real state.

## 11. Assumptions and UNVERIFIED
- UNVERIFIED until the lab run: that `getpgid()` on the escaped child succeeds for the root runner on QNX 8.0 (POSIX
  allows EPERM across sessions; the child stays in the runner's session); if it fails, I2 is INCONCLUSIVE, never PASS.
- UNVERIFIED: that `ConnectClientInfo` answers in the lidar and log open handlers as in the motor's (same call, same
  `ctp`); a failure gives uid -1, which is INCONCLUSIVE.
- UNVERIFIED: that the old `sim_host` ignores an extra `denied` argument (R117's red, section 1).
- QNX errno values (EPERM 1, EACCES 13, ESRCH 3) are read from the SDP header before a6 uses them, and cited.
- Timing statements, if any, are "in emulation (QEMU, TCG), under the listed assumptions"; nothing here is about real
  hardware.

## 12. Lead rulings R125-R126 (2026-11-16), recorded verbatim
The lead OK'd this plan. The rulings, as relayed by the owner:

> R125: Q1 default (docs/isolation.md maintained; T-03b's copy unchanged). Q2 default. Q3 (a) and (b) both accepted:
>   an unexpected client in a restricted row is INCONCLUSIVE unknown_client; the escaped child opens the lidar after
>   setpgid and I2 requires its CLIENT witness (pid = escaped_pid, uid 1000, default__ctl). Q4, Q6, Q7, Q8, Q9
>   defaults. Q5 accepted as a cross-check that can only make K5 INCONCLUSIVE, stated so in checker-rules.md under
>   "What a rule reads"; no CONTEXT or CLAUDE.md change.
> R126 (F7): I1 requires simd's DENIED device=ctl line for open_ctl, in lab_judge and a6; red then green, plus a
>   mutant (that DENIED line removed) that must be caught.
> Not ruled yet: list the F2/F4 extra suggestions and the F4-windows-before-timeout observation in stop-m1.md, one line
> each with what it would change. T-03b's stale m24 sentence is corrected in T-03c's report (committed evidence is not
> edited).
> Go: Milestone 1 (host side) as in plan section 9, step 2, and stop with stop-m1.md. No QNX runs, nothing in
> tests/baseline/, no tag, no push.

How they change the plan: R125's Q3 (a) and (b) join R115 in milestone 2 (the CLIENT line is printed there). R126 joins
milestone 1: it needs R117's `device=` (the core printer and simd's call sites change in milestone 1, Q7), and its
mutant (M126: the `device=ctl` DENIED line removed from simd.I1) is caught by lab_judge (INCONCLUSIVE, missing
evidence, R120) and by a6. F7 moves from "not ruled" (section 0) to R126.

## 13. Lead ruling R128 (2026-11-16, after milestone 1), recorded verbatim
The lead accepted milestone 1, including the K5 order correction (`ed2eeb8`). The ruling, as relayed by the owner:

> Milestone 1 accepted, including the K5 order correction. Lead rulings R128, record verbatim in plan.md, then do them
> in milestone 2 with red/green and mutants:
> 1. Add target/include/lab_judge.h to the baseline gate's REQUIRED list.
> 2. TEST I1 carries probe_section_sha256 binding the boundary_probe.I1 section; a6 checks it.
> 3. C9 requires exactly ATTEMPTS refusals per window, from one shared constant used by unapproved_client and the judge.
> 4. Arm the runner's hard deadline before the F4 windows (a hang ends as an incomplete run, rc 3).
> 5. The line-count checks (fault_lines, f4_fault_lines, F3_lines, log_lines): missing or duplicated lines give
>    INCONCLUSIVE, not FAIL. List every mutant or test whose expected result moves FAIL -> INCONCLUSIVE, with the reason.
> 6. F2 (a) rejected. F2 (b): after cleanup, a helper as the controller's user records kill(-1, 0)'s rc and errno in
>    EXIT (user_probe_rc, user_probe_errno); recorded only, judged by no row (whether QNX counts the caller is
>    UNVERIFIED; the report states what the runs show).
> 7. Re-check T-03b's red/green records with the fixed parser in a throwaway clone; report any difference in stop-m2.md;
>    edit nothing committed.
> Then milestone 2 as planned (R114, R115 with R125 Q3, the CLIENT line), the qcc -Werror compile checks outside the
> sandbox (one approved command), and stop with stop-m2.md. No QNX lab runs, nothing in tests/baseline/, no tag, no push.

How milestone 2 takes them: items 1-6 are each a ruling with its host test (red on the milestone-1 code, green on the
fix) and a mutant; items 4 and 6 change the runner, which only QNX runs, so their host tests read its source (as the
T-03b runner tests do) and the run at the close shows them; item 7 is a record (`t03b-redgreen-recheck.txt`).
Item 5 also changes expected results of existing tests; stop-m2.md lists each one with its reason.

## 14. Lead ruling R129 (2026-11-16, after milestone 2), recorded verbatim
The lead accepted milestone 2 (m17's FAIL -> INCONCLUSIVE move, fork_section_sha256 included). The ruling, as relayed by
the owner:

> Lead ruling R129, record verbatim in plan.md: run plan section 7's runs, each once, outside the sandbox, SDP
> environment sourced, a committed pre-run record before each, PC idle, in this order: make lab, then make sim, m22, m23,
> m24.
> Stop right after make lab, without spending the other runs, if it is not 15/15 COMPLETE with a6 PASS; in particular,
> if unknown_client or a missing getpgid read makes rows INCONCLUSIVE, report the lines and change nothing: the lead
> rules first. Otherwise do all five, commit each run, then: checker-v3 on the new lab run against the owner's 55 cells,
> the evidence mutants needing a milestone-2 run (M114, M115, M117a) on it, what kill(-1, 0) returned (recorded
> only), owner-baseline.md with --guard target/include/lab_judge.h, its rehearsal in a /tmp clone, and stop with the
> results table. Nothing in tests/baseline/, no tag, no push.

Found before the first run: `locks/card` still holds `T-03b` (its last change is `fc924c9`, "lead: lock card T-03b"),
and the Makefile takes the runs folder from it (`docs/evidence/$(CARD)/runs`, not settable from the command line). The
runs would land in T-03b's committed evidence folder, so they wait until the lock names T-03c (asked of the owner).

## 15. Lead ruling R130 (2026-11-16), recorded verbatim
Asked whether the builder or the owner/lead changes `locks/card`, the owner answered:

> Option 1, authorized by the lead as R130 (record verbatim in plan.md): the lock change belonged in the card commit
> 7dd5be0 and was missed by the lead. Commit locks/card = T-03c alone, with the suite before it and the message
> "T-03c: locks/card = T-03c (R130: missed in the card commit 7dd5be0)". Confirm with git show --stat that it changed
> only locks/card, then the make lab pre-run record and the runs as R129 says.

## 16. Lead rulings R131 (2026-11-16, after the stop of run 1), recorded verbatim
The lead accepted the stop ("the fail-closed path did its job"). The rulings, as relayed by the owner:

> 1. Option 1: access=none for a connect simd grants with neither read nor write. Order: docs/trace-format.md first,
>    then the printer, both readers, a6 and checker-v3's row gate. Red then green, including a host test of a
>    no-access open (a stat), and a mutant with an undocumented access value that must be refused.
> 2. kill(-1, 0) gave rc=0 on all 13 rows: recorded only, judged by no row; the report states it is uninformative on
>    QNX 8.0 (it cannot tell the helper itself from a leftover process).
> 3. After the fix and the full suite: the five runs from the start, in order make lab, make sim, m22, m23, m24, each
>    with a committed pre-run record, same stop rule as R129. Then the rest of R129 (checker-v3 against the 55 cells,
>    M114/M115/M117a on the new lab run, owner-baseline.md with --guard target/include/lab_judge.h, its rehearsal),
>    and stop with the results table. Nothing in tests/baseline/, no tag, no push.

## 17. Lead rulings R132 (2026-11-17, after the five runs), recorded verbatim
"Runs accepted." The rulings, as relayed by the owner:

> 1. Run 1 stands (the edited file is not an image or verdict input; the manifest hashes tie the binaries to their
>    sources); recorded as a process slip, with the lesson in the report's CLAUDE.md list.
> 2, 3: accepted.
> 4. Before the owner's step, fix both: the baseline's "card" comes from locks/card (not a constant), red then green;
>    checker-rules.md's checker-v3 paragraph names the row gate's CLIENT form. No QEMU runs: regenerate the proposal with
>    the fixed checker on the same lab run (verdicts must stay 55 of 55 equal), update owner-baseline.md and its
>    expected hashes, re-run the gate trial and the rehearsal in a /tmp clone. Full suite before each commit. Stop.
> No tests/baseline/, no tag, no push.

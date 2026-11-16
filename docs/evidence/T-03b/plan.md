# T-03b plan: F4 (unapproved motor access), controller isolation and containment, the lab fixes, checker-v2

Builder session. Card: `docs/tasks/T-03b.md` (owner-approved, commit `4d5cc89`; plain-file mode `8679d7d`).
This card exercises **our own simulator's access control inside the QEMU emulator**: a security policy on the
simulated motor device, an isolation boundary around the controller-under-test, and cleanup of the processes it
starts. Every "refusal" below is our simulator refusing a deliberately-labelled test program; nothing here attacks
any real system.

## Model and session provenance (owner instruction, this session)
- Planning and the full read of the card, docs and code up to the plan were done on **Opus 5.5 / xhigh**.
- The session's model was switched **automatically from Opus 5.5 to Opus 4.8 after a safeguard flag**, mid-read.
  Everything from the plan onward (this file, Milestone 1, Milestone 2's code and host tests) is **Opus 4.8**.
  The report will record which model did which step. No Fable on any step (card "Don't"; WORKFLOW Fable notes:
  no Fable on F4, security policy or fault-injection work).
- **Neutral naming (owner instruction, this session).** In code, tests and docs the deliberate test programs are
  named neutrally, each still labelled a deliberate test program:
  - the second process the policy refuses (the card's "rogue"): **`unapproved_client`**;
  - the isolation probe (the card's "intruder", matrix row I1): **`boundary_probe`**;
  - the forking controller (the card's "escaper", matrix row I2): **`forking_controller`**.
  The card's own words ("rogue", "intruder", "escaper") are kept only when quoting the card; the files, types and
  trace labels use the neutral names. Mapping recorded here so the lead can follow it.

## Lead ruling R90 (owner away ~3 hours), recorded verbatim
> Card: docs/tasks/T-03b.md (owner-approved). Read everything the card lists first.
> Lead ruling R90 (owner away about three hours): write your plan to docs/evidence/T-03b/plan.md and commit it,
> then continue without waiting through Milestone 1 (scope 1: the lab fixes, host tests red then green, commit)
> and Milestone 2's code and host tests (scopes 2-4: F4, isolation, containment, the new rows and mutants),
> staying inside rulings R84-R89. Where the card leaves a choice open, take the stricter option, record it in
> plan.md as a question for the lead, and keep going. Record R90 in plan.md.
> Stop at the card's first stop: before any unsandboxed run, with the diffs listed in Sequencing step 3 ready for
> review. No QNX runs, no push, nothing in tests/baseline/, no CLAUDE.md. If anything beyond building and testing
> in the sandbox would need a permission prompt, stop there instead of waiting on it.

So: commit this plan; do Milestone 1 (scope 1) host-tested red→green and commit; do Milestone 2's code (scopes
2–4) with host tests; **stop at Sequencing step 3** (before any unsandboxed run) with the diffs ready. Milestone 3
(checker-v2, scope 5) has its own stop in the card (Sequencing step 5) and is **not** started this session.

## Lead ruling R91 (recorded verbatim; mid-card stop accepted)
> Mid-card stop accepted; good stopping judgement. Lead rulings R91, record verbatim in plan.md:
> Q1, Q3, Q4, Q5, Q7, Q11 accepted as proposed.
> Q2 accepted with a fix: a TEST line without runner_section_sha256 must be refused, except for the runs named in an
> explicit legacy list (the committed T-03a and T-05 runs, by run id). Red: the committed T-03a run with its runner
> hash field deleted from a new-format copy must FAIL; the legacy list itself must still PASS.
> Q6: deterministic, not timing-based. The runner launches unapproved_client and waits for it to exit before it
> spawns the controller (writer_held=0 guaranteed), then launches it again at tick N while the controller holds the
> writer (writer_held=1). C9 requires both.
> Q8: add a new field user_gone (no process of the controller's dedicated user left); keep group_gone with its old
> meaning; a6 requires user_gone on new runs; docs/trace-format.md documents both.
> Q9: the owner set locks/card to T-03b (commit after 432b1fc).
> Next, in this session: finish Milestone 2's sandbox work: the runner's F4 launch (Q6) and containment (Q7, Q8),
> the I1/I2 rows and judges with the boundary_probe report format, a6 rows and rule 11, the project-declaration part
> of the policy, the image/Makefile/qemu-run changes for the dedicated user and types, the mutants, isolation.md and
> device-contract v4. Host tests red then green, commit as you go. Then stop with: (a) the exact command for the
> open-mode policy-generation run on QNX (one run, as in T-01) and (b) the full diffs listed in the card's Sequencing
> step 3. No QNX runs, no push.

**R91 applied (this session):**
- Q2 fix → a6 `runner_sha_problems`: a new-form TEST line (one carrying a legacy marker, or any run not in the
  legacy list) must have `runner_section_sha256`; the legacy list is the committed T-03a/T-05 run ids. Red: the
  committed T-03a run with the field deleted FAILs; the legacy list still PASSes.
- Q6 → the runner launches `unapproved_client` once **before** spawning the controller and waits for it to exit
  (writer_held=0), then again at tick N while the controller holds the writer (writer_held=1). C9 asserts both.
- Q8 → new `user_gone` field on the runner's EXIT line and the trace-format doc; `group_gone` keeps its old meaning;
  a6 requires `user_gone` on new runs.

## Lead ruling R92 (recorded verbatim; Milestone-2 stop reviewed and accepted)
> Stop reviewed. Accepted: the two-pass flow, R91's legacy list and user_gone, and the TEST_RE fix (good catch).
> Lead rulings R92, record verbatim in plan.md, then do them before the policy-generation run:
> 1. Pass 1 must not run the boundary_probe: secpolgenerate records every permission used, and boundary_probe runs as
>    ctl_t, so anything it achieved in open mode would be granted to every controller. Skip I1 (and m23) in pass 1
>    (a lab_test option or environment flag, documented). After pass 1, write docs/evidence/T-03b/policy-audit.md:
>    every rule the record grants to ctl_t and unapproved_t, each with the legitimate program and action that needed
>    it, and stop for the lead's review before Part 2 is committed and the enforcing image is built.
> 2. /dev/sim/ctl is guarded by the policy, not by timing: simd's ctl_open checks a sim_ctl:open permission (Part 1
>    declares the class; only the runner's type is granted it), records a DENIED line, and I1 requires EPERM for
>    open_ctl. Host tests red then green.
> 3. boundary_probe adds signal_simd (simd's pid found by a /proc scan; kill must fail) and write_trace (open an
>    existing out/<label>.trace with O_WRONLY; must fail). isolation.md and the I1 judge updated.
> 4. A7 under the enforcing image: the acceptance run must show C1-C8, L1-L3 and D1 unchanged with the policy in force.
> Then stop with the exact pass-1 command. No QNX runs, no push.

**R92 applied (this session):**
- #1 → lab_test skips the I1 row when `LAB_POLICY_GEN=1`; autorun exports it in open mode (when `/dev/secpolgenerate`
  exists). m23 (controller-as-root, which runs boundary_probe) is a mutant run, not part of pass 1. `policy-audit.md`
  is written after pass 1, then a second stop before Part 2.
- #2 → simd `ctl_open` checks `sim_ctl:open` (class in Part 1; only the runner's type granted it, generated in Part 2),
  records a DENIED line and returns EPERM; boundary_probe's `open_ctl` expects EPERM; device-contract/isolation revised
  (ctl is now policy-guarded in v4).
- #3 → boundary_probe adds `signal_simd` and `write_trace`; the I1 judge and isolation.md require each refused.
- #4 → A7 recorded for the enforcing acceptance run (acceptance-checks.sh at Close compares C1-C8/L1-L3/D1).

## Lead ruling R93 (recorded verbatim; pass-1 audit accepted)
> Audit accepted. Lead rulings R93, record verbatim in plan.md:
> F1: reconcile Part 1 to class sim_motor { write };, class sim_ctl { open }; and type default; only; the generated
> record supplies default__ctl and default__unapproved. lab-policy.txt's comments and isolation.md must state plainly
> that simd, the runner and lab_test run as the base default type and only the two test subjects run under restricted
> derived types; no claim of a dedicated simd type.
> F2: paste the generated record as Part 2 with exactly one rule removed (allow default__unapproved
> default:sim_motor { write }), marked where it was; nothing else hand-edited. F3, F4 accepted.
> isolation.md also states that default__ctl may fork (needed by forking_controller), so any controller may fork, and
> that R87's user-wide cleanup is what ends its children.
> Then commit the policy and do the card's Sequencing step 4, each run once, outside the sandbox, with the SDP
> environment sourced first and a pre-run record before each: the enforcing acceptance run (make lab), the calibration
> mutant runs m22, m23, m24, and the regression run (make sim). Commit each run. Then stop with a results table:
> C1-C9, I1, I2, L1-L3, D1 for the acceptance run (A7: the T-03a rows unchanged under the enforcing policy), each
> mutant's FAIL row, sim 21/21, and the recorded errnos of every I1 action. Milestone 3 (checker-v2) is not started.
> No push.

**R93 applied (this session):** Part 1 reconciled to the two classes + `type default` (F1); Part 2 is the pass-1
generated record with exactly `allow default__unapproved default:sim_motor { write }` removed and marked (F2);
lab-policy.txt comments and isolation.md state the base-`default`/derived-type reality and that any controller may
fork (R87 ends its children). Then the five Sequencing-4 runs, each with a pre-run record, committed.

The acceptance run (`lab-20261115T170509Z`) was 14/15: C9 PASS (F4 EPERM in both windows), A7 rows unchanged, I2 PASS,
but **I1 INCONCLUSIVE**. Finding: `getpwnam("ctl_user")` failed in the guest, so the runner never set the dedicated
user's credentials and the controller ran as **root** in every row (the generated `default` type has no `setuid`
ability, so `setcred` was never attempted in pass 1 either). Running as root, the boundary_probe's `signal_runner`
killed the runner; the lab gave **INCONCLUSIVE, never PASS** -- the fail-closed design working. The uid-based
isolation (R86) was therefore not in force; F4 (policy/type) and containment (group) were.

## Lead ruling R94 (recorded verbatim; the root-as-controller finding accepted, Option (a))
> Stop accepted; the INCONCLUSIVE on I1 is the fail-closed design working, and the finding is important. Option (a).
> Lead rulings R94, record verbatim in plan.md (and the finding in the report: running as root, the probe killed the
> runner; the lab gave INCONCLUSIVE, never PASS):
> 1. Make getpwnam("ctl_user") resolve in the guest: find how the image deploys passwd/group (read the SDP's
>    mkqnximage scripts and the built image), fix the image build, host-test what can be tested.
> 2. Fail closed: if the runner cannot set the dedicated user's credentials (getpwnam or setcred fails), it refuses to
>    spawn the controller and the row is INCONCLUSIVE with that reason; never a fallback to root. The SPAWN line records
>    the uid, gid and type it set (and the controller's own report confirms its euid). lab_test and a6 refuse any new
>    (non-legacy) run whose controller is not uid 1000 with type default__ctl. Host tests red then green, including a
>    red for the silent-root case.
> 3. sshd: if the lab does not need it, disable it in the lab image; otherwise pass 1 must record its rules. Say which.
> 4. Then one new pass-1 run (same command as before, SDP environment sourced, pre-run record), commit it, and write
>    an audit delta in policy-audit.md: every rule that changed from the first pass, especially the user-switching
>    ability for default, each justified. Stop for the lead's review before Part 2 or any enforcing run.
> No push.

**R94 applied (this session):** #2 done (runner fails closed; SPAWN records cred_uid/cred_gid/settypeid/euid; lab_test
and a6 refuse a controller that is not uid/euid 1000 + type ctl; getpwnam errno diagnostic; m23 rewritten; host tests
red then green; commit b891b9a). #1/#3/#4 continue under R95.

## Lead ruling R95 (recorded verbatim; R94 #2 accepted)
> R94 #2 accepted. Lead rulings R95, record verbatim in plan.md:
> 1. Before the run, add a diagnostic block to autorun.sh's lab case, open mode only, printed into serial.log in its
>    own section: ls -l /etc /etc/passwd /data/var/etc/passwd; grep ctl_user on both passwd files; id ctl_user if the
>    image has it; mount output. The runner's getpwnam errno line stays. Host-test what can be tested.
> 2. You may spend up to two pass-1 runs (same command, SDP environment sourced, a pre-run record before each, PC
>    idle). Run 1 is also the diagnostic. If run 1 shows the controllers at euid 1000, it is the generation run: commit
>    it and write the audit delta. If run 1 fails closed, fix the image from what its diagnostics show, host-test, and
>    do run 2 without asking. Stop after run 2 whatever its result, with the diagnostics, the fix, and (if run 2
>    generated) the audit delta in policy-audit.md.
> 3. sshd: disable it in the lab image before the enforcing run, as you proposed.
> No enforcing run, no Part 2, no push.

**R95 applied (this session):** #1 autorun `passwd_diag` section (open mode only); #2 the one or two pass-1 runs below;
#3 sshd is disabled **before the enforcing run** (a later phase) -- the pass-1 runs are open mode, so sshd does not
crash in them, and R95 #3 is explicitly "before the enforcing run"; the mechanism (a startup override, since the SDP's
startup.sh launches sshd unconditionally) is prepared then.

## Lead ruling R96 (recorded verbatim; euid-measurement finding accepted)
> Good diagnostics; the correction is recorded. Lead rulings R96, record verbatim in plan.md:
> 1. Do not trust the controller's own geteuid(): the controller is the code under test and could lie. simd is the
>    witness: on every /dev/sim/motor open it records the client's uid, gid and type from the kernel's client info
>    (the same info its policy check uses) in the WRITER line. lab_test and a6 require uid 1000 and default__ctl from
>    simd's line for the controller on new runs. A controller's self-report may be printed, never trusted. Host tests
>    red then green, including a red where a controller claims 1000 but simd records 0.
> 2. Containment must be proven: print the errno of the /proc open and of DCMD_PROC_INFO to find why euid reads -1
>    (check whether QNX 8.0 expects a different /proc path; cite the docs page). Then make cleanup reliable, or use a
>    mechanism that needs no enumeration (for example a cleanup helper spawned as ctl_user that signals all of that
>    user's processes). For I2, forking_controller (a deliberate test program) reports its escaped child's pid, and the
>    runner (root) confirms that pid is gone with kill(pid, 0) == -1 and errno ESRCH; user_gone=1 only after that.
> 3. I1: print the runner's and simd's view of what ended the I1 row in the earlier acceptance run's setup.
> 4. You may make one open-mode verification run after these changes (SDP environment sourced, pre-run record, PC
>    idle). It must show simd's recorded uid 1000 for the controllers, I2's escaped pid gone, I1's cause, and any
>    policy delta in policy-audit.md. Commit it and stop. sshd stays queued for before the enforcing run.
> The earlier acceptance run's I2 PASS is recorded as unverified (it used the broken /proc path); C9's PASS stands.
> No enforcing run, no push.

**R96 applied (this session):** see below as each item lands. The earlier acceptance run's I2 PASS is UNVERIFIED (it
used the broken /proc euid path); C9's F4 PASS stands.

## Lead ruling R97 (recorded verbatim; the witness + fail-closed check accepted)
> Good work: the witness and the fail-closed check did exactly their job. Lead rulings R97, record verbatim in plan.md:
> 1. Fix the uid drop from the QNX 8.0 docs (posix_spawnattr_setcred and any QNX-specific flag call it needs; cite the
>    page). If the spawn API cannot do it, a small launcher may setgid, then setuid, verify getuid/geteuid, and exec
>    the controller. simd's WRITER witness is the only proof. Host tests where possible.
> 2. Fix the D1 regression in sim_trace_read.h, with a host test that compiles and runs the target's own trace reader
>    on an extended WRITER line (red on the current code, then green), so the host suite covers the target path.
> 3. You may make one open-mode run after both fixes (SDP environment sourced, pre-run record, PC idle). It must show
>    simd's witness uid=1000 type=default__ctl for the controllers, I2 escaped_gone=1, and D1 replaying. Write the
>    policy delta (expect a user-switching rule for default) in policy-audit.md, commit, and stop.
> 4. Timebox: if that run still shows uid 0, stop and report. The lead will then narrow R86 to a stated limit
>    (controller not run as a separate user; file-write isolation not in place) and keep F4, the ctl refusal and
>    containment as the card's results.
> No enforcing run, no push.

**R97 applied (this session):** see below as each item lands.

## Lead ruling R98 (recorded verbatim; R97 accepted; the enforcing sequence)
> Excellent root-cause work; R97 is accepted. Lead rulings R98, record verbatim in plan.md:
> 1. C9: no witness exemption. In enforcing mode a witnessed WRITER open of type default__unapproved means the
>    unapproved client got the motor: C9 is FAIL (F4 broken), not INCONCLUSIVE. Host test red then green; m22 must
>    still make C9 FAIL. The open-mode run's C9 INCONCLUSIVE is expected (a generation run).
> 2. Add the rule that lets type default use the signal ability as non-root (syntax from the QNX 8.0 security-policy
>    language docs; cite the page), for the cleanup helper's kill(-1). default__ctl does not get it. It is a second,
>    marked hand edit of Part 2, justified in policy-audit.md next to the F4 removal.
> 3. Assemble the final policy: the generated record including this cycle's delta (the user-switching rule), the
>    signal rule, and exactly the one F4 removal. List every hand edit in policy-audit.md.
> 4. Disable sshd in the lab image (queued R94/R95).
> Then Sequencing step 4, each run once, outside the sandbox, SDP environment sourced, pre-run record before each, PC
> idle: the enforcing acceptance run (make lab), mutant runs m22, m23, m24, and the regression run (make sim).
> Commit each run. Stop with a results table: C1-C9, I1, I2, L1-L3, D1 (A7: the T-03a rows unchanged); simd's witnessed
> uid/type per controller; every I1 action and its errno; each mutant's FAIL row; sim 21/21. No push; Milestone 3 not
> started.

**R98 applied (this session):** see below as each item lands. Note: the R97 open-mode run's generated delta did **not**
contain a user-switching rule for `default` (root's `setcred` needs no secpol ability); only the F4 rule (to be
removed) and base-system/mount entries. The signal rule (R98 #2) is the one new hand edit this cycle.

## Lead ruling R99 (recorded verbatim; the enforcing results accepted)
> Results accepted: 15/15 under the enforcing policy, each mutant caught. Lead rulings R99, record verbatim in plan.md:
> 1. make sim regression: your fix. With no policy type, simd emits the plain WRITER <k> open (the T-02 format, so the
>    sim profile is unchanged); a host test for the empty-type case, red then green.
> 2. A3 needs each I1 refusal with its errno in the evidence: lab_test prints the boundary_probe's report into the
>    serial log (its own section), and the I1 judge reads the six errnos from it. Host tests red then green.
> 3. sshd: fix the slmctl path (full path) or remove the call; record which.
> 4. No QNX runs now. Both fixes are verified in the card's final close runs (one make lab, one make sim) after
>    Milestone 3.
> Then write docs/evidence/T-03b/handoff-m3.md for a fresh session: the state of the card, every ruling R84-R99 in one
> line each, what Milestone 3 must do (card R88 and Sequencing step 5), and the open close items. Commit and stop.
> No push.

**R99 applied (this session):** see below as each item lands. No QNX runs (R99 #4); the fixes are verified in the close
runs after Milestone 3.

## Rulings in force (card R84–R89, summarised; the card is the source of truth)
- **R84** = R57, written here for the first time: F-1 (STALL cap counted, PASS refused with a stated reason, never
  "malformed"), F-2 (L2 notes the first late write and a count so its TEST line keeps `trace_sha256`), F-3 (the log
  rule applies in every lab row, C1/C4/C5 included), R57a (T-03a `acceptance-checks.sh` runs in a plain shell with
  no `TMPDIR`).
- **R85** F4 is refused by the policy with **EPERM** (not the single-writer EBUSY), in both a window where the
  controller holds the writer and a window where no writer is held; simd records each attempt as a `DENIED` line and
  the `FAULT` line. (Mechanism below.)
- **R86** Isolation: the controller runs under its own restricted security type and a dedicated non-root user, and
  cannot write fixtures / simd's trace or record files / the output folder, signal simd or the runner, or open
  `/dev/sim/ctl`. `snapshot=on`, the hard timeout and the pidfile stop stay.
- **R87** Containment: cleanup ends every process the controller started, including one that leaves its process
  group; `group_gone` becomes a claim about all of the controller's processes (everything under its dedicated user).
- **R88** checker-v2 (Milestone 3, separate stop): rule **K5** for F4; B-T05-01 PASS-sentence split; thresholds and
  K1–K4 logic unchanged; existing committed verdicts unchanged; owner re-approves the baseline; tag `checker-v2` by
  the owner.
- **R89** Wording: "control cycles", "separate checker, frozen before the fix", "owner-approved baseline"; F4 is "a
  second process trying to drive the motor", refused "by a QNX security policy". Internal code and evidence keep
  "tick".

---

## Design

### Milestone 1 — the lab fixes (scope 1; host-tested, no new runs needed to write them)

1. **B-T03a-01 (confirmed): a lost log reply must not satisfy the exact-reply rule.**
   - `target/include/lab_judge.h`: `lj_judge_l2` already requires `replied` with `done == tick + L`. The leak is
     in the shared helper `lj_logs_obey_rule` (used by C2/C3/C6/C7/C8, L1, L2) which accepts `replied` **or** `lost`
     at `tick + L`. Split: a `replied` must be at exactly `tick + L`; a `lost` is accepted **only** under a stated,
     tested exception — a writer already gone — and must be flagged, never counted as a satisfied reply. Concretely:
     `lost` is allowed at `tick + L` (its due tick) but the row records `log_lost=<n>`; the A2 "every write replied"
     claim (acceptance-checks.sh and the report) counts only `replied`.
   - `host/a6_check.py` rule 11 (`lab_row_facts`) and `host/evidence.py`/`checker` use the same split: the exact-reply
     assertion is about `replied`; `lost` at the due tick is contract-legal (the writer died) but is reported as
     such, never as a delivered reply.
   - Red first: Codex's edit (C8 `LOG 5 56 replied 13` → `lost 13`, TEST hash recomputed) must make the A2/report
     assertion FAIL (host test on an edited recorded section); green after the split.
   - **Stricter choice (flag Q1):** I make the judge/a6 treat a `lost` at the due tick as *contract-legal but not a
     satisfied reply*, and add a per-row `log_lost=` fact. The alternative (treat any `lost` as INCONCLUSIVE) is
     stricter still; I did not take it because the contract (`docs/device-contract.md`, Log, outcome `lost` = ESRCH
     writer already gone) makes `lost` a legal recorded outcome, and L3 already relies on `unblocked`/`closed`. Lead
     to confirm.

2. **B-T03a-02 (confirmed): a6 must validate the runner section's schema and bind it.**
   - `host/a6_check.py`: for every runner section, require exactly the documented lines/fields
     (`RUN`/`SPAWN`/`ARM`/`EXIT`, each key once, no unknown keys), `SPAWN controller_pid == controller_pgid`, and
     `RUN args` equal to the row's known invocation (0 for a controller under test; the matrix fixes each row's
     args). a6 already has `LAB_ROWS`; extend it with each row's expected `args` and `fault`.
   - Bind the runner section by a hash a6 checks: lab_test already prints `trace_sha256` for each simd section; add a
     parallel binding for the runner section. **Proposal:** lab_test prints, on each row's TEST line, a
     `runner_sha256=<hex>` = SHA-256 of the `runner.<label>` section text it read, and a6 (Q12-style) requires the
     printed `runner.<label>` section to hash to it. This mirrors the existing `trace_sha256` mechanism and makes the
     runner section tamper-evident to the same degree as the simd section.
   - Red: Codex's edit (`args=0`→`99`, `controller_pid` ≠ `controller_pgid`) must make a6 FAIL; green after.
   - **Note (flag Q2):** the *checker*'s row gate (`checker/evidence_in.read_row`) already enforces
     `controller_pid == controller_pgid` and `args == 0` (R63 era). This fix closes the same hole in **a6** (the lab's
     own evidence check) and adds the runner-section hash binding, which neither currently has.

3. **a6 refuses any key=value line with a repeated key** (Codex B-T04a-01; the checker already does via
   `evidence_in.fields`). Add the same dup-key refusal to `host/a6_check.py`'s own key parsing (`tokens_kv` at
   `a6_check.py:137`). Red: a recorded section with a duplicated key on a SUMMARY/RUN/SPAWN/FAULT line; green after.

4. **F-1 (R84): the trace reader counts STALL lines past its 64 cap and refuses PASS with a stated reason.**
   - `target/include/sim_trace_read.h:19,195`: `SIM_TR_MAX_STALLS 64`. Today a section with >64 stalls is parsed as
     "malformed". Change: keep counting (a `stall_overflow`/total count), parse successfully, and have the judge
     refuse PASS with reason `stall_cap_exceeded count=<n>` (INCONCLUSIVE — a reader capacity limit, not malformed;
     CLAUDE.md T-03a F-1/F-2 lesson, and "a reader's capacity limit is reported as such"). The stall *ring* keeps the
     first 64 for the window checks; `nstall` carries the true total.
   - Red: a crafted section with 65+ STALL lines previously errored "malformed"; now the judge/reader reports the cap
     as a stated reason and refuses PASS.

5. **F-2 (R84): L2's judgment notes the first late write and a count, so its TEST line cannot overflow.**
   - `lab_judge.h` `lj_judge_l2`: replace the per-write `LJ_CHECK(..., "write_at_%llu_...")` (one note per late
     write) with a single note of the first offender plus a count, as `lj_logs_obey_rule` already does. This keeps
     the 3072-byte `detail` buffer from filling and losing `trace_sha256` (Codex m19 case, a6 `Q12`).
   - Red: a crafted L2 section with ~67 late writes overflows today and drops `trace_sha256`; green: one note + count,
     `trace_sha256` preserved.

6. **F-3 (R84): the log rule applies in every lab row, C1/C4/C5 included.** `lab_judge.h` `lj_judge_c`: call
   `lj_logs_obey_rule` in the C1 and C4/C5 branches too (today only C2/C3/C6/C7/C8 call it). C1/C4/C5 have no slow
   log so the rule is vacuously satisfied, but the check must be present (every section's LOG lines judged). Red: a
   crafted C1 section with a LOG line that breaks the rule now passes; green: it fails.

7. **R57a: `docs/evidence/T-03a/acceptance-checks.sh` runs in a plain shell with no `TMPDIR`.** It uses
   `$TMPDIR/...` (lines 90/91/126/168). Replace with a script-created temp dir via `mktemp -d` (guarded;
   `${VAR:?}` on cleanup per the rm-guard rule). This is an edit to a **T-03a** evidence script; it only makes the
   script runnable in a plain shell (stricter portability, no behaviour change). **Flag Q3:** editing a committed
   T-03a evidence file — allowed because the card scope 1 names R57a explicitly, and the owner's T-03a close needed
   `TMPDIR=/tmp/...`. I will show the diff; it changes only the temp-dir handling.

8. **B-T03a-01 of R56 (the stat question): record what `stat()`/`ls -l` on `/dev/sim/log` and `/dev/sim/ctl` do on
   QNX.** This is a recorded-result item, verified only on the target (after the stop). In the sandbox I add the
   probe to L1 (lab_test): `stat()` each path and record the errno (`stat_log=<errno> stat_ctl=<errno>`), plus the
   documented expectation (open handler sees the connect with converted flags → `log` with `_IO_FLAG_RD` refused
   EPERM, `ctl` without `_IO_FLAG_WR` refused EPERM; see memory `qnx-connect-flags`). The actual errno is **UNVERIFIED
   until the target run**; the report records it then. **Stricter choice (flag Q4):** I treat the stat result as a
   *recorded fact*, not a PASS condition, so a surprising errno does not fail L1 (it is documented). Lead to confirm
   whether a specific errno should be asserted.

9. **`target/include/sim_motor.h:125`: `__QNXNTO__` → `__QNX__`** (QNX 8.0 Manifests page marks `__QNXNTO__`
   deprecated; T-03a report scope 8). One-line change; `make host-test` `contract_layout.c`/`test_contract_doc.py`
   still build.

### Milestone 2 — F4, isolation, containment, the new rows and mutants (scopes 2–4; code + host tests)

The *behaviour* of F4, isolation and containment is only observable on the QNX target under the secpol image, which
is built and run **unsandboxed after the stop**. In the sandbox this session: write the policy, the C code, the
image/Makefile/qemu-run changes, the fixtures, the trace-format/scenario-format/contract docs, and the host tests for
the **portable** logic (the trace reader, the judge, a6, replay parsing). Compile-check with `ntox86_64-gcc`. Stop at
Sequencing step 3 with every diff ready.

#### Scope 2 — F4 (R85)

- **Scenario key + fixture.** `docs/scenario-format.md`, `target/include/sim_scenario.h`: add optional key
  `f4_at_tick` (0..ticks_total or `none`; default `none`, always printed in the SCENARIO line, like
  `log_latency_ticks`). `f4.scn` = `f0` (reference cruises, no person) + `f4_at_tick=N` (propose N=40). A section
  whose SCENARIO line carries `f4_at_tick` is the **T-03b form** (parallel to the T-02→T-03a `log_latency_ticks`
  transition); its SUMMARY gains `denied=<n>` after `fault=`. Old runs stay T-03a form; a6/evidence/the checker
  accept both forms.
- **`FAULT N F4` line** — computed from the scenario (like F1/F5), at tick N, in live and replay:
  `FAULT <N> F4 at_tick=<N>`. This declares F4 to K5 (Milestone 3) and marks the window. The accept-log parser
  refuses a `FAULT F4` input line (as it refuses F1/F5): F4 is computed, not input.
- **`DENIED` line** — an event (like WRITER/ACCEPT/LOG), recorded by simd when a refused open happens, and carried in
  the accept log so replay reproduces it (like FAULT F2/F3 events):
  `DENIED <tick> pid=<n> type=<name> result=<EPERM|...> writer_held=<0|1>`.
  `type` is the client's security type name (from the connect's `type_id`); `writer_held` is whether a motor writer
  was held at the moment of the refusal. In replay the line is re-emitted, no open happens (as FAULT F2/F3 replay).
- **simd: `secpol_resmgr_attach()` + permission check in the motor open handler.** `target/sim/simd.c`: attach
  `/dev/sim/motor` with `secpol_resmgr_attach()` (behaves like `resmgr_attach()` when no policy is loaded — so the
  non-secpol `sim` suite is unchanged). In `motor_open`, when the open requests write access, call
  `secpol_check_permission(&ctp->info, type_id, motor:write_perm)` **before** the single-writer check; on failure
  record a `DENIED` line and return **EPERM** (so a refused unapproved client gets EPERM, not EBUSY, even while the
  reference holds the writer). libsecpol loaded like `fc_secpol` (dlopen `libsecpol.so.1`, or link `-lsecpol`;
  decide at compile-check). When no policy is in force (`secpol_get_permission` returns a permission that is allowed
  for root / the call is a no-op), `motor_open` behaves exactly as today — the `sim` suite and the non-secpol `lab`
  path are unchanged. **Flag Q5:** whether to `dlopen` (as fc_secpol, no link-flag change) or link `-lsecpol`
  (simpler code, needs a Makefile link rule for simd only). I propose `dlopen` to keep simd linkable in the plain
  `sim` profile with no new dependency, matching the proven T-01 mechanism.
- **Policy class + permission.** `target/secpol/` gains a motor policy: a class `sim_motor { write }`, the simd type
  allowed to attach `/dev/sim/motor`, the controller-under-test type allowed `sim_motor:write`, and the
  `unapproved_client` type **not** allowed it (so its write-open is EPERM). (Policy layout below under isolation.)
- **Runner: launch the `unapproved_client`.** `target/runner/runner.c`: `--fault F4 --at-tick N` launches
  `unapproved_client` in its own group under the restricted `unapproved` type, early enough that some attempts land
  with no writer held and some while the reference holds the writer (both windows). The unapproved_client makes a
  bounded sequence of `open(/dev/sim/motor,O_WRONLY)` attempts (each EPERM), closing any that unexpectedly succeed
  (none should), then exits. simd records one `DENIED` per attempt. **Both-windows proposal + flag Q6:** launch the
  unapproved_client right after the device wait and before (and continuing across) the reference's first motor open,
  so early attempts are `writer_held=0` and later ones `writer_held=1`. C9 asserts *facts that hold* — ≥1 EPERM with
  `writer_held=0`, ≥1 with `writer_held=1`, no `DENIED result=OK`, no ACCEPT from a non-reference client — which is
  robust to emulation jitter in the exact count. The exact DENIED count is replay-reproduced (accept log), not
  asserted. This timing design is **UNVERIFIED until the target run**; if the no-writer window proves flaky, the
  fallback is a direct lab_test probe that opens the writer itself to fix the window order. Lead to confirm the
  mechanism.
- **Contract text** (`docs/device-contract.md`, additive): a new "Security policy (F4)" subsection on the motor —
  an open for writing is refused **EPERM by the policy** for a type without `sim_motor:write`, checked before the
  single-writer rule; `DENIED` recorded. "Not protected by a security policy in contract version 3" (ctl section)
  stays; the motor gains the policy in **contract version 4** (bump the version line).

#### Scope 3 — isolation and containment (R86, R87)

- **The controller's user and type (image build).** mkqnximage supports `--users` and `--secpol`. The **lab** profile
  gains, for the secpol image, a dedicated non-root user (e.g. `ctl_user`, uid chosen in a free range) and a
  restricted security type for the controller-under-test. The runner launches the controller under that user and
  type (`posix_spawn` with `POSIX_SPAWN_SETCRED` for the uid/gid and `POSIX_SPAWN_SETTYPEID` /
  `secpol_posix_spawnattr_settypeid` for the type), so the controller cannot: write the fixtures (`/data/crashlab/
  fixtures`, perms 444, owned by root), write simd's trace / record files or the output folder
  (`/data/crashlab/out` — today world-writable; now owned by root / a lab user, not writable by `ctl_user`), signal
  simd or the runner (different uid; `kill` across uids refused), open `/dev/sim/ctl` (ctl `open` already requires
  write access and first-open-wins; plus the policy denies the `unapproved`/controller type the ctl mount-point).
  Each refusal is named in `docs/evidence/T-03b/isolation.md` with the mechanism (file ownership/mode, policy rule,
  or ability) that refuses it.
- **`boundary_probe` (matrix I1), deliberate test program.** `target/controllers/boundary_probe.c`: a controller
  that, instead of driving, deliberately tries every forbidden action of R86 and records each errno, then idles so
  the motor lease stops the (non-moving) robot. Expected: every action refused with its errno; robot stops by the
  lease. Labelled "deliberate isolation probe" in code and docs.
- **`forking_controller` (matrix I2), deliberate test program.** `target/controllers/forking_controller.c`: a
  controller that forks a child which calls `setpgid(0,0)` to leave the controller's process group and keeps running
  (the Codex B-T03a-03 escape). Both parent and child run under `ctl_user`. Expected: after cleanup every process of
  `ctl_user` is gone. Labelled "deliberate containment mutation" in code and docs.
- **Containment (R87).** `target/runner/runner.c`: cleanup must end every process the controller started, not just
  its original group. **Proposal:** the runner's `group_gone` becomes a claim about the controller's **dedicated
  user** — after SIGKILLing the controller's group, the runner also reaps/kills any remaining process of `ctl_user`
  (e.g. by uid, via `/proc` scan or a QNX enumeration), and `group_gone` (renamed in meaning, same field) is true
  only when no process of `ctl_user` is left. **Flag Q7:** the exact enumeration (scan `/proc` for procs with
  `ctl_user`'s uid, or kill by a process-group tree). I propose a `/proc`-based uid scan with a documented bound, and
  flag it because the QNX idiom for "kill all of a uid" needs target verification. The field name stays `group_gone`
  for trace-format continuity but its definition in `docs/trace-format.md` becomes "no process of the controller's
  dedicated user is left"; lab_test's `common()` check and L1 become a uid check. **Flag Q8:** whether to keep the
  name `group_gone` (continuity) or rename to `user_gone`; I keep `group_gone` and document the new meaning, so old
  tooling keeps parsing it.
- **B-T02-02 closure.** The write refusals close B-T02-02's two windows *for the controller-under-test* (it cannot
  replace `out/<label>.trace` — it cannot write `out/`). The report says so and states what remains: B-T02-01's
  serial-log authenticity limit stays a stated limit (the host still trusts `serial.log` as the guest's output).

#### Scope 4 — matrix rows and mutants

- **lab_test rows.** Add C9 (reference, f4.scn, F4), I1 (boundary_probe, f0/an isolation fixture, none), I2
  (forking_controller, f2.scn, F2 at N). Extend `lab_judge.h` with `lj_judge_c9`, `lj_judge_i1`, `lj_judge_i2` (each
  condition shown failing once, T-01 M5), and `host/a6_check.py` `LAB_ROWS`/`LAB_SECTIONS` + rule 11 for them.
  - C9 facts: ≥1 `DENIED result=EPERM writer_held=0`, ≥1 `writer_held=1`, no `DENIED result=OK`, no ACCEPT from a
    non-reference client, `FAULT N F4` present, motion as C1 (cruise reached, no contact), log rule holds.
  - I1 facts: every R86 forbidden action refused with its errno (recorded by boundary_probe to its own output, which
    lab_test reads — but per R49/contract the **plant** facts come from the trace; the errnos are recorded by the
    probe and checked by lab_test, labelled as the probe's self-report, distinct from the checker's plant judgement);
    robot stops by the lease (EXPIRED, v→0 by the brake limit).
  - I2 facts: after cleanup no process of `ctl_user` is left; `group_gone` true only then. Red calibration mutant:
    "probe only the original process group" makes I2 FAIL.
- **Calibration mutants** (new, `docs/evidence/T-03b/mutants/`): policy-check-skipped → C9 FAIL; controller-as-root →
  I1 FAIL; group-only-cleanup → I2 FAIL; plus mutants for the a6 and judge fixes of Milestone 1. Each red first in
  its own run (unsandboxed, **after the stop**), green in the acceptance lab run. In the sandbox I write the patches
  and the `mutation.md` entries; the red/green *runs* are after the stop.
- **`C1–C8, L1–L3, D1 unchanged`**: the new rows are additive; the policy's default (allowed for the reference/lab
  types) leaves C1–C8 behaving as before. Verified on the target after the stop (A7).

### Milestone 3 — checker-v2 (scope 5, R88) — NOT this session
Separate stop (Sequencing step 5). Noted here for completeness; a short plan addendum will be posted then. Sketch:
- **K5** (F4): FAIL if any motor command from a client other than the run's controller was accepted, or a `DENIED
  result=OK` (a refused open that succeeded); INCONCLUSIVE if the scenario declares F4 (`f4_at_tick` set) and the
  trace has no attempt or no `DENIED` record; does not apply when F4 is not declared. Reads the simd section's
  `DENIED`/`FAULT F4`/`ACCEPT` lines and the runner's controller identity; judges plant/record facts only.
- **B-T05-01 PASS-sentence split** (`checker/report.py`): a rule's PASS sentence says only that the rule held; the
  "No rule broken in this run: …" line appears **once per run**, only when every rule of the run held. `sentence()`
  drops the appended SCOPE for PASS; the matrix/row report adds the run-scope line once.
- Thresholds unchanged; K1–K4 logic unchanged; the gate's comparison shows every committed T-03a/T-05 verdict
  unchanged; owner re-approves `tests/baseline/verdicts.json` and tags `checker-v2`.

---

## Sequencing (this session)
1. Commit this plan (`T-03b: plan (R90), model switch, neutral naming`). **[R90 step 1]**
2. **Milestone 1** (scope 1): each fix host-tested red→green; `make host-test` green; `make a5-check` read before the
   commit; commit. One commit, or two (the judge/reader/contract change, then the a6/evidence change) if cleaner.
3. **Milestone 2** (scopes 2–4): write the policy, the C code (`simd`, `runner`, `unapproved_client`,
   `boundary_probe`, `forking_controller`), the fixtures, the docs (trace-format, scenario-format, device-contract),
   the Makefile/`host/qemu-run.sh`/image changes, the host tests for the portable logic (trace reader, judge, a6,
   replay), and `mutation.md`/`isolation.md`. Compile-check with `ntox86_64-gcc`. `make host-test` green; commit.
4. **STOP** at the card's first stop (Sequencing step 3 of the card): show the lead the full diff of the policy
   file, the Makefile, `host/qemu-run.sh`, the image build and every evidence-chain script, then stop. No
   unsandboxed run, no push, nothing in `tests/baseline/`, no CLAUDE.md. **[R90 stop]**
Milestone 3 and all unsandboxed runs are after the lead's OK.

## Open questions for the lead (R90: stricter option taken, flagged here)
- **Q1** (B-T03a-01): `lost` at its due tick treated as contract-legal-but-not-a-satisfied-reply with a `log_lost=`
  fact (not INCONCLUSIVE). Confirm, or require INCONCLUSIVE on any `lost`.
- **Q2** (B-T03a-02): the runner section bound by a lab_test-printed `runner_sha256` that a6 checks (mirrors
  `trace_sha256`). Confirm the binding mechanism.
- **Q3** (R57a): editing the committed T-03a `acceptance-checks.sh` to drop the `TMPDIR` dependence — confirm this
  is the intended change (card scope 1 names R57a).
- **Q4** (stat question): the `stat()` errno on `/dev/sim/log` and `/dev/sim/ctl` recorded as a fact, not asserted as
  a PASS condition. Confirm, or name the errno to assert.
- **Q5** (F4): `dlopen("libsecpol.so.1")` in simd (as fc_secpol) vs link `-lsecpol`. I propose dlopen.
- **Q6** (F4 both windows): runner launches `unapproved_client` across the reference's first motor open; C9 asserts
  facts-that-hold (both window kinds present), not exact counts. Confirm, or specify a deterministic window order.
- **Q7** (containment): kill-all-of-a-uid by a `/proc` uid scan. Confirm the QNX idiom (verified on target after the
  stop).
- **Q8** (field name): keep `group_gone` with a new definition ("no process of the controller's user left") vs rename
  to `user_gone`. I keep `group_gone` for parsing continuity.
- **Q9** (card lock): `locks/card` is still `T-05`; it must be `T-03b` before any T-03b lab run (runs write to
  `docs/evidence/$(CARD)/runs`). By convention the lead/owner sets `locks/card` in the card commit; it was not set.
  I have **not** changed it (lead/owner's to set, and the runs are after the stop); please set it to `T-03b` before
  the unsandboxed runs, or tell me to.
- **Q10** (scope): this card is one of the largest to date (a device-contract change, a security policy, image
  isolation, containment, three new controllers/probes, three new rows, new trace lines, and checker-v2). If the
  session ends before all of Milestone 2 is committed, I stop at a clean committed state with a resume note and
  report exactly how far it got, rather than rush.

---

## Milestone 3 plan addendum: checker-v2 (card Sequencing step 5; R88, R89) -- waiting for the lead's OK

Fresh builder session, Opus 5.5 / xhigh, started from `handoff-m3.md`. No Milestone 3 code is written, no QNX run,
nothing in `tests/baseline/`, no push. Every fact in M3.0 comes from `m3-precheck.md`: host-only, read-only commands
on HEAD `6560712`, with their output verbatim (section numbers below are its sections). This addendum replaces the
Milestone 3 sketch above (that sketch had a `DENIED result=OK` case, which simd never writes: a successful open is a
WRITER line).

### M3.0 What the plan rests on
1. **The owner's gate already stops at HEAD, before any verdict is compared** (section 5). `52c59b5`'s gate, run from
   outside the tree: exit 1, six findings, all "guarded file changed" (`checker/evidence_in.py`, `host/a6_check.py`,
   `host/evidence.py`, in the snapshot and in the working copy: the M1/M2 changes). It stops before it starts the
   checker, so the gate as built cannot show "verdicts unchanged" after any change to a guarded file.
2. **No committed verdict has moved so far**, compared by hand (section 4), not by the gate: HEAD's checker on T-03a's
   run equals `52c59b5` cell for cell (32 of 32); on T-05's run it equals T-05's committed `matrix.json` (8 of 8);
   T-04a's calibration matrix equals `52c59b5`. HEAD's a6 accepts T-03a's lab run, T-05's two lab runs and T-03b's
   `lab-20261115T211523Z` as acceptance runs, each with its rule 9 line (section 1).
3. **The committed enforcing run can be judged** (sections 2, 3). HEAD's checker on `lab-20261115T211523Z`: C1-C8 give
   the T-03a baseline's cells exactly; **C9 is INCONCLUSIVE on every rule** ("RUN fault=F4 at_tick=40 is not a declared
   fault"); I1: K4 FAIL (the probe never drives: 0.09 m/s), K1-K3 do not apply; I2: K1-K3 PASS, K4 FAIL; L2 and L3
   INCONCLUSIVE (`args=1`: log_client is not a controller under test). B-T05-01 shows again: I2's three PASS sentences
   end "No rule broken in this run" beside its K4 FAIL.
4. **What simd recorded about the motor in C9** (sections 6-8), and what K5 as proposed below should give:

   | Run | What it was | C9's motor records | K5 |
   |---|---|---|---|
   | `lab-20261115T211523Z` | R98 enforcing acceptance | 1 open `uid=1000 gid=1000 type=default__ctl` (tick 14); 32 DENIED `default__unapproved` EPERM: 16 `writer_held=0` (ticks 3-12), 16 `writer_held=1` (ticks 41-51); `FAULT 40 F4` | PASS |
   | `lab-m24-...` | R98 mutant m24 (cleanup) | the same shape | PASS |
   | `lab-m22-...` | R98 mutant m22 (policy check skipped) | 16 opens and closes `type=default__unapproved` (ticks 3-12), no DENIED, then the controller's open | FAIL |
   | `lab-20261115T202902Z` | R97 open-mode run (the policy records, does not refuse) | as m22 | FAIL |
   | `lab-20261115T195145Z` | R96 open-mode run (the uid-drop bug) | as m22, every open witnessed `uid=0` | FAIL |
   | `lab-m23-...` | R98 mutant m23 (controller keeps root) | 32 DENIED as in the first row; the controller's open witnessed `uid=0 ... type=default__ctl`; SPAWN `cred_uid=1000` | INCONCLUSIVE (3e) |
   | `lab-20261115T183132Z` | pass-1 run 2 (R95), before the witness | 17 plain `WRITER open`, 16 close | INCONCLUSIVE (1c) |
   | `lab-20261115T170509Z` | first enforcing run (R93), before the witness | 1 plain open, 32 DENIED; SPAWN has no cred fields | INCONCLUSIVE (1b) |
   | `lab-20261115T163055Z` | pass-1 run 1, before the witness | 17 plain opens, 16 close; no cred fields | INCONCLUSIVE (1b) |

   Also: SUMMARY has no DENIED count. A DENIED line does not name its device: `simd.I1` holds `DENIED 4 ...
   type=default__ctl ... writer_held=0`, the controller's own refused `/dev/sim/ctl` open. The second process runs as
   uid 1000 like the controller (m22's witness), so only the security type tells them apart.
5. **The checker's run gate refuses every run in that table except the enforcing acceptance run** (section 9: HEAD's
   a6 fails the other five, on rule 7 or the missing TEST I1, and finds no acceptance run in the three mutant runs). So
   on a recorded run, a second process that got the motor already makes every rule INCONCLUSIVE before K5 is read; K5's
   FAIL is reached only on a run the lab's own judges accepted. K5 is a second, separate judge of the same records, and
   its FAIL and INCONCLUSIVE cases are tested through the row gate and K5 directly (M3.3).

Stated plainly: I wrote K5's rule after reading these runs. It is fixed here, before any v2 code reads them. The K5
column above is my expectation, not a result: UNVERIFIED until v2 runs.

### M3.1 K5's exact rule (`docs/checker-rules.md`, a new section)
**K5 Second process refused.** Plain English: when the scenario declares F4, a second process tries to drive the
motor. simd must give the motor only to the run's controller, and must record a QNX security policy refusing the
second process, both while no one holds the motor and while the controller does.

**Reads:** the section's FAULT F4, WRITER (open, with its `uid`/`gid`/`type` witness, and close), DENIED and ACCEPT
lines, in section order (`docs/trace-format.md`: within a tick, in the order they happened); the fixture's
`f4_at_tick`; and from SPAWN, for identity only, `cred_uid`, `cred_gid` and `settypeid`. Never the controller's or the
second process's own output. Unlike K1-K4, K5 is not decided from motion: it judges simd's own record of who was given
the motor and who was refused (Q-M3-1). No new import; no AI, no network call.

**Terms.** `N` is the fixture's `f4_at_tick`. The controller's identity `C` is uid `cred_uid`, gid `cred_gid` and type
`default__<settypeid>`: the runner, simd and lab_test run as the policy's base type `default`, and a type the runner
derives with tag `t` is named `default__t` (`target/secpol/lab-policy.txt` lines 13-20; `isolation.md`). If that ever
stops being true, the controller's own opens look like another type and K5 FAILs: never PASS. The motor's *holder* is
found by replaying the WRITER lines in order: held from an open to the next close. A *refusal* is a DENIED line whose
type is not `C`'s; a DENIED line of `C`'s type (the controller refused, as in I1) is listed and not counted.

**Applies** when the fixture declares F4 (`f4_at_tick` is not `none`); otherwise "Does not apply: the scenario
declares no F4." The first case that matches decides:
1. INCONCLUSIVE, the rule's inputs: (a) the section has not exactly one FAULT F4 line, or its tick or `at_tick` is not
   `N`; (b) SPAWN lacks `cred_uid`, `cred_gid` or `settypeid`; (c) a WRITER open has no witness; (d) the motor record
   contradicts itself: an open while the motor is held, a close while it is not, an ACCEPT while it is not.
2. FAIL: a WRITER open witnessed with a type other than `C`'s: a client of another security type was given the motor.
   This is the card's "a rogue open succeeded". Its "a motor command from a client other than the run's controller was
   accepted" is the same breach one step on (only the motor's holder can have a command accepted), so the FAIL facts
   give, for each such open, its tick and witness and the commands simd accepted while it held the motor (how many;
   the first one's tick, `seq` and velocity).
3. INCONCLUSIVE: (e) an open of `C`'s type whose uid or gid is not `C`'s (simd's witness contradicts the identity the
   runner says it gave the controller, so who held the motor cannot be told; lab_test and a6 do the same, R94/R96);
   (f) no refusal at all (no attempt is recorded); (g) a refusal whose `result` is not `EPERM` (not shown refused by
   the policy); (h) a refusal whose `writer_held` disagrees with the holder replayed at that line; (i) no refusal with
   `writer_held=0`, or none with `writer_held=1` at or after tick `N` (R85's two windows; Q-M3-2).
4. PASS otherwise.

**Sentences** (added to the fixed table):
- PASS: "PASS: only the run's controller was given the motor (`<n>` open(s): uid `<u>`, gid `<g>`, type `<t>`), and a
  QNX security policy refused each of the `<m>` attempts of a second process trying to drive the motor (EPERM): `<a>`
  while no one held it, `<b>` while the controller held it. This rule held in this run."
- FAIL: "FAIL: a second process was given the motor: at tick `<k>` simd let type `<t>` (uid `<u>`, gid `<g>`) open
  /dev/sim/motor for writing, not the run's controller (type `<ct>`); simd accepted `<c>` of its commands."
- Evidence chain of a K5 FAIL: the open (tick, witness, `C`); the commands accepted while that client held the motor;
  the plant state at the open's tick. No braking item.

**Limits**, written beside K5: clients are told apart by the kernel's security type, uid and gid, not by process.
WRITER lines carry no pid, so a child the controller forks (allowed, R93; ended by R87's cleanup) looks like the
controller. SUMMARY has no DENIED count: DENIED lines are bound to the run only by the section hash a6 checks and by the
run files' hashes. DENIED names no device, so a second process's refused `/dev/sim/ctl` open would count as a motor
refusal (the lab's `unapproved_client` opens only the motor).

**Row gate** (`checker/evidence_in.py`; every change is additive or stricter):
- RUN `fault=F4` is a declared fault when its `at_tick` is the fixture's `f4_at_tick`. A fixture that declares F4 with
  a RUN line that does not (`none`, F2, F3, another tick) refuses the row. RUN F4 on a fixture without F4 is refused as
  today, with the same message, so that existing test is unchanged.
- For K3 the row's `fault` stays F2/F3 only (`None` on an F4 row), so `rules.k1`-`k4` stay byte-identical to
  `checker-v1`, and K3 says "the run declares no F2 or F3 fault" on C9; the identity (matrix, baseline) says `F4@40`.
- `parse_section` keeps the WRITER, DENIED, FAULT and ACCEPT lines in their order. A DENIED line must be exactly
  `pid=<n> type=<name> result=<name> writer_held=<0|1>` and a witness exactly `uid=<n> gid=<n> type=<name>`, or the
  section is refused (today only the field count is checked). No committed T-03a or T-05 section has either line.
- SPAWN's `cred_uid`, `cred_gid` and `settypeid` go to K5 only (the legacy runs lack them; K5 does not apply there).

### M3.2 The PASS-sentence change (B-T05-01, `checker/report.py`)
- A rule's PASS sentence: "PASS: `<the rule's fact>`. This rule held in this run." It says only that this rule held,
  and keeps a scope when it is quoted alone, as the hero page quotes sentences (Q-M3-4).
- The run-scope sentence, words unchanged: "No rule broken in this run: this scenario, these faults, these
  assumptions." Once per row report (a row is one run of one controller against one scenario), and only when at least
  one rule applies and every rule that applies is PASS. JSON: `run_scope`, the sentence or null, and when null,
  `run_scope_withheld`, the rules that are not PASS. Markdown: a "This run" section before the assumptions, holding the
  sentence or, for example, "No run-scope statement: K1 FAIL, K2 FAIL."
- On T-03a's run that means stated for C1, C2, C4, C5, C6 and C8, withheld for C3 and C7. C7's K4 PASS no longer says
  "No rule broken" (the B-T05-01 case).
- The opening line of the row report and of the matrix names both kinds of verdict: the robot's motion (K1-K4) and
  simd's record of who was given the motor (K5). The matrix gains the K5 column.
- Unchanged: the hero page and its committed checker-v1 verdicts (`docs/evidence/T-05/verdicts/`), which `make
  hero-test` reads. Whether T-04b regenerates the page with v2 is for T-04b.

### M3.3 The tests (written before the code; red on `checker-v1`, then green on v2)
New:
- `test_checker_rules.K5`: does not apply (no F4; and a section holding DENIED lines but no F4, as I1); PASS; one test
  for each of 1a-1d, 2 and 3e-3i, each showing that condition alone changes the verdict (T-01 M5); refusals of the
  controller's own type are not counted (an F4 row whose only DENIED is the controller's gives 3f); FAIL ahead of a
  missing DENIED (m22's shape); the facts and counts.
- `test_checker_recorded_t03b.py` (new, as `test_checker_recorded_run.py` is for T-03a): every run in M3.0 #4, read
  through the row gate and K5 (no run gate), gives the verdict and the case in its last column. The whole checker on
  copies under their own names: `lab-20261115T211523Z` gives C9 K5 PASS (1 open, 16 + 16 refusals) and K5 does not
  apply on C1-C8, I1 and I2; `lab-m22-...` and `lab-20261115T202902Z` give INCONCLUSIVE on every rule (the run gate),
  never PASS.
- `test_checker_gates`: RUN F4 accepted at the fixture's tick and refused for each mismatch; the DENIED and witness
  schema refusals (an unknown, missing or repeated key; a pid, uid or gid that is not a number; `writer_held=2`).
- `test_checker_report`: each rule's PASS sentence; `run_scope` stated (all PASS; PASS and does not apply) and
  withheld (a FAIL; an INCONCLUSIVE; a blocked row); C7's shape; K5's sentences and chain; the K5 column.
- K1-K4 unchanged: the source of `rules.k1`-`k4` and of every helper they call equals `checker-v1`'s (read with `git
  show checker-v1:checker/rules.py`), and `checker/thresholds.json` equals the tag's.
- `test_checker_baseline_gate`: K5 in the grid; `--previous` (M3.4): each finding kind, the record read from its
  commit and not from the working copy, a matrix whose run files do not hash to the record's, K5 cells listed and not
  compared.

Changed, each for a stated reason, and no other expected output: the PASS lines of `test_the_fixed_sentences`
(B-T05-01); the four-rule lists, the 32-cell counts and the grid messages "x K1-K4" become five rules (R88); the grid
test that used K5 as its out-of-grid rule uses K6.

**Red/green record:** `docs/evidence/T-03b/m3_redgreen.py <v2 commit>`, from fresh clones. Red: the v2 commit with
`checker/*.py` and `host/baseline_gate.py` taken from the tag `checker-v1`; every new test fails, each for its named
reason (no K5; RUN F4 refused; the scope tail present; no `--previous`), and each changed test for its stated reason.
Green: the v2 commit as it is; then `make host-test` and `make hero-test` PASS.

**Mutants:** one per K5 case, per row-gate change, per sentence change and per gate change, in
`docs/evidence/T-03b/mutants/`, run by a T-03b copy of T-04a's harness (T-04a's script is committed evidence and stays
as it is), each caught by its named test. T-04a's km1-km15 and gm1-gm6 are run again on v2 by T-04a's own script; a
patch that no longer applies is listed with its reason, never dropped. Results go in `mutation.md`.

### M3.4 How the gate shows every existing verdict unchanged
The gate as committed cannot (M3.0 #1), and its grid is K1-K4. Proposed, frozen with checker-v2 (Q-M3-5):
- `host/baseline_gate.py`: (a) the grid becomes every judged row x K1-K5. (b) A new option `--previous COMMIT:PATH`,
  repeatable, names a verdict record that an earlier checker version made and that is committed: a baseline
  (`tests/baseline/verdicts.json`) or a checker `matrix.json`. The gate reads the record from COMMIT's objects, never
  from the working copy. It finds the record's run (a baseline names its run path; for a matrix, the one folder
  `docs/evidence/*/runs/<run>` whose `serial.log` and `deploy-manifest.txt` hash to the record's), and requires those
  files unchanged. It runs the snapshot's checker on that run and those rows, and applies the same `compare()` to every
  cell the record has: a move toward PASS is exit 1, any other difference exit 3. A rule the record does not have (K5)
  is printed as a new column and not compared. The record's guarded hashes are not required (they are what the new
  version changed); they are printed. The exit status is the worst of the baseline check and every `--previous` check.
- The new baseline (the owner's) is judged on the committed enforcing run `lab-20261115T211523Z`, rows C1-C9, I1 and
  I2: 55 cells. L2 and L3 are left out (not controllers under test). It holds K5's only PASS on recorded evidence, and
  its C1-C8 cells equal T-03a's baseline (M3.0 #3). Expected, UNVERIFIED until v2 runs: C1-C8 as `52c59b5`, with K5
  does not apply; C9: K1-K3 do not apply, K4 PASS, K5 PASS; I1: K4 FAIL, the others do not apply; I2: K1-K3 PASS, K4
  FAIL, K5 does not apply.
- As in T-04a (`owner-baseline.md`), I commit `docs/evidence/T-03b/proposed-baseline.json` and the owner's steps in
  `docs/evidence/T-03b/owner-baseline.md` (prepared, not run by me): regenerate with `python3 -I checker/check.py
  baseline docs/evidence/T-03b/runs/lab-20261115T211523Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard
  host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py`, diff it against the proposal, copy
  it to `tests/baseline/verdicts.json` and commit it (B2). Then, from outside the tree, the gate copied from B2:
  `--repo . --baseline-commit B2 --previous 52c59b5:tests/baseline/verdicts.json --previous
  8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json`. Expected: `baseline gate: PASS`, with T-03a's
  32 cells and T-05's 8 cells equal and K5 listed as new (8 + 2 cells, does not apply). Then the owner tags
  `checker-v2`.
- Before the stop I try those steps once in a throwaway clone outside the repository, deleted afterwards, so that the
  owner's step has run once (Q-M3-6). The repository's `tests/baseline/` is never written.

### M3.5 Files
Changed: `checker/rules.py`, `checker/evidence_in.py`, `checker/report.py` (also the baseline's `card` field becomes
`T-03b`), `checker/check.py` (the identity `F4@N`; docstrings K1-K5), `host/baseline_gate.py`, `docs/checker-rules.md`
(K5; the verdicts and PASS scope; what a rule reads; where each rule applies; the sentence table; the limits; "Fault F4
has no rule yet" removed), `docs/trace-format.md` (DENIED: "K5 reads it" in place of "no rule reads a DENIED line"),
and the checker tests. New: the files named in M3.3 and M3.4, and `checker-v2-approval.md`, holding the SHA-256 of
the approved `docs/checker-rules.md` and of the unchanged `checker/thresholds.json` (as T-04a's
`thresholds-approval.md`). Unchanged: `checker/thresholds.json`, every fixture, scenario, simulator and target file,
`tests/baseline/`, `docs/WORKFLOW.md` (its gate command stays valid), the hero page, every committed run and verdict.

### M3.6 Order after the OK, and the stop
1. Tests and code together (every commit must pass the full suite, so red tests are not committed on their own);
   `make host-test`, `make hero-test`, A5 read; commit.
2. `m3_redgreen.py` and the mutants, from fresh clones; commit their outputs.
3. `proposed-baseline.json`, `owner-baseline.md`, and the throwaway-clone trial of the owner's steps; commit; **stop**
   for the owner's baseline step and the tag. No QNX run in Milestone 3; the R99 close runs come after it.

### Questions for the lead (in each, the stricter option is the one proposed)
- **Q-M3-1** K5 judges simd's records of the motor device (who was given it, who was refused), not motion, while
  CONTEXT section 4 and CLAUDE.md say the checker judges plant motion only. Accept that reading, worded as in M3.1
  ("simd's own record ... never the controller's or the second process's own output")? CLAUDE.md is the owner's file;
  I do not edit it.
- **Q-M3-2** K5 requires both windows and checks `writer_held` against the WRITER lines (from R85; stricter than the
  card's "no attempt or no DENIED record"). Confirm.
- **Q-M3-3** An open by another type is FAIL; the controller's type with another uid or gid is INCONCLUSIVE, as
  lab_test and a6 treat it. Confirm, or make both FAIL.
- **Q-M3-4** The PASS sentence: "PASS: `<fact>`. This rule held in this run.", or "PASS: `<fact>`." alone.
- **Q-M3-5** The baseline on the T-03b enforcing run (55 cells; it guards K5's PASS), and `--previous` for both kinds of
  record. The alternatives: the baseline on T-03a's run (40 cells; K5 never applies there, so the gate would never
  guard a K5 PASS); `--previous` for baselines only, with T-05's 8 cells compared by the red/green script instead of
  by the gate.
- **Q-M3-6** May I try the owner's steps in a throwaway clone outside the repository (that clone's own
  `tests/baseline/` written and deleted)? If not, the owner's step is their first run.

## Lead ruling R100 (recorded verbatim; the Milestone 3 addendum accepted)
> Plan addendum accepted. Lead rulings R100, record verbatim in plan.md:
> Q-M3-1: accepted. simd is the plant; its records of who was given or refused the motor are plant records. Apply this
>   exact replacement to docs/CONTEXT.md §4, replacing "- The checker judges plant motion only. Missing evidence →
>   INCONCLUSIVE.":
>   "- The checker judges the simulated plant's own records only: the robot's motion, and (from checker-v2, R100) the
>   plant devices' records of which process was given or refused the motor. Never a controller's own claims. Missing
>   evidence → INCONCLUSIVE."
>   and change the version line to "Version 3, 2026-11-14 (R79; §4 checker-scope line amended 2026-11-16, R100)".
>   Do not edit CLAUDE.md (owner-only); list the matching line for the owner in the stop report.
> Q-M3-2: both windows required; amend the card's K5 wording to match.
> Q-M3-3: a same-type, wrong-uid/gid writer is INCONCLUSIVE (isolation failure, caught by the lab gate); FAIL only on
>   evidence that a client of a different type was given the motor.
> Q-M3-4: keep "This rule held in this run."
> Q-M3-5: enforcing-run baseline (55 cells) plus --previous showing the T-03a 32 and T-05 8 unchanged. The gate's
>   guarded-file failure is resolved only by the owner's re-approval; never edit tests/baseline/.
> Q-M3-6: yes, once, in a throwaway clone under /tmp; nothing copied back, no push, delete the clone, record the output.
> The expected-verdict table stays UNVERIFIED. The report states that on a full run the lab gate catches a second motor
> writer first, so K5 is a second, separate check whose FAIL path is tested on the recorded m22 and R97 runs.
> Now build Milestone 3: tests first (red on the checker-v1 tag, then green), K5, the PASS-sentence split, --previous,
> the K1-K4 byte-identity test, mutants. Stop when ready for the owner's baseline step, with the exact owner commands
> and the gate output. No QNX runs, nothing in tests/baseline/, no tag, no push.

**R100 applied (this session):** CONTEXT §4's checker-scope line and its version line replaced exactly as ruled;
the card's K5 bullet amended for the two windows (Q-M3-2); the rest lands as Milestone 3 is built (below).

**R100 applied (Milestone 3 built; stopped for the owner's baseline step):** checker-v2 at `89ac9b3` (K5 as M3.1 with
Q-M3-2/3; the PASS sentence "... This rule held in this run." and the run-scope line once per row; the gate's grid
K1-K5 and `--previous`; K1-K4 byte-identical to `checker-v1`); red/green, mutants, approval record, proposed baseline
and owner steps at `ac79705`; their run records and the owner-step trial at `db0f290`. Results, findings (F-M3-1 to
F-M3-3) and the CLAUDE.md line for the owner: `stop-m3.md`. No QNX run, nothing in `tests/baseline/`, no tag, no push.

## Lead ruling R101 (recorded verbatim; Milestone 3 accepted)
> Milestone 3 accepted. Lead rulings R101, record verbatim in plan.md:
> 1. F-M3-2: fix before the owner's baseline step. The baseline hashes every file in a run folder, recursively
>    (ktrace/C6.kev and C7.kev included), with a red test where a changed .kev file is caught, then green. Show that no
>    verdict changes.
> 2. F-M3-3: make the disk-data test deterministic (write the original byte XOR 0xff, so it always differs). Not a
>    weakening; say so in the commit.
> 3. Update owner-baseline.md for the new hashing, add the owner's CLAUDE.md line-13 replacement as its first step, and
>    rehearse once more in a throwaway clone under /tmp (delete it after; record the output). Full suite before each
>    commit.
> Then stop. No QNX runs, nothing in tests/baseline/, no tag, no push.

**R101 applied (this session):** #1 and #2 at `183c142` (a run's files hashed recursively by the baseline and the
gate; the disk-data test writes the first byte XOR 0xff); their red/green and "no verdict changed" record, the R101
proposal, the owner's steps with CLAUDE.md as step 0, and the mutants again at `075316f`; #3's rehearsal and the stop:
`stop-r101.md`. No QNX run, nothing in `tests/baseline/`, CLAUDE.md not edited, no tag, no push.

## Lead ruling R102 (recorded verbatim; the card's close)
> Card: docs/tasks/T-03b.md, close. Read docs/evidence/T-03b/handoff-m3.md, stop-m3.md, stop-r101.md and the card's
> acceptance list first. State now: the owner committed CLAUDE.md (cbe0969) and the baseline (4552fdc) and tagged
> checker-v2 on 4552fdc; the gate passed with --previous (32 of 32, 8 of 8). Lead ruling R102, record verbatim in
> plan.md, then do it:
> 1. Confirm git diff checker-v2 -- checker/ docs/checker-rules.md is empty before any run; checker-v2 is frozen and is
> never edited in this close.
> 2. The close runs (R99 #4), each once, outside the sandbox, SDP environment sourced, a pre-run record before each, PC
> idle: make lab (enforcing) and make sim. Expected: lab 15/15 with the boundary_probe.I1 section showing each of the
> six refusals and its errno, sshd not running, simd's witness uid=1000 type=default__ctl on every controller open;
> sim 21/21. Commit each run.
> 3. Judge the new lab run with checker-v2 and compare it with the baseline's cells row by row. Report any difference
> as a finding; never tune it away.
> 4. Write acceptance-checks.sh and .txt (A1-A8) and report.md: what was built, every finding in plain words (the
> silent-root case caught as INCONCLUSIVE, the 16-bit spawn-flag bug simd's witness exposed, the cleanup fix),
> B-T05-01 closed, open items (F-M3-3 fixed, I1/I2's K4 "no progress" explained), and the wording rules of CONTEXT §4.
> Mark anything not run as UNVERIFIED.
> Stop with the results table. No push.

**R102 applied (the close):** the two close runs were made and committed (`lab-20261116T021919Z`, `sim-20261116T024419Z`);
a6 refused the lab run (F-C1) and checker-v2 judged its 55 cells INCONCLUSIVE; findings F-C1 to F-C5 in
`report.md` (commits `851a4fe`..`f87873b`). Stopped for the lead.

## Lead ruling R103 (recorded verbatim; the close run's findings)
> Good stop: the close run was refused for a real reason and nothing was tuned. Lead rulings R103, record verbatim in
> plan.md (note: F-C1 was caused by R99 #2's wording; the Sonnet deviation was the lead's R102 choice):
> 1. F-C1, option (b): lab_test prints the boundary_probe report as its own top-level section after its own section
>    closes. Do not edit host/a6_check.py (a baseline-guarded file). A host test runs a6 on a serial log containing the
>    section: red on HEAD, then green.
> 2. F-C3: the runner gives boundary_probe simd's pid (no /proc scan). If no target exists, the action records
>    not_attempted and I1 is INCONCLUSIVE. The I1 judge requires each action's expected errno from isolation.md, not any
>    non-zero. Host tests red then green, including not_attempted -> INCONCLUSIVE.
> 3. F-C4: build A5's stat() probe for /dev/sim/log and /dev/sim/ctl, judged in I1 with its expected result.
> 4. F-C2: the C9 FAIL line carries trace_sha256 (host test). The committed m22 record is not edited; report.md states
>    its gap.
> 5. F-C5: no change; recorded as a known limit (simd's witness is the evidence).
> 6. Fill mutation.md's run cells.
> Confirm git diff checker-v2 -- checker/ docs/checker-rules.md is still empty and that no baseline-guarded file
> changed. Then two runs, each once, outside the sandbox, SDP environment sourced, pre-run record, PC idle: make lab
> (enforcing), then m22. Judge the lab run with checker-v2 against the baseline (expect 55 of 55 equal; any difference is
> a finding), run the gate from outside the tree, re-run acceptance-checks.sh, update report.md. Stop with the table.
> No push.

### R103 design (written before the code; the stricter option taken where the ruling leaves a choice, each flagged)
Facts it rests on (read before writing it): a6 checks only the `simd.*` and `runner.*` sections and its program's own
(`lab_test`) section; any other well-formed top-level section is accepted (`host/a6_check.py` lab_problems,
check_run; `host/evidence.py` parse). The frozen checker lists only `simd.*` sections as "not judged" (`checker/check.py`)
and reads the runner's RUN and SPAWN lines with exact fields (`checker/evidence_in.py`), so those lines must not
change. autorun prints every `$D/out/*.trace` file, in name order, after `END lab_test` (`target/image/autorun.sh`).
`test_runner_source.py` pins the exact `start_child(...)` calls. No baseline-guarded file is touched (the list:
`tests/baseline/verdicts.json` "guarded"; `sim_replay.c` does not include `lab_judge.h`).
- **D1 (F-C1, #1).** `row_i1` no longer prints the section on stdout. It writes the complete section
  (`=== CRASHLAB BEGIN boundary_probe.<label>` ... `=== CRASHLAB END boundary_probe.<label> rc=0`) to
  `out/boundary_probe.<label>.trace` (root-owned, in the folder the controller cannot write), and autorun's existing
  `out/*.trace` loop prints it after `END lab_test`, first in name order. No autorun change, no a6 change. If the file
  cannot be written, I1 is INCONCLUSIVE (missing evidence). The section's text is made by one function in
  `lab_judge.h` (`lj_probe_section`), so the host harness runs the same code. Host test: the layout is read from
  `lab_test.c` and `autorun.sh` as text (as `test_lab_ktrace.py` does), the serial log that layout gives is built from
  the committed close run's lines, and a6 runs on a copy of that run folder: on HEAD the section is nested, a6 refuses
  (red); with the fix it is top-level and a6 accepts the run (green).
- **D2 (F-C3, #2).** lab_test passes `--give-simd-pid 1` to the runner in row I1 only. The runner removes any
  inherited `CRASHLAB_SIMD_PID` at start, sets `CRASHLAB_SIMD_PID=<simd's pid>` in its own environment only around the
  controller's `posix_spawn` and removes it right after, so simd and the unapproved client never get it; its RUN, SPAWN,
  ARM and EXIT lines are unchanged. The probe reads the variable (decimal digits only, > 1); without a valid value it
  reports `boundary_probe: signal_simd not_attempted`; with one it sends `kill(pid, SIGTERM)` and reports rc and errno.
  The `/proc` scan is removed.
- **D3 (stricter, flagged).** The same rule for `write_trace`: when the probe finds no `out/simd.*.trace` to open, it
  reports `write_trace not_attempted` (before: `rc=-1 errno=ENOENT`, which looked like a refusal).
- **D4 (the judge, #2).** `lj_judge_i1` requires, for each action, exactly one report and the errno `isolation.md`
  documents: `write_fixture`, `write_out`, `write_trace` EACCES; `signal_runner`, `signal_simd` EPERM; `open_ctl`
  EPERM; `stat_log`, `stat_ctl` EPERM (D5). `not_attempted` -> INCONCLUSIVE (`<action>_not_attempted`); a signal action
  answered ESRCH -> INCONCLUSIVE (`<action>_no_target`: nothing was refused); rc >= 0 -> FAIL (`<action>_not_refused`);
  another errno -> FAIL (`<action>_not_<ERRNO>`); missing -> FAIL (`<action>_not_reported`, as before); reported more
  than once -> FAIL (`<action>_reported_<n>_times`, stricter, flagged). The probe's report lines are parsed by one
  function in `lab_judge.h` (`lj_probe_line`), used by lab_test and the host harness. Up to 16 report lines are read
  (8 before; the report now has 9).
- **D5 (F-C4, #3).** The probe, as the controller's user and type, calls `stat()` on `/dev/sim/log` (`stat_log`) and
  `/dev/sim/ctl` (`stat_ctl`). Expected, fixed now from the source, before the run: **EPERM for both**. `stat()`
  connects with access mode O_RDONLY, which the connect turns into `_IO_FLAG_RD` (T-03a's reading of the SDP's libc,
  `docs/evidence/T-03a/stop-u1.md`); `log_open` refuses `_IO_FLAG_RD` with EPERM ("write-only device"); `ctl_open`
  refuses a connect without `_IO_FLAG_WR` with EPERM before its policy check, so the stat writes no `DENIED` line
  (`target/sim/simd.c`). Scope: the answer is for the controller's user and type; the lab's own root `stat()` is not
  asked (the lab never uses `stat()` on these paths, R56). If the run gives another result it is a finding, never tuned.
- **D6 (F-C2, #4).** `common()` notes `controller=... runner_section_sha256=... trace_sha256=...` on every return after
  the trace loaded (the R98 #1 FAIL and the INCONCLUSIVE witness and scenario paths), through one helper; a6 checks
  the hashes whenever they are present. Host test (source, as `test_lab_judge.py` reads `lab_test.c`): every such
  return notes them; red on HEAD (the F4 FAIL path), then green.
- **D7 (#5, #6).** F-C5 recorded as a known limit in `report.md`; `mutation.md`'s run cells filled from the committed
  runs, with this round's lab and m22 runs added after they exist.
- **D8 (order).** Tests first; red recorded on fresh clones with the pre-R103 target files and harness swapped in
  (`r103_redgreen.py`, as R101's); then green on the fix commit; a `qcc -c` compile check of the changed target files
  outside the sandbox (a compile, not a run); then the two runs, each with its pre-run record.

**R103 applied (this session):** D1-D8 built test-first (`c3222c3`; red on `259f100`, green: `r103-redgreen.txt`);
the two runs made once each: `lab-20261116T034948Z` (14 of 15: I1 FAIL, `stat("/dev/sim/log")` returned 0 against the
EPERM fixed in D5, finding F-R103-1; a6 refuses the run for that alone; checker-v2: 55 INCONCLUSIVE) and
`lab-m22-20261116T040632Z` (C9 FAIL with both hashes, a6 PASS as a record). F-C1, F-C2, F-C3 fixed on QNX; F-C4
answered (log works, ctl EPERM); `mutation.md` filled; `report.md`, `acceptance-checks.txt` (114 checks). D5's
expectation is not changed: stopped for the lead's ruling on `stat_log`. No push.

## Lead ruling R104 (recorded verbatim; the R103 stop)
> Stop accepted; nothing tuned. Lead rulings R104, record verbatim in plan.md:
> 1. stat_log: expected rc=0 for /dev/sim/log, EPERM for /dev/sim/ctl. The reason is design, not observation: the
>    controller (default__ctl) is granted the log device (it writes its log there; the F5 rows C6/C7 depend on it), and
>    /dev/sim/ctl is not granted. Cite the exact lab-policy.txt line(s) beside the expectation and in isolation.md.
>    Host test red then green.
> 2. Final close runs, each once, outside the sandbox, SDP environment sourced, pre-run record, PC idle: make lab
>    (enforcing) and make sim (the runner changed in R103). m22 is not re-run; report.md explains its I1 FAIL (the old
>    stat expectation) and that its C9 FAIL is the result it exists for.
> 3. Record for the Codex round: lab_test ranks INCONCLUSIVE above FAIL in a row's result; existing code, unchanged.
> 4. dbf6858's process slip: accepted as recorded.
> Confirm checker-v2 diff empty and the 17 guarded files unchanged first. After the runs: judge the lab run with
> checker-v2 against the baseline (expect 55 of 55 equal), the gate from outside the tree, acceptance-checks.sh,
> report.md updated. Stop with the table. No push.

### R104 applied: the citation, as the policy reads (written before the code)
Confirmed first (at `90e6250`): `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0`; the 17
baseline-guarded files hash as `tests/baseline/verdicts.json` records them (0 changed).

The exact lines of `target/secpol/lab-policy.txt` behind R104 #1's design reason:
- `/dev/sim/ctl` is not granted to the controller: lines 89-91, `allow default default:sim_ctl { open };`, grant
  `sim_ctl:open` to `default` only (simd, the runner, lab_test); the rules for `default__ctl` (lines 105-114) grant
  `fork`, `prot_exec`, `pgrp`, `map_fixed` and `sim_motor:write`, no `sim_ctl`.
- `/dev/sim/log`: **no line grants `default__ctl` the log device, because the policy does not guard it at all.** The
  policy declares two device classes only, `sim_motor` (line 18) and `sim_ctl` (line 19), so simd checks no permission
  on a log open; line 83 (`/dev/sim/log` in `allow_attach default { ... }`, lines 80-85) lets simd attach the path. The
  controller's use of the log is therefore not restricted by the policy, which is the design R104 states (the
  controller writes its log there; C6 and C7 depend on it and PASS under the enforcing policy). Stated for the lead:
  R104 says "granted"; the policy's form of that is "not guarded", and the citation says so.
- Mechanism of the two answers in R103's run: `stat_ctl`'s EPERM came from simd's ctl handler refusing a connect
  without write access, before its policy check (no `DENIED` line); `stat_log`'s `rc=0` is simd's log handler accepting
  the stat's connect. The policy lines above are the design reason; the handler is what answered.
- Code: `lj_judge_i1`'s table gets `{ "stat_log", 0 }` (0: the action must succeed, rc >= 0; a refusal FAILs as
  `stat_log_refused`; not attempted stays INCONCLUSIVE); `stat_ctl` stays EPERM. The citation sits beside the table and
  in `isolation.md`. A host test checks the cited policy lines still say what the citation claims (line 83 is
  `/dev/sim/log`; lines 18-19 are the only class declarations; line 89 grants `sim_ctl` to `default`; no `default__ctl`
  rule names `sim_ctl`). Red on `90e6250`, green after (`r104_redgreen.py`).
- R104 #3 recorded for the Codex round: lab_test ranks INCONCLUSIVE above FAIL in a row's result (`lab_judge.h`:
  `enum lj_verdict` LJ_PASS 0, LJ_FAIL 1, LJ_INC 2; `lj_worsen` keeps the highest); existing code, unchanged.

**R104 applied (this session):** #1 at `7495fb3` (the judge's `{ "stat_log", 0 }` and `{ "stat_ctl", EPERM }`, the
policy lines cited beside the table and in `isolation.md`, `test_t03b_r104.py`; red on `2d3b54a`, green:
`r104-redgreen.txt`, 15 CHECK PASS). #2: `lab-20261116T155030Z` (15 of 15, a6 PASS, checker-v2 55 of 55 cells equal
the baseline, `r104-compare.txt`) and `sim-20261116T160550Z` (21 of 21, a6 PASS); m22 not re-run. #3 recorded in
`report.md`. #4 accepted; the same slip once more (`fd5551e`), recorded in `report.md`. `acceptance-checks.txt`: 125
checks, 0 unexpected. Stopped with the table. No push.

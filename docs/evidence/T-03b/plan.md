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

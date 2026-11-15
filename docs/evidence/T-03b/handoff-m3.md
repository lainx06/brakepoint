# T-03b handoff -- for a fresh session starting Milestone 3 (written at R99)

Read first: `docs/CONTEXT.md` (scope), `docs/WORKFLOW.md` (process), `CLAUDE.md` (builder rules), and
`docs/evidence/T-03b/plan.md` (every ruling R90-R99 verbatim + R84-R89 summarised). This file is a convenience index
(R14: committed files win). Nothing is pushed.

## State of the card
Milestones 1 and 2 are done and committed. The security deliverables (F4, isolation R86, containment R87) are built,
host-tested, and **verified on target under the enforcing policy**: the R98 Sequencing-step-4 runs gave **acceptance
15/15 PASS**, and the three calibration mutants were each caught (results: `sequencing4-results.md`). R96/R97 fixed the
witness and the `setcred` uid drop (`posix_spawnattr_setflags` is 16-bit and truncated `POSIX_SPAWN_SETCRED`; use
`setxflags`). R99's three code fixes are committed but **UNVERIFIED on target** until the close runs (R99 #4). Host
suite: 865+ PASS. Not pushed.

Enforcing policy `target/secpol/lab-policy.txt` = Part 1 (declarations) + Part 2 (the pass-1 `secpolgenerate` record)
with exactly two marked hand edits: the F4 removal and `allow default self:ability { nonroot signal:9 }` (the cleanup
helper). It compiles (`secpolcompile` rc 0). Hand edits justified in `policy-audit.md`.

## Rulings in one line each
- **R84** (=R57): F-1 (STALL-cap PASS refused with a reason, never "malformed"), F-2 (L2 notes the first late write + a count, keeps trace_sha256), F-3 (the log rule in every lab row), R57a (acceptance-checks.sh in a plain shell, no TMPDIR).
- **R85**: F4 is refused by the policy with EPERM (not the single-writer EBUSY), in both the writer-held and no-writer windows; simd records a DENIED line and the FAULT line per attempt.
- **R86**: isolation -- the controller runs under a restricted security type and a dedicated non-root user; it cannot write fixtures / simd's trace or out files / the out folder, signal simd or the runner, or open /dev/sim/ctl.
- **R87**: containment -- cleanup ends every process the controller started (including one that left its process group); group_gone/user_gone is a claim about all of the controller's user's processes.
- **R88**: checker-v2 (Milestone 3): rule **K5** for F4; split the B-T05-01 PASS sentence; thresholds and K1-K4 logic unchanged; existing committed verdicts unchanged; owner re-approves the baseline; owner tags `checker-v2`.
- **R89**: wording -- "control cycles", "separate checker, frozen before the fix", "owner-approved baseline"; F4 is "a second process trying to drive the motor", refused "by a QNX security policy"; code and evidence keep "tick".
- **R90**: owner away ~3h -- commit the plan, do M1 + M2 code+tests without waiting; take the stricter option on open choices and flag them; stop before any unsandboxed run with the diffs ready.
- **R91**: finish a6's C9/I1/I2 rows and rule 11; user_gone; the TEST_RE `[TSCLDI]` fix; commit.
- **R92**: pass 1 skips the boundary_probe (so ctl_t gets no forbidden grant); /dev/sim/ctl guarded by a sim_ctl:open policy (DENIED; I1 needs EPERM for open_ctl); boundary_probe adds signal_simd + write_trace; A7; one open-mode pass-1 run + policy-audit.md; a6 refuses any new lab run lacking a TEST I1 line.
- **R93**: reconcile Part 1 (2 classes + `type default`); Part 2 = the pass-1 record with exactly one rule removed (F4); isolation.md; then Sequencing step 4 + a results table.
- **R94**: make getpwnam("ctl_user") resolve; fail closed (getpwnam/setcred failure -> INCONCLUSIVE, never a root fallback); SPAWN records the uid/gid/type set; lab_test/a6 refuse any new run whose controller is not uid 1000/default__ctl; disable and record sshd; one pass-1 run + an audit delta.
- **R95**: add an open-mode-only passwd_diag to autorun; up to two pass-1 runs (run 1 also the diagnostic; fix the image and do run 2 without asking if it fails closed); sshd disabled before the enforcing run.
- **R96**: do not trust the controller's geteuid() -- simd is the witness (records the client's uid/gid/type from the kernel on the WRITER line); containment proven with no enumeration (a kill-helper that drops to the user and kill(-1)s it; forking_controller reports its escaped child's pid and the runner confirms kill(pid,0)==ESRCH); print I1's cause; one open-mode run.
- **R97**: fix the uid drop from the QNX docs (`posix_spawnattr_setxflags`, 32-bit -- `setflags` truncated SETCRED); fix the D1 regression (`sim_trace_read.h` reduces the WRITER witness to plain for replay); one open-mode run.
- **R98**: a witnessed default__unapproved motor open = C9 FAIL (F4 broken); add `allow default self:ability { nonroot signal:9 }` (not default__ctl) for the cleanup helper; assemble the final policy (2 hand edits); disable sshd; Sequencing step 4 (make lab enforcing + m22/m23/m24 + make sim), commit each, results table.
- **R99**: sim fix (plain WRITER when no policy type); A3 -- lab_test prints the boundary_probe report into the serial log (its own section) and the I1 judge reads the six errnos; fix/remove the slmctl call (removed); no QNX runs now -- both verified in the close runs after M3; write this handoff.

## What Milestone 3 must do (card R88 + the card's Sequencing step 5; read the card for the exact wording)
1. **checker-v2** (R88), a separate stop, frozen and tagged before the AI scene / step-5 runs:
   - add rule **K5** for F4 (a second process's motor write refused by the policy);
   - split the B-T05-01 PASS sentence;
   - leave the thresholds and K1-K4 logic unchanged, and every existing committed verdict unchanged (show it);
   - the owner re-approves the baseline and tags `checker-v2` (owner-only; the builder never edits tests/baseline/).
2. Keep the wording of R89 (K5's PASS sentence, the report).

## Open close items (R99 #4 and after)
- **Two close runs verify the R99 fixes** (one each, outside the sandbox, SDP sourced, pre-run record, PC idle):
  - `make sim` -- must now be **21/21** (the R99 #1 fix: no-policy-type -> plain WRITER; was 18/21, S4/S5/S6 malformed).
  - `make lab` (enforcing) -- must still be 15/15 AND now carry the **boundary_probe.I1** section with each forbidden
    action and its errno (R99 #2), and show sshd not running (R99 #3).
- **R99 #3 sshd**: the explicit `slmctl "stop ssh"` was **removed** (slmctl was not reliably on the lab image's PATH;
  it errored in run 1). sshd does not run anyway (started but no host key, `--ssh-ident=none`); autorun's sshd_disable
  section records the empty sshd process list (`slay -p sshd`). If the lead wants an explicit stop, find slmctl's full
  path in the lab ifs or write `stop ssh` to /dev/slm, and verify.
- The R96 open-mode run's I2 PASS was recorded UNVERIFIED (broken /proc path); it is **superseded** by the R98
  enforcing run's I2 PASS (escaped_gone=1). C9's F4 PASS stands (enforcing: denied=32, both windows).
- The I1 per-action errno VALUES are now in the evidence via R99 #2's printed section (close run confirms).

## Where things are
- Code: `target/sim/simd.c` (witness), `target/runner/runner.c` (spawn/containment), `target/tests/lab_test.c`
  (the lab judge + row drivers), `target/include/{sim_core.h,sim_trace_read.h,lab_judge.h}`, `host/a6_check.py`,
  `checker/` (checker-v1; checker-v2 is M3).
- Policy: `target/secpol/lab-policy.txt`; mutants: `docs/evidence/T-03b/mutants/m22-m24.patch`.
- Runs: `docs/evidence/T-03b/runs/`; results: `sequencing4-results.md`; audit: `policy-audit.md`; isolation: `isolation.md`.
- Build/run: `make host-test` (sandbox); `make lab [MUTANT=mN] [SECPOL_MODE=open]`, `make sim`, `make a5-check`,
  `make a6-check <run>` need the SDP sourced (`. ~/qnx800/qnxsdp-env.sh`) and run OUTSIDE the sandbox (qcc/QEMU need
  ~/.qnx; accel=tcg, no /dev/kvm). qcc compile check: `qcc -Vgcc_ntox86_64 ... -c -o x.o` (not -fsyntax-only).
- Milestone 3 (checker-v2) is NOT started. No push without the owner.

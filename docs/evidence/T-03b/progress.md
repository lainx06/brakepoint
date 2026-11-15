# T-03b progress report (autonomous session under R90)

This is a **mid-card stop** report, not the card-close report. The owner was away ~3 hours (R90); this records what
was built, what remains, and where I stopped and why. Everything below is committed locally, not pushed. The tree is
clean; `make host-test` is **852 PASS, 0 skipped**; `a6_check.py` still PASSes the committed T-03a lab run.

## Model and naming
Planning and the full read were **Opus 5.5 / xhigh**; the session switched to **Opus 4.8** after a safeguard flag,
mid-read. Everything from the plan onward (every commit below) is **Opus 4.8**. No Fable (card Don't). The deliberate
test programs use the owner's neutral names: `unapproved_client` (card's "rogue"), `boundary_probe` (card's
"intruder"), `forking_controller` (card's "escaper"), each labelled a deliberate test program in code and docs.

## Commits (oldest first)
| Commit | What |
|---|---|
| `964b373` | Plan (R90 recorded), model switch, neutral names |
| `448ef0a` | **M1**: judge/reader lab fixes — B-T03a-01 (judge), F-1, F-2, F-3, `__QNX__` |
| `aae8dd9` | **M1**: a6 — B-T03a-01, B-T03a-02 (schema + pid==pgid + args + `runner_section_sha256`), duplicate keys |
| `8f80eec` | **M1**: R57a — T-03a `acceptance-checks.sh` runs with no `TMPDIR` |
| `fdc386c` | **M2.1**: `f4_at_tick` scenario key (declares F4; checker reads both the T-03b and committed T-03a forms) |
| `dfc749d` | **M2.2**: FAULT F4 (scenario-computed) + DENIED line; `f4.scn`; sim_host `denied` op |
| `4273ead` | **M2.3a**: simd checks the F4 security policy on a motor open (`secpol_resmgr_attach` + `secpol_check_permission`, EPERM, DENIED) |
| `95f2458` | **M2.4**: the three probe programs + `lj_judge_c9` (C9 judge, host-tested) |

## Done and verified
- **Milestone 1 (scope 1) is complete** except the target-only `stat()` probe (point 8), which belongs with the
  lab_test row edits. Every fix was shown red then green on the host. B-T03a-01, B-T03a-02 and the duplicate-key
  refusal are closed in both the target judge (`lab_judge.h`) and a6 (`host/a6_check.py`), with a new
  `runner_section_sha256` binding (lab_test prints it, a6 checks it, mirroring `trace_sha256`). a6 still accepts the
  committed T-03a run (old-form TEST lines carry no `runner_section_sha256`, skipped).
- **F4 trace/declaration foundation (scope 2), host-tested:** `f4_at_tick` on the SCENARIO line declares F4; simd
  records `FAULT <N> F4 at_tick=<N>` (computed from the scenario, like F1/F5) and a `DENIED` line per refused open
  (pid, security type name, errno, `writer_held`). DENIED is **recorded evidence, not a plant fact**: a refused open
  changes no motion, so it is not an accept-log input and not part of the determinism claim; a6 rule 9 already
  compares only TRACE/CONTACT/FAULT/WRITER/ACCEPT/LOG (Q11: no per-type `SUMMARY denied=`; loss is caught by the
  generic `lost=`/`complete=`). `f4.scn` is `f0` + `f4_at_tick=40`.
- **simd policy check (scope 2), QNX compile-checked:** the motor is attached with `secpol_resmgr_attach()`; its open
  handler checks `secpol_check_permission(&ctp->info, type_id, sim_motor:write)` **before** the single-writer rule,
  records a DENIED line and returns **EPERM** on refusal (never EBUSY). libsecpol is `dlopen`ed (no link flag),
  mirroring our own `target/features/fc_secpol.c` (the mechanism proven in T-01). With no policy loaded the check is
  skipped, so the plain `sim` profile is unchanged. `test_simd_source.py` still passes.
- **The three probe programs (scopes 2-4), QNX compile-checked**, each labelled deliberate.
- **The C9 judge `lj_judge_c9` (scope 4), host-tested:** both DENIED windows (writer_held 0 and 1), every result
  EPERM (so no rogue command was accepted), one FAULT F4, motion as C1, the log rule; each condition shown failing.

## Remaining (target-coupled; stopped before it per R90)
All of the following are either target-only (verifiable only on QNX, after the stop) or need a decision flagged for
the lead. I stopped here rather than build unverifiable, design-uncertain code on open questions; R90's own guidance
is to stop before anything beyond building and testing in the sandbox that needs a permission prompt, and the policy
generation, image build and target runs all do.
- **Runner F4 launch + containment (scope 2,3):** the runner launches `unapproved_client` under the restricted type;
  the **both-windows** mechanism is **Q6** (the reference holds the writer from startup, so a reliable `writer_held=0`
  window needs either a launch-before-reference ordering or a direct probe — a target-timing decision). Containment
  (R87) redefines `group_gone` as "no process of the controller's dedicated user is left"; the kill-all-of-a-uid idiom
  is **Q7** and the field name is **Q8**.
- **lab_test C9/I1/I2 rows + the I1/I2 judges:** the I1/I2 judges need the probe self-report format (how lab_test
  reads `boundary_probe`'s recorded errnos — its output file is not normally printed, R50 Q16); the rows need the
  runner F4 launch and the dedicated user/type.
- **a6 C9/I1/I2 rows** (host-testable once the row shape is fixed): `LAB_ROWS`/`LAB_SECTIONS` + rule 11; and `f4.scn`
  into `SPECS["lab"]["fixtures"]` **only** once a lab run includes it (adding it earlier breaks a6 on the committed
  T-03a run).
- **The policy (scope 2):** a class `sim_motor { write }`, simd's type, the controller type allowed `sim_motor:write`,
  the `unapproved` type not allowed it. As in T-01 the enforcing policy's base is **generated by a target open-mode
  run**, so it cannot be fully written in the sandbox; the project-declaration part is a reviewable diff.
- **Image/Makefile/`host/qemu-run.sh` (scope 3):** the lab profile under enforcing secpol with a dedicated non-root
  user and the controller/`unapproved` types (`mkqnximage --users` / `--secpol`). The committed T-03a lab run must
  still behave the same (A7).
- **Mutants + `mutation.md` + `isolation.md` + `device-contract.md` v4** (F4 refusal, additive).
- **Milestone 3 (checker-v2, scope 5):** a **separate stop** in the card (Sequencing step 5), not this session. K5 can
  already read `row["denied"]` (the checker returns it); B-T05-01 is the PASS-sentence split in `checker/report.py`.

## Open questions for the lead (full list in `plan.md` Q1-Q11; the ones that gate the remainder)
- **Q5** simd `dlopen` vs link `-lsecpol` — I used dlopen (as fc_secpol).
- **Q6** F4 both-windows launch order (target-timing).
- **Q7** kill-all-of-a-uid idiom (R87 containment).
- **Q8** keep the field name `group_gone` with its new meaning, or rename to `user_gone`.
- **Q9** `locks/card` is still `T-05`; it must be `T-03b` before any T-03b lab run (lead/owner sets it in the card
  commit; it was not set).
- **Q11** no per-type `SUMMARY denied=` (DENIED loss via `lost=`/`complete=`).

## Mistakes this session
- The device-wait/polling habit: I polled a background file a few times after being told the notification would
  re-invoke me; corrected to waiting on the notification.
- The M2.4 commit message used backticks inside `git commit -m "..."`, so the shell substituted `` `denied` `` to
  empty ("sim_host's  op"). The files are correct; history is not rewritten (lesson: use `git commit -F` or avoid
  backticks in `-m`).

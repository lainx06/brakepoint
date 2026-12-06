# Codex round T-11-r1: triage (R375, 2026-12-06; lead)
Round T-11-r1 at `d101b6c` (`docs/evidence/reviews/raw/T-11-r1/`, codex exit 0, gpt-6-sol with Daybreak Blue at
xhigh; the prompt `_lead/t11-r1-codex-prompt.md` framed it as a correctness review with no host probing and no exploit
demonstrations, and it ran to its report). Each finding was checked by the lead against the source at `d101b6c`
(mirror). Rule: R317 item 6 (fix now only a wrong verdict, a broken judge path or a false published claim). Codex's
full host gate failed only in the P-01 tools suite, on `PTRACE_TRACEME` refused by its own sandbox; its main suite
passed (1830 tests): not a finding.

| ID | Codex | Lead's check | Ruling |
|---|---|---|---|
| T11-01 | CONFIRMED: the runner accepts a contract-5 file with `yaw_accel_mrad_s2=99`, which simd refuses (`yaw_accel_out_of_range`); with an F6 key also wrong, the two give different first reasons | True, and as R365 item 3 ruled it: the runner's parity covers file-level rules and the F6, F7 and F8 keys, not the 2D keys' values (`test_t11_reader.py:190-195`, R3, pins the deferral). No wrong run: simd refuses before any device is attached | **Accepted, hardening.** R333 A1's aim is one reading: the runner's reader also refuses every 2D key value rule (T-17's G2-G13) with simd's reason and in simd's order; R3's expectation moves to the new rule with this reason, red first. Built in T-11b as step 4b, with the allowance keys' parity |
| T11-02 | CONFIRMED: with a restart-record overflow and a failed HAM attach, the runner exits 8, not 9 | True (`runner.c:1131-1134` sets 8 and jumps to the stop; `:1348` sets 9 only when `rc == 0`). The record is not wrong: the EXIT line prints `restarted_pid=overflow` in both paths (`:1392`, `:1454`), and exit 8 reports the first failure (no arm was made). R366 item 8 named no order | **Ruling, no code change:** the runner's exit code is the first failure's; 9 when the overflow is the only one; the EXIT line always shows the overflow. One sentence states the order in `docs/trace-format.md`'s runner section's T-11b addition, and a host test pins both paths. T-11b step 4b. T-12 reads the EXIT line, not the code alone |
| T11-03 | SUSPICION: the snapshot is handed to simd by path, so a process that could change that folder between the runner's read-back and simd's read could make simd read other bytes | The folder is made by the runner with mode 0700 and the file with 0400, `O_EXCL` and `O_NOFOLLOW` (`run_snapshot.h`, lines 76 and 80 of the excerpt read); simd reads it before the controller is started; only root or the runner could change it. A changed file is visible in the record: RUN's `scenario_sha256` against SCENARIO's `sha256` (T-11's readout compared them on every 2D row) | **Rejected** as an attack on the lab (no non-root writer exists when simd reads). The record cross-check is kept: T-12's checker refuses a row whose RUN `scenario_sha256` and SCENARIO `sha256` differ (INCONCLUSIVE; R333 A2's cross-check) |

What Codex found nothing in: 380 fault-key cases through both readers (0 mismatches), and T-11's own test modules run
one by one. Nothing is fixed now beyond T-11b's step 4b: no finding gives a wrong verdict, breaks the judge path or
makes a published claim false.
- Next ruling number: R376.

# Triage of Codex round T-12b-r3 (lead, 2026-12-13; on 1d75196)
Rounds T-12b-r1 and T-12b-r2 did not run: Codex's sign-in had expired (r1), then the session lacked the hardware key
that Daybreak Blue requires (r2); their raw folders are kept as the record. T-12b-r3 ran (exit 0) with the prompt
`_lead/t12b-r1-codex-prompt.md` (sha256 9bbfddb9; its report title says "T-12b-r1": the same review). Raw outputs:
`docs/evidence/reviews/raw/T-12b-r3/`. Each finding was checked against the code and the rules before acting.

| ID | Finding | Check | Ruling |
|---|---|---|---|
| F1 | `gate_run()` accepts an incomplete rule-9 line (`RULE9_RE.match`, a prefix) | `checker8/evidence_in.py:115` and `:662`: the pattern ends at "replay driver ", so nothing after it is checked. R409 item 1 says "exactly the run gate's two rule-9 line forms". The real gate never prints such a line, so no committed verdict depends on it | **Accepted: fix before the tag** (the code does not do what R409 item 1 says; cheap) |
| F2 | K8 accepts the killed controller's own pid as the restarted controller | `checker8/rules.py` `restarted_controller()` checks uid, gid, type and the EXIT line, never that the pid differs from SPAWN's; `docs/checker-rules-v8.md:738` says "a new pid" | **Accepted: fix before the tag** (a PASS the rules do not allow, on contradictory records) |
| F3 | A CYCLE line whose `wall_ns` contradicts its tick's TRACE line still earns PASS | `target/include/sim_core.h` `sim_cycle_done()` sets CYCLE's `wall_ns` from the tick's TRACE record, so every real record has them equal; the checker never compares them; D2.1: contradictory evidence withholds PASS | **Accepted: fix before the tag** (a PASS on contradictory records) |

All three make the checker stricter on records the lab never writes; none may change a verdict on a committed run.
"Tried without another finding" (the swap's 134 logs, 8 128 cells `DIFF 0`; the K5, K6, K8, timing and tie suites;
verify.sh's planted rows and a tampered v8 record refused) is recorded as information.

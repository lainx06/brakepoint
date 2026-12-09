# Codex round T-12-r1: triage (R393)

Lead, 2026-12-09. Round run by the owner with `tools/loop/review.sh T-12-r1 0ca7599 t12-r1-codex-prompt.md codex`
(prompt sha256 6e8cf485; Daybreak Blue, xhigh; codex exit=0). Report: `docs/evidence/reviews/raw/T-12-r1/
codex-last-message.txt` (sha256 26ddf162). Each claim checked against `checker8/` at `0ca7599` before ruling.

| ID | Codex's claim | Lead's check | Ruling |
|---|---|---|---|
| F1 | An early F2 whose FAULT line says `sent=0` gives K4 "does not apply" where the rule's inputs make it INCONCLUSIVE | `checker8/rules.py` `k4()`: the case-1 return (`early`, "does not apply") comes before the input checks; `fault_line_problem()` runs only later, inside `k4_excuse()`. D2.1 puts step 5 (each rule's inputs) before step 6 (the rule) | **Accepted.** Not a PASS, but the wrong answer on contradictory evidence |
| F2 | An early F8 with a supervisor motor open gives K4 "does not apply" where `docs/checker-rules-v8.md` says INCONCLUSIVE | The same early return precedes `supervisor_opened()` in `k4()` | **Accepted** |
| F3 | An F8 whose FAULT line says `sent=0`, or names another process group, still earns K4 PASS (case 3, excuse F8) | `k4_excuse()` checks only the F8 line's count and tick, never `sent` or `pgid` (the F2/F3 path uses `fault_line_problem()`) | **Accepted, the most serious:** a PASS on evidence that contradicts itself |
| F4 | A REJECT line with `seq=4294967295` is refused, though the motor's sequence is a `uint32_t` | `checker8/evidence_in.py:73`: `NUMBER_RE` allows at most nine digits | **Accepted** as a wrong refusal (the row turns INCONCLUSIVE, never PASS) |

**Fixes, in T-12b before any new rule** (each red first with Codex's probe as the red, in one commit):
1. In every rule of `checker8/`, the rule's input checks (fault lines, the supervisor rule, record agreement) run
   before any case that returns "does not apply" or a verdict (D2.1 steps 5 then 6). A test plants each rule's
   inputs contradicting a does-not-apply case and expects INCONCLUSIVE.
2. An excuse or fault the rules rely on is taken only from a FAULT line that `fault_line_problem()`'s checks accept
   (delivered, the controller's own group), for F2, F3, F6, F7 and F8 alike.
3. Every field that records a `uint32_t` (sequence numbers and any other the contract types so) reads
   `0..4294967295`; a search of `checker8/`, `host/evidence8.py` and `host/a6_forms8.py` lists each such field and its
   pattern.
4. T-12's A4 is run again after the fix: `DIFF=0`, `DIFF_V7=0`; any change is a stop.

Nothing else was found by these probes (T-12's geometry, reader, rule and cross-check tests passed). A clean area means
the probes found nothing, not that nothing is there.

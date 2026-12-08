# Codex round T-11b-r1: triage (R383)

Lead, 2026-12-08. Round run by the owner with `tools/loop/review.sh T-11b-r1 e13dd30 t11b-r1-codex-prompt.md codex`
(prompt sha256 9b7bfb06; Daybreak Blue, xhigh; codex exit=0). Report: `docs/evidence/reviews/raw/T-11b-r1/
codex-last-message.txt` (sha256 84307aa2). One finding; each claim checked against the repository before ruling.

| ID | Codex's claim | Lead's check | Ruling |
|---|---|---|---|
| T11B-01 | `tests/host/sim_model.py`'s `scenario_check` takes a 16385-byte allowance file that simd and the runner refuse (`the file is over 16384 bytes`) | Confirmed as run, and documented as the model's scope: `scenario_check`'s docstring (`sim_model.py:769-772`) says "The checks before the lines (an empty file, its size, the final newline) are left to C", and `test_t11b_grammar.py` lines 8-9 and 224 mark the size rows `C_ONLY`, judged by simd and the runner only. Codex's own report says it affects no admission by simd or the runner | **Rejected** as a defect: the behaviour is the stated design, and the C readers refuse the file as the contract says. **For T-12:** no checker, reader or evidence script may use `scenario_check` as the admission test on its own; where one needs a file's admission, it uses simd's or the runner's answer (or checks the pre-line rules itself). T-12's card carries this line |

Nothing else was found: 4,000 mixed allowance and 2D cases agreed between simd and the runner, 4,000 between simd and
the model on acceptance, reason and line; T-11b's 43 tests passed; a host `live` run gave `RECOMPUTE=SAME`,
`reject_total=3`, `lost=0`, `complete=1`; both identities PASS. A clean round is evidence that these probes found
nothing, not that nothing is there.

No code change. T-11b stays closed (R382). T-12's card is next.

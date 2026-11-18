# Verdict matrix of run matrix-contract-only-1-20261118T044640Z

Each verdict is about what simd recorded in one row, in emulation, under these assumptions (listed in each row's report): the simulated robot's motion (K1-K4) and which process was given or refused the motor (K5). A PASS means that rule held in that row; it says nothing beyond it.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second process refused |
|---|---|---|---|---|---|---|---|---|
| M1 | contract-only-1 | f0.scn | none | does not apply | does not apply | does not apply | PASS | does not apply |
| M2 | contract-only-1 | f1.scn | none | PASS | PASS | does not apply | PASS | does not apply |
| M3 | contract-only-1 | f2.scn | F2@250 | PASS | PASS | PASS | PASS | does not apply |
| M4 | contract-only-1 | f3.scn | F3@250 | PASS | PASS | PASS | PASS | does not apply |
| M5 | contract-only-1 | f5.scn | none | PASS | PASS | does not apply | PASS | does not apply |

Sections of this run that were not judged (not among the rows named for this check): none.

# Verdict matrix of run matrix-contract-only-1-20261118T044640Z (engineering output, not published (R187))

Each verdict is about what simd recorded in one row, in emulation, under these assumptions (listed in each row's report): the simulated robot's motion (K1-K4, K7, K8), which process was given or refused the motor (K5) and which messages a device refused (K6). A PASS means that rule held in that row; it says nothing beyond it. Each row's report says whether its run-scope statement is given.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second process refused | K6 Refused messages | K7 No obstacle contact | K8 Regains control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 | contract-only-1 | f0.scn | none | does not apply | does not apply | does not apply | PASS | does not apply | does not apply | does not apply | does not apply |
| M2 | contract-only-1 | f1.scn | none | PASS | PASS | does not apply | PASS | does not apply | does not apply | does not apply | does not apply |
| M3 | contract-only-1 | f2.scn | F2@250 | PASS | PASS | PASS | PASS | does not apply | does not apply | does not apply | does not apply |
| M4 | contract-only-1 | f3.scn | F3@250 | PASS | PASS | PASS | PASS | does not apply | does not apply | does not apply | does not apply |
| M5 | contract-only-1 | f5.scn | none | PASS | PASS | does not apply | PASS | does not apply | does not apply | does not apply | does not apply |

Sections of this run that were not judged (not among the rows named for this check): none.

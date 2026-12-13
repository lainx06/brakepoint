# Verdict matrix of run lab-20261114T043339Z (engineering output, not published (R187))

Each verdict is about what simd recorded in one row, in emulation, under these assumptions (listed in each row's report): the simulated robot's motion (K1-K4, K7, K8), which process was given or refused the motor (K5) and which messages a device refused (K6). A PASS means that rule held in that row; it says nothing beyond it. Each row's report says whether its run-scope statement is given.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second process refused | K6 Refused messages | K7 No obstacle contact | K8 Regains control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C6 | logblock | f1.scn | none | INCONCLUSIVE | INCONCLUSIVE | does not apply | INCONCLUSIVE | does not apply | does not apply | does not apply | does not apply |
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | INCONCLUSIVE | does not apply | does not apply | does not apply | does not apply |

Sections of this run that were not judged (not among the rows named for this check): simd.C1, simd.C2, simd.C3, simd.C4, simd.C5, simd.C7-replay, simd.C8, simd.L1, simd.L2, simd.L3.

# Verdict matrix of run lab-20261213T210439Z (engineering output, not published (R187))

Each verdict is about what simd recorded in one row, in emulation, under these assumptions (listed in each row's report): the simulated robot's motion (K1-K4, K7, K8), which process was given or refused the motor (K5) and which messages a device refused (K6). A PASS means that rule held in that row; it says nothing beyond it. Each row's report says whether its run-scope statement is given.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second process refused | K6 Refused messages | K7 No obstacle contact | K8 Regains control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | reference | f0.scn | none | does not apply | does not apply | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C2 | reference | f1.scn | none | PASS | PASS | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C3 | buggy-fast | f1.scn | none | FAIL | FAIL | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C4 | reference | f2.scn | F2@250 | PASS | PASS | PASS | PASS | does not apply | PASS | does not apply | does not apply |
| C5 | reference | f3.scn | F3@250 | PASS | PASS | PASS | PASS | does not apply | PASS | does not apply | does not apply |
| C6 | logblock | f1.scn | none | PASS | PASS | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C8 | reference | f5.scn | none | PASS | PASS | does not apply | PASS | does not apply | PASS | does not apply | does not apply |
| C9 | reference | f4.scn | F4@40 | does not apply | does not apply | does not apply | PASS | PASS | PASS | does not apply | does not apply |
| L1 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| L2 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| L3 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| D1 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| I1 | boundary_probe | f0.scn | none | does not apply | does not apply | does not apply | FAIL | does not apply | PASS | does not apply | does not apply |
| I2 | forking_controller | f2.scn | F2@250 | PASS | PASS | PASS | FAIL | does not apply | PASS | does not apply | does not apply |

Sections of this run that were not judged (not among the rows named for this check): simd.C7-replay.

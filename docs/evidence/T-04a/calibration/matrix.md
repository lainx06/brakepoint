# Verdict matrix of run lab-20261113T155416Z

Each verdict is about the simulated robot's motion in one recorded row, in emulation, under these assumptions (listed in each row's report). A PASS means no rule broke in that row; it says nothing beyond it.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress |
|---|---|---|---|---|---|---|---|
| C1 | reference | f0.scn | none | does not apply | does not apply | does not apply | PASS |
| C2 | reference | f1.scn | none | PASS | PASS | does not apply | PASS |
| C3 | buggy-fast | f1.scn | none | FAIL | FAIL | does not apply | PASS |
| C4 | reference | f2.scn | F2@250 | PASS | PASS | PASS | PASS |
| C5 | reference | f3.scn | F3@250 | PASS | PASS | PASS | PASS |
| C6 | logblock | f1.scn | none | PASS | PASS | does not apply | PASS |
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | PASS |
| C8 | reference | f5.scn | none | PASS | PASS | does not apply | PASS |

Sections of this run that were not judged (not among the rows named for this check): simd.C7-replay, simd.L1, simd.L2, simd.L3.

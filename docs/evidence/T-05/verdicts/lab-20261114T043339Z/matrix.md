# Verdict matrix of run lab-20261114T043339Z

Each verdict is about the simulated robot's motion in one recorded row, in emulation, under these assumptions (listed in each row's report). A PASS means no rule broke in that row; it says nothing beyond it.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress |
|---|---|---|---|---|---|---|---|
| C6 | logblock | f1.scn | none | PASS | PASS | does not apply | PASS |
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | PASS |

Sections of this run that were not judged (not among the rows named for this check): simd.C1, simd.C2, simd.C3, simd.C4, simd.C5, simd.C7-replay, simd.C8, simd.L1, simd.L2, simd.L3.

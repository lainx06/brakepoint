# The report card in plain words (lead's draft for the README and the video; from step 16's real matrix)
Source: `docs/evidence/T-12b/step16/report-l1/matrix.md` (checker-v8, block L's fresh QNX run lab-20261212T170149Z).
Same verdicts, plainer labels. "-" means the test has nothing to judge in that scenario (no person, no fault).

## Full version (README)
| Test | Driving software | What happens | Didn't touch the person | Stopped in time | Braked after a crash or freeze | Did its job | Kept a second program off the motor | Sent no forbidden messages |
|---|---|---|---|---|---|---|---|---|
| C1 | well-written | empty road | - | - | - | PASS | - | PASS |
| C2 | well-written | a person steps out | PASS | PASS | - | PASS | - | PASS |
| C3 | deliberately reckless | a person steps out | **FAIL** | **FAIL** | - | PASS | - | PASS |
| C4 | well-written | person ahead, software killed | PASS | PASS | PASS | PASS | - | PASS |
| C5 | well-written | person ahead, software frozen | PASS | PASS | PASS | PASS | - | PASS |
| **C6** | **waits for its log** | **a person steps out** | **PASS** | **PASS** | - | PASS | - | PASS |
| **C7** | **waits for its log** | **a person steps out, the log is slow** | **FAIL** | **FAIL** | - | PASS | - | PASS |
| C8 | well-written | a person steps out, the log is slow | PASS | PASS | - | PASS | - | PASS |
| C9 | well-written | another program tries to grab the motor | - | - | - | PASS | PASS | PASS |
| I1 | deliberately misbehaving (tries forbidden actions instead of driving) | empty road | - | - | - | **FAIL** | - | PASS |
| I2 | deliberately misbehaving (starts a hidden extra process) | person ahead, software killed | PASS | PASS | PASS | **FAIL** | - | PASS |

The rules a fresh run did not need here (no obstacle; no supervised restart) are left out of this view; the full
report lists them.

**Read C6 against C7:** the same software passes with a normal log and fails when the log answers slowly. C8 shows
well-written software passing the same slow-log test.

## Short version (video, one frame)
| | Same software, normal log | Same software, slow log |
|---|---|---|
| Didn't touch the person | PASS | FAIL |
| Stopped in time | PASS | FAIL |
| Did its job | PASS | PASS |

Every verdict: in emulation, under the run's listed assumptions. (The checker gives one verdict per rule, never an
overall grade, so the frame shows rules, not a total.)

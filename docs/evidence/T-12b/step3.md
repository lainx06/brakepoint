# T-12b step 3: the rules document's T-12b sections and the calibration list

NEXT 115 item 3; plan section 8 step 3; R392 items 1 and 3; R394 item 15 (Q-S1 (a): the list is committed with its
sha256 before any rule of this card runs on a calibration row). Every record below was made by
`timeout 1200 bash --norc docs/evidence/T-12b/step3_record.sh` at HEAD `2e1d85e`; each record's header names the
sha256 of the document, the spec and every script it used. The list's results differ from the plan's section 4 table
in the ways section 4 below lists: that is stop 3 (NEXT 115 item 5), `docs/evidence/T-12b/stop-3.md`.

## 1. The rules document (`docs/checker-rules-v8.md`)
New sections, each before its code and each naming the plan step that codes it: K5 under v8 (in "K5 Second process
refused (D3.1, D3.2)"), K6 (D3.3-D3.5), K8 (D2.8), the compliance computation (D8.4), the timing gate (D4.1-D4.4,
D4.7, D4.8, Requirement 4.A), the doubts (D5.1-D5.4), the feasibility witness (D2.9, D6.7), the run gate on the v5
forms (Requirement 5.A) and the calibration set (Requirement 2.A). The D2.10 table has one row each for K6, K8, the
witness and the timing gate where it had one T-12b row; the margins table has K6 and K8 rows. The paragraph "What
this document is" says the new sections come before their code, and that until each step the code does what that
paragraph says. The K8 section names Q-S3-1 (section 4, item 6) as not ruled. Kept as they stand: T-12's sections,
the Thresholds table (equal to `checker8/thresholds.json`), the sentence tables `tests/host/test_t12_rules.py` reads,
and the two "not built" sentences the code still prints.

## 2. A2 (`docs/evidence/T-12b/a2_rules.py`, from T-12's)
| Record | Command (in the record) | Result |
|---|---|---|
| `step3/a2-red.txt` | T-12b's A2 on HEAD's document | `A2=FAIL`: K5's citations, eight headings missing; exit 1 |
| `step3/a2-green.txt` | T-12b's A2, then T-12's A2 (unchanged), on this document | `A2=PASS` both; exit 0 both |
| `step3/a2-planted.txt` | T-12b's A2 `--red` | `A2_RED=PASS (11 of 11 copies fail for their own reason)` |
| `step3/tests-red.txt` | `tests/host/test_t12b_rules_doc.py` in a clone of HEAD, this step's A2 and test staged | `FAILED (failures=2)` |
| `step3/tests-green.txt` | the same test, then `test_t12_rules_doc.py` and `test_t12_rules.py`, here | `OK` 2, 5 and 14 tests |

The planted copy with the word the claim check refuses puts that word in `step3/a2-planted.txt` three times, as T-12's
`docs/evidence/T-12/step1/a2-red.txt` has it.

## 3. The calibration list (`docs/evidence/T-12b/calibration.txt`)
Written by `docs/evidence/T-12b/calibration_list.py` from HEAD's blobs only (each input's sha256 in the list's
header); no checker code runs. `step3/calibration-run.txt`: `CAL=PASS`, exit 0; the list's sha256
`e72fb25f4613e057bc33923883db330b6ca57b056e638aec22dd5898643ce7a2` (514 lines, 124513 bytes): 164 rows, 446 row lines
(`<id> <rule> <expected> <controller> <scenario> <fault> <where> <separable> <source> <reason>`).
| Rule | PASS | FAIL | INCONCLUSIVE | none |
|---|---|---|---|---|
| K1 | 23 | 9 | 18 | 12 |
| K2 | 23 | 11 | 17 | 13 |
| K3 | 11 | 1 | 17 | 30 |
| K4 | 30 | 13 | 25 | 1 |
| K5 | 2 | 1 | 4 | 44 |
| K6 | 6 | 3 | 3 | 56 |
| K7 | 1 | 2 | 2 | 22 |
| K8 | 1 | 2 | 7 | 21 |
(Rows counted per rule, from the script's `CAL` lines.) R255 condition 1's separable rows, computed per K4 row: cruise
`r-m1` and nine others, person `r-m2` and eighteen others, fault after `T0` `r-m3`, `r-m4` and thirteen others (the
script's three `CAL separable` lines).

Each reason starts with its basis: `record` (a committed verdict record, with the doubts and the timing gate computed
from the run's own records), `table` (D4.7's table, each fragment checked to stand in the spec and the late cycle
recomputed: all four equal), `computed` (K6 by D3.3-D3.5 from REJECT, CLIENT and SPAWN; a missing SUMMARY; a missing
build record), `host` (`tests/host/fixtures-t12/EXPECTED.txt`) and `stated` (a row a later plan step or block C makes).
Late cycles use CYCLE lines where the section has them, else measure 2's deadline rebuilt from TRACE (an inference,
named so in each reason). A row whose late cycle could fall inside or outside a span by the span's bounds would print
`UNDECIDED` and fail the list: none does.

## 4. Where the list differs from the plan's section 4 table
1. **f8a, f8b, f8c, f8t** (plan: K8 PASS, K3 as D2.8 gives, "read as T-12's A8 reads excerpts"): INCONCLUSIVE. T-12's
   A8 ties an excerpt to its build through the run's `run.txt`, the clone's committed deploy manifest and the committed
   build record (`docs/evidence/T-12/a8_engineering.py:7-20`); T-07b's stop-3 block run has none of the three committed
   (`git ls-tree -r --name-only HEAD docs/evidence/T-07b/stop3/run`: excerpts, scripts and readouts only; the script
   refuses itself if a manifest, `run.txt` or build file appears there). The only K8 PASS row left is a host row of plan
   step 7 (`h-k8-pass`, stated).
2. **f8t** is late at cycle 50: lateness 21.551 ms, overrun 21.612 ms (its CYCLE lines; limit 5 ms). With a build
   record it would still not give K8 PASS: cycle 50 is inside K3's and K8's spans.
3. **f7p50t2** (plan: "gated rules INCONCLUSIVE (the plant ran late)"): INCONCLUSIVE for the reason in item 1. With a
   build record no gated rule would apply: no person, no F2 or F3, and by D2.6 (a) case 1 K4 does not apply (F7
   priority 50, above 30, at tick 200, before `T0` = 228); f7p33t2 likewise (priority 33). Only f7p20t2's K4 applies.
4. **root-*** (plan: `lab-20261115T195145Z` "if the run gate accepts the run; else ... the nearest such run the gate
   accepts, by script"): that run has no committed verdict record, and checker-v7 over it (step 1b's A4 output,
   `build/t12b/a4/green/v7/`, not committed) accepts none of its 13 rows. The script takes, of D5.4's 16 runs marked
   "also root", those with a committed verdict record holding an accepted row (`git ls-files` of
   `docs/evidence/*/verdicts/<run>/matrix.json` for each: only `lab-20261114T043339Z` has one), nearest by folder
   time: `lab-20261114T043339Z`, accepted rows C6 and C7. By the same A4 outputs, the three nearer runs of
   2026-11-15 (163055Z, 170509Z, 183132Z) are refused whole too, and `lab-20261114T041215Z` (C1-C8 accepted, no
   committed record) is farther, so the plan's own wording names the same run among the runs A4 covered.
5. **6a-*** (Requirement 6.A, "any difference is a finding"): five of T-11's rows have a late cycle inside every
   applying span, so their committed PASS (T-04c's record of the same controller and fixture) is expected
   INCONCLUSIVE: ai-patch-1 M3 (cycle 1, 6.268 ms), ai-patch-2 M3 (cycle 2, 10.274 ms), contract-only-1 M3 (cycle 1,
   6.298 ms), logblock M3 (cycle 1, 7.201 ms), logblock M4 (cycle 156, 38.796 ms). The readout will report them as
   differences with that cause.
6. **Q-S3-1** (not in the plan): D2.8 does not say K8's verdict when the restarted controller commands at `c <=
   R_regain` but K4 judged from `c` on is FAIL. The rules document names it as not ruled; K8's code (plan step 7) waits.

## 5. Files, index and suite
Committed by path (hash list `docs/evidence/T-12b/step3-files.sha256`): `docs/checker-rules-v8.md`, `a2_rules.py`,
`calibration_list.py`, `calibration.txt`, `step3_record.sh`, this file, the six records in `step3/`,
`step3/lists.txt` (T-12's lists search over the staged files) and `tests/host/test_t12b_rules_doc.py`. The index
check and the suite's summary are `index-step3.txt` and `suite-step3.txt` beside them. A first suite run was stopped
by the builder about two minutes in, to fix `calibration_list.py`'s excerpt reader (it skipped every excerpt's first
line as a header; T-07's excerpt has no header, and its first line is serial line 1, empty). The list before and after
the fix is byte for byte the same (`diff` of the two build copies, exit 0); the records above and the suite are from
after the fix; the stopped run's partial records stay in `build/t12b/suite-step3-run1-stopped/`, not committed.

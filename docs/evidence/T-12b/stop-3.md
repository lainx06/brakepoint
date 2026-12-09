# T-12b stop 3: the calibration list against the plan's table, and K8's unruled case (NEXT 115 items 3 and 5)
Builder, 2026-12-09 (New York), on `plant-2d` after step 3 (`b28f5a3`). Step 3 is committed: the rules document's
T-12b sections (A2 PASS) and the calibration list (`docs/evidence/T-12b/calibration.txt`, sha256 `e72fb25f...`,
`CAL=PASS`), as `docs/evidence/T-12b/step3.md` records. The list's computed rows differ from the plan's section 4
table in the ways `step3.md` section 4 lists, and K8 has a case D2.8 does not decide. NEXT 115 item 5 says to stop on
a result that differs from the plan; the card's Don't says to stop rather than decide an uncovered case. No code of
plan step 4 is written. This file holds the three questions (sections 2-4) and what needs no ruling (section 5).

## 1. Facts the questions rest on
- T-12's A8 reads an excerpt only through the run's `run.txt`, the clone's deploy manifest and the build record, all
  committed (`docs/evidence/T-12/a8_engineering.py:7-20`). For T-07b's stop-3 block (rows f8a, f8b, f8c, f8t) and
  T-07's block (rows f7p50t2, f7p20t2, f7p33t2) only the excerpts, readouts and scripts are committed
  (`git ls-tree -r --name-only HEAD docs/evidence/T-07b/stop3/run`; `docs/evidence/T-07/readout/records/`).
- The originals are in the owner's scratch folders (names listed; each file hashed and counted by `grep -c` as below;
  nothing else read): for T-07b,
  `~/t07b-scratch/stop3/records/build-t07b.txt` (`98839181...`), `.../records/clone-ref-deploy-manifest.txt`
  (`018e04bb...`), `.../runs/t07bn-20261203T191251Z/run.txt` (`98271301...`) and
  `.../runs/t07bt-20261203T191421Z/run.txt` (`20ec06eb...`): all four hashes stand in T-07b's committed
  `docs/evidence/T-07b/stop3/run/readout.txt`, and its two excerpts' headers name the two `serial.log` hashes, which
  the scratch files have. For T-07, `~/t07-scratch/stop1/records/build-t07.txt` (`48507ce0...`) stands in T-07's
  committed `readout/readcheck.txt`; its manifest (`5d9a9b12...`) and `t07n` run's `run.txt` (`ea727b0f...`) are in
  no committed file (the build record may name them: not read). `grep -c` finds neither the home folder nor the login
  name in any of the seven files.
- f8t is late at cycle 50 (lateness 21.551 ms, overrun 21.612 ms, its CYCLE lines), inside K3's and K8's spans.
- f7p50t2 and f7p33t2 declare F7 at tick 200 with priority 50 and 33, above the controller's 30, before `T0` = 228:
  by D2.6 (a) case 1 K4 does not apply; with no person and no F2 or F3, no gated rule applies to either row.

## 2. Q-S3-1: K8 when the restarted controller commands in time but K4 from `c` FAILs (recommendation first)
D2.8 (a) (R255): K8 PASS needs `c <= R_regain`, the restarted controller's command, "and K4's rule from `c` on ... does
not FAIL"; FAIL is only "when no such command comes by `N + R_regain`"; INCONCLUSIVE when the run ends first or the
client cannot be told. R394 item 7 (Q-K8a (a)) says K8 is not PASS when K4 from `c` is FAIL. Nothing gives the verdict.
- **(a) FAIL**, the reason naming K4-from-`c`'s case and first breaking tick: the restarted controller took the motor
  but did not do its job, which the rule's plain English ("then do its job") counts against regaining control.
- (b) INCONCLUSIVE, with the same reason: the spec gives no verdict, so the checker gives none.
**Q-S3-1b**, the same clause read the other way: when K4 from `c` is INCONCLUSIVE (for example the run ends before a
job point), D2.8 (a)'s words "does not FAIL" give PASS. (a) INCONCLUSIVE (stricter: a PASS never rests on a part
judged on incomplete evidence, CLAUDE.md "Honesty"); (b) PASS, as the words say. Recommended: (a).
Either way K8's code (plan step 7) and its host rows (`h-k8-*` in the list) follow the ruling.

## 3. Q-S3-2: the T-07 and T-07b block rows (recommendation first)
- **(a)** Copy the seven files of section 1 into `docs/evidence/T-12b/t07-records/` (a folder name no `runs/` walker
  keys on) by a committed script that refuses a file whose sha256 differs from the committed record that names it
  (T-07b's four; T-07's build record), lists T-07's manifest and `run.txt` as named only by the build record, if it
  does, else leaves T-07's rows as they are; then the list reads f8a-f8c, f8t and the f7 rows as T-12's A8 reads an
  excerpt. Expected after (a): f8a-f8c K3 by D2.8 and K8 by Q-S3-1's ruling (T-07b's readout gives f8a
  `regain_margin=57`, data only); f8t INCONCLUSIVE (cycle 50); f7p50t2 and f7p33t2 K4 none; f7p20t2 K4 by its record.
  Cost: one script and seven copies of another card's run records under T-12b, a step before plan step 4.
- (b) Keep the rows INCONCLUSIVE as listed: K8's one PASS row is the host row `h-k8-pass` (plan step 7).
- (c) Add an F8 row to block C, which needs HAM in block C's image.
Recommended: (a): it gives the plan's table its target K8 rows from committed, hash-checked records.

## 4. Q-S3-3: the F7 row the timing gate was to show (recommendation first)
The plan's table expects f7p50t2's "gated rules INCONCLUSIVE (the plant ran late)" (R391 item 3). Section 1's last
fact leaves that row no gated rule to withhold, whatever Q-S3-2's answer.
- **(a)** Add a host row at plan step 5, `h-tg-f7`: an F7 hog above simd's 40 on a row with a person (K1 and K2
  apply), late inside their spans, both INCONCLUSIVE; listed in the calibration list with the ruling.
- (b) A target F7 row with a person in block C.
- (c) No new row: R391 item 3's F7 case is then shown on no row (the `h-tg-*` host rows are not F7 rows).
Recommended: (a).

## 5. Needs no ruling (information)
- root-*: the plan's proviso named `lab-20261114T043339Z` (C6, C7), `step3.md` section 4 item 4.
- 6a-*: five of T-11's rows are expected INCONCLUSIVE where T-04c's records say PASS, each for a late cycle
  (`step3.md` section 4 item 5); the readout will report them as Requirement 6.A differences with that cause.

## 6. What the owner and the lead are asked
- Owner: `! tools/loop/handoff.sh docs/evidence/T-12b/stop-3.md`.
- Lead: Q-S3-1 with Q-S3-1b, Q-S3-2 and Q-S3-3. Plan step 4 (the reader) does not read these answers; the builder
  waits for the ruling all the same, as NEXT 115 item 5 says.

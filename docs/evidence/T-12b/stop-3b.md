# T-12b stop 3b: K3 and the motor doubt on an F8 row whose controller is back before its lease runs out
Builder, 2026-12-09 (New York), on `plant-2d` after R396 item 3's copy (`193fc88`; NEXT 116 items 2 and 4). With the
copies committed, T-07b's four F8 rows (f8a, f8b, f8c, f8t) can be tied to their build, and their records show two
cases the spec and the rulings do not decide (sections 2 and 3), plus one more that the host rows will reach (section
4). The card's Don't says to stop rather than decide such a case. Nothing else of NEXT 116 item 2 is written: the
spec amendment for R396 items 1 and 2, the K8 section's update and the calibration list's additions for R396 items 1,
2 and 4 wait for this ruling, because the list's next version must also give T-07b's rows their expected K3 and K8,
and the committed list keeps `CAL=PASS` only if every row has one.

## 1. Facts (`docs/evidence/T-12b/stop3b/f8-facts.txt`, by `docs/evidence/T-12b/f8_facts.py` from HEAD's blobs)
- Ties: both runs' `run.txt` name the commit the clone's manifest and the build record name (`9a5e762`), the build
  record's sha256 (`98839181...`) and the `serial.log` sha256 their excerpt's header names. The commit descends from
  `d5aceed` and `e61bfbd` (`git merge-base --is-ancestor`), and the manifest's staged policy blob (`13c410b438e2`) has
  the `sim_ctl` class.
- Each row: FAULT F8 at N with `sent=1` and the controller's process group; one new pid with the controller's uid, gid
  and type opens the motor (WRITER open and CLIENT line) at N + 5; it is the runner's EXIT `restarted_pid`; no motor
  open of a supervisor type; `c`, its first ACCEPT after N:

| Row | N | `c` | K3's span `N + lease .. c - 1` | `R_regain` | `R_regain - c` | K4 from `c`: `R_t`, held to 400 | Late cycles |
|---|---|---|---|---|---|---|---|
| f8a | 120 | 126 | 130..125, empty | 183 | 57 | 222, yes | none |
| f8b | 150 | 156 | 160..155, empty | 228 | 72 | 222, yes | none |
| f8c | 180 | 186 | 190..185, empty | 273 | 87 | 222, yes | none |
| f8t | 150 | 157 | 160..156, empty | 226 | 69 | 226, yes | 50 (21.551 ms late) |

  `R_regain` and `c - N` equal T-07b's own readout's data lines for all four. From N + 1 to `c` the speed fell by
  `dv_brk` (20000 um/s) every tick, TRACE's state `DISCONNECTED` after the WRITER closed at N (f8t: then `IDLE` from
  its new open), `IDLE` at `c` (the record's `N+1..c` lines); K3 does not read it.
  f8t's runner EXIT says `exit_tick=151` where its FAULT line says 150 (data).

## 2. Q-S3b-1: K3 when its span on an F8 row is empty, `c <= N + lease` (recommendation first)
D2.8 (a) (R255) makes the restart's stop "K3's condition from `N + lease` to the tick before the restarted
controller's first accepted command `c`"; R385 item 10 the same. On all four committed rows that range has no tick:
the controller was back before the lease ran out.
- **(a) K3 does not apply** ("none"), reason "the restarted controller's first command came at `c` (<= `N + lease`):
  no tick to judge": the lease never ran out, so K3's condition never started.
- (b) INCONCLUSIVE, as K3's "the run ends before tick `N + lease`".
- (c) PASS with no tick judged.
Recommended: (a). (c) would give a PASS with nothing judged.

## 3. Q-S3b-2: the "another client was given the motor" doubt on an F8 row (recommendation first)
D5.1's table closes this doubt by "every motor WRITER open paired with a CLIENT line of the controller's pid (R134)"
(`docs/checker-rules-v8.md`, "The doubts"). On an F8 row the second WRITER open (N + 5) pairs with the restarted
controller's CLIENT line, a new pid. Read word for word ("the controller's pid" = SPAWN's), the doubt stays open on
every F8 row, so D5.2 withholds K8's PASS on every F8 run whatever happens.
- **(a)** On an F8 row, from N on, the restarted controller as K8 identifies it (one new pid with the controller's uid,
  gid and type, its WRITER open paired, after N) counts as the controller for the pairing, and must be the runner's
  EXIT `restarted_pid`; any other new holder keeps the doubt open.
- (b) Word for word: the doubt stays open on F8 rows, and K8 is never PASS on a target run.
Recommended: (a). It changes nothing for a row without F8.

## 4. Q-S3b-3: K3 when the span is not empty but ends with the robot still braking (recommendation first)
Not in the committed rows, but a host row of plan step 7 can reach it (a restarted controller whose `c` is after `N +
lease` and before `R_regain`). K3's "PASS when every such tick holds and `v = 0` at `ticks_total`" and its "INCONCLUSIVE
when ... ends with every judged tick holding but the robot still moving" were written for spans that end at
`ticks_total`; an F8 span ends at `c - 1`, where a robot braking within its envelope is still moving (K8 accepts any `c
<= R_regain`).
- **(a)** On an F8 row with `c`, K3 is PASS when every tick from `N + lease` to `c - 1` holds; the standstill is not
  required (K8 judges what follows); its margin is "not applicable: the span ends at the restarted controller's
  command".
- (b) As K3's text: still moving at `c - 1` is INCONCLUSIVE.
Recommended: (a).

## 5. Expected rows after the ruling, if (a), (a), (a)
f8a, f8b, f8c: K3 none; K4 none (F8 at N <= `T0` = 228, case 1); K8 PASS, margins 57, 72, 87; timing gate within.
f8t: K3 none; K4 none; K8 INCONCLUSIVE (cycle 50 inside K8's span 1 .. `R_regain`); timing gate outside. T-07's three
F7 rows stay INCONCLUSIVE (their `run.txt` is not copied, R396 item 3). Then the one commit NEXT 116 item 2 names:
the spec amendment items for R396 items 1 and 2 (and this ruling's, if the lead adds them), the K8 and K3 sections,
and the calibration list with R396 items 1, 2 and 4's rows and T-07b's rows as above.

## 6. What the owner and the lead are asked
- Owner: `! tools/loop/handoff.sh docs/evidence/T-12b/stop-3b.md`.
- Lead: Q-S3b-1, Q-S3b-2 and Q-S3b-3.

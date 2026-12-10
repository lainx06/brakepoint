# T-12b plan step 7, K8: K8 with K3 on F8 rows, and R398 item 1 in K6
Builder, 2026-12-10 (New York), on `plant-2d` after `37a86d5` (NEXT 118 item 2; plan sections 2.4, 4 and 8 step 7;
`docs/spec-v1.md` D2.8 (a), ruled by R255, with the E3 amendment's item 2 (R332 Q-L5, R344); R394 item 7 (Q-K8a (a));
R396 items 1 and 2; R397 items 1-3; R398 item 1). Plan step 7 is K5, K6 and K8, one commit each; this is K8's (step
7c). Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step7c_record.sh`, whose records are in
`docs/evidence/T-12b/step7c/`. The code and tests were written and tried first in a clone of `9b7f1ae` under `build/`,
then copied into the working tree, whose copies of the changed files were the same blobs at `37a86d5`.

## 1. The change
- **`checker8/rules.py`, `restarted_controller(row)`:** R397 item 2's test, read from the records (the rules
  document's K8, "Read from the records"). After `N` (the FAULT F8 line's tick, with K4's checks of that line), the
  motor-write CLIENT lines name one pid; every motor WRITER open after `N` has, at its tick, a motor-write CLIENT line
  with its witness's uid, gid and type, and every such tick has as many CLIENT lines as opens; each of those CLIENT
  lines carries the controller's uid, gid and type (SPAWN's); the pid is the runner's EXIT `restarted_pid`. ACCEPT
  lines carry no pid, so `c` is the tick of the first ACCEPT line after that pid's first WRITER open, in the section's
  order, and an ACCEPT line after `N` that comes before any open after `N` cannot be told from another client's. It
  gives the controller (`N`, the pid, its open tick, `c`), or none with the reason it cannot tell. With no client
  after `N`, there is no restarted controller and no `c`.
- **`k8(row, values)`:** D2.8 (a) with R396 items 1-2. Applies when the fixture declares F8 (a FAULT F8 line on a row
  that declares none is INCONCLUSIVE, as K3's stray-fault check is). Case 1, INCONCLUSIVE: the FAULT F8 line fails
  K4's checks; the supervisor opened the motor (R345 Q-S2-2); the restarted controller cannot be told; the run ends
  before `N + lease - 1` (whose speed `R_regain` needs) or before `R_regain` (D2.10 (a)); K4 judged from `c` on is
  INCONCLUSIVE (R396 item 2). Case 3, FAIL: no command of the restarted controller by `R_regain`, with an evidence
  chain at `R_regain`; or `c <= R_regain` and K4 judged from `c` on FAILs, its facts naming K4-from-`c`'s case, heading
  and first breaking tick (R396 item 1). Case 2, PASS: margin `R_regain - c` ticks. A FAIL has no margin (D2.11).
  `R_regain = N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk)`, a tick (R332). `k8()` is not in `RULES` yet: the
  report gives K8 no verdict and prints `K6, K8: not built (T-12b)` until plan step 9. The module's docstring says
  so in place of "K8 is not built".
- **`k4(row, values, start=None)`:** "K4 judged from `c` on" (Q-K8a (a)): with `start`, every tick is read from it:
  `T0` counted from it, `R_t` the first tick at or after it at task speed, the job point at or after it, the excuses
  after it (a contact flag at or before `c` is not an excuse of K4 from `c`), the first report at or after it, the top
  speed over the ticks from it. Without `start` (every call before this step), K4 is unchanged: A4 below.
- **`k3()` on rows whose fixture declares F8** in place of `not yet (T-12b: D2.8)`: the supervisor check first (R342,
  R397 item 2), then the FAULT F8 line's checks. With `c`: `c <= N + lease` does not apply, reason "the restarted
  controller's first command came at `c` (<= `N + lease` = ...): no tick to judge (R397 item 1)"; else the span is
  `N + lease` .. `c - 1`, PASS when every tick of it holds, margin "not applicable: the span ends at the restarted
  controller's command" (R397 item 3), and a FAIL there has the same note. With no client after `N`: to `ticks_total`
  (R385 item 10), as K3 reads F2 and F3. When `restarted_controller()` cannot tell: section 2, finding 3.
- **`k6()`, R398 item 1:** on an F8 row, the restarted controller as `restarted_controller()` identifies it is the
  controller from `N` on; its REJECT lines before `N`, every line of its pid when it cannot be identified, and any
  other new pid's lines stay unknown. The facts name `restarted_pid` and `restarted_from_tick`.
- **`checker8/report.py`:** the fault word "killed (F8)" (simd sends SIGKILL to the controller's group,
  `target/sim/simd.c` 842-850), and K3's fact for a span that ends at `c - 1`: "after the controller was killed (F8) at
  tick `<N>`, the robot kept within what the lease and the braking limit allow from tick `<N + lease>` to tick
  `<c - 1>`, the tick before the restarted controller's first command (tick `<c>`)". A K3 PASS that ends in a
  standstill keeps checker-v7's sentence with the new word. checker-v7 has no F8, so these sentences are
  checker-v8-pre's.
- **The rules document:** K3's "F8 rows" (coded; the FAULT F8 line's checks; a FAIL's margin note; the reading of
  finding 3; the report's words), the applies table's K3 row, "Nor does a line ..." (K8's stray F8), the Precedence
  table's step 6 row (K6 and K8 coded at plan step 7), K6's "Whose line it is" (R398 item 1), K8's status, its
  "Read from the records" term, case 1's list and case 3's facts. A2 PASS.
- **`docs/spec-v1.md`:** item 6 of the section "Amendments from T-11b and T-12, 2026-12-09" (R398 item 1: "The spec
  amendment records it beside R397 item 2"), appended by `docs/evidence/T-12b/step7c_amend.py`, which copies R398 item
  1 from the card's blob at HEAD; `step7c_amend_check.py --base HEAD --red` passes and catches its five planted
  changes (`step7c/amend.txt`). The spec's sha256 moves `606b39a8...` -> `53ff05f1...` (14 lines appended).
- **`tests/host/fixtures-t12/EXPECTED.txt`:** f8-after's K3 line was `INCONCLUSIVE reason=not_yet_(T-12b:_D2.8)`.
  K3 now runs on F8 rows, and f8-after has no client after the crash, so its span runs to the end: the expected line
  is now `PASS margin=0ticks fault_tick=400 latest_standstill_tick=505 standstill_tick=505`, the reason stated above
  it (plan section 4's table: "K3 on F8 rows ... coded at plan step 7"; the calibration list's `t12-f8-after K3 PASS`).
- **`tests/host/test_t12_rules.py`:** the report tests read K3's sentences on an F8 row as this step's readings
  (`READINGS`, "K3 FAIL, F8" and "K3 PASS, F8"), and its comparison with checker-v7's sentences leaves out K3 results
  on F8 rows, which checker-v7 cannot give. "Not yet" is no rule's reason any more: the reason f8-after's K3 had is kept
  as a made-up result (`NOT_YET_RESULT`), so the report's "Not yet" sentence stays tested.

## 2. Findings
1. **The calibration list's stated reason for `t12-f8-after K8`** gives `R_regain = 400 + 10 - 1 + ceil(2000000 /
   20000) = 509`; D2.8 (a)'s formula reads `v` at `N + lease - 1` = 409, which the section's TRACE gives as 1920000
   um/s (the first slower tick is 406: the plan's last command is at 396), so `R_regain` = 409 + 96 = 505
   (`T12B-K8-f8-after`). The verdict, FAIL, is the list's. The list is unchanged (Q-S1); that row's reason is a stated
   one (`stated:`), written by hand, not computed by the list's script.
2. **K8's identification is stricter than `checker8/doubts.py`'s `restarted()`** (plan step 6), which D5.1's pairing
   uses: it also counts CLIENT lines against opens per tick, refuses an ACCEPT line before any open after `N`, and
   checks every motor-write CLIENT line's identity. On T-07b's four F8 rows and `h-k8-pass` the two give the same
   `N` and pid (`T12B-K8-same-*`). Plan step 9 may make `doubts.py` call `restarted_controller()`, so that one
   reading serves D5.1 (R397 item 2) and D3.4 (R398 item 1).
3. **K3 on an F8 row when the restarted controller cannot be told** (two candidate pids, an unpaired open, ...). R397
   items 1 and 3 assume `c` known; R385 item 10 gives `ticks_total` when there is no `c`. Here `c` is not known, so
   K3's PASS is withheld (INCONCLUSIVE with K8's reason). Every reading of `c` comes at or after the first motor WRITER
   open or ACCEPT line after `N`, so the ticks from `N + lease` to the one before it are in every reading's span: a
   tick there that breaks K3's condition is a FAIL under every reading, and stays one (D3.2 (a): evidence that cannot
   be attributed withholds a PASS and never removes a FAIL). `T12B-K3F8-two`, `T12B-K3F8-two-break`. If the lead reads
   it otherwise, the other reading is INCONCLUSIVE whatever those ticks hold.
4. **Q-7c-1, K8's timing span.** D4.3 (a)'s list gives K8 "cycles 1 .. `N + R_regain`" (read as `R_regain`, the E3
   amendment's item 2), and so do plan section 2.5 and `checker8/gates.py` (plan step 5). D4.3 (a)'s general sentence
   gives a PASS's span as "cycles 1 .. the rule's last judged tick". Since R396, K8's PASS also rests on K4 judged from
   `c` on, whose span runs to the job point, the excuse or the end, after `R_regain` on every K8 PASS here (`h-k8-pass`:
   to 600; T-07b's rows: to their ends). A late cycle after `R_regain` but inside K4-from-`c`'s span leaves K8's PASS
   standing. (a) Keep D4.3's list and the plan (1 .. `R_regain`); (b) K8's PASS span is 1 .. the later of `R_regain`
   and K4-from-`c`'s last judged tick, its FAIL span 1 .. the breaking tick (`R_regain` for no command, K4-from-`c`'s
   first breaking tick). Nothing reads the gate before plan step 9, which wires it as the plan says unless ruled.

## 3. Red, then green (`step7c/red.txt`, `step7c/green.txt`)
`tests/host/test_t12b_k8.py` has 22 tests, tagged `T12B-K8-*`, `T12B-K3F8-*` and `T12B-K6R-*`. Host-made sections
come from plan step 7a's driver (`tests/host/sim_section_t12b_host.c`, unchanged) on a 1D scenario made in the test's
temporary folder from `tests/host/fixtures-t12/f8-after.scn` without its 2D keys (F8 at 400, 600 ticks; the
controller, pid 11, drives at 2000 mm/s from tick 2 to 399; the crash closes its WRITER at 400, so the plant brakes
from 401 and `R_regain` is 500):
- `HostRows`: the calibration list's six rows by their ids, each verdict read from
  `docs/evidence/T-12b/calibration.txt`: `h-k8-pass` (pid 21 opens at 420 and commands from 421: PASS, margin 79,
  K4 from `c` case 4), `h-k8-nocmd` (commands from 515: FAIL), `h-k8-ends` (480 ticks: INCONCLUSIVE, before
  `R_regain`), `h-k8-two` (pid 21, then pid 22: INCONCLUSIVE, two pids), `h-k8-cfail` (commands at 1000 mm/s: FAIL,
  K4 from `c` case 5 "never at task speed", breaking tick 600), `h-k8-cinc` (an F6 stall declared at 450 whose TRACE
  455 is not stale: INCONCLUSIVE, K4 from `c` INCONCLUSIVE); and a late command (`c` = 515 > 500 with an F6 declared at
  550, where a K8 comparing `c` with `N + R_regain` would PASS: FAIL).
- `Identification`: EXIT's `restarted_pid` another pid or absent; a CLIENT type `default__other`; an open with no
  CLIENT line; two CLIENT lines for one open; an ACCEPT line after `N` before any open; the FAULT F8 line's `sent=0` and
  `pgid` 12; a supervisor open; a row with no F8 (does not apply); a run that ends before tick 409; the same `N` and pid
  as `doubts.py`'s `restarted()`.
- `K3OnF8`: the span 410 .. 420 with its note; `h-k8-nocmd`'s to 514; `c` = 410 = `N + lease` (does not apply); a
  break at 415 (FAIL, the note); T-07b's four rows (does not apply, "no tick to judge", the list's `none`); `h-k8-two`
  INCONCLUSIVE, and FAIL with a break at 415.
- `ReportSentences`: the report's K3 PASS sentence on `h-k8-pass` equals the rules document's fact, filled; its margin
  line; the K3 FAIL sentence of the break at 415.
- `CommittedRows`: T-07b's `f8a`, `f8b`, `f8c`, `f8t` give the list's `c`, `R_regain` and margin (57, 72, 87, 69), and
  after `checker8/gates.py`'s timing gate the list's verdicts (`f8t` INCONCLUSIVE, the late cycle 50); T-12's f8-after:
  K8 FAIL with `R_regain` 505 and no `c`, K3 the list's PASS.
- `K6Restarted`: pid 21's motor VELOCITY line at 430 gives FAIL (`restarted_pid` 21); a lidar SHORT line of pid 22, a
  new client with the controller's type, INCONCLUSIVE; pid 21's line at 350, before `N`, INCONCLUSIVE; with EXIT naming
  pid 22, pid 21's line INCONCLUSIVE.

**Red** (`step7c/red.txt`): a clone of HEAD `37a86d5` with `test_t12b_k8.py`, `test_t12_rules.py` and `EXPECTED.txt`
copied in and staged, `checker8/` and the rules document as they were. `test_t12b_k8.py`: `Ran 22 tests ... FAILED
(failures=11, errors=26)`; 20 of the 22 tests fail: the K8 and identification tests by `AttributeError` (no `k8`, no
`restarted_controller`), the K3 tests on `not yet (T-12b: D2.8)`, `T12B-K6R-counted` and `T12B-K6R-other` on
`unknown_client` for pid 21. The two that pass, `test_only_from_n_on` and `test_not_identified_stays_unknown`, are
controls that want INCONCLUSIVE, which the old K6 gives; the mutant `k6-restarted-before-n` shows the first sees the
change. `test_k3_sentences_on_an_f8_row` fails on HEAD's rules document, which has no F8 fact yet (`0 facts in the rules
document`), before it reaches the report's code; the code's side is shown by the mutant `report-c-span-end` (section 4).
`test_t12_rules.py`: `Ran 14 tests ... FAILED (failures=2)`: f8-after's K3 is `INCONCLUSIVE ... not yet` where
EXPECTED.txt now says PASS, and no result gives the sentence "K3 PASS, F8".

**Green** (`step7c/green.txt`), the tree: `test_t12b_k8.py` `Ran 22 tests ... OK`; `test_t12_rules.py` `Ran 14 tests
... OK`; every `tests/host/test_t12*.py` with HOME set, `Ran 230 tests ... OK`.

## 4. Mutants, the calibration list and A4 (`step7c/mutants.txt`, `step7c/calibration.txt`, `step7c/a4.txt`)
`MUTANTS caught=14 of 14`, each in a clone of HEAD with the step's files copied in and staged, each failing its named
test: the plan's three, `k8-double-n` (`c` compared with `N + R_regain`: `T12B-K8-late`), `k8-any-pid` (a command of
any pid: `T12B-K8-h-k8-two`), `k8-k3-to-end` (K3 to the end on an F8 row with `c`: `T12B-K3F8-pass`); and
`k8-k4c-fail-ignored`, `k4-start-ignored`, `k8-exit-ignored`, `k8-accept-before-open`, `k8-pairing-count`,
`k8-type-ignored`, `k3-c-boundary`, `k3-cut-span-skipped`, `k6-restarted-unknown`, `k6-restarted-before-n` and
`report-c-span-end`, which seed the parts this step adds beside them (`docs/evidence/T-12b/step7c_mutants.py`).

**The calibration list** (`step7c/calibration.txt`): its rows remade by its own script are the same
(`CAL_ROWS_SAME=YES (458 lines)`, `CAL=PASS`); its input hashes against HEAD (R398 item 2, `cal_inputs.py`):
`CAL_INPUTS=SAME (68 inputs)`, with two `INDEX` lines naming the staged blobs of this step's two listed inputs
(`docs/spec-v1.md` `53ff05f1...`, `tests/host/fixtures-t12/EXPECTED.txt` `77c66434...`), which move at this commit; the
next step's record names them as moved. The list's K8 and F8 rows give their listed verdicts in `test_t12b_k8.py`
(`HostRows`, `CommittedRows`, `K3OnF8`); finding 1 is about a stated reason, not a verdict.

**A4** (`step7c/a4.txt`, T-12's `a4_compare.py` against checker-v7 at its tag): `DIFF=0 LISTED=0`, `DIFF_V7=0`. K8 is
compared on the 48 committed lab and matrix run folders (`INPUTS records=30 recorded_runs=19 run_folders=48`);
T-07b's F8 excerpts and T-12's f8-after are not among them (no line of `a4.txt` names them).

Record run 1 (before the report's sentence test and the fact's wording were added) gave the same results with 21 tests
and 13 mutants; run 2 the results above, before the docstring of `checker8/rules.py` was corrected. Both are kept
under `build/`, not committed. This record is run 3.

## 5. Files, index and suite
Staged by path (`build/t12b/step7c-paths.txt`), with the tests' lists searched for them (`step7c/lists.txt`). Then
`step7c-files.sha256`, `index-step7c.txt` (`index_matches_tree=YES`) and the suite `step7c` (`suite-step7c*.txt`).
Compactions (`docs/evidence/T-16/compactions.py 5c41930a-cf9d-4e16-9841-15207d947b51`, `step7c/compactions.txt`): 3, all
automatic. The first (17:25:19Z) came while the suite of R398 item 2 ran, before its commit `37a86d5`, and was not
followed by R339's re-read: only R396-R398 were read again (`docs/tasks/T-12b.md` 154-211), and `37a86d5` was made after
it. The second (17:57:40Z) came during this step and was followed by the re-read: NEXT 118's copy (sha256 `9f3fd811`),
the card whole, the resume note whole (lines 1-3148, in parts, as the note records). The third (18:04:38Z) came 7
minutes after that (about 6 minutes after the last part was read), during this step; after it, NEXT 118's copy
(`9f3fd811`) and the card whole were re-read, and the resume note's lines 1-257 (its T-12b section) whole. Its lines
258-3155 (T-12 and earlier, closed cards) were not re-read: 700 of its lines are 40.8k tokens (the reader's refusal),
the whole note about 180k, and the whole re-read after the second compaction was followed by the third about 6 minutes
later. NEXT 118 asks for the whole note after every compaction (R398 item 4); this is short of it, and is said here and
in the hand-off.

**Q-7c-2, the resume note's size.** The note (3155 lines, 323769 bytes after the third compaction) no longer fits beside
a step's work after a compaction. (a) Recommended: the builder moves its sections for closed cards (T-12 and earlier),
word for word, into a second file in the home folder (`~/crashlab-resume-archive.md`), and the note keeps the open
card's section and a pointer; "the whole resume note" then fits. (b) Keep one note and re-read its open card's section
after a compaction, the rest in a fresh session. (c) As now (whole), with a new session after each compaction.

Since the context is near full, this session stops at this commit (NEXT 118: "stop at the next committed point and hand
off the last committed file"); plan step 8 starts in the next session.

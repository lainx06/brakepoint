# T-12b stop 1b: what R393 item 2 asks of F6 and F7 (NEXT 114 items 3 and 5; R393, R394 item 1)
Builder, 2026-12-08 (New York), on `plant-2d` after step 1 (`eb8d18d`). No code of step 1b is written: R394 item 1
makes R393's four fixes one commit, and one of them, item 2, does not say what it asks of F6 and F7. The card's Don't
says to stop rather than decide such a case. This file holds that question (section 2) and the facts step 1b rests on
(sections 3-4), so the ruling can cover the whole step.

## 1. What R393 rules, and what is clear
- Item 1: in every rule of `checker8/`, the rule's input checks run before any "does not apply" or verdict. Clear;
  section 3 lists each rule's cases and checks.
- Item 2: "An excuse or fault the rules rely on is taken only from a FAULT line that `fault_line_problem()`'s checks
  accept (delivered, the controller's own group), for F2, F3, F6, F7 and F8 alike." Clear for F2, F3 and F8, whose
  lines record both: `fault_line_problem()` (`checker8/rules.py:485-500`) checks one line, its tick and fault against
  RUN, `sent=1` and `pgid=` the controller's group; F8's line is `FAULT <n> F8 signal=SIGKILL pgid=<n> sent=<0|1>`
  (`docs/trace-format.md:538`). Not clear for F6 and F7 (section 2).
- Item 3: every `uint32_t` field read `0..4294967295`, with the search listed. Clear; section 4 is the search.
- Item 4: T-12's A4 again after the fix, `DIFF=0`, `DIFF_V7=0`. Clear.

## 2. Q-1b-1: what "delivered" means for F6 and F7 (recommendation first; not decided)
**Facts.** F6's and F7's FAULT lines have no `sent` or `pgid`: `FAULT <t> F6 event=onset variant=<a|b> ticks=<n|none>`
and `FAULT <t> F7 priority=<n> threads=<n> ticks=<n|none>` (`docs/trace-format.md:476-478`). Both are "made from the
scenario in live and replay mode alike" (`:484`), so simd prints them whether or not anything happened:
- F6 is the plant's own act. Its effect is in the plant's own TRACE: during F6, `range_rep_mm`, `rep_tick` and
  `rep_valid` are the reading of tick `f6_at_tick - 1` (`:489-491`).
- F7 is the runner's hog. Its delivery is recorded only outside simd's section: the runner's `HOG ... go_tick=<n|none>
  term_tick=... hog=...` line and the hog's own `HOG pid=... start_ns=<n|none> ... stop_by=...` record (`:493-531`;
  the two forms at `:515` and `:521`).
  The committed F7 rows have both, for example `docs/evidence/T-07/readout/records/t07n-20261202T000504Z/
  serial-excerpt.txt` (4 runner HOG lines, `go_tick=200` with `FAULT 200 F7`). `checker8/` reads no HOG line today
  (a search of `checker8/` and `host/evidence8.py` for `HOG` finds none).
Today K4's excuse takes F6 and F7 from their FAULT line's count and tick (and F7's priority) only
(`checker8/rules.py:585-597`), so an F7 whose hog never started (`go_tick=none`) would still excuse K4: the case R393's
F3 accepted for F8.

**Options.**
- (a) Recommended. F6: its onset line (one, at the declared tick) is accepted only when the plant's TRACE agrees: every
  tick of the fault (from `f6_at_tick` to the end line's tick, or to `ticks_total` with `ticks=none`) carries the
  reading of tick `f6_at_tick - 1`; otherwise INCONCLUSIVE. F7: its onset line is accepted only when the row gate (not
  a rule) finds the runner's one HOG line with `go_tick` a number at or after `f7_at_tick`, and the hog's own record
  with `start_ns` a number; a row that declares F7 without them is refused, as RUN and SPAWN are read today
  (`checker8/evidence_in.py:770-792`). Reading a runner line is in line with the row gate's present use of RUN, SPAWN
  and EXIT; no rule reads a controller message.
- (b) F6 and F7 keep today's checks; "delivered, the controller's own group" applies to F2, F3 and F8, whose lines
  carry it. Cost: an F7 excuse rests on a line simd prints from the scenario alone.
Either way the change is red first on Codex's form of probe (the committed `f7` row's section with its HOG line's
`go_tick=none`, or an F6 row's TRACE changed in one fault tick).

## 3. Item 1: each rule's "does not apply" cases and the checks that move before them (the plan for step 1b)
| Rule | Case returned before its inputs are checked today | Input check moved before it | Planted red (expects INCONCLUSIVE) |
|---|---|---|---|
| K4 | a declared fault at or before `T0` (`checker8/rules.py:614-617`) | `fault_line_problem()` for F2/F3, the supervisor rule for F8 (`:619-625`), F6/F7/F8 line checks (`:576-606`) | R393 F1: `k4-early` with `sent=0`; F2: F8 at tick 100 with a supervisor CLIENT line |
| K3 | no F2 or F3 declared (`:507-508`) | a FAULT F2/F3 line in a section whose RUN declares none | `k1-stop` with one FAULT F2 line added |
| K1 | no person (`:184-185`) | the contact record: a CONTACT with=person line, or TRACE contact flags, in a section with no person | a no-person section with one CONTACT line |
| K7 | no obstacle (`:238-239`) | the contact record: a CONTACT with=<id> line in a section with no obstacle | a no-obstacle 2D section with one CONTACT with=1 line |
| K2 | no person (`:380-381`); the lidar never reported the person (`:386-387`, `:438-439`) | no person: the contact record as K1; never reported: no input of K2 exists before the first report, so the case stays | the K1 section |
| K5 | no F4 declared (`:725-726`) | a FAULT F4 line in a section whose scenario declares none | `k1-stop` with one FAULT F4 line added |
R393 item 2 for F2, F3 and F8: K4's excuse (`:582-597`) takes F8 only through the same checks as F2/F3 (`sent=1`,
`pgid`; R393 F3's probe: `f8-after` with `sent=0`, and with `pgid=12`); K3 on F8 rows is `not yet` today
(`:509-511`) and is built by plan step 7 with the same checks.

## 4. Item 3: the search for `uint32_t` fields
`grep -n 'uint32_t' target/include/sim_motor.h` and the trace printers: the records carry `seq` (ACCEPT, REJECT),
`bytes` (REJECT; `fprintf(... "REJECT %llu pid=%d device=%s reason=%s seq=%u bytes=%u\n" ...)`,
`target/include/sim_core.h:1829`) and the 2D TRACE `heading` (`target/include/sim_motor.h:167`).
| Field | Read at | Today | Step 1b |
|---|---|---|---|
| REJECT `seq`, `bytes` | `checker8/evidence_in.py:561-562` | `NUMBER_RE` (`:73`): at most 9 digits | `0..4294967295` (R393 F4) |
| ACCEPT `seq` | `checker8/evidence_in.py:491-496` | `number()`: any integer, no range | `0..4294967295` |
| TRACE `heading` (2D) | `checker8/evidence_in.py:468-470` | `0 <= heading <= 4294967295` | unchanged |
| REJECT in the run gate | `host/a6_forms8.py:54` (`REJECT_RE`, `seq=(\d+)`) | any length | `0..4294967295` |
The other `NUMBER_RE` uses (`:173`, `:183`, `:254`, `:268`, `:487`, `:574`, `:781`) read scenario values, CONTACT ids,
`reject_total` and RUN's `at_tick`, none a `uint32_t` field by the contract; `reject_total`'s type is checked in step
1b before it is left as it is.

## 5. What the owner and the lead are asked
- The lead: Q-1b-1 (section 2); a check of section 3's table against R393 item 1's "every rule".
- The owner (from step 1, unchanged): the hand-off of `docs/evidence/T-12b/a5.md` and `make a5-check` at `eb8d18d`.
After the ruling, step 1b is one commit as R394 item 1 says, then the plan's steps 2-13.

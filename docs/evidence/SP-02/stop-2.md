# SP-02 stop 2: OR1-OR5 (the five grammar rules E6 found open), the ddmin note, and OR6-OR14 for T-11

Builder: Opus 5.5 / xhigh. Card `docs/tasks/SP-02.md` (`539e8d3`, R323), plan `plan.md` section 4 (accepted by NEXT
59, verbatim in `next-59.txt`). HEAD `bc71f06`. Drafted by a fork of the builder's session (same model). **No spec text
is written here**: `docs/spec-v1.md` is not edited at this stop. The lead rules on section 9; the amendment section
(plan section 5, item 5) then writes the rulings. By Q-P7 (NEXT 59: yes) this note is committed with stop 1's package
and handed off in the same round. Nothing here ran simd, the checker, QEMU or the network.

## 1. Facts (commands run for this note)
- **F1, the spec lines E6 cited are today's lines.** `git diff --stat 539e8d3 HEAD -- docs/spec-v1.md` and `git diff
  --stat d2e41d9 HEAD -- docs/spec-v1.md` (`d2e41d9` is E6's readout commit) both print nothing, exit 0;
  `git rev-parse HEAD:docs/spec-v1.md` prints `97f791bf334b594c623621aab8eea675bce96ae0`. Every quote below is
  `grep -n '' docs/spec-v1.md | sed -n '<a>,<b>p'` at HEAD.
- **F2, E6's record.** `e6/readout.txt` is `S-02/e6/readout.txt` (`python3 -I -B
  docs/evidence/S-02/scratch/e6_readout.py --rev d2e41d9`): lines 23-27 are OR1-OR5 (`needed_by` a case), 28-36 are
  OR6-OR14 (`needed_by=none`), 37 is
  `E6=INCONCLUSIVE unreadable=none cases=none open_rules_needed=OR1-arm-place,...,OR5-f7-ranges`. R300 Q-H2
  (`docs/tasks/S-02.md:112-116`): OR2 and OR3 are rules the spec leaves open, not text with two readings; all five go
  to the amendment, closed before T-11. The parser is `S-02/scratch/e6_scn.py` (throwaway, not product code).
- **F3, the cards that would build each option.** `docs/CONTEXT.md:565-566`: "T-07 (F6-F8, timing records), T-11
  (contract version 5 allowances, legal-limits mode, the device compliance record, K6 records)"; `:571`: "T-13 (runner,
  campaign files, hunt, minimize)". `docs/spec-v1.md:1306`: "The card that builds v5 (P2D-4 or T-11)".
- **F4, the lab's priorities.** `git grep -n -E 'define (CONTROL|RUNNER|SIMD)_PRIO ' -- target/controllers/reference.c
  target/runner/runner.c target/sim/simd.c`:
  ```
  target/controllers/reference.c:22:#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35) */
  target/runner/runner.c:79:#define RUNNER_PRIO 35                  /* above the controllers (30), below simd (40) */
  target/sim/simd.c:68:#define SIMD_PRIO 40
  ```
- **F5, QNX's priority range** (local docs, `com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html`, read as
  text): "Threads can have a scheduling priority ranging from 0 to 255 ... three priorities are reserved for system
  threads: 0 — per-processor idle thread 254 — per-processor clock IST (but is configurable) 255 — per-processor IPI
  IST ... Unprivileged threads can have a priority ranging from 1 to 63 (by default); threads with the
  PROCMGR_AID_PRIORITY ability enabled ... are allowed to set priorities above 63."
- **F6, D7.4 and D7.5 (a), the lines most options touch:**
  ```
  1638:- (a) Bounds plus overrides: `log_delay_min`, `log_delay_max` (0 .. 100) for the generator, and repeatable
  1639:  `log_delay=<n>:<ticks>` lines for the n-th write; `lidar_age_min`, `lidar_age_max` (0 .. 50) and repeatable
  1640:  `lidar_age=<tick>:<age>` lines, with D6.3's monotone rule applied after the overrides (`L_k = min(value,
  1641:  L_(k−1) + 1)`, recorded as applied). At most 256 override lines per kind. A contract-5 file may be up to 16384 bytes;
  1642:  a v4 file keeps 4096. Costs: two more repeatable keys and a larger buffer in simd's parser. Rules out: schedules
  1643:  longer than 256 entries per kind.
  1660:- (a) Scenario keys: `f6_at_tick`, `f6_variant=a|b`, `f6_ticks` (its length, or `none` to the end); `f7_at_tick`,
  1661:  `f7_ticks`, `f7_priority`, `f7_threads` (the runner starts the hog; simd records the FAULT line). F8's keys are
  1662:  reserved until section 10. The process a fault targets is named by the runner's row definition (a campaign file,
  1663:  R177) and recorded on the RUN and ARM lines, not in the scenario; the default target is the controller's group, as
  1664:  today. Costs: the runner learns targets (GUARD G4). Rules out: nothing.
  ```

## 2. OR1, where F2/F3 are armed (`spec-v1.md:1662`)
**E6:** `E6.open_rule=OR1-arm-place docs/spec-v1.md:1662 needed_by=neg_f2f3 choice=F2/F3 have no scenario key; the
runner's row definition (a campaign file) has no grammar in the spec; check_row takes the armed faults as a list beside
the file (CLI --arm F2:<tick>)` (`e6/readout.txt:23`). Its case passed with the arms beside the file (`:14`).
**Spec lines:** 1660-1664 (F6) and D7.2 (a):
```
1598:- (a) Any set of faults in one row, each at most once, with F2 and F3 exclusive (both act on the controller's group),
1599:  and a fixed delivery order within a tick: the scenario's FAULT lines first (F1, F4, F5, F6, F7), then the armed
1600:  F2/F3, as today's step 10 (`docs/scenario-format.md:60-77`). Costs: combination rows for hunt; each fault's onset is
```
**Open:** D7.2 (a) checks a row's faults together, but F2/F3 are armed outside the file (today by the runner, at most
one per row, `:1567-1568`) and the "campaign file" D7.5 (a) names has no grammar; nothing says where D7.2's check runs.
- **(a) The campaign file's row grammar now.** A new decision in section 7: a row names the scenario (by hash), the
  controller, `F2:<tick>` or `F3:<tick>` and the target; it is parsed and refused like a scenario (exit 2), and D7.2 is
  checked over the scenario and the row. Touches 1598-1600, 1662-1664. Costs: a second grammar frozen before T-13
  builds the campaign runner (`CONTEXT.md:571`), named in the final freeze too. Rules out: T-13 choosing the form.
  T-11 (or T-13 early) builds the reader and its host tests.
- **(b) Arms stay the runner's; the spec says where the check runs.** One sentence after 1664: F2/F3 are armed by the
  runner as today (`docs/scenario-format.md:153-154`); each arm and its tick are recorded on the RUN and ARM lines
  (where D7.5 (a) already records targets); the runner refuses a row that breaks D7.2 (exit 2, before the run), and the
  checker reads a row's faults from the scenario plus its RUN/ARM lines (missing lines: INCONCLUSIVE). The campaign
  file's grammar is T-13's. Costs: the scenario's hash does not bind the arms (the RUN line records them); a hunt over
  crash ticks varies the row, not the file. Rules out: a scenario file that is the whole row. T-11 builds nothing new
  for F2/F3; T-13 builds the campaign file.
- **(c) Scenario keys `f2_at_tick` and `f3_at_tick`** (v5-only, ranges as `f4_at_tick`; both in one file refused).
  Touches 1598-1600 (the armed F2/F3 become scenario faults, so the delivery order is restated), 1660-1664, and D6.1's
  v5-only keys (`:1312`, OR8). Costs: two ways to arm F2/F3 (v4 runner arm, v5 key); simd would deliver from the file
  what the runner delivers through ctl today (`:1669` cites `docs/device-contract.md:301-331`); the size of that
  change is UNVERIFIED. Rules out: reusing one scenario with different arm ticks.
- **Recommendation: (b).** It writes only what is missing (where D7.2's check runs and what records it), keeps today's
  lab and D7.5 (a)'s ruled text (targets in the runner's row definition, recorded on RUN and ARM lines), and leaves the
  campaign grammar where `CONTEXT.md:571` puts it.

## 3. OR2, F5 and `log_latency_ticks` in a v5 file (D6.2 (a), `spec-v1.md:1337`)
**E6:** `E6.open_rule=OR2-f5-in-v5 docs/spec-v1.md:1337 needed_by=hunt,min choice=the spec does not say how F5 is
declared in a v5 file or how log_latency_ticks combines with the log_delay keys; a v5 file with log_latency_ticks and
any log_delay key is refused (log_latency_with_log_delay); F5 is present when log_latency_ticks>=1, log_delay_max>=1 or
an override has ticks>=1` (`e6/readout.txt:24`; `e6_scn.py:247-248`, `:274-276`).
**Spec lines:** 1638-1639 (F6) and:
```
1337:- (a) Each log reply's delay is set per write: the n-th accepted write of the run (all connections, in accept order,
1338:  n from 1) gets delay `d_n` in 0 .. 100 ticks, from explicit override lines and otherwise from a seeded generator
1339:  within stated bounds (section 7). Replies to different waiting writes may then arrive in any order. All of it is
1540:| A5 | Each log write blocks its writer 0 .. 100 ticks | v5 clause D6.2 | Becomes per-reply within 0 .. 100; new in v5 |
```
Today: `docs/scenario-format.md:36` (`log_latency_ticks`, optional, 0 when absent, "(fault F5)") and `:151` (`FAULT 0
F5 log_latency_ticks=<n>` at tick 0 when it is 1 or more).
**Open:** whether the v4 key is allowed in a v5 file, how it combines with the `log_delay` keys, and when a v5 file
declares F5.
- **(a) The v4 key is v4-only.** A contract-5 file with `log_latency_ticks` is refused (exit 2); a v5 file's delays come
  only from `log_delay_min`/`log_delay_max`, `seed` and overrides, and a v5 file with none of them delays no write (as
  the v4 key's absent 0); F5 is declared when a write's delay can be 1 or more (`log_delay_max` >= 1 or an override
  with ticks >= 1). A fixed delay n is `log_delay_min=n`, `log_delay_max=n` (D7.3's draw with lo = hi is lo, `:1619`).
  Touches 1337-1341 (one sentence), 1638-1639, D6.1 `:1312-1313` (a "v4-only" key). Costs: a v4 fixture becomes a v5
  file only by rewriting one key as two. Rules out: the one-key form in v5.
- **(b) Either form, never both (E6's choice).** A v5 file has `log_latency_ticks` (every write delayed n, F5 as today)
  or the `log_delay` keys; both is refused. Costs: two spellings of a fixed delay in v5, and two forms of F5's FAULT
  line. Rules out: nothing a file needs.
- **(c) The v4 key as the base.** In a v5 file `log_latency_ticks` is the delay of every write no override names, when
  no bounds are given; beside bounds it is refused. Costs: three sources for one value and a precedence rule to test.
  Rules out: nothing.
- For each, T-11 builds the rule in simd's v5 reader and the checker's reader, host tests on every refusal, and F5's
  v5 FAULT line (the record shows each value used, D8.4).
- **Recommendation: (a)**, and the same shape for OR3. One source per value in a v5 file; D6.10's A5 row already says
  the delay "Becomes per-reply" in v5 (`:1540`); the v4 key keeps its exact meaning in v4 files (Requirement 6.A,
  `:1304-1305`).

## 4. OR3, `lidar_latency_ticks` beside D6.3's per-tick ages (D6.3 (a), `spec-v1.md:1364`)
**E6:** `E6.open_rule=OR3-lidar-latency-in-v5 docs/spec-v1.md:1364 needed_by=hunt,min choice=D6.3 sets each tick's age
from overrides or the generator, while today's required key lidar_latency_ticks sets one L; the spec does not say what
lidar_latency_ticks means in a v5 file with lidar_age keys; it stays required (today's grammar) and is read but its
role is left unset (lidar_latency_role=open)` (`e6/readout.txt:25`; `e6_scn.py:201-202`, `:266`). Both E6 files
carry `lidar_latency_ticks=2` beside lidar_age keys; `S-02/scratch/e6_min.scn` also has `lidar_age_min=2` and
`lidar_age_max=2`: two sources for one age.
**Spec lines:** 1639-1641 (F6) and:
```
1364:- (a) Per tick: the reading reported during tick k has age `L_k` in 0 .. 50 ticks, from overrides or the seeded
1365:  generator (section 7), with `L_k <= L_(k−1) + 1`, so `measured_tick` never goes backwards. Every read during one tick
1536:| A1 | Lidar reading L ticks old, L 0 .. 50, one L per run | v5 clause D6.3 | Becomes a per-tick age within 0 .. 50, monotone; new in v5 |
```
Today: `docs/scenario-format.md:33` (`lidar_latency_ticks`, 0 .. 50, required: `:17`, R32 Q3).
**Open:** what the required v4 key means in a v5 file, and where a v5 file's ages come from with no lidar_age key.
- **(a) The v4 key is v4-only** (as OR2 (a)). Refused in a contract-5 file; in v5, `lidar_age_min` and `lidar_age_max`
  are both required (today's age key is required with no default), overrides optional; a fixed age L is min = max = L.
  Touches 1364-1366 (one sentence), 1639-1641, D6.1 `:1312-1313`. Costs: one key rewritten as two in a promoted
  fixture. Rules out: the one-key form in v5.
- **(b) Either form, never both.** A v5 file has `lidar_latency_ticks` (one L, as v4) or the lidar_age keys; both is
  refused. Costs: two spellings of a fixed age. Rules out: nothing a file needs.
- **(c) The v4 key as the base.** `L_k` = `lidar_latency_ticks` for every tick no override names, when no bounds are
  given; beside bounds refused; D6.3's monotone rule after (`:1640-1641`). Costs: as OR2 (c).
- T-11 builds as for OR2 (both readers, host tests).
- **Recommendation: (a)**, the same shape as OR2 so both v4 keys have one rule; D6.10's A1 row says "Becomes a per-tick
  age" (`:1536`).

## 5. OR4, the F6 keys' ranges (`spec-v1.md:1660`)
**E6:** `E6.open_rule=OR4-f6-ranges docs/spec-v1.md:1660 needed_by=hunt,min choice=no ranges for f6_at_tick and
f6_ticks; f6_at_tick 1..ticks_total-1 (as f4_at_tick), f6_ticks 1..ticks_total or none` (`e6/readout.txt:26`;
`e6_scn.py:254-260`). D6.9 (a), the fault itself, is `:1495-1497`.
**Open:** the ranges, whether F6 may start at tick 0, and what a length running past `ticks_total` means.
- **(a) E6's ranges:** `f6_at_tick` 1 .. `ticks_total` − 1 (as `f4_at_tick`, `docs/scenario-format.md:37`),
  `f6_variant` a or b, `f6_ticks` 1 .. `ticks_total` or `none`; a length past the end ends with the run. Costs: two
  spellings of "to the end". Rules out: F6 from tick 0.
- **(b) As (a), and `f6_at_tick + f6_ticks <= ticks_total`, else refused** (`none` is the one "to the end"). Costs: a
  hunt that draws a length clips it itself. Rules out: nothing a file needs.
- **(c) Tied to the run:** `f6_at_tick` after D2.6's start allowance `T0` (`:577-579`). Costs: `T0` needs `a_max`, a
  constant T-12 measures (`:577-579`), so the reader waits for T-12; D2.6's case 1 (`:581`) already makes a fault at or
  before `T0` "does not apply". Rules out: F6 rows during start-up.
- The card that builds F6 (T-07, `CONTEXT.md:565`) builds the reader's ranges and host tests on their edges.
- **Recommendation: (b).** One spelling per meaning, no wait on T-12, and D2.6's case 1 keeps handling early faults.

## 6. OR5, the F7 keys' ranges (`spec-v1.md:1661`)
**E6:** `E6.open_rule=OR5-f7-ranges docs/spec-v1.md:1661 needed_by=hunt,min choice=no ranges for f7_at_tick, f7_ticks,
f7_priority, f7_threads; f7_at_tick 1..ticks_total-1, f7_ticks 1..ticks_total, f7_priority 1..255, f7_threads 1..64`
(`e6/readout.txt:27`; `e6_scn.py:261-265`). E6's files use `f7_priority=33`, `f7_threads=1`.
**Spec lines:** 1660-1661 (F6); `:1671` "F7's priority range and simd's fixed priority are recorded with the row";
`:575` (D2.6's excuse: "F7 when its recorded priority is above the controller's"); `:1118` (R255: the hog above simd's
priority runs one busy thread per virtual CPU). `docs/CONTEXT.md:138` names F7's two cases: a hog between the
controller's and simd's priorities (simd keeps ticking) and one above simd's (the plant stalls; the timing gate makes
the row INCONCLUSIVE). Priorities 30, 35, 40 (F4).
- **(a) E6's ranges.** Costs: `f7_priority` 254 and 255 are QNX's reserved clock and IPI priorities (F5); a priority
  equal to 30, 35 or 40 is neither of `CONTEXT.md:138`'s cases (its effect is UNVERIFIED). Rules out: nothing.
- **(b) Ranges from the lab's facts.** `f7_at_tick`, `f7_ticks` as OR4 (b) (`f7_at_tick + f7_ticks <= ticks_total`);
  `f7_priority` 1 .. 63 (QNX's default range for unprivileged threads, F5) without 30, 35 and 40, so each hog is
  strictly below the controller, between it and the runner, between the runner and simd, or above simd;
  `f7_threads` 1 .. the number of virtual CPUs of the lab's normal runs. **`f7_threads` waits on stop 1:** D4.9's
  branch (`D4.9=one-CPU` or `two-CPU`, R323's rule) gives 1 or 2. Reasoning, UNVERIFIED: more busy `SCHED_FIFO` threads
  at one priority than CPUs add no load. Costs: the threads bound waits for stop 1's verdict; a priority above 63 needs
  the PROCMGR_AID_PRIORITY ability (F5). Rules out: ties with the lab's priorities, and 64 .. 255.
- **(c) Tied to the run (the plan's candidate):** `f7_at_tick` after `T0` (as OR4 (c)); `f7_priority` below the
  runner's 35, so the runner and simd always run. Costs: the hog-above-simd case of `CONTEXT.md:138` leaves the
  scenario grammar (a calibration case only, D4.9); the reader waits for T-12. Rules out: F7 rows that stall the plant.
- The card that builds F7 (T-07, `CONTEXT.md:565`) starts the hog with these values (`:1661`) and tests the edges.
- **Recommendation: (b)**, with `f7_threads`' upper bound written from stop 1's D4.9 line. It keeps both cases
  `CONTEXT.md:138` names, leaves out the reserved priorities and the ties, and makes D2.6's excuse (`:575`) a
  comparison with 30.

## 7. D7.4's ddmin note (data, R300 Q-H2)
**Record** (`e6/readout.txt:21-22`, printed and not judged: E6's pass condition names C7's 8 log writes, `:11`
`c7_log_lines=8`, and its two ddmin cases passed with at most 6 lines, `:19-20`):
```
# note (not judged: the pass condition names the log write count): a per-tick lidar_age ddmin over ticks_total+1=701 values at g=2 needs up to 351 override lines for a chunk, 351 for a complement (limit 256)
# note (not judged: the pass condition names the log write count): a per-tick lidar_age ddmin over ticks_total+1=701 values at g=4 needs up to 176 override lines for a chunk, 526 for a complement (limit 256)
```
The limit is `:1641`'s "At most 256 override lines per kind".
- **(a) Window lines.** A new repeatable key, `lidar_age_window=<from>:<to>` (at most 256): inside a window a tick's
  age is the generator's draw for that tick, outside every window a stated base age; a chunk of contiguous ticks is
  one line, its complement at most two. Costs: a new key, and a rule that the lidar stream's k-th draw belongs to tick
  k whether used or not (D7.3 `:1617-1620` gives one stream per use but not its indexing; OR14); T-11 builds it in
  both readers. Rules out: nothing. Counts beyond ddmin's first steps: not computed.
- **(b) A larger lidar_age limit**, `ticks_total` + 1 lines within the 16384 bytes. Arithmetic: 701 lines of at most
  17 bytes (`lidar_age=700:50` and its line end) is at most 11917 bytes; but `ticks_total` may be up to 60000
  (`docs/scenario-format.md:29`), and 60001 lines of at least 14 bytes cannot fit. Costs: the limit then depends on the
  run's length, and long runs still cannot. Rules out: nothing new.
- **(c) D7.4 unchanged; the bound written as data.** The amendment states that a per-tick lidar_age ddmin fits only
  while its largest configuration has at most 256 lines (not over C7's 701 ticks), so minimize narrows lidar ages by
  their bounds first. Costs: no per-tick minimal age schedule for a long run in one file; if T-13 later needs one,
  (a) after the final freeze needs a new explicit freeze (`CONTEXT.md:569-570`). Rules out: per-tick lidar ddmin from
  its first step on runs like C7.
- **Recommendation: (c).** D7.4 as ruled is what E6 tested (every case PASS); T-11 builds nothing new; minimize is
  T-13's (`CONTEXT.md:571`). If the lead wants per-tick lidar minimize in v1.0, (a) is the option, and it must be in
  T-11's grammar.

## 8. OR6-OR14 (`needed_by=none`): listed as T-11's, with E6's choices, no options (Q-P11)
| Rule | Spec line | E6's choice (`e6/readout.txt`) |
|---|---|---|
| OR6 fault key sets | `:1660` | each of F6's and F7's key sets is all or none (`incomplete_fault_keys`) (`:28`) |
| OR7 new keys optional | `:1617` | every new key is optional and an absent one has no value (`:29`) |
| OR8 the v5-only set | `:1312` | every key section 7 adds is v5-only (seed, log_delay*, lidar_age*, f6_*, f7_*, the 2D keys) (`:30`) |
| OR9 bounds | `:1638` | min > max refused (`bounds_reversed`); a lone bound refused (`unpaired_bound`) (`:31`) |
| OR10 override ids | `:1699` | a repeated n or tick refused (`duplicate_override`); any order accepted (`:32`) |
| OR11 override index range | `:1639` | n is 1 .. the number syntax's maximum; the tick 0 .. `ticks_total` (`:33`) |
| OR12 v5 line rules | `:1641` | D7.4 raises the byte limit only; the 120-character line limit and line rules kept (`:34`) |
| OR13 version values | `:1312` | absent means 4, 5 means v5, an explicit 4 is v4, other values refused (`:35`) |
| OR14 the generator | `:1618` | not written out; E6 drew no value (a parse and a line count need none) (`:36`) |

Two meet the options above: OR8 with OR2 (a)/OR3 (a) (a "v4-only" key class beside the v5-only set) and OR14 with the
ddmin note's (a) (the k-th draw's tick).

## 9. Questions for the lead (each with a recommendation)
- **Q-S2-1 OR1.** (b): F2/F3 stay runner arms recorded on RUN and ARM lines; the runner refuses a row breaking D7.2;
  the campaign grammar is T-13's. Recommended: (b).
- **Q-S2-2 OR2.** (a): `log_latency_ticks` is v4-only; F5 in v5 is "a delay can be 1 or more". Recommended: (a).
- **Q-S2-3 OR3.** (a): `lidar_latency_ticks` is v4-only; v5 requires both lidar_age bounds. Recommended: (a), and
  whatever shape OR2 takes, OR3 takes the same.
- **Q-S2-4 OR4.** (b): E6's ranges, with the silence inside the run or `none`. Recommended: (b).
- **Q-S2-5 OR5.** (b): 1 .. 63 without 30, 35, 40; `f7_threads` up to the CPU count stop 1's D4.9 line gives.
  Recommended: (b).
- **Q-S2-6 The ddmin note.** (c): D7.4 unchanged, the bound stated as data. Recommended: (c); (a) only if per-tick
  lidar minimize is wanted in v1.0.
- **Q-S2-7 OR6-OR14.** Listed in the amendment as T-11's with E6's choices as above, no options (Q-P11 answered yes).
  Recommended: as listed.

## 10. UNVERIFIED
- What a hog at the same priority as the controller, the runner or simd does to a row (OR5 (a)); that more busy FIFO
  threads than CPUs add no load (OR5 (b)). Reasoning only; no run made.
- How much simd would change to deliver F2/F3 from a scenario key (OR1 (c)).
- Which card parses the F6/F7 keys: `CONTEXT.md:565` gives F6-F8 to T-07 and contract v5 to T-11; the files read do not
  say which reads the scenario keys.
- The window option's line counts past ddmin's first steps (section 7 (a)).
- No option was tried in a reader: E6's throwaway parser is the only code that read these keys, with its own choices.

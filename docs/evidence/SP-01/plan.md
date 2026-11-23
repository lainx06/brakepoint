# SP-01 plan: the v1.0 spec (`docs/spec-v1.md`) and its check (`spec_check.py`)

Builder: Opus 5.5 / xhigh. Card: `docs/tasks/SP-01.md` (approved by the owner, R235). Instruction: NEXT.md number 4.
Read at HEAD `875df38`: CLAUDE.md, `docs/CONTEXT.md` (§2b R173-R210, §5), `docs/WORKFLOW.md`, the card, and every file
its "Read first" names (`docs/tasks/S-01.md`, `docs/tasks/T-04d.md`, `docs/evidence/reviews/gate-A/triage.md`,
`docs/evidence/S-01/report.md`, `plant-2d.md`, `allowances.md`, `timing-records.md`, `sdp-inventory.md`,
`part1d/part1d.md`, `docs/evidence/external/guard-integration-notes.md`, `docs/checker-rules.md`,
`docs/device-contract.md`, `docs/scenario-format.md`, `docs/trace-format.md`).

This is a plan only. No spec text is written before the lead's OK. This card changes no lab, checker, threshold,
scenario, image, contract, controller, test-baseline or run-script file, CLAUDE.md or `.claude/`, takes no lock
(`locks/card` stays `T-04d`, R211), runs no QEMU and builds no target code. Every builder commit touches only
`docs/spec-v1.md` and paths under `docs/evidence/SP-01/` (A4).

## 1. Facts found while planning (checked at `875df38` unless marked)
- `host/freeze_check.py:46-48`: `LAB_PATHS` names `Makefile`, `checker`, `host`, `target`, `tests/host`, `tests/hero`,
  `tests/baseline`, `locks` and six docs (device-contract, controller-guide, checker-rules, scenario-format,
  trace-format, isolation). `docs/spec-v1.md` and `docs/evidence/` are not in it, so committing the spec moves no
  freeze record. `CHECKER_PATHS` (`:49`) does not include them either.
- `Makefile:533-545`: `make host-test` runs `tests/host` and then every `docs/evidence/*/tools` folder with
  `tests/host/run.py` (`test_*.py`, an empty set fails). A `docs/evidence/SP-01/tools/` folder would join the full
  suite (question Q2).
- The grandfathered runs (item 5, G3): `host/a6_check.py:618-623` lists 15 runs in `PRE_R141_I1_RUNS`, `:1329-1332`
  lists 4 in `MATRIX_V4_RUNS`. One of R227's four rows, `lab-20261116T155030Z` C6, is also in `PRE_R141_I1_RUNS`, so
  items 4 and 5 meet on that run; the spec says so in both places.
- The frozen timing limits are `MAX_LATENESS_NS = 5000000` and `MAX_WINDOW_NS = 105000000` (`host/a6_check.py:185-186`).
- OI-7 and OI-8 are in `host/run_report.py`: the "Matches the earlier committed record" line at `:196`, and the
  "frozen before the fix" sentence at `:69`.
- O-S01-1's code is `target/include/lab_judge.h:322-372` (R213 cites it; the file has 1111 lines).
- `docs/evidence/S-01/allowances.md` has 21 allowance rows (A1-A21) and **12** controller candidates (C1-C12). The
  card's item 14 and R211 name "C1-C8". C9-C12 touch only logging (R195), not motion (question Q4).
- "G3" names two different things: GUARD's G3 (environment, `guard-integration-notes.md`) and Gate A's G3
  (grandfathered runs, triage R232). The traceability ids must keep them apart (question Q1).
- GUARD's G1-G7 already carry the lead's rulings of 2026-11-19 (`guard-integration-notes.md:56-88`), with no R
  number. A2 requires an R number on every `Ruling:` line (question Q5).

## 2. How `docs/spec-v1.md` is built
### 2.1 Layout
- Title, then a header block: status ("draft; not the freeze, R184"), the commit its line references were read at,
  the rulings it applies, and the words rule (2.4).
- `## Traceability` first (item 15), then `## 1.` to `## 14.`, numbered as the card's scope items, so section 6 sits
  after section 5 in the file even though it is drafted at stop 1.
- Each section opens with **Facts** (each with its evidence), then its decisions. Facts and proposals never share a
  paragraph. A fact I have not checked myself is marked UNVERIFIED with what would check it.
- Each decision is a `### D<section>.<n> <title>` heading, unique in the file, in this fixed form:

  ```
  ### D1.3 The scan's N and spread
  **Options.**
  - (a) <option>. Costs: <...>. Rules out: <...>.
  - (b) <option>. Costs: <...>. Rules out: <...>.
  **Evidence.** `docs/evidence/S-01/plant-2d.md:95-96`; <a committed record>
  **Proposed:** (a), because <...>.
  **S-02 test:** <the R186 experiment that tests the assumption, or "none needed">
  Ruling: pending
  ```
  The `S-02 test` line is my addition: it names where a proposal rests on an assumption S-02 must check (R186), so
  the amendment path in CONTEXT §5 step 3 is visible per decision.
- Requirements that are not choices (the identity requirement, "v4 controllers run unchanged", the HAM install step
  as S-01 set it) are written as `**Requirement.**` paragraphs with their source; they carry no Ruling line.

### 2.2 Evidence and citations
- Every repo path in backticks, relative to the repo root; line references as `path:N` or `path:N-M`, always with the
  full path (this plan's short forms, such as `plant-2d.md` or a bare `:242`, are not used in the spec, since the check
  could not resolve them). No absolute host path and no user name (CLAUDE.md, Git). Guest paths (`/dev/sim/motor`)
  begin with `/` and are not repo paths.
- A file the spec says a later card will create is written `new:<path>` (for example a future scan header), so the
  check can tell a planned file from a missing one.
- QNX 8.0 documentation is read from the local help (no network) and cited by its public URL, as
  `docs/device-contract.md:333-360` does.
- Rulings are cited by R number with the file that holds them (card, triage, notes).

### 2.3 Applying rulings (sequencing step 5)
- The lead's ruling text is copied verbatim onto the decision: `Ruling: R<n>: <text>`. The `Proposed:` line stays as
  written (it is the record of what was proposed). Where a ruling picks another option or adds a condition, only the
  ruling line says so; I don't rewrite the proposal to match.
- Wording fixes the lead asks for are applied as asked and listed in the report.

### 2.4 Words
- Verdict words PASS / FAIL / INCONCLUSIVE only, each with its scope. CLAUDE.md's banned words appear only inside
  quotation marks, as a rule being stated, never as a claim (question Q3 makes that mechanical).
- Every timing statement is "in emulation, under these assumptions", followed by the list; R205's "a simplified
  software-in-the-loop plant"; R177/§4 wording ("1-minimal", "points tried", "first-order").

## 3. `docs/evidence/SP-01/spec_check.py` (A1, A3, and stricter checks)
### 3.1 What it is
- `python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md [--repo DIR] [--rev REV] [--final]`; defaults:
  the current directory's repository, `HEAD`. Stdlib only; no network; writes nothing (no bytecode: `-B`; children are
  only `git` reads).
- `git` is called by a fixed absolute path, with every `GIT_*` variable removed from its environment and
  `--no-replace-objects` (the Gate A D01/D02 lessons). It reads the tree and blobs of REV, never the working tree. The
  spec itself is read from the path given (so it can be checked before its commit); the output prints its SHA-256 and
  `spec_at_rev=same|differs|absent`.
- Every check runs, whatever an earlier one found, and prints `CHECK <TAG> PASS|FAIL <detail>` with the tag first
  (T-04c lesson). The last line is `spec_check: PASS` or `spec_check: FAIL (<n> checks)`. Exit 0 PASS, 1 any check
  FAIL, 2 inputs or usage (a missing or empty file, a git failure).

### 3.2 The checks
| Tag | What it checks | Card item |
|---|---|---|
| `INPUT` | the spec, and at REV `docs/evidence/S-01/allowances.md` and `docs/tasks/SP-01.md`, exist and are non-empty; allowances.md's table has the expected 21 rows (asserted before any comparison, CLAUDE.md Evidence) | A1, A3 |
| `TRACE-TABLE` | the spec has exactly one `## Traceability` heading, and a table under it with the columns `Id`, `Item`, `Section` | A1 |
| `TRACE-HEADING` | every row's `Section` cell is the text of a heading that exists in the spec, exactly once | A1 |
| `TRACE-IDS` | every required id (3.3) has exactly one row; extra rows are allowed (carried items such as R192), each still checked by TRACE-HEADING | A1 |
| `HEADING-UNIQUE` | no heading text appears twice (else a row could name an ambiguous heading) | stricter |
| `S01-2-ROWS` | the section the S01-2 row names contains each of R227's four (run, row) pairs | A1 |
| `PATH` | every backticked repo path exists at REV. A token is a repo path when its first component is a top-level entry of REV's tree (read from the tree, not a fixed list), with an optional `:N` or `:N-M`. Tokens with `<`, `*` or `{` are placeholders: counted and printed, not checked | A1 |
| `PATH-LINE` | each `:N-M` lies inside the file's line count at REV | stricter |
| `PATH-NEW` | each `new:<path>` does **not** exist at REV (a "new" file that exists is stale text) | stricter |
| `PATH-BARE` | no repo path outside backticks (a path can't escape PATH by losing its backticks) | stricter |
| `ALLOW` | section 6's allowance table lists each of allowances.md's rows A1-A21 exactly once, each with `v5 clause <id>` or `excluded`; prints `allowances=21 mapped=<n>` | A3 |
| `BLOCK` | every `### D` decision has, in order, `**Options.**` (each option with `Costs:` and `Rules out:`), `**Evidence.**` with at least one citation, `**Proposed:**`, and one `Ruling:` line that is `Ruling: pending` or `Ruling: R<n>...` | scope, A2 |
| `FINAL` | (only with `--final`) no `Ruling: pending`, every Ruling names an R number, and `spec_at_rev=same` | A2 |

Question Q7 proposes one more: `PATH-STALE`, the text of every cited line range compared between the commit the
header names and REV.

### 3.3 Required ids (from the card; question Q1)
`R184-1` .. `R184-6` (R184's six bullets); `S1` .. `S15` (the card's scope items); the eight plant choices `P2D-1`
arc-exact or explicit, `P2D-2` width, `P2D-3` scan N and spread, `P2D-4` signed coordinates, `P2D-5` shelf contact
and K1, `P2D-6` K2 off the path, `P2D-7` goal region, `P2D-8` per-beam allowances; `GUARD-G1` .. `GUARD-G7`; `OI-7`,
`OI-8`, `OI-9`; `R214-COND`; `S01-2`; `S01-3`; `O-S01-1`; `GATEA-G3`; `GATEA-G5A`. 45 rows. The list lives in
spec_check.py with the card line each id comes from, and `INPUT` also checks that each id's source phrase (for
example "G5a", "S01-3", "OI-9") appears in the card at REV, so a card amendment that drops an item shows up.

### 3.4 Tests and red/green
- Hermetic unit tests in `docs/evidence/SP-01/tools/test_spec_check.py` (Q2): each builds a scratch git repository in
  a temporary folder with small fixture files, commits them, and runs spec_check on a fixture spec. One valid spec
  passes; then one planted defect per check, each asserting exit 1, **that check's own tag** in the output, and that
  the other checks still ran (T-04c: a mutant counts only if its named test runs). They read no file of the real
  repository but spec_check.py itself, so a later card's edits can't break them (R201).
- On the real spec, at every stop and at the close (A1's red/green), from the committed spec: the file as is gives
  exit 0; a copy under `build/sp01/` with one heading removed gives exit 1 with `TRACE-HEADING`; a copy with one
  cited path changed to a missing one gives exit 1 with `PATH`. Commands and outputs go to
  `docs/evidence/SP-01/spec_check-<stop>.txt`. Scratch paths are fixed under `build/sp01/` and every `rm` uses
  `${VAR:?}`.
- spec_check and its tests are tried once before the commit that adds them (CLAUDE.md lesson).

## 4. The sections, in the card's order of stops
The skeleton goes in first (with stop 1): every `##` heading of sections 1-14, the full traceability table, and each
section not yet drafted holding one line, "Drafted at stop <n>". So spec_check runs green from the first commit and
every later commit keeps it green (Q6). Decision lists below are the ones I expect; reading may add some, which the
stop note lists.

### Stop 1: sections 1, 6, 7, 8 (plant, contract, scenarios, records)
**1. The 2D plant** (plant-2d.md §§2-4, 7; prototype and mutants).
- Facts: the state, integer physics and exactness points of `plant-2d.md:37-83`, `:184-200`; the prototype's 35 of
  35 SAME on four runs and its six mutants (`:245-264`), with what it does not show (`:266-275`).
- D1.1-D1.8: the card's eight open choices, each with the study's proposal as one option among others (for example
  D1.2 width: a constant 500 mm, a constant 600 mm, or a scenario key; D1.4: the quadrant, or signed numbers in the
  grammar). D1.5 (shelf contact), D1.6 (person off the path) and D1.7 (goal region) are decided here as plant facts
  and cross-referenced from section 2, where the rules use them. D1.8 cross-references section 6.
- Further decisions the study left implicit: the integer trig method (polynomial or table), the heading resolution
  (32-bit proposed; the prototype used 16), the yaw-acceleration limit and its standard value, the obstacle count and
  shape limits, the moving person (deferred or not).
- **Requirement:** the identity condition (R205 a): `y = 0`, heading 0, no turning replays every committed 1D run
  identically, checked mechanically before the branch merges over **every** committed run folder (the count comes
  from a listing made for the spec, not from memory), through the `plant-2d` core and the Python model.
- GUARD G2 (turning honoured in 2D) is noted here and ruled in section 9.

**6. Contract v5** (device-contract v4, allowances.md, R174, R189, R192, GUARD G1, plant-2d §§3-4).
- D6.1 v4/v5 semantics: how a run records its contract version; v4 controllers reported apart for "new in v5"
  allowances (R174); the text frozen by hash (R174, R189).
- D6.2 per-reply log delay and D6.3 per-reply lidar age (S-01 A2/A4, R209): a schedule in the scenario, a seeded
  generator inside fixed bounds, or a separate schedule file; each delay recorded per reply in simd's compliance record.
- D6.4 motor command v2 (16 bytes, the YAW reason), the status DCMD v3 and the event version (plant-2d §4);
  D6.5 the scan device beside lidar v1 kept as the centre beam (plant-2d §3).
- D6.6 the mount prefix launch parameter (GUARD G1), recorded in every run manifest.
- D6.7 the feasibility witness (R192): a reference controller, a computed braking trajectory, or both; what the report
  says without one.
- D6.8 whether contract v5 bounds or tells the controller the brake limit and the lidar latency (allowances.md
  "What this part does not answer"; C1-C4).
- D6.9 F6 (sensor goes silent, both variants) as a contract clause.
- **Requirement:** v4 controllers run unchanged on 1D scenarios, with the test that shows it.
- The allowance map (A3): a table of A1-A21, each `v5 clause <id>` or `excluded` with its reason, in one decision
  block (the lead may rule rows by number).

**7. The scenario grammar and run termination** (scenario-format.md, plant-2d §6, R186's expressiveness test).
- D7.1 the 2D keys and their 1D defaults; the repeated `obstacle` key; the two forms (1D files unchanged byte for byte).
- D7.2 fault combinations (today one armed fault per row); D7.3 seeds (where they live; an integer generator defined
  in the spec with its constants; recorded on the SCENARIO line); D7.4 the per-reply schedule syntax within today's
  4096-byte and 120-character limits, or new limits; D7.5 the F6-F8 keys and the per-process fault target GUARD needs
  (G4); D7.6 run termination: `ticks_total`, the runner's hard timeout, any early end, what happens after the last
  tick on both sides (the T-05 lesson), and that a run that does not end is INCONCLUSIVE; D7.7 the grammar version and
  its hash.

**8. One shared record format** (trace-format.md, timing-records.md's eight gaps, R174, R176).
- D8.1 one line grammar for every new simd record: `<KIND> <tick> key=value ...`, fixed key order, each key once,
  units in the key names (as CLIENT and DENIED today), or positional fields (as TRACE).
- D8.2 the eight gaps, one decision each or one table: (1) the armed deadline per cycle, (2) when a cycle's work ended,
  (3) why a cycle was late, (4) wall times of events inside a cycle, (5) the clock is the guest's, (6) tick 0's
  `wall_ns` is the arm time, (7) no per-cycle flag, (8) a run that doesn't end has no timing records. Each is closed by
  a record or by a stated limit with its effect on the verdict.
- D8.3 the 1D form stays byte-identical: new records only in v5-form sections; D8.4 buffers, `lost` and SUMMARY
  counts for the new lines; D8.5 the parser rule (unknown lines refused, as today).

**Stop 1:** spec_check output, the suite, a stop note `docs/evidence/SP-01/stop-1.md` (decisions ready for ruling,
questions, UNVERIFIED items), commit, the owner's handoff, wait.

### Stop 2: sections 2-5 (checker rules, K5/K6, timing gate, doubts), with the Gate A items
**2. K1-K6 and F8 in 2D.** Per rule: when it applies, the evidence it needs, its precedence among the gates and the
other rules, when it gives INCONCLUSIVE; margins only for distance and time rules (R185); the doubts that touch it
(R176).
- K4: D2.x on what "doing the job" means in 2D, with D1.7's goal region. It must not FAIL a controller correctly
  stopped by a fault (G5b), must not PASS one that never starts, and must not PASS one that reaches task speed and
  then quits before the lidar reports the person (G5a, R232, R234; today K2 "does not apply" then,
  `docs/checker-rules.md:185-186`, and K4 needs one cycle, `:242`). The spec names the seeded mutant "reach task
  speed, then stop" that the v8 rules must not PASS (built later, in T-12).
- F8: initial progress, stopping during the restart, regaining control, each with its window and margin.
- The calibration set R188 requires (normal, violating and incomplete evidence per rule) and R196's withheld-PASS
  cases, as requirements on T-12.

**3. K5 and K6:** what each can observe (WRITER has no pid, a child looks like the controller,
`docs/checker-rules.md:296-307`); what missing attribution does to the verdict; K5 described as a lab-isolation check
(R231); what counts as a contract-breaking message for K6.

**4. The timing gate:** the clock and the measure (per-cycle `wall_ns` with the derived deadline, R211, not the
documented measure, `timing-records.md:67-71`); the threshold; what one late cycle invalidates (the row, or the rules
whose windows hold it); the S-02 calibration plan (20-30 runs, tracing on and off, hogs above and below); R214's
condition; S01-2 with R227's four rows, what each gets under v8, and how a report states a row ran outside the limits;
S01-3; whether published runs are shift-2 recordings, with R217's costs; the assumption list.

**5. How each doubt is closed:** R176's six doubts and any the reading adds, each with the pre-freeze record that
closes it or "open"; G3: the 19 runs of `PRE_R141_I1_RUNS` and `MATRIX_V4_RUNS`, each listed, with the choice
INCONCLUSIVE or never published.

**Stop 2:** as stop 1, `stop-2.md`. The lead rules these with the Gate A triage (R227, R232, R234).

### Stop 3: sections 9-15
- **9. GUARD G1-G7**, each as a requirement or a ruled exclusion, from the notes' rulings (Q5).
- **10. HAM and F8:** the owner's install step written exactly as S-01's card sets it (R211: Software Center's list
  read first; anything besides the HAM package means cancel and report; version, hashes and the host-tools lock
  recorded), and both branches: F8 with HAM, and F8 dropped or re-scoped without it. Never faked.
- **11. The report generator:** OI-7, OI-8, OI-9.
- **12. The fault-path secpol auditor:** in or out for v1.0; if in, what it checks and what it can't (security work,
  R127; Opus).
- **13. lab_test's role** (O-S01-1): evidence or smoke test.
- **14. Controller candidates** as campaign candidates only, never verdicts (Q4 on C9-C12).
- **15. The traceability table** completed and checked.

**Stop 3:** as before, `stop-3.md`.

### Close (sequencing step 5)
Apply every ruling verbatim; spec_check with `--final` (A1, A2, A3); `grep -c 'Ruling: pending' docs/spec-v1.md`
printing 0 (A2); A4 by `git status --short` and `git show --name-only` per builder commit; the full suite (A5);
`report.md` per the WORKFLOW template (A6).

### Each stop's routine
1. Draft; spec_check on the draft, read its output.
2. The full suite in the background with `timeout` (`make host-test`, then `make hero-test`), output under
   `build/sp01/`, the summary lines copied to `docs/evidence/SP-01/suite-<step>.txt`. Read it.
3. In a separate step, commit by explicit path (no chained suite and commit; no count typed before it is printed).
4. Ask the owner to type `! tools/loop/handoff.sh docs/evidence/SP-01/stop-<n>.md`; stop.
5. Update `~/crashlab-resume.md` before stopping.

## 5. Facts already known to be missing
Each goes into the spec as UNVERIFIED or "not measured", with what would close it; none is filled in by guessing.
- **HAM is not installed** (S-01 A2; R211). F8's design waits on the owner's install step; no HAM behaviour (restart
  timing, new PID, security type, the motor lease after restart) has been observed. R186's `ham` experiment is S-02's.
- **The one-CPU stall's cause** (R215), and why no fixed-shift recording has one: UNVERIFIED.
- **S01-3's cause** (snapshot setup or the one-CPU stall): INCONCLUSIVE on one run (R220).
- **The virtual CPU speed at shift 2** (instructions per microsecond) is not measured. The only figure is the lead's
  estimate at `auto` (R213, UNVERIFIED). It belongs on the assumption list if published runs are recordings.
- **The two `init` snapshot entries** (R217): UNVERIFIED.
- **`-smp 2` under record/replay:** not documented, not attempted (R214, R217).
- **The tracing overhead** (R176) is not measured; only one run's 22 µs against 16-18 µs (R206).
- **The timing-gate calibration** (20-30 runs, tracing on and off, hogs) has not run: S-02. Any threshold the spec
  proposes is a proposal for S-02 to test.
- **Whether SIGSTOP unblocks a REPLY-blocked writer** (allowances A7): UNVERIFIED.
- **Process events and libsecpolev in our image:** whether `PROCMGR_EVENT_PROCESS_DEATH`/`_CREATE` reach a non-root
  process, whether the image can load libsecpolev, and what its events hold: UNVERIFIED (S-01 A2). Item 12 depends
  on it.
- **K5/K6 records:** contract v4 records no contract-breaking messages (R176); what exists today is R186's experiment.
- **The armed deadline** is not recorded (timing-records gap 1); every deadline figure is rebuilt from the code's rule.
- **Turning in 2D:** no 2D reference exists to compare a turn against; the prototype is Python only and modelled no log
  rule, STALL or SUMMARY (`plant-2d.md:266-275`). Nothing about the C core in 2D has run.
- **GUARD:** the builder has not read GUARD's repository; everything about it comes from the lead's notes at
  `bf4c417` (UNVERIFIED by me). No network is used.
- **The feasibility witness** (R192) exists only as a rule; no witness trajectory has been computed for any scenario.
- **How `host/freeze_check.py` treats a docs-only change after LAB_FREEZE 3** (R233): UNVERIFIED; T-04f's plan
  answers it. It matters to the spec only where the spec names a LAB_PATHS doc change for a later card.

## 6. Questions for the lead
- **Q1 Ids.** The 45 ids of 3.3, with `GUARD-G1..G7` and `GATEA-G3`/`GATEA-G5A` kept apart. Accept, or name others.
- **Q2 Tests in the suite.** spec_check's hermetic tests in `docs/evidence/SP-01/tools/`, so `make host-test` runs
  them (it runs every `docs/evidence/*/tools` folder). The card names only `spec_check.py`. Yes or no.
- **Q3 A words check (stricter).** spec_check adds `WORDS`: CLAUDE.md's banned words, read at run time from CLAUDE.md's
  Honesty section at REV (so the checker does not spell them, R220), may appear in the spec only inside quotation
  marks. Yes or no.
- **Q4 C1-C8 or C1-C12.** allowances.md has 12 candidates; the card and R211 say C1-C8. Proposed: list all 12,
  C1-C8 as motion candidates for the campaign and C9-C12 as function candidates (R195). Or C1-C8 only.
- **Q5 GUARD's rulings.** G1-G7 were ruled on 2026-11-19 without R numbers, and A2 wants an R number on every Ruling
  line. Proposed: section 9 restates each as a decision with "adopt as written" proposed (G2 now reads "honour `w`",
  since R205 made the plant 2D), and the lead's stop-3 ruling gives each an R number.
- **Q6 Skeleton first.** All headings and the full traceability table at stop 1, undrafted sections marked "Drafted at
  stop <n>", so spec_check passes from the first commit. Yes or no.
- **Q7 Stale line references (stricter).** The spec header names the commit its line references were read at;
  `PATH-STALE` compares each cited range's text at that commit with REV and fails on a difference, so a line number
  that moved under a later commit is caught. Yes or no.

## 7. What this plan does not answer
Any spec content: every choice above is a proposal until the lead rules it. Whether any design works (S-02 tests that),
whether any controller passes or fails (only a pre-registered campaign decides), or anything about real hardware
timing.

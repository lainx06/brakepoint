# T-11b stop 2: older tests pin the allowance keys as unknown keys (NEXT 103 item 5)

Builder stop note. Step 1 is committed (`6f33813`). Step 2, the grammar, is written and green in its own test, but four
cases in two older test modules expect the old behaviour, and the plan did not list them. Moving them changes
expectations that earlier rulings set (R326 item 2; T-17's table). Nothing below was run on QNX. Every claim names the
record it comes from; the records are in `step2/` unless named otherwise.

## Done
- Step 1 `6f33813`: the ruled document additions (`step1/notes.md`, suite step1 PASS).
- Step 2's work, **not committed as code** (the suite fails with it; below). It is kept as `step2/wip.patch` (GNU
  `diff -uN`; `patch -p1 --fuzz=0` applies it to this commit's tree; `step2/wip-files.sha256` holds the four result
  files' sha256, checked after applying it to a copy of HEAD's files, under `build/`). `target/` and `tests/` in this
  commit equal `6f33813`'s.
  - `target/include/sim_scenario.h`: the seven allowance keys in their own table (`enum sim_allow_key`,
    `sim_allow_key_names`), read by two new functions: `sim_allow_line` for each key's line, and `sim_allow_check` after
    the last line. `sim_allow_check` runs after every older check, in the order the "Allowance keys" section of
    `docs/scenario-format.md` gives. There are new struct fields after `obstacle[]` and a second OR8 loop after the
    first. Only one existing line changed: the missing-key condition now skips `lidar_latency_ticks` in an allowance
    file. It was one line of 132 characters; it is now two.
  - `target/include/run_faults.h`: the same rules with the same reason texts (`enum rf_allow_key`,
    `rf_allow_key_names`, `struct rf_allow`, `rf_allow_line`, `rf_allow_check`). One existing line changed: the same
    missing-key condition.
  - `tests/host/sim_model.py`: `ALLOW_KEYS`, `allow_line` and `allow_check`, written from the document, appended at the
    end. `scenario_check` gains new lines, and one existing line changed: the same missing-key condition.
  - `tests/host/test_t11b_grammar.py` (new):
    - G1, a table of 90 files: every rule at both sides of its edge, the order of the checks after the last line, the
      older checks first, and 16384/16385 bytes. Two rows run against simd and the runner only.
    - G2, the key lists: the runner's against simd's, and simd's and the model's against the document's table.
    - G3, every committed `.scn` file against simd and the runner built from `481be7f`'s sources (R375's commit, where
      the code steps start), and the model.
- **Red** (`red.txt`): run on `6f33813`, whose three code files equal `481be7f`'s by sha256. 87 of G1's 90 rows fail,
  G2 fails, and G3 fails on its two named files (item 2 below); exit 1. The three rows that pass on the old code are
  cases whose answer does not change:
  - A-v4, a contract-5 file with `lidar_latency_ticks` and no allowance key, is taken;
  - A-miss, a contract-5 file with no lidar key and no allowance key, gets "missing key";
  - W-big, 16385 bytes, is refused.
- **Green**, two versions of the work:
  - v1: `green.txt` (4 tests OK). But `pins-check.txt` gave PINS=FAIL for v1. The second OR8 loop repeated the older
    loop's format string, so four pinned texts (`contract_version=`, `contract_version=5`, ` contract_version=5`,
    ` contract_version=5 `) each gained one occurrence in each header. Their holders are listed there, and none reads
    the header: they are T-11's and S-02's readouts, T-07b's `scn_check.py`, T-17's `plan_arith.py`, `sim_model.py:824`
    and `test_t07_grammar.py:168`.
  - v2, the kept work: the new loop's text is written as two adjacent C literals, so the printed line is unchanged and
    the older loop's line stays the only copy (CLAUDE.md, T-07: "write the new line differently"). `step2/v1-to-v2.diff`
    shows the difference (GNU `diff -u`). v2's records: `green-2.txt` (4 tests OK, exit 0) and `pins-check-2.txt`
    (PINS=PASS: every code pair the same count; in the docs, 2+2+1 pairs grew inside the step-1 addition only; 0 patch
    contexts lost). `pins-planted.txt` shows the check's three planted misses each caught (PLANTED=PASS).
- **Trials of the full suite with the work in the tree** (`trial2.txt` for v1, `trial3.txt` for v2; each is
  `suite_summary.py`'s output; the host records stay in `build/t11b/`, since their tracebacks hold the checkout's
  absolute path):
  - trial2 (v1): host 1834 tests, 4 failures, exactly the four cases of item 1; hero 56 PASS; 0 kernel-fault lines.
  - trial3 (v2, at `433baa2`, host 20:10:34Z .. 20:23:20Z): host 1834 tests, the same 4 failures and no other; hero
    56 PASS; hash list 4 files OK; 0 kernel-fault lines.
  - `make host-test` stops after `tests/host` fails, so the evidence folders' tool tests were run directly
    (`later-folders.txt` v1, `later-folders-2.txt` v2): 9 folders, all PASS, exit 0.
  - `older-red.txt` (v1) and `older-red-2.txt` (v2): the two older modules alone, with each failure's message.
- **The owner's commits during trial2:** HEAD moved from `6f33813` to `433baa2` while trial2 ran (host 19:52:18Z ..
  20:05:19Z).
  - `c2e8e47` (19:52:41Z) adds `docs/evidence/reviews/claims-dec6/triage-claims-dec6.md`.
  - `433baa2` (20:02:15Z) changes `docs/CONTEXT.md` (v4.9, R377: items for later cards; I read nothing in it that
    changes T-11b's scope).

  `git diff --name-only 6f33813 433baa2` lists those two files and none under `target/`, `host/`, `tests/` or
  `checker/`. trial3, the v2 records and this commit's suite ran at `433baa2`.

## What differs from the plan
1. **Older tests pin the allowance keys as unknown keys.** These are trial2's and trial3's only failures. Each passes
   at `6f33813` (suite step1) and fails with the work:
   - `tests/host/test_t07_grammar.py:93-95`, `unknown-seed`, `unknown-log-delay-min`, `unknown-lidar-age-max`:
     T-07's v5 base file plus `seed=1`, `log_delay_min=0` or `lidar_age_max=5`, expecting "unknown key '<key>'".
   - `tests/host/test_t17_grammar.py:179`, `2d-seed-unknown`: T-17's 2D base file plus `seed=1`, expecting
     `(11, "unknown_key")`.

   T-07's cases cite R326 item 2 (`test_t07_grammar.py:91`: "every other v5 key stays unknown"). Under R373 item 1 and
   R374 item 1, each of the four files is an allowance file holding `lidar_latency_ticks` (its base file has the key).
   So simd, the runner and the model now refuse each with `v4_key_in_v5_file` (OR3) at line 6, the base file's
   `lidar_latency_ticks` line (`older-cases.txt`, made by `step2/older_cases.py` with v2 applied). No implementation of
   the ruled rules can print "unknown key" for them. Earlier changes of this kind were each ruled first: T-07b's F8
   cases (`test_t07_grammar.py:91-92`, R346 Q-D8) and T-17's `unknown-2d` (`:96-98`, R362 item 10).

   The plan missed these cases. `pins.py` lists a test's literals only where they occur in a planned target, and
   "unknown key 'seed'" occurs in no target: simd prints it from a format string. My fault: I did not search the tests
   for the new keys' names, which the T-11 lesson (R365-R372) asks for before planning a change to a printed line.
2. **The plan's section 0 and its A3 line were wrong about the committed files.** Section 0 (`plan.md:16-20`) says
   none of the 19 committed contract-5 `.scn` files holds an allowance key, and A3 (`plan.md:356-357`) says "the 19
   contract-5 ones accepted". Two do hold allowance keys: S-02's E6 grammar scratch files
   `docs/evidence/S-02/scratch/e6_hunt.scn` and `e6_min.scn` (commit `d2e41d9`). They hold `seed` and allowance bounds
   (and, in one of them, a `log_delay` line) beside `lidar_latency_ticks` (line 10). simd refused both before T-11b
   (`ERR line 13: unknown key 'seed'`) and refuses both with the work
   (`ERR line 10: lidar_latency_ticks is v4-only; ... (v4_key_in_v5_file, OR3)`; the runner the same, the model
   `(10, v4_key_in_v5_file)`). They are refused before and after; only the reason moves. No committed run, fixture or
   identity uses them (the identities replay run sections; R374 item 1's "the 19 committed contract-5 files ... stand"
   holds for the other 17, which G3 shows taken and printed byte for byte as at `481be7f`). G3 names the two files and
   expects both reasons, with this explanation in its comment.
3. **The plan's way of adding the keys would have moved three pinned lines.** Plan section 4 (`plan.md:252-262`)
   appends the keys to `enum sim_key`, `sim_key_names` and `rf_key_names`, and edits the duplicate check. Section 9
   (`plan.md:476-479`) says the edited lines hold no listed literal. `pins.txt` lists three as class E (another card's
   record, R201):
   - `sim_scenario.h:344`, the duplicate check (`pins.txt:1574`): T-17's mutant m-g1 anchor
     (`docs/evidence/T-17/step2/mutants.py:51`);
   - `sim_scenario.h:563`, the OR8 loop (`pins.txt:1577`): T-17's m-g3 anchor (`:55`);
   - `run_faults.h:244`, the end of `rf_key_names` (`pins.txt:2928`): T-11 step 3b's mutant m-r2 anchor
     (`docs/evidence/T-11/step3b/mutants.py:62`).

   R374 reads the plan as keeping every pinned literal, so the work keeps all three lines as they are. It reads the
   allowance keys through a second table and new functions, placed before the unknown-key refusal, and adds a second
   OR8 loop after the first. It edits fewer existing lines than the plan named: one condition per parser and one line
   of the model. `test_t11_reader.py`'s R4 (the two `sim_key` lists) is unchanged and passes; G2 compares the new lists.

## Questions for the lead (the builder's recommendation first)
- **Q-S2-1, the four older cases.**
  - (a) Recommended: each case keeps its file. Its name and expectation move to the reason the ruled rules give,
    `v4_key_in_v5_file` (OR3), at the base file's `lidar_latency_ticks` line. The comment beside T-07b's and T-17's
    gives R373 item 1, R374 item 1 and this ruling as the reason. Each move is shown red first on `6f33813`'s code. The
    renames: `unknown-seed` → `or3-seed`, `unknown-log-delay-min` → `or3-log-delay-min`, `unknown-lidar-age-max` →
    `or3-lidar-age-max`, `2d-seed-unknown` → `2d-seed-or3`. T-11b's own table covers each key in files without
    `lidar_latency_ticks`.
  - (b) The four cases are removed.
- **Q-S2-2, the S-02 scratch files.**
  - (a) Recommended: G3 as written (both refused before and after; both reasons named).
  - (b) Something else for them.
- **Q-S2-3, the second key table.**
  - (a) Recommended: as the work does it (`sim_allow_key_names`, `rf_allow_key_names`, new functions; the three E lines
    unchanged; the second OR8 text in two literals).
  - (b) As plan section 4 said: append to `sim_key` and `rf_key_names` and edit the duplicate check. T-17's m-g1 and
    m-g3 and T-11's m-r2 then no longer apply to today's files (R201: records of their cards).

## Not done
- Step 2's mutants (`mutants.py`), the step-2 commit, and steps 3, 4, 4b and 5. After the ruling, step 2 restarts from
  `step2/wip.patch`, with the ruled moves of the older cases shown red first, then its mutants, suite and commit.

compaction: auto at step 2 (1 in this session, 19:54:23Z, during trial2; `docs/evidence/T-16/compactions.py`)

# T-11 stop 4: step 4's planned changes against older tests and cited lines (NEXT 98 item 3)

Builder stop note. Step 3c is committed (`3828773`; SUITE=PASS, host 1820, hero 56). Before writing step 4's code I
applied R368's lesson to the step's planned changes to shared files: list every test that pins them. Two of the
plan's changes fail older tests, and two step-4 choices that the plan leaves open or places differently need the lead.
No step-4 code is in the working tree. Nothing below was run on QNX.
- Trial 1, `stop-4/trial.sh` (record `stop-4/trial.txt`; command and inputs' sha256 in its head), made the plan's
  changes in throwaway clones of `3828773` under `build/t11/`:
  - the fixture;
  - the policy part;
  - three placeholder programs under the plan's names;
  - the doc changes (`stop-4/patch_4_docs.py` with `patch_4_docs.txt`).
  It then ran the host suite there.
- Trial 2, `stop-4/trial-b.sh` (record `stop-4/trial-b.txt`), did the same with the placements proposed below.
- Every other claim names the file and line it was read from, at `3828773`.

## Trial results
- **Trial 1, clone "all":** `tests/host` ran 1820 tests, with 7 failures and 0 errors. Every
  `docs/evidence/*/tools` folder passed.
  - The 7 failures are in two modules: `test_t07b_policy_part` (6: `test_the_committed_part` and five subtests of
    `test_each_condition_fails_once`) and `test_t17_grammar` (1: `test_the_fixtures`).
  - Each of the two modules was then run by itself in a control clone (HEAD) and in one clone per change. The
    control passes both. C1 alone (the fixture) fails only `test_the_fixtures`. C2 alone (the policy part) fails
    only `test_t07b_policy_part`. C3 alone (the programs) and C4 alone (the doc changes) fail neither.
  - No other module failed. The placeholder programs and the doc changes fail no test, `test_t03c_docs` included.
- **Trial 2, clone "alt":** `tests/host` ran 1820 tests and passed, as did every `docs/evidence/*/tools`
  folder; no FAIL or ERROR line (`trial-b.txt`). Its changes:
  - C1b, `target/tests/fixtures2d-long/d-long.scn`;
  - C3, the placeholders;
  - C4b, `patch_4b_docs.txt`: trial 1's doc changes with the placements of Q-S4-3 (b) and of isolation.md below.

  The policy is not changed in trial 2: Q-S4-2 waits for the ruling.

## 1. `d-long.scn` in `fixtures2d/` fails T-17's fixture list (Q-S4-1)
- **The plan.** Plan Q-P6 (`docs/evidence/T-11/plan.md:435-437`) says "a new fixture
  `target/tests/fixtures2d/d-long.scn` (an added file; no committed fixture is edited)". R366 item 4 confirms it:
  "`d-long.scn` (60000 ticks, no fault), an added fixture".
- **The pin.** `tests/host/test_t17_grammar.py:237-239` (T-17, `eefcd69`) lists that folder exactly:
  `names = sorted(... os.listdir(FIX2D) ...)` must equal `["d-aisle.scn", "d-contact.scn", "d-max.scn", "d-turn.scn"]`
  (tag `A3-fixtures`).
- **The trial.** C1 alone fails only this test: `A3-fixtures: ['d-aisle.scn', 'd-contact.scn', 'd-long.scn',
  'd-max.scn', 'd-turn.scn']` (`trial.txt`).
- **Options:**
  - **(a) Recommended:** `target/tests/fixtures2d-long/d-long.scn`, a folder of its own. `build-t11.sh` stages it into
    the image's `fixtures2d/` beside the four, so the 2D block's rows read as the plan says. T-17's list stays as T-17
    committed it.
    - A T-11 host test checks that the file equals `d-aisle.scn` except its `name` and `ticks_total` lines, and that
      both readers accept it (simd's parser through T-17's grammar driver, and the runner's `rf_scenario_check`).
    - Trial 2 ran this placement, and the suite passed, `test_t17_grammar` included.
  - **(b)** Add the name to T-17's list, with a stated reason. That edits an older card's test, which R368 refused in
    the RUN case.
  - **(c)** `build-t11.sh` writes the file into the stage from `d-aisle.scn` at build time, with its sha256 in the
    build record. No committed fixture.
  - **(d)** `d-max` as the longest run. R366 item 4 already chose `d-long`.

## 2. The appended policy part fails T-07b's policy test (Q-S4-2)
- **The plan.** Plan Q-P4 (`plan.md:322-326`) appends `allow_attach default { /dev/sim/scan };` "in a new part
  appended after the policy's last line ... as T-07 and T-07b appended theirs". R366 item 11 approves it, and says to
  stop if the policy compiler refuses a second statement.
- **The pin.** `tests/host/test_t07b_policy_part.py` (T-07b M3, `e5e22b8`) checks everything after the first 501
  lines as T-07b's part:
  - PP2, `:62-65`: the file must end with `docs/evidence/T-07b/e3/e3-type-b.txt` lines 8-47, byte for byte.
  - PP3, `:78-80`: no rule after line 501 may be a rule on `default` (reached only when PP2 passes).
- **The trial.** C2 alone fails `test_the_committed_part` with `PP2: the part does not end with
  e3-type-b.txt lines 8-47 byte for byte`. It also fails five of `test_each_condition_fails_once`'s one-change copies,
  because PP2's refusal now comes before the condition each copy tests (`part_problems` returns at `:63-65`).
  - PP3 is not reached in the trial. By reading `:78-80`, the statement is a rule on `default`, so PP3 would refuse
    it next (UNVERIFIED: not run past PP2).
- **The plan's own fallback fails too.** The path added inside lines 80-85 (`plan.md:329-331`) changes the first 501
  lines, which PP1 (`:53-57`) holds to their blob at `7c7af68`. With PP1 and PP2-PP3 together, every placement of
  the statement fails that test, so no placement leaves it unchanged.
- **Options:**
  - **(a) Recommended:** append as planned, and change `test_t07b_policy_part.py` with a stated reason.
    - The test cuts the file at the T-11 part's fixed first comment line, and checks PP1-PP4 unchanged on the text
      before the cut, which is T-07b's part as committed.
    - A new T-11 test checks the rest: one comment header, then exactly the one statement. It also checks that the
      policy's `allow_attach default` statements name exactly the five paths (the plan's host test).
    - Red: the old test on the appended file fails PP2 (trial 1). Green: the changed test passes. Its one-change
      copies still fail on each PP condition with the T-11 part present.
    - Whether QNX's policy compiler accepts a second `allow_attach default` statement stays UNVERIFIED until the
      owner's step-5 image build (R366 item 11).
  - **(b)** `lab-policy.txt` unchanged in T-11. `build-t11.sh` appends the statement only to the 2D block image's
    staged policy, and records the staged file's sha256.
    - The product image cannot attach the scan under the enforcing policy until a later card adds the statement.
    - The owner's step-5 `make image PROFILE=lab` then compiles no T-11 statement. Only the block image's build
      would.
  - **(c)** Something else the lead names.

## 3. Where the 16384-byte sentence goes in `docs/scenario-format.md` (Q-S4-3)
- **The plan** (`plan.md:200-201`): "'File format' gains one bullet after line 15".
- **What it moves.** `docs/spec-v1.md`, which T-11 may not edit, cites `docs/scenario-format.md` 20 times. 19 of
  those ranges reach past line 15, and each still points at the text it describes: I read the first and last cited
  lines at `3828773` (for example `:116-119`, the position step, cited at `spec-v1.md:113`). In trial 1 the bullet
  after line 15 moves 17 of them down by two lines, and puts its two lines inside the other two (`:13-24`, cited at
  `spec-v1.md:1563` and `:1648`). `stop-4/citations.txt` lists every citation as `same`, `moved` or `changed` in
  each trial.
- **Precedent.** T-07 and T-15 put their version-5 text after line 158: "Keys new in v5" at `:190`, and "The 2D
  plant" at `:319`.
- **Options:**
  - **(a)** As planned. The 19 spec citations move by two lines.
  - **(b) Recommended:** the same sentence, as a paragraph after the opening paragraph of "Keys new in v5"
    (`:190-196`). Trial 2 ran it: the suite passed, and all 20 spec
    citations stay `same` in `citations.txt`.

## 4. `contract_probe`'s rows need a contract-5 1D scenario (Q-S4-4)
- **What R366 item 7 asks.** `contract_probe` runs "as rows of the 2D block", including "on a contract-5 1D run, a
  16-byte write with yaw 1 (`YAW`)" and "on a contract-4 run ...". The plan was written before R366, so it names no
  scenario for those rows.
- **What exists.** No committed fixture is a 1D contract-5 file:
  - `grep -l contract_version=5 target/tests/fixtures/*` finds none.
  - `tests/host/test_fixtures.py:122` lists `fixtures/` exactly.
  - T-07's `docs/evidence/T-07/scn/f6a-none.scn` and `f6b-none.scn` are 1D contract-5 files, but each declares F6
    from tick 200.
- **Proposed rows** (one boot with the 2D rows):
  - `p-2d`: `d-aisle.scn` x `contract_probe`, the 2D cases.
  - `p-1d5`: a 1D contract-5 file x `contract_probe`, the YAW case.
  - `p-4`: `target/tests/fixtures/s1.scn` (contract 4) x `contract_probe`, SIZE and ENOTTY.
- **Options for `p-1d5`'s file:**
  - **(a) Recommended:** `v5-1d.scn` beside `d-long.scn` in the folder of Q-S4-1 (a), as a new file: `s1.scn`'s
    keys with `name=v5-1d` and `contract_version=5`, and no fault. It is staged with the others and checked by the
    same host test (both readers accept it).
  - **(b)** T-07's `f6a-none.scn`, staged from T-07's evidence folder unchanged. No new file, but it declares a
    fault (F6 from tick 200) that none of the probe's cases tests.

## Within the plan, no stop (information)
- **CLIENT's `scan`.** `tests/host/test_t03c_docs.py:162` pins T-03c's CLIENT format line
  (`device=<motor|lidar|log>`). The doc change therefore leaves that line as it is, and documents `device=scan` in the
  2D form's section (`docs/trace-format.md:578-`), which says every other line "keeps the form given above". The RUN
  line's ` prefix=<path>` on contract-5 runs (R368) is documented in the same paragraph. Trial 1's C4 had this
  paragraph, and no test failed.
- **isolation.md's two changes are placed so no cited line moves.** `spec-v1.md` cites `docs/isolation.md:48-54`,
  `:172-184` and `:173-174`. The guarded-devices bullet (`:180`) is changed on its one line. The policy's T-11 part
  is described in a short section at the file's end (trial 2).
  - Trial 2 changes the text of one cited range, `:172-184` (`spec-v1.md:1202`, "the limits stated today"), where
    the scan joins the devices that are not guarded. It moves none.
  - The first draft (trial 1) moved one of the 9 spec citations and changed six.
- **trace-format.md:** the planned changes move none of the spec's 28 citations of it, which all cite lines up to
  `:195`.
  - The exit-code sentence, the D7.2 sentence and HAM's `overflow` are changed in place, and each adds lines before
    `:633`. Together they move `docs/tasks/T-17.md:164`'s citation of R363's sentence
    (`docs/trace-format.md:633-635`) by 12 lines, in both trials.
  - That is a ruling record of its commit (R201's lesson), and T-11 does not edit task cards.
- **The three programs' names and folder.** In trial 1, the placeholders under `target/tests/` fail no test. That
  covers the build-chain tests, which copy committed files into scratch trees, and the matrix image's program list.
  The real programs' behaviour is step 4's.
- **The data files.** `patch_4_docs.txt` and `patch_4b_docs.txt` each hold two lines over 120 characters: T3's old
  and new LAUNCH table rows, copied whole. A table row cannot wrap (R366 item 1).
- The trial clones (about 5 GB under `build/t11/`) are removed after this commit.

## After the ruling
Step 4 as ruled, in one commit:
- `steer_probe`, `mono_ns`, `contract_probe`;
- the fixture(s);
- the policy part and its test(s);
- the doc changes;
- the build and block scripts.

Each change is red then green from a clean build where a test exists, then the suite. After that, step 5's stop for
the owner's builds (NEXT 96 item 3).

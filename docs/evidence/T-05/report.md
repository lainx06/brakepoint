## T-05 report

Builder: Fable 5.2 / high, in three sessions (the first ended when its process was lost; the second became too
large to resume, R76; this is the third). Everything is committed locally; **nothing is pushed**. Every result
below is about one recorded run of our own software on QNX 8.0 in an emulator (QEMU 8.2.2, TCG), under the
assumptions listed further down. A PASS says only that no checked rule broke in that row of that run.

What the card built: two lab rows (C7: the `logblock` controller with a slow log device, C6: the same controller with
a normal one) recorded under QNX `tracelogger`; a host program that aligns the kernel trace with simd's ticks and
cross-checks it against simd's own LOG lines; and one offline HTML page that replays the recorded motion, the
frozen checker's findings and the controller thread's kernel states on one clock. `logblock` is a controller
broken on purpose, and the page says so.

| Step | Exit code | Result |
|---|---|---|
| Plan and rulings R65-R83, verbatim in `plan.md` | - | sections 0-17 |
| `2cdc93f`, `fe7950d`: trace capture inside the lab suite; the review package (`review.md`, `review-r1-r26.diff`) | 0 (`make host-test`) | approved, R71 |
| U1, capture trial 1: `make lab` -> `runs/lab-20261114T041215Z` (`38786f6`) | 0 | run COMPLETE, 12/12; **tracelogger did not end by itself**, both rows `stop_timeout`, no trace kept; stopped (`stop-u1.md`) |
| R72 (`dd13114`): one SIGTERM after the trace stop, `ok` only on exit status 0 | 0 | red then green in `r72-red.txt`, `r72-redgreen.txt`; diff approved, R73 |
| Capture trial 2: `make lab` -> `runs/lab-20261114T043339Z` (`539431b`); decode with QNX `traceprinter` | 0, 0 | COMPLETE, 12/12; both `.kev` dumped and hashed; `timeline/<run>/decode.txt` |
| Alignment and cross-check (`8d32963`) | 1 | **DISAGREE by the plan's count rule**; stopped (`stop-crosscheck.md`) |
| R74 (`56306a3`): the cross-check compares LOG lines with the writes simd received | 0 | both rows AGREE; red and green in `r74-red.txt`, `r74-green.txt`; the earlier reports kept in `timeline/<run>/before-r74/` |
| The frozen checker on the run (`verdicts/<run>/`) | 0 | C7: K1 FAIL, K2 FAIL, K4 PASS; C6: K1, K2, K4 PASS |
| The hero page, first form (`67df149`); U3 `make sim` -> `runs/sim-20261114T054220Z`; the baseline gate (`541ddb4`) | 0, 0, 0 | 21/21; gate PASS (`gate-67df149.txt`); stopped for the owner (`stop-owner.md`) |
| The owner's System Profiler step (`20aff10`, `25a86a4`) | - | opened in Momentics 8.0.3; the same interval found (`system-profiler.md`, `system-profiler-C7.png`) |
| R78 Tier 1: the page redesigned, `make hero-test` (`b65c37d`, `d87f154`, `e174fe0`) | 0 | `r78-redgreen.txt`; stopped (`stop-r78-tier1.md`) |
| R81: the page rebuilt to `docs/design/hero-design.md` (`9991831` plan, `ead3696`, `be5d70b`, `e1c81d1`) | 0 | `r81-redgreen.txt`: 53 CHECK PASS, 27 of 27 mutants caught; stopped (`stop-r81.md`) |
| The lead's screenshot check of R81 (Chrome, 1920x1080, 12 frames, E, D) | - | accepted; six polish items, R82 |
| R82 (`6bb456b` plan, `6d4be9a`): the six items, tests first | 0 | `r82-redgreen.txt` (below) |
| The lead's design review of the R82 screenshots | - | thirteen more items, R83 |
| R83 (`f0d7458` plan, `8b51351`): the thirteen items, tests first; `hero-design.md` amendment 11 | 0 | `r83-redgreen.txt` (below) |
| `acceptance-checks.sh`, run again after R83, on `a616cf7` | 0 | 75 CHECK PASS, 0 CHECK FAIL (`acceptance-checks.txt`) |

### R82, the six polish items
Tests were written first this time and run on the unchanged page: `hero-test: FAIL (6 failures, 0 errors)`, one
failure per item, each for the item's own reason; then the generator was changed. `r82-redgreen.txt` repeats this
from fresh clones.

| Item | What the page does now | Reading of mine the lead may overrule |
|---|---|---|
| P1 | The other run's outline is a 2 px dashed line in the instrument-line colour, 28 px above the robot's base, at C6's recorded position; the legend sample is dashed the same way. | The far lane line was 10 px above the base. I moved it (and the floor band's far edge) up to 28 px in the single view so that the outline stands on it. The stacked view has no outline and keeps its floor. |
| P2 | One canvas-colour line a quarter of the body's height from its top; a 3 px primary-colour line on the body's front edge, its right side at the recorded front. | The accepted page drew no front-edge line on the robot. What looked like one at cycle 510 was probably the outline's right edge, 15 px ahead. I added a real one. |
| P3 | Three shelf units per scene as filled shapes (two uprights, three boards, three or four item blocks), fill "scenery" only, no stroke. | - |
| P4 | Both Results scenes on one projection, 1.50 m before the person to 0.30 m past, 240 px wide; caption "Close-up · last 1.5 m"; C6 has the gap bracket, C7 a mark at the person and the word "Contact". | Rows without one common person position (made-up data only) keep the whole-aisle scale and get no caption. |
| P5 | The callout's two lines sit at baselines y=156 and y=190: their middle is y=168, the box's middle. | By the estimated glyph box (0.8 em above, 0.22 em below the baseline). |
| P6 | The event list's last row is highlighted only while its cycle is inside the trace window (window start <= cycle < window end, the rule the flags use). | - |

### R83, the final polish (thirteen items)
Tests first again: on the page of `6d4be9a` the 12 new frame tests and the 3 host tests for the CSS items were red
(`hero-test: FAIL (10 failures, 2 errors)`; `test_hero_page.py`: `FAILED (failures=3)`), then the generator was
changed. `python3 -I docs/evidence/T-05/r83_redgreen.py 8b51351 6d4be9a` repeats it from fresh clones: exit 0 on its
first run, 100 CHECK PASS, 0 CHECK FAIL (`r83-redgreen.txt`): the 15 tests of the thirteen items fail on the old
page, and besides them only the 3 older tests whose expected numbers R83 itself changed; all 92 tests of the two
files pass on `8b51351`; 68 of 68 mutants are caught by their named tests (25 for R83, then R82's 16 and R81's 27
again, three of them carried over to lines R83 rewrote); the page generated twice and from a second clone equals
the committed one (348 117 bytes).

A row given as "y, h" with a line height is read as: baseline = y + (h - size)/2 + 0.8 x size, rounded.

| Item | Built as ruled | Where I chose, or differ |
|---|---|---|
| 1 heights | Single: robot 104 px, person 144 px (body and head), on y=520. Stacked: robot 88, person 112. The outline is the robot's size, 28 px higher. Lengths and x positions are untouched (tests compare them with the record). | Stacked: the person's top is 40 px under the scene's top, 13.6 px under the run label's text by the estimate. |
| 2 controls | Play 48/112; speeds 192/192, 396/88, 496/88; y=972 h=56; the scrubber's line 616..1252. | The slider's box is 604..1264 (12 px each side for the thumb). "0.25×" has about 5 px to spare in its 88 px button by the estimate. |
| 3 paired trace | Legend 732/28, axis 916/28 (its text ends 11 px above the border; no exception from the clearance test any more), run labels centred on their lanes, lanes 32 px. | **Rows moved within the 4 px R83 allows:** flags 764 and 839 (ruled 768, 840), lanes 801 and 876 (ruled 800, 872). As ruled, a 22 px label is 7 px above the 4 px tick of an unlabelled event and the lane; mutant qm5 (the rows as ruled) fails the clearance test. My plan (section 17) said the rows could stay as ruled with the text 1 px higher; that overlooked the tick. |
| 4 stacked headline | 40 px bold, baseline y=140; sentence 24 px, baseline y=183. A test allows 40 px for this text only. | - |
| 5 flags | 22 px, weight 600, colours as before; a test allows 22 px for flag labels only. Sleeping stroke 3 px #8EA5B7 and axis text 20 px were already so; tests now pin them. | Wider labels: 167 labels on the sampled frames against 174 before; a label that no longer fits keeps its tick, as before. The width estimate treats 600 and 650 as bold. |
| 6 speed graph | 3 px lines, normal log dashed 10/8 (line and key), each event symbol with a 2 px #111B24 outline, positions unchanged (tested against the record). | - |
| 7 speed plate | 1 px #8EA5B7 outline. | - |
| 8 marker label | In the annotation band, its text starting at the marker's x when that keeps 16 px from the speed plate (C7: cycles 302 to 416, by a listing of every second cycle); otherwise on the nearer side of the plate, 16 px from it. | The label's plate is now as wide as its text plus 16 px (it was 320). While the robot is near the marker the plate covers it, so the label sits left of the plate, about 190 px from the marker at cycle 510: that is as close as the plate allows. |
| 9 distance value | Number, 12 px, unit as one group centred under the bracket's midpoint; row 576/64 (baseline 625, was 626). | It reaches the scene's right edge and is moved left when the gap is small or the unit reads "m overlap" (254 of the 802 cycles with a person). The old left limit (x=476) is gone: with another person position than the recorded one the group could overlap the scene notes. |
| 10 checker box | rx 8, border 2 px only while reporting, text x=1304, baselines y=152 and y=192 in every state. | R82's centring test still holds (the two lines' middle is y=167; the box's is 168). |
| 11 left edges | Scene note and outline legend at x=72 (legend text 108); stacked run labels at x=48. | - |
| 12 Events heading | x=1292 (single), x=1388 (stacked), 24 px, weight 650. | - |
| 13 run selector | CSS on the three buttons: one 2 px #8EA5B7 outline, 8 px radius at the outer corners, 1 px dividers at x=1520 and x=1736. | The selected segment keeps the outline's colour (its fill still inverts). A page with one row keeps a full outline on its single button. Tested as CSS text only. |

Also changed, to keep 8 px between text and strokes: the legend's text is 1 px higher (both trace views), and a text
inside a 32 px lane ("Not yet replayed", the INCONCLUSIVE note) is 1 px lower.

Acceptance:
- A1 PASS: `docs/evidence/T-05/acceptance-checks.sh`, section A1 -> the lab run is COMPLETE under TCG; the evidence
  check prints `PASS run=lab-20261114T043339Z (0 problem(s))`; `A6 PASS run=lab-20261114T043339Z (acceptance)`;
  `TESTS total=12 pass=12 fail=0 inconclusive=0`; for C6 and C7 `state=ok ... match=yes ... logger_lines=0
  usable=yes`, and each committed `.kev` has the recorded size and SHA-256. Lost events: none seen (buffer numbers
  consecutive on every CPU, every kernel-call entry with its exit, every tick found).
- A2 PASS: `python3 -I host/ktrace.py check <run> --row <ROW> --text <ROW>.filtered.txt --verdict <ROW>.json --out
  <dir>` for both rows -> exit 0, the reports and alignment files equal the committed ones byte for byte;
  `crosscheck: AGREE`; `A2 PASS: every tick found, and the kernel's and simd's records of each log write simd
  received agree within one tick`; all 8 writes of each row with difference 0. On edited copies:
  `tests/host/test_ktrace.py`, 32 tests ok.
- A3 PASS: the page written twice and from a second clone equals the committed page (348 117 bytes after R83); the page's
  whole-run words are the checker's (C7 FAIL, C6 PASS); it opens on row C7 at cycle 510, the checker's K2 first
  break; no claim word. `test_hero_page.py` 36 tests ok; `make hero-test` 56 tests.
- A4 PASS: `A4 PASS block_covers_break: the checker's K2 first break is tick 510: the control thread's write of 53
  bytes waits from tick 506 to tick 514 in the kernel trace (simd: 506 to 514), which covers it`; C6: `A4 PASS
  no_block: ... the longest wait spans 0 tick(s) (at most 1 allowed)`.
- A5 PASS: the baseline gate, run from a copy outside the tree, on the owner's baseline `52c59b5`: exit 0,
  `baseline gate: PASS`; the checker's files equal the tag `checker-v1`; `make lab` 12/12 (trial 2 itself) and
  `make sim` 21/21 (`runs/sim-20261114T054220Z`), both with a6 PASS as acceptance runs.
- A6 PASS: `system-profiler.md` with the owner's result block: opened in System Profiler (Momentics
  8.0.3.202602121122), the file's SHA-256 is the committed `C7.kev`'s, the same interval as the page; screenshot
  committed.
- A7 PASS: this file.
The exact lines, the count of checks and the commit they ran on are in `acceptance-checks.txt` and in the
section "Acceptance run" at the end of this report.

Tests (after R83): `make host-test`: `host-test: PASS (842 tests, 0 skipped)`. `make hero-test` (needs nodejs, never
skips): `hero-test: PASS (56 tests, 0 skipped)`. Records from fresh clones: `r83-redgreen.txt` (exit 0, 100 CHECK
PASS, 68 of 68 mutants; above) for today's page; `r82-redgreen.txt` (exit 0, 61 CHECK PASS, 43 of 43 mutants) for
the page of `6d4be9a`; `r81-redgreen.txt`, `r78-redgreen.txt` for the rounds before.

Tool versions and exact command lines:
- QNX SDP 8.0 (the owner's reading of QNX Software Center: 8.0.5), `qcc` 12.2.0 `gcc_ntox86_64`; QEMU 8.2.2
  (Debian 1:8.2.2+ds-0ubuntu1.18), accelerator TCG; host Ubuntu 24.04.5 LTS under WSL2; all from the run's `env.txt`.
- QNX `tracelogger` in the guest (SHA-256 `ed4d46d1...1083e4`, equal to the SDP's file) and QNX `traceprinter`
  1.02 on the host (`timeline/<run>/decode.txt`). Momentics IDE 8.0.3 (the owner).
- Python 3.12.3; nodejs v18.19.1 (the only one tried).
- Runs: `timeout --kill-after=30 1500 make lab` (trials 1 and 2, outside the sandbox, one approved command each;
  `pre-run.txt`, `pre-run-2.txt`); `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim` (U3;
  `pre-run-3.txt`). The page: `python3 -I host/hero_page.py --run <run> --rows C7,C6 --verdicts <dir> --timeline
  <dir> --checker-label checker-v1 --out docs/evidence/T-05/hero/hero.html`.

Hashes (SHA-256; the full list with sizes is at the head of `acceptance-checks.txt`):
- `runs/lab-20261114T043339Z/serial.log` `0796bd9d...4fec0267`; `ktrace/C7.kev` `5717531e...7fa91afcb`;
  `ktrace/C6.kev` `ea7be4ae...95069b21`; the binaries of the run are in its `deploy-manifest.txt`.
- `verdicts/<run>/C7.json` `a877d1b4...19751fa2`, `C6.json` `317fcc63...b8c0fe65`.
- `timeline/<run>/C7.filtered.txt` `03656f11...072904f7`, `C6.filtered.txt` `9b0c8632...36776b13`.
- `hero/hero.html` `9d0ea039119ddd4ddea2dba8b505593d1ac92ef30f4f4b931d39c5767bcdb551` (348 117 bytes), written by
  `host/hero_page.py` `ba96400f...4ace1143`.

Commit: the page and its tests are `8b51351` (R83); the R83 record, the changed acceptance script and this
report's R83 parts are the commit after it, and the acceptance output the one after that. Not pushed.

Model / effort used, and any escalation: Fable 5.2 / high throughout. No step was declined and nothing was
escalated in the sessions whose records I have.

Assumptions every verdict depends on (from the checker's JSON for the row; "in emulation, under these assumptions"):
- QEMU 8.2.2, accelerator TCG, host Ubuntu 24.04.5 LTS under WSL2; tick length 10 ms.
- Reaction allowance 1 tick; margin 0.02 m; lease 10 ticks; task speed 2.00 m/s; sensor latency 2 ticks; braking
  limit 2.00 m/s^2; log latency 8 ticks (C7) or none (C6); thresholds file `d677b9dd...`, checker files equal to
  tag `checker-v1`.
- The run gate passed; no STALL line; the largest tick lateness in C7's section was 942 717 ns.
- For the kernel timeline: one recorded run; ticks are simd's; kernel timestamps are the trace's cycle counts; the
  decode is QNX `traceprinter`'s.

UNVERIFIED (not run or not checked):
- **The thirteen R83 changes have not been seen in a browser.** This machine has none. The lead's screenshots
  cover the page of `e1c81d1` (accepted) and of `6d4be9a` (the design review that led to R83); nobody has looked at
  the page of `8b51351`.
- Text widths are estimated. New or changed by R83 and so not covered by any screenshot: flag labels at 22 px,
  weight 600; the stacked headline at 40 px; the speed labels in their narrower buttons; the taller figures.
- The run selector's look (item 13) and the focus outline on it: tested as CSS text only.
- The page under any nodejs but v18.19.1; any browser but the lead's Chrome; the system-font fallbacks.
- Playback on a real screen is tested with made-up frame times only.
- `acceptance-checks.sh` does not run QEMU or `traceprinter` again: the two runs and the decode are the recorded
  ones. Whether a new capture gives the same picture is not shown; this is one run.
- Whether tracelogger's handling of SIGTERM always writes out what the stop flushed (`stop-r72.md`); in trial 2 the
  host's completeness checks found nothing missing.

Deviations from the card and open questions:
- **R75.** U3 (`make sim`) was run as `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim`, one more
  word than the approved command, because the new shell had no QNX environment (`pre-run-3.txt`). Environment
  set-up only; accepted by the lead.
- **R74, stated plainly.** The cross-check's rule was refined after trial 2's data had been seen. The plan's rule
  required the kernel trace and simd to show the same number of log writes; trial 2 showed 9 against 8 in both
  rows, so the first result was DISAGREE and I stopped (`8d32963`, reports kept in `before-r74/`). The ninth is a
  49-byte send in tick 700, after the run's last tick, which the kernel ended with errno 9 and simd never
  received. The refined rule compares simd's LOG lines with the writes simd received, and tolerates an
  unreceived send only if the kernel shows it failed, simd has no receive event for it, and it was sent at or
  after the last tick; each tolerated send is listed (one per row). It touches only that post-run send: the
  eight writes inside the run, the block from tick 506 to 514 among them, agreed with difference 0 before and
  after. A rule changed after seeing the data is weaker evidence than one fixed before; a second capture judged
  by the refined rule would remove that doubt and has not been made.
- **R76.** The card says one session; it took three (above). Scope unchanged.
- **Capture change.** R66 forbids simulator changes; simd, the runner, the controllers, the contract, the fixtures
  and the checker are unchanged (the gate guards 16 files; checker files equal `checker-v1`). The capture changed
  `target/tests/lab_test.c`, `target/include/lab_ktrace.h`, the Makefile, `host/qemu-run.sh` and the image's
  autorun script, as reviewed (R71, R73).
- **The page is not the card's scope 3 to the letter**, by rulings R78 and R81: no simd lane (the spec draws the
  controller's lane only); the "red stopping line" is a "Brake by here · 2.00 m/s" marker from the checker's K2
  numbers, shown only while the recorded speed is that speed (Q78-2); the checker's sentences are in the
  evidence panel (E), the main view uses fixed plain phrases; "cycle" for "tick" in what a viewer reads.
- **`stop-r81.md` lists 13 deviations** from the spec's pixel rows and from the plan; the lead's check accepted
  the result. R82's three readings and R83's choices are in the two tables above; R83 gave no word on R82's
  readings, and its items build on them (the outline's 28 px, the front edge). `docs/design/hero-design.md` now
  has amendment 11 with the page's numbers, as R83 asked; the body of the spec below it is unchanged.
- **R83, the paired trace rows** differ from the ruled ones by 1 to 4 px (table above), which R83 allows.
- **Plan before code, R82.** I recorded R82 and a short plan (`6bb456b`) and went on without waiting, because R82
  names its items and its sequence. Say if that was wrong.
- **Order of work.** In R78 and R81 the generator was written before the tests and the red was run afterwards on
  the old page. In R82 the tests came first.
- **Trial 1's run folder is kept** as the record of the failed capture; the acceptance script lists it and checks
  only that a6 does not refuse it.
- **Open bug B-T05-01 (for T-04b).** The checker appends "No rule broken in this run: ..." to every PASS rule
  sentence, also on a row where another rule FAILed (C7's K4 line; `checker/report.py` lines 11 and 74). Not
  changed here; the page shows the sentence word for word in the evidence panel only. To be fixed in a new
  checker version before the AI scene is judged, with the owner re-approving the baseline.
- Open question: does the lead want a look at the page after R83 before the push?

Mistakes this round (what went wrong, how it was caught, what was redone):
- Capture: my size estimate (2-3 MB per row; measured 5.4 MB) and the assumption that tracelogger ends by itself
  after the stop. Trial 1 was there to find out; R72 fixed it.
- The cross-check's count rule (R74, above), caught by the rule itself printing DISAGREE.
- The first parser refused the real `traceprinter` text (field lines with long names start in column 0); fixed
  before any result.
- At `dd13114` I chained the commit to the A5 listing instead of reading it first. Since then A5 is run alone and
  read; at the page's first commit that reading caught a test file holding two forbidden path prefixes.
- I appended to the committed `pre-run.txt` once and undid it at once; later records are separate files.
- A test that recomputed the whole check once per event ran for over ten minutes; stopped by its task id, fixed.
- More than once a read or an edit of mine meant for C7's section also hit `simd.C7-replay` (in tests, and
  while planning R78); the lab's own parser is used since.
- `r72_redgreen.py` read its arguments one position off on its first run. `r78_redgreen.py` ended its first run
  with 3 CHECK FAIL that were the script's (a failure inside a subTest has no result line; a test listed as a red
  that the old page also passes). `r81_redgreen.py` needed three runs (my harness stopped on the old page; the
  script judged a test it should only print). Each failed record is committed beside the final one.
- R78: the page's script could start two animation-frame chains when the speed was changed during playback; found
  by reading, fixed with a per-run id, tested. R81: events of one cycle were sorted by their id as text ("e10"
  before "e9"); found by the event-list test.
- R81: the harness lost the end of a large output by exiting right after writing to a pipe.
- Wrong expectations of mine in new tests, each corrected to what the program rightly does, for a stated reason:
  about a dozen over the card (listed in `stop-owner.md`, `stop-r78-tier1.md`, `stop-r81.md`).
- R81: six text-to-line clearance problems in my first layout, found by the new 8 px test, fixed by moving rows.
- R82 and the close: the first draft of `acceptance-checks.sh` had three faults, found by running it before
  committing it: it took `--out` of `ktrace.py check` for a file (it is a folder); it ran the baseline gate from
  inside the tree (the gate refuses, as T-04a built it); and its match for a test's "ok" line also counted the
  next test's. A first try of one changed host test named the module wrongly and ran nothing.
- R83: my plan said the paired rows could stay as ruled; the clearance test showed they cannot (the tick of an
  unlabelled event), and the rows were moved within the allowed 4 px. Four expectations in my new tests were
  wrong and were corrected for stated reasons: three lower bounds I had guessed (85 plates, 167 labels, 548
  centred values, each now from a listing), and a key shared by the graph's axis lines and the trace's axis
  text. I once started the full suite with `&` inside a foreground command; it died with its shell, and I ran
  it again properly before the plan's commit. None known beyond these in what has been tested.

Lessons for CLAUDE.md (owner applies):
- A rule that compares two records should say in the plan what happens after the run's last tick; both sides keep
  working there for a moment.
- A tool that must end before its output is read is ended explicitly and judged by its exit status, never
  assumed to end by itself.
- When a page cannot be seen on the build machine, turn the drawing into data (a display list) and test the data;
  say UNVERIFIED for the look until someone has seen it.
- A red/green script must run its harness on the old code before it is trusted: an old page can fail for the
  harness's reasons.
- Try an acceptance script once before committing it; its own faults look like findings.

The owner's first step: in a plain shell at the repo root, `docs/evidence/T-05/acceptance-checks.sh >
/tmp/t05-acceptance.txt; echo $?` (several minutes; it runs `make host-test` and `make hero-test`), then open
`docs/evidence/T-05/hero/hero.html#row=C7&cycle=510`, `#row=both&cycle=515` and
`#row=both&cycle=700&view=results` to look at the R83 changes.

### What this card does not answer
Whether an AI agent produces this hazard (T-04b). Anything about a real robot. Timing outside emulation: every tick
and timestamp is from QEMU under TCG, under the assumptions above.

### Acceptance run
First run: `acceptance-checks.sh` on the clean tree of `3ece5fc`, before R83: exit 0, 73 CHECK PASS, 0 CHECK FAIL
(its output is the `acceptance-checks.txt` of commit `add5eb3`). R83 changed the generator, so the script now names
the R83 record and the new test counts (`a616cf7`), and was run again.

Second run, the one `acceptance-checks.txt` now holds: `docs/evidence/T-05/acceptance-checks.sh`, once, on the clean
tree of `a616cf7` ("tracked files changed since: 0"), in the sandbox: exit 0, 75 CHECK PASS, 0 CHECK FAIL
(`grep -c '^CHECK PASS'`, `grep -c '^CHECK FAIL'`), last line `T-05 acceptance checks: ALL PASS`. In it:
`host-test: PASS (842 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`, the baseline gate
`PASS (every row equal, every guarded file unchanged before and after the checker ran)` on that commit, the three
generated pages identical to the committed one, and the R83 record's counts (100 CHECK PASS, 68 mutants). The
commit that adds this output changes only `acceptance-checks.txt` and this section and one table row. Not run in
a plain shell by me: that is the owner's first step.

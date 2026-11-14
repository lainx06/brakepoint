# T-05 plan (builder, Fable 5.2 / high)

Status: posted for the lead's review. No code is written until the lead's OK. Base `22b655b` (HEAD = origin/master,
tag `checker-v1` present). Baseline: `make host-test` -> `host-test: PASS (701 tests, 0 skipped)`. This is testing of
our own software in an emulator. No Fable step was declined so far.

**Read this first (question Q1).** `docs/tasks/T-05.md` is not in the repository, and `locks/card` still says
`T-04a`. I found a card at `~/T-05.md` (96 lines, sha256
`6db5395093cbe82fc8b0441efea0b41f7473948101a6131906caa5a7b3e9829e`) and planned against that copy. The repo wins
(R14): if the committed card differs, I re-read it and amend this plan before anything else.

## Rulings received
The card copy carries R65-R68. Rulings on this plan are recorded here verbatim as the owner relays them.

R70 (lead), on plan.md (`0493080`):
Lead ruling R70 on plan.md (0493080): approved. Record R70 verbatim in plan.md. The owner has now committed
docs/tasks/T-05.md (sha256 6db53950...3e9829e, the copy you planned against), docs/CONTEXT.md and locks/card = T-05.
Q2: approved (lab_test.c changes; the traced run is a normal make lab run). Q3: locks/ktrace. Q4: .kev allowed only at
docs/evidence/T-*/runs/*/ktrace/*.kev, tests both ways; always commit the filtered decoded text with the full text's
hash (the full text is regenerable by make ktrace-decode). Q5: approved with the capture-trial stop rules; if
tracelogger does not exit by itself, stop and report; you may propose the SIGINT variant, the lead rules before it is
built. Q6: approved. Q7: the one-offset check stays a reported measurement. Q8: keep "at most 1 tick" as the PASS
criterion; print every difference. Q9: the fixed line, labelled, with the close-up. Q10: approved; the full
assumption list in a section closed by default. Q11: make lab and make sim only. Q12: approved, plus the IDE version
and the .kev hash recorded. Q13: confirmed. Q14: approved. Q15: no lab mutant.
Yes: do commit 2 (the capture change, its tests, the trace-format section, review.md and the full R1/R26 diff,
compile check), then stop for the lead.

R71 (lead), on the review package (`fe7950d`):
Lead ruling R71: the review package at fe7950d is approved (diff sha256 a36477e2...3658f08 checked; points 1-12
accepted). Record R71 in plan.md.
Yes: run U1 (the capture trial) with review.md's exact command and stop rules. If U1 is clean, run U2 (decode), commit
the run, ktrace.txt, the .kev files and the timeline inputs, then continue with commits 4 and 5 (ktrace.py, the
alignment and cross-check, the checker's C6/C7 reports, the hero page). Stop if a cross-check is DISAGREE or a trace
is INCONCLUSIVE (plan section 10). Run U3 at the regression step. Stop for the owner's System Profiler step. No push.

R72 (lead), on stop-u1.md (`38786f6`):
Lead ruling R72 on stop-u1.md (38786f6): option A with SIGTERM. After TraceEvent(_NTO_TRACE_STOP), lab_test sends
tracelogger one SIGTERM and waits up to 5 s; state=ok only if it exits with status 0. Whether the file is complete is
decided only by the host's completeness checks (all of simd's ticks to the last, consecutive CONTROL buffer numbers,
entry/exit pairs, traceprinter decoding without error); a cut-off trace is INCONCLUSIVE, never partial. Options B and
C rejected. Keep the od dump; measure its time on the next run; if the run comes within 300 s of its 1200 s timeout,
stop and propose a denser format. lab-20261114T041215Z is listed in the report as capture trial 1 (no kernel trace;
the checker's C6 PASS / C7 FAIL with tracing on stands).
Record R72 in plan.md. Yes: make that change in lab_test.c and lab_ktrace.h with its tests (red first: the state rule
on a capture that needed SIGTERM), compile check, make host-test, commit; show the lead the diff of lab_test.c and
lab_ktrace.h with its sha256 in a short stop note, then stop. U1 is not re-run before the lead's OK on that diff.

R73 (lead), on the R72 diff (`dd13114`):
Lead ruling R73: the R72 diff at dd13114 is approved (sha256 0bc9b51b...6e2a checked; the 500 ms flush pause and the
clock-measured wait accepted). Record R73 in plan.md.
Yes: run trial 2 (timeout --kill-after=30 1500 make lab > build/console/t05-lab-2.txt 2>&1) with the same stop rules
plus R72's 900 s rule. If it is clean, continue as R71 said: U2 decode, commit the run and traces, then commits 4 and 5
(ktrace.py, alignment, cross-check, the checker's C6/C7 reports, the hero page), stopping on DISAGREE or an
INCONCLUSIVE trace; U3 at the regression step; stop for the owner's System Profiler step. No push.

R74 (lead), on stop-crosscheck.md (`8d32963`), relayed with the owner's instruction to commit the stop state first:
Lead ruling R74 on stop-crosscheck.md: proposal A accepted. The cross-check compares simd's LOG lines with the
writes simd received. A controller send with no receive event is tolerated only if (1) the kernel shows it failed with
an error, (2) there is no receive event for it, and (3) it was sent at or after tick ticks_total (recording frozen);
any other unreceived send stays DISAGREE. Every tolerated send is counted and listed in the crosscheck output and the
report. Trial 2 may be the demo run; the report states plainly that this rule was refined after trial 2's data, why,
and that it touches only the post-run write. Record R74 in plan.md. Yes: change crosscheck() with tests (red: a
tolerated-looking send inside the run, or without an error, or with a receive event, each still DISAGREE), regenerate
the crosscheck and align outputs, commit, then continue to commit 5 (the hero page) and the rest as R71/R73 said:
U3 (make sim) at the regression step, then stop for the owner's System Profiler step. No push.

R78 (lead), on the hero page (`541ddb4`), relayed by the owner on 2026-11-14:
Lead ruling R78 (replaces R77 H2-H5; H1 becomes item 7 below). Full visual redesign of the hero page, owner-approved.
Record R78 in plan.md. Plan first and wait for my OK.

Hard rules: every moving or changing thing is driven by recorded data at the displayed tick. No interpolation
between ticks, no invented motion or events, no impact effects, no causal arrows. UI transitions (panel fades, badge
reveals) <= 300 ms and never move the clock. One offline file, deterministic, no external fonts or libraries,
1920x1080. Forbidden words as in CONTEXT. Playback speed labels say "1x (recorded speed)", never "real-time".

Tier 1 (must):
1. Layout: title "Crash-Test Lab" + one-line premise; one large replay region; one short finding line; a large
   QNX trace region; one bottom bar (play, speeds 1x / 0.25x / 0.05x, scrubber with the fault ticks marked in it,
   recorded tick and seconds). "Both" mode stacks C7 above C6 at full width, same metre scale, same tick window.
2. Findings in time order: no verdict before its tick. C7: K2 finding appears at tick 510, contact at 594; the
   whole-run strip appears at the end or is labelled "Whole-run result". Final frame: two equal strips
   "FAIL · reached the person at 0.40 m/s" / "PASS · stopped 0.12 m before the person" (numbers from data) and
   the line "Results apply to these recorded runs and checked rules."
3. Plain labels: lanes "SLOW LOG · C7" / "NORMAL LOG · C6"; "logblock, a controller broken on purpose";
   trace title "QNX kernel trace: what the controller was doing"; controller lane states "Running",
   "Waiting for log reply", "Sleeping between cycles", "No trace coverage", each visually distinct (sleep must
   not look like a fault). simd lane secondary. All distances in metres.
4. Event markers on the shared clock: log request 506, checker K2 break 510, log reply 514, braking starts 515;
   the wait bracket "8 ticks · 80 ms of simulated time". The red wait bar grows with the playhead.
5. Demo sequence key (D): C7 at 1x to tick 500, then 0.05x through 500-520 with a 2 s hold at 510, then 1x to
   the end. Holds never advance the displayed tick.
6. Evidence panel (E key, hidden by default): the checker's chain, K1-K4, provenance, assumptions, hashes.
7. Gap-to-person bracket, from recorded robot front and person position. A "brake by here" marker only if it uses
   the checker's own K2 function; test: shown as passed exactly when the K2 margin is negative, first at 510 in
   C7, never in C6. Otherwise no marker: say which.
8. Comparison check before any comparison wording: diff f1.scn and f5.scn and the two rows' inputs, and explain
   from code and evidence why C7 does not brake at tick 500 like C6. Write it in plan.md; the page's comparison
   sentence states only what this confirms.
Tier 2 (motion polish, after Tier 1 is committed):
9. Warehouse scene with depth (static racks, floor markings, orthographic measurement plane), an original robot
   glyph with a marked front edge, brake light lit when recorded speed drops, a crisp contact marker at the recorded
   contact tick, the person appearing at its recorded tick. Lidar beam only if lidar is recorded every tick.
Palette: background #090E13, surface #141E28, lines #334453, text #F3F6F8 / #ACBAC7, robot and running #62C8FF,
person #FFD078, FAIL #FF665E, PASS #79DFA8. Text >= 20 px, key numbers >= 56 px, tabular figures.
Acceptance: tests red then green for items 2, 4, 5, 7 and for every-tick equality of drawn values with the data
(scrubbing backward gives the same frame); determinism twice and from a second clone; make host-test; A5 alone and
read it; commit Tier 1, stop for the lead's screenshot check; then Tier 2, commit, stop again. No push.

R75, R76, R77 and the answers to Q78-1 .. Q78-6 (lead), on the plan (`fb9f9f7`), relayed by the owner on 2026-11-14:
OK, plan fb9f9f7 approved with these rulings. Record each in plan.md.
R75: U3 ran with the SDP env script sourced first; environment setup only; accepted; report.md lists it as a
deviation citing pre-run-3.txt.
R76: T-05 continues in a fresh session; the previous one was too large to resume; scope unchanged.
R77: issued by the lead but never delivered; replaced entirely by R78 (its H1 is R78 item 7).
Q78-1: R78 stands alone with R75 and R76. Q78-2: marker with the speed condition; its label states the speed
("brake by here at 2.0 m/s"). Q78-3: no exception to the 7:1 guard; use the red closest to #FF665E that reaches 7:1
on #141E28 and report its hex. Q78-4: a separate make hero-test runs the page's script under nodejs and fails if node
is missing; make host-test stays Python-only; acceptance-checks.sh runs both. Q78-5: "Brief waits" class, quiet,
legend "Brief waits (ready, sending, short device replies)", never drawn as Running. Q78-6: yes, plus the footer line
"Recorded in emulation (QEMU, TCG) · checker-v1 · press E for evidence". Your three readings are accepted; scrubber
labels in plain words ("slow log on" at tick 0 in C7, "person steps in" at 300); C6's braking tick is labelled as from
the recorded speed. The comparison wording is limited to what 14.1 confirmed ("same controller, only the log device's
delay differs"; "9 ticks after the log write"; never "15 ticks later").
docs/evidence/T-05/system-profiler.md has an uncommitted owner edit (the System Profiler result). Leave it alone and
never stage it; I will commit it myself.
Go: Tier 1, then stop for the lead's screenshot check. No push.

R79 (lead, owner-approved), as R81 relays it: docs/CONTEXT.md version 3 is adopted (owner commit `b858698`). Its own
text is the ruling; section 4, "Wording in user-facing text (R79, item 7)", binds this card.

R81 (lead, owner-approved), relayed by the owner on 2026-11-14, on the Tier 1 stop (`e174fe0`):
Lead ruling R81 (owner-approved). Read first: docs/CONTEXT.md (now version 3, R79; section 4 "Wording" in
particular) and docs/design/hero-design.md (the lead amendments at the top first, then the whole file).

The hero page's look is replaced by docs/design/hero-design.md. It supersedes R78's layout, palette and Tier 2
(item 9), and the lead's Tier 1 screenshot fixes, except these two, which still apply:
- "cycle", not "tick", in all viewer-facing text (CONTEXT v3, section 4); the evidence panel defines once
  "one cycle = one 10 ms simd tick".
- T1-5: in the evidence panel, C7's K4 line ends "No rule broken in this run: ...", which is false for a row with
  FAILs. Report where that sentence comes from. If the page adds it, show it only on rows whose whole-run result is
  PASS. If it is the checker's own text, show it verbatim and tell me (no checker change).

Unchanged from R78: the time rule, verdicts only from the checker, R74, item 7's marker logic, item 8's comparison
wording, make hero-test, determinism, one offline file.

Also in R81, owner-approved additions:
(1) In the single-run slow-log view, a faint outline of the normal-log robot at the same cycle, labelled
    "Normal-log run, same cycle" (same projection, from C6's recorded positions; outline only, non-text colour).
(2) One 20 px line under the kernel lane: "Waiting for a reply is what QNX calls REPLY-blocked: the controller sent
    a message and can't continue until the log device answers."
(3) In the Results view, a speed-over-time chart of both runs from the recorded speeds, with log request, rule
    broken and braking-start marks.
(4) In Demo mode only, a 2 s title card "Same controller. One difference: the log device is slow.", labelled as a
    title card, which never advances the displayed cycle.

Owner's housekeeping since your stop (for your records, no action): 20aff10 and 25a86a4 commit the owner's System
Profiler screenshot and result block; b858698 commits CONTEXT v3 and the design spec; the sandbox's empty placeholder
files at the repo root are now hidden locally through .git/info/exclude.

Record R79 (CONTEXT v3 adopted) and R81 in plan.md. Plan first and wait for my OK: map each section of the spec and
each addition to the generator and to tests (pixel regions, the 7:1 pairs from the token table, the 20 px minimum,
no text box crossed by a line within 8 px where computable, 0 ms data transitions, the lidar beam ending exactly at
front + reported range, the Results view rules, the stacked layout). Then build, tests red then green, make
host-test and make hero-test, A5 alone and read it, commit, and stop for the lead's screenshot check. No push.

R80 and the answers to T1-5 and Q81-1 .. Q81-8 (lead), on the plan (`9991831`), relayed by the owner on 2026-11-14:
OK, plan 9991831 approved with these rulings; record each in plan.md.
R80: issued by the lead but never delivered; replaced by R81.
T1-5: show the checker's sentence verbatim in the evidence panel only, as you planned. Record open bug B-T05-01 for
T-04b: the checker appends "No rule broken in this run" to every PASS rule sentence even when another rule FAILed;
fix it in a new checker version before the AI scene is judged, with the owner re-approving the baseline. No checker
change in T-05.
Q81-1 accepted (three 592 px Results columns; the 56 px values must still fit their fields). Q81-2 accepted.
Q81-3 accepted with the state line "Lidar: nothing in range (reads its 10.00 m maximum)". Q81-4, Q81-5, Q81-6, Q81-8
accepted. Q81-7 accepted (canvas-colour face lines, no new colour). Both new phrases approved ("The run begins.",
"Log requested and answered").
Estimated text widths accepted; the lead's screenshot check is the measurement.
One addition: the scene and trace may be one SVG display list, but all controls stay real HTML elements (<button>,
visible 4 px cyan focus outline, text labels), as the spec requires.
Go: build, tests red then green, make host-test and make hero-test, A5 alone and read it, commit, then stop for the
lead's screenshot check. No push.

**Open bug B-T05-01 (for T-04b; recorded by the lead's ruling above).** The checker appends "No rule broken in this
run: this scenario, these faults, these assumptions." to every PASS rule sentence, also on a row where another rule
FAILed (`checker/report.py` lines 11 and 74; seen on C7's K4 line). To be fixed in a new checker version before the
AI scene is judged, with the owner re-approving the baseline. Not changed in T-05; the page shows the sentence
verbatim in the evidence panel only.

R82 (lead), after the lead's screenshot check of R81, relayed by the owner on 2026-11-14:
Lead's R81 screenshot check (Chrome, 1920x1080, 100% zoom; 12 frames, E panel, D demo): accepted. Every frame fits,
nothing clips, no console errors, no network, all text readable. Polish as R82, then close the card:
P1: the normal-log outline nearly coincides with the robot (cycle 510) and reads as part of it. Draw it as a 2 px
dashed outline (instrument-line colour) raised onto the far lane line, about 28 px above the robot's base, same x
from C6's recorded position; legend sample dashed to match.
P2: the robot's two face lines read as a crosshair. Replace them with one horizontal canvas-colour line about a
quarter down from the top, keep the white front-edge (contact boundary) line.
P3: shelves are empty outline boxes. Draw filled shelf units with a few item blocks, scenery colour only, inside the
physical scene band.
P4: Results endpoint scenes are unreadable at full-aisle scale. Both cards share one close-up projection: from 1.5 m
before the person to 0.3 m past them, with a 20 px caption "Close-up · last 1.5 m" under each scene; keep the gap
bracket or "Contact" mark from the record.
P5: centre the checker callout's text vertically in its 128 px box.
P6: the event list highlights a stale event (cycle 100 highlights cycle 12). Highlight an event only while its cycle
is inside the current kernel trace window; otherwise all rows use secondary text.
Tests for each (red then green), make host-test, make hero-test, determinism, A5 alone and read it, commit.
Then continue the card's close: acceptance-checks.sh with its output committed, and report.md (status table,
deviations R75 and the rest, the R74 refinement stated plainly, B-T05-01 open, mistakes list from stop-owner.md
and this session). Stop before any push for the owner's close.

Builder's note on R82 (mine): R82 names its six items and gives the sequence through to the commit and the close,
so I take it as the go for them; the plan is section 16, committed before any code, and its three readings are
listed there for the lead to overrule.

R83 (lead), from a design review of the R82 screenshots, relayed by the owner on 2026-11-14:
Lead ruling R83: final polish of the hero page from a design review of the R82 screenshots, owner-approved. Record
R83 in plan.md, and update docs/design/hero-design.md's lead amendments so the spec matches the page (new type sizes
22 and 40 px; speed-plate outline; checker box; the new rows and sizes below). Plan briefly, then go without waiting
(the items and sequence are named here).
1. Robot and person heights: single view robot 104 px, person 144 px, bottoms at y=520; stacked view robot 88 px,
   person 112 px (must stay inside the scene body, clear of the title band). Widths, x positions and contact
   boundaries unchanged (data). The raised ghost outline keeps its 28 px offset at the new height.
2. Controls: Play x=48 w=112; speed buttons x=192 w=192, x=396 w=88, x=496 w=88 (32 px after Play, 12 px between);
   y=972 h=56; scrubber starts at x=616, right end unchanged at 1252.
3. Paired trace (Both and Results): legend y=732 h=28; upper flags 768/28; upper lane 800/32; lower flags 840/28;
   lower lane 872/32; axis 916/28, leaving 8 px above the panel border; run labels centred on their lanes. Adjust by
   up to 4 px if the 8 px clearance test needs it.
4. Stacked-view headline 40 px / 48 px, weight 700, at y=104; its sentence 24/32 at y=160.
5. Trace flag labels 22 px / 28 px, weight 600, colours unchanged; sleeping stroke 3 px #8EA5B7; axis text 20/28.
6. Results speed graph: 3 px lines; normal log dashed 10/8; event symbols get a 2 px outline in #111B24; sample
   positions unchanged.
7. Speed plate outline: 1 px #8EA5B7 (fill, radius and the 56 px value unchanged).
8. "Brake by here" label: as close to its marker as the speed plate allows (16 px from the plate), still in the
   annotation band; do not move it into the physical scene band.
9. Distance value: the number-and-unit group centred under the bracket midpoint, y=576 h=64, clamped inside
   x=72..1232 only when needed.
10. Checker box: 8 px corner radius, 2 px border kept, 24 px horizontal padding (text at x=1304); cycle label at
    y=132 h=28, message at y=168 h=32; the same text positions in the unbordered states.
11. Left edges: single-view scene notes and ghost legend start at x=72 (ghost text x=108); stacked run labels at x=48.
12. Events heading aligned with the first text column (single x=1292, stacked x=1388), 24/32 weight 650.
13. Header run selector as one group: 2 px #8EA5B7 outer border, 8 px outer radius, 1 px dividers at x=1520 and
    x=1736, square inner corners.
Tests first (red on the current page, then green), make host-test, make hero-test, determinism, A5 alone and read it,
re-run docs/evidence/T-05/acceptance-checks.sh and commit its output, add an R83 section to report.md, commit, stop
before any push.

Builder's note on R79 and R81 (mine): no ruling numbered R80 and no list of "Tier 1 screenshot fixes" has reached
this session; of that list I know only the two items R81 keeps. The plan for R81 is section 15.

Builder's note on R78 (mine): R75, R76 and R77 have not reached this session and are in no committed file
(`git grep -n -E 'R7[5-7]'` at `541ddb4` prints nothing). The plan for R78 is section 14; it is built from R78's
own text and from R65-R74. Question Q78-1 asks what of R75-R77 still binds.

Builder's notes on R70 (mine, not the lead's words):
- The committed card (`7143b3a`) is byte-identical to the copy this plan was written against
  (`sha256sum docs/tasks/T-05.md` -> `6db5395093cbe82fc8b0441efea0b41f7473948101a6131906caa5a7b3e9829e`), so no
  amendment is needed. `locks/card` now says `T-05`.
- Q4 changes section 3: the decoded text is never committed whole. The filtered text (the two processes' lines,
  the header and the CONTROL lines) is committed with the full text's hash.
- No ruling numbered R69 has reached me; none is recorded in a committed file (`grep -rn "R69" docs CLAUDE.md` is
  empty at `7143b3a`).

## 0. Facts found while planning
| # | Fact | Command or source | Consequence |
|---|---|---|---|
| P1 | The card and its lock are not committed. `~/CONTEXT.md` also differs from `docs/CONTEXT.md` (a T-05 schedule row, two section 7 items). | `git ls-files docs/tasks` (T-01 .. T-04a only); `cat locks/card` -> `T-04a`; `diff ~/CONTEXT.md docs/CONTEXT.md` | Q1. `make lab` would write runs to `docs/evidence/T-04a/runs` until the lock says T-05. |
| P2 | The frozen checker only judges a run that the lab's evidence check accepts as an acceptance run, and that check only knows runs named `target-test`, `sim` or `lab`. | `checker/evidence_in.py` `run_gate()`; `host/a6_check.py` `RUN_RE`, `LAB_ROWS`, `lab_problems()` | A run with any other name gets INCONCLUSIVE on every rule. The traced run must be an ordinary lab run (section 2.1). |
| P3 | That check also fixes the run's shape: commands.txt must say exactly `make: make lab`; simd sections exactly C1-C8, L1-L3, C7-replay; TEST ids exactly C1-C8, L1-L3, D1. Sections with other names, and lines that are not result lines, are ignored. | `host/evidence.py` `expected_for()`, `run_problems()`, `RESULT_RE`; `host/a6_check.py` lines 646-719, 755-771 | Tracing cannot be a make option or a new row. It can add its own section names and its own line words (not `TRACE`, `LOG` ..., which are plant-trace words). |
| P4 | The owner's baseline guards 16 files, among them `host/a6_check.py`, `host/evidence.py`, `host/src_stamp.py`, `host/baseline_gate.py`, `tests/host/sim_replay.c`, the checker's files and five fixtures. | `python3 -I -c` over `tests/baseline/verdicts.json` (`guarded` keys) | Touching any of them turns the gate to exit 1 until the owner regenerates the baseline (A5). This plan touches none. |
| P5 | The SDP has a Linux `traceprinter` (sha256 `dfbda585...d34a0c`), and it needs the QNX license: in the sandbox it prints `license check failed` (exit 129). | `timeout 20 ~/qnx800/host/linux/x86_64/usr/bin/traceprinter -f /nonexistent.kev </dev/null` | Decoding is an unsandboxed step (section 3). Everything after it must work from committed text, so the page and its tests need no license. |
| P6 | Target `tracelogger` is build `QNXOS_805_B132` (sha256 `ed4d46d1...1083e4`); its usage text lists `-w` (wide events), `-c`, `-n`, `-s`, `-d1`, `-E`, `-F <class>`, `-k` (kernel buffers per CPU, default 8 of about 16k), `-b`, `-A key=value`, `-f`. | the binary's `QNX_usage` and `QNX_info` ELF sections, read with Python (the SDP's `usemsg` also fails the license check) | Options for section 2.3. |
| P7 | `host/a5-check.sh` item 3 fails when any `.kev` file is tracked ("no image or trace file is tracked"). | `host/a5-check.sh` line 51 | The card wants the C7 `.kev` committed. Needs a ruling and a narrow change with tests (Q4). |
| P8 | The lab image runs the instrumented kernel. | T-03a lab run `serial.log` line 30: `procnto-smp-instr` | No kernel change is needed for tracing. |
| P9 | simd's tick: tick 0 arms a one-shot `CLOCK_MONOTONIC` timer with an absolute deadline; each timer pulse is one tick; each tick except the last re-arms the timer with the next absolute deadline, then delivers faults and replies to due log writes. One dispatch thread, FIFO 40. | `target/sim/simd.c` lines 456-483, 700-731; `docs/scenario-format.md`, "The tick timer" | The kernel trace already holds one `TimerSettime` call per tick, carrying a deadline that can be recomputed from simd's own TRACE lines (section 4). No simd change is needed for alignment, as far as documents show. |
| P10 | `logblock`'s control loop is its main thread (FIFO 30); its log thread is a second thread (FIFO 10). The blocking `write()` is in the main thread. | `target/controllers/logblock.c` lines 80-105, 135-170 | "The controller's control thread" is tid 1 of the controller's pid; wide thread events carry the priority as a second check. |
| P11 | In T-03a's recorded run: C7 has `LOG 506 53 replied 514`, the checker's K2 first break is tick 510, braking starts at 515, contact at 594; C6 has `LOG 498 53 replied 498` and no contact. Rows C6 and C7 are 700 ticks each. | `docs/evidence/T-04a/calibration/C7.json`, `C6.json`; the run's simd.C6 and simd.C7 LOG lines | What the traced rows should look like if they repeat. Live runs differ; a different result is reported as it is. |
| P12 | That lab run took 140 s from start to result, and its console carried 20 binary dumps (1 045 472 bytes, about 3.1 MB of hex text) plus 585 kB of sections. | `env.txt` `date_utc` against the mtime of `result.txt`; an `awk` sum over the `dump` lines of `serial.log`; `stat` on `serial.log` | Basis for the dump-time estimate in section 2.5. |
| P13 | `make target` builds every program and every profile stages all of them. | `Makefile` lines 161-169, 204 | A changed `lab_test` changes every profile's image (A5: `make lab` and `make sim` again). |
| P14 | T-01's trace check ran `tracelogger -s 1 -n 4` (fast events) and decoded on the target: 83 203 bytes, `TRACEPRINTER version 1.02`. | `docs/evidence/T-03a/runs/trace-20261113T160349Z/serial.log` | The only measured size so far; it was capped at 4 buffers, so it gives no rate. |
| P15 | Host: Python 3.12.3; 932G disk free, 17 GB memory available. | `df -h --output=avail .`; `free -g` | Well inside the 20 GB limits; the card adds megabytes. |

**QNX 8.0 documentation read for this plan** (read-only, the card's allowance; see Q13), all under
`https://www.qnx.com/developers/docs/8.0/`:
- `com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html`: daemon mode (`-d1`) leaves start and stop to the
  application (`TraceEvent(_NTO_TRACE_START)` / `_NTO_TRACE_STOP`); `-E` still sets up the events; `-F` may be
  repeated; continuous mode logs "until terminated"; one tracelogger at a time; start tracelogger before any
  `_NTO_TRACE_START`.
- `com.qnx.doc.neutrino.utilities/topic/t/traceprinter.html`: options, the header fields
  (`TRACE_CYCLES_PER_SEC`, `TRACE_BOOT_DATE` ...), sample THREAD, PROCESS and CONTROL lines.
- `com.qnx.doc.neutrino.lib_ref/topic/t/traceevent.html`: `_NTO_TRACE_STOP` flushes the active buffer on every CPU;
  a pid filter names one process.
- `com.qnx.doc.sat/topic/kercall_table_Events.html`: the data of each event. Used below: wide `TIMER_SETTIME` entry
  carries the timer's flags and `itime` seconds and nanoseconds; wide `MSG_SENDV` entry carries `coid` and the
  first three words of the message; wide `MSG_RECEIVEV` exit carries `rcvid`, three words and the sender's pid and
  tid; `COMM` events carry `rcvid, pid` or `tid, pid`; THREAD state events carry `pid, tid` (wide: also priority
  and policy); `PROCCREATE_NAME` carries `ppid, pid, name`; `SYS_PATHMGR` carries `pid, tid, pathname`;
  `CONTROLBUFFER` carries a buffer sequence number and an event count.
- `com.qnx.doc.sat/topic/buffers.html`, `buffers_Overruns.html`: a buffer is 1011 slots of 16 bytes; when the
  logger falls behind, the kernel drops all events of that CPU until a buffer is free, and the timestamps then show
  a gap.

All of the above about trace content is from documents. None of it has been seen in a wide-mode trace of this
image: **UNVERIFIED until the first traced run**, and section 4 says what happens if it does not hold.

**Disclosure.** I read the recorded T-03a run's C6/C7 LOG lines and T-04a's C6/C7 reports (P11). The PASS
expressions for A2 and A4 in sections 4 and 5 are the card's, fixed here before any kernel trace exists.

## 1. Scope map
| Card scope | Where in this plan |
|---|---|
| 1 Traced rows C7 and C6, `.kev` through the evidence chain, lost events | section 2 |
| 2 Decoding and alignment, cross-check | sections 3, 4, 5 |
| 3 The hero page | section 6 |
| 4 System Profiler (owner step) | section 7 |
| 5 Tests | section 8 |
| Sequencing, review package, stops | sections 9, 10 |
| Exact unsandboxed commands | section 11 |
| Questions | section 12 |

## 2. Capture: how the trace is recorded, filtered, sized and brought out
### 2.1 The traced run is an ordinary `make lab` run
The goal says all three layers come from one recorded run, and the verdict is the frozen checker's. By P2-P4 the
checker gives a verdict only on a run folder named `lab-<UTC>` that the unchanged evidence check accepts. So rows
C6 and C7 are traced **inside the normal lab suite**: same 12 rows, same sections, same `make lab`, and the kernel
trace is extra evidence beside them. Nothing the baseline guards changes; the gate stays at exit 0.

Rejected: a new suite (for example `hero`). It needs `a6_check.py` and `evidence.py` to learn the name, both
guarded, so the owner would have to regenerate the baseline, and the checker's run gate would be judging through a
changed program. Also rejected: one trace over the whole of `lab_test` (only `autorun.sh` changes, but about 80 s
of events for 12 rows, most of it unused).

### 2.2 What switches tracing on
A new committed file `locks/ktrace` holds the rows to trace, one line: `C6 C7`. `make image` stages it as
`/data/crashlab/ktrace-rows` in the lab profile, with its blob check and hash in the manifest like `autorun.sh`.
It is not settable from the command line, so `make: make lab` stays the whole truth and the manifest shows that the
run was traced. A later card turns tracing off by changing that file in a reviewed commit. (Alternative: always
on, a constant in `lab_test`. Q3.)

### 2.3 Who starts and stops the trace: `lab_test`
`target/tests/lab_test.c` gets two small functions, called around `run_runner()` for the rows named in
`ktrace-rows`. simd, the runner, the controllers and the contract are not touched (R66); `lab_test` is the suite's
test program, which the card does not list, so this needs the lead's OK (Q2).

- **Start.** Spawn `/system/bin/tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=<row>
  -f /dev/shmem/crashlab.<row>.kev`, its output through a pipe. Wait for it to be ready, then
  `TraceEvent(_NTO_TRACE_START)`. This is the documented application-controlled flow: tracelogger sets up the
  events, `lab_test` opens and closes the window.
- **Stop.** After the runner returns: `TraceEvent(_NTO_TRACE_STOP)` (flushes every CPU's buffer), then wait up to
  10 s for tracelogger to exit by itself.
- **Record.** One line in `lab_test`'s own section:
  `KTRACE row=<row> state=<ok|...> tracelogger_exit=<n> kev_bytes=<n> kev_sha256=<hex> tracelogger_sha256=<hex>
  start_ms=<n> stop_ms=<n>`, and tracelogger's own output, each line prefixed `KTRACE-LOG <row> `. `state` is
  `ok` only when tracelogger started, exited 0 by itself and left a non-empty file within the size limit; the
  other values name what went wrong (`start_failed`, `not_ready`, `stop_timeout`, `exit_nonzero`,
  `over_capacity`, `no_file`). The file's SHA-256 is taken in the guest right after tracelogger exits.
- The row itself is judged exactly as today. A trace problem never changes a TEST line; it makes that row's
  **trace** INCONCLUSIVE for the page.

UNVERIFIED and settled by the first traced run (the capture trial, section 10): how `lab_test` can tell that
tracelogger is ready (planned: its output file exists; if `_NTO_TRACE_START` comes too early the docs say
tracelogger fails with a busy error, which shows as `exit_nonzero`), and that tracelogger exits by itself after
`_NTO_TRACE_STOP`. If the documented flow does not behave that way, I stop and report with the observed output.
The fallback I would propose then is continuous mode ended by `SIGINT`; it is not used without a ruling.

### 2.4 Filter
- Wide events (`-w`): alignment and the cross-check need the arguments only wide mode records (the event table
  cited in section 0).
- Class off: Interrupt (`-F 2`). Nothing in the page uses interrupt events.
- Classes kept, and why: Thread (the lanes), Communication (message, reply and pulse events), Kernel calls
  (`TimerSettime` for the tick identity; `MsgSendv` for the write's size and connection), Process (pid to name),
  System (the path-manager event that names `/dev/sim/log`), Control (buffer sequence numbers).
- No pid filter in the kernel: `TraceEvent`'s pid filter takes one process and the page needs two. The host keeps
  only the lines of simd and the controller.

### 2.5 Size
- Estimate: 150-250 slots of 16 bytes per tick (two message round trips of the control loop, the tick's pulse and
  timer calls, the runner's polling, the log thread's sleeps, idle threads on two CPUs), so **2-3 MB per row,
  about 5 MB for both**. This is arithmetic, not a measurement: UNVERIFIED. The measured sizes go in the report.
- Kernel ring: `-k 64` is about 1 MB per CPU, several hundred ticks of headroom if tracelogger (default priority,
  below the controller's 30 and simd's 40) is kept off the CPU.
- Limit: a `.kev` over 16 MiB is not dumped; `state=over_capacity`. That is a capacity limit and is reported as
  one, never as a malformed trace.
- Console cost: `od` prints 3 characters per byte, so about 15 MB of hex for both rows. From P12 the console
  moved about 3.7 MB within a 140 s run that also booted and ran 12 rows (I estimate 80 s of rows; not measured),
  so I expect 1-4 minutes more per lab run.
  UNVERIFIED. The lab timeout stays 1200 s; if a traced run comes near it I stop and propose a denser dump.

### 2.6 Out of the guest: dumped and hashed like the binaries (R22 style)
- `target/image/autorun.sh`, lab profile, after the plant traces: for each `/dev/shmem/crashlab.<row>.kev`,
  `=== CRASHLAB KDUMP BEGIN <row> <bytes>`, `od -An -tx1 -v`, `=== CRASHLAB KDUMP END <row>`.
- `host/serial_dump.py` learns the KDUMP section: decodes it, writes the bytes to a file, and replaces the section
  in the committed log by one line: `ktrace <row>: <bytes> B, sha256 <hex>, dump: ok`. A dump that is truncated,
  holds a non-hex token, has the wrong size, is repeated, sits inside a program's section, or names a row that
  `ktrace-rows` does not, is a problem: `dump_check_rc=3`, the run is INCONCLUSIVE (stricter than today). A KDUMP
  marker it fails to condense stays in the log, where the unchanged parser calls it a malformed marker: the run
  then fails the evidence check by itself.
- `host/qemu-run.sh` passes the output folder, copies `ktrace/<row>.kev` into the run's evidence folder and writes
  `ktrace.txt`: per row the size, the host's SHA-256 of the decoded bytes, the guest's `KTRACE` values, and
  `match=yes|no`. The raw console log stays under `build/` with its hash recorded, as today.
- **Three hashes must be equal** for a trace to be used: the guest's (taken before the dump), the host's (decoded
  from the console) and the committed file's. Plus: `tracelogger_sha256` from the guest equals the SDP's
  `tracelogger`, whose hash `make image` writes into the manifest.
- A5's text patterns skip binary files, so before a `.kev` is committed I scan it as bytes for the home folder and
  the login name (`grep -a -c`), and show the counts (expected 0: the file is made in the guest).

### 2.7 Lost events
Three independent signs, each recorded; any one makes that row's trace INCONCLUSIVE for the page, never partial:
1. `KTRACE state` is not `ok`, or tracelogger printed anything (`KTRACE-LOG` lines are shown in the report).
2. The decoded trace's `CONTROL BUFFER` sequence numbers are not consecutive per CPU. Recorded as
   `missing_buffers=<n>` (each up to 1011 slots; the exact event count cannot be known, and the report says so).
3. The aligner's own completeness rules (section 4): a missing tick, a kernel-call entry without its exit for the
   two threads, a state sequence with a hole.
The docs describe only a timestamp gap as the sign of an overrun; whether the sequence numbers also show it is
UNVERIFIED. Sign 3 does not depend on that.

## 3. Decoding (host, outside the sandbox, QNX's `traceprinter`)
New Makefile target `ktrace-decode RUN=<run id>` (needs the license, P5):
- asserts each `ktrace/<row>.kev` of that run exists, is non-empty and has the size and hash in `ktrace.txt`;
- runs `"$QNX_HOST/usr/bin/traceprinter" -f <kev> -o build/ktrace/<run>/<row>.txt` **twice**, under `timeout`,
  stdin from `/dev/null`; asserts both outputs are non-empty and identical;
- writes `build/ktrace/<run>/decode.txt`: the tool's SHA-256, the two version lines it prints, the SDP records
  already used in `env.txt`, each command line, and the SHA-256 of every input and output (home folder as `~`).

No custom binary parser: the host program reads `traceprinter`'s text only (CONTEXT section 3).

What is committed, under `docs/evidence/T-05/timeline/<run>/` (never inside the run folder, which stays as
`qemu-run.sh` wrote it): `decode.txt`, and the decoded text. If both rows' decoded text is over 25 MB together, I
commit instead the lines of the two processes plus the header and CONTROL lines, made by a stated filter, with the
full text's hash in `decode.txt` (Q4). The `.kev` files are committed in the run folder.

## 4. Alignment: kernel events onto simd's ticks, without changing simd (R66)
Host program `host/ktrace.py` (Python 3, standard library only, no simulator or checker import). Inputs: the
decoded text, the row's `simd.<row>` section, the row's `runner.<row>` SPAWN line.

1. **Which processes.** simd's pid and the controller's pid come from the runner's SPAWN line. The trace's
   `PROCCREATE_NAME` events must give those pids the names `simd` and `logblock`. Disagreement: INCONCLUSIVE.
2. **Tick identity, exact.** By P9 simd calls `TimerSettime` once in each of ticks 0 .. N-1 (N = `ticks_total`),
   with the absolute deadline of the next tick. The plant trace records `wall_ns` for every tick, and the documented
   rule gives each deadline from them: `D_0 = wall_0`; `D_(k+1) = D_k + 10 ms` if that is after `wall_k`, else
   `wall_k + 10 ms` (the rule in `docs/scenario-format.md`, "The tick timer"). So the aligner requires: simd's
   thread 1 has exactly N wide `TIMER_SETTIME` entries, and the j-th in trace order (j = 1 .. N, made during tick
   j-1) carries `itime` equal to `D_j` to the nanosecond. Two recordings made by different mechanisms (kernel call
   arguments; simd's own trace) then name every tick one by one. No clock conversion is involved.
3. **Tick boundaries.** simd's thread 1 must return from `MsgReceivev` with a pulse of one and the same code
   exactly once between each two consecutive `TimerSettime` entries, and once more after the last: N tick pulses.
   `T_k`, for k = 1 .. N, is the kernel timestamp of the k-th of them; `T_0` is the timestamp of the first
   `TimerSettime` entry (tick 0 has no pulse). A kernel event at time t belongs to tick k when
   `T_k <= t < T_(k+1)`. This is simd's own meaning of "during tick k": it handles one message at a time, so what
   it receives between two tick pulses is what it records in that tick.
4. **Complete or INCONCLUSIVE.** Every tick 0 .. N found (A2); section 2.7's signs clear; for both lane threads
   every kernel-call entry has its exit and every state event follows from the one before.
5. **Fallback, only if step 2's arguments are not in the decoded text.** Count the tick pulses (the k-th is
   tick k) and require that one constant clock offset puts every `wall_k` between its pulse receipt and its
   `TimerSettime` entry (cycles converted with the header's `TRACE_CYCLES_PER_SEC`). Which method is used is
   decided on the trace's form and recorded before any blocked interval is looked at. If neither works, I stop and
   propose the smallest simulator change (R66: one user trace event per tick); nothing in simd is edited without
   a ruling.
6. **Also reported, not required:** the same one-offset check when step 2 works (Q7), the offset found, and the
   time from pulse receipt to `TimerSettime` per tick. They are in the output as measurements, not in a PASS
   expression.

Output: `timeline/<run>/<row>.align.json` (per tick `T_k` in cycles; per lane thread its state intervals, each
with start and end as tick plus thousandths of that tick, the state, and for a send or reply block the server
pid, the connection id, the message's first words, and the path when the trace names it).

## 5. Cross-check against simd's LOG lines (R67)
Two sources, recorded by different mechanisms:
- **Kernel trace.** Every `MsgSendv` of a controller thread whose first message word is the write message type,
  sent to simd on the connection the trace ties to `/dev/sim/log` (the path-manager event followed by that
  thread's `ConnectAttach` to simd's pid). For each: the byte count (second message word), the tick in which simd
  received it (its `MsgReceivev` exit naming that sender), and the tick in which simd replied (`MsgReplyv` entry
  or the `COMM` reply event to that thread). The thread's REPLY-blocked interval lies between them.
- **simd.** The section's `LOG <tick> <bytes> <outcome> <done_tick>` lines.

Rule: both lists have the same length; in order, the byte counts are equal; the accept tick and the reply tick
each differ by at most one tick (the card's A2; the exact differences are printed, and by section 4's definition
I expect 0). Result per row, in `timeline/<run>/<row>.crosscheck.txt`: `AGREE`, `DISAGREE` (both values shown) or
`INCOMPLETE` (with the reason). If the trace has no path-manager event, the connection is the one on which every
matched write travels, and the page then says the device name comes from simd's record (honest label, R68).

A4, as mechanical checks in the same program: **C6**: no REPLY-blocked interval of the control thread on the log
connection spans more than one tick; **C7**: one such interval has accept tick <= the checker's
`first_break_tick` < reply tick. Each condition is in the PASS expression and has a test that makes it fail.

Use of the result (R67): the page draws the blocked interval only for a row that is complete and `AGREE`.
Otherwise the kernel lane shows an INCONCLUSIVE notice with the reason, and that run is not the demo. **Every
traced run made in this card is listed in the report with its outcome.** The demo run is the first one that is
COMPLETE, passes the evidence check, has both traces complete and both cross-checks `AGREE`: chosen by that rule,
stated here in advance, not by how it looks.

The verdicts: `python3 -I checker/check.py matrix <run folder> --rows C6,C7 --out
docs/evidence/T-05/verdicts/<run>/`, after showing that the checker's files, `thresholds.json`, the rules document,
`a6_check.py` and `evidence.py` at HEAD equal the tag (`git diff --quiet checker-v1 HEAD -- <those paths>`). The
card expects C7 FAIL and C6 PASS. A live run can differ; whatever the checker says is committed as it is.

## 6. The hero page
`host/hero_page.py` writes one HTML file, `docs/evidence/T-05/hero/hero.html`, from: the run folder (plant trace,
LOG lines, manifest, env), the checker's `C6.json` and `C7.json`, and the two `align.json` and `crosscheck.txt`
files. Inline CSS, inline script, inline SVG; the data embedded as JSON with sorted keys and integers only. No
network request, no external font or library, no clock, no absolute path, no random number: the same inputs give
the same bytes (A3: twice, and from a second clone).

### 6.1 Layout (one 16:9 stage, top to bottom)
1. **Title line.** "Crash-test of `logblock` (a deliberate mutation): a person steps out while the log device is
   slow", and the row switch **[ C7: slow log ] [ C6: normal log ] [ both ]**.
2. **The aisle** (about 35% of the height), from the plant trace: the aisle to scale, the robot (0.6 m), the
   person from the tick they appear, the red stopping line, the contact mark. Beside it a **close-up of the last
   2.5 m** at 4x, because the distances that matter are small (0.09 m in the recorded run, P11) and vanish at
   aisle scale. A readout: tick, speed, distance to the person, distance in hand.
   The red line is placed from the checker's K2 numbers, not recomputed: for a FAIL, person minus
   (`first_break_gap_um` + `first_break_shortfall_um`); for a PASS, the front at `smallest_slack_tick` plus
   `smallest_slack_um`. Label: "Stopping line: past this point a robot at `<v>` m/s can no longer stop in time
   (the checker's rule K2)", with `<v>` the plant speed at that tick (2.00 m/s in the recorded run). It is the
   line for that one speed and says so (Q9).
3. **The verdict** (about 20%): the word FAIL or PASS, large, with a shape as well as a colour; under it the
   checker's sentences for K1 and K2 exactly as its JSON gives them, and the evidence chain as six short lines.
   Nothing here is computed by the page.
4. **The kernel timeline** (about 35%), two lanes on one tick axis: "Controller: control thread" and
   "Simulator (simd): dispatch thread". States drawn as bars: running, ready, waiting for its next period,
   **blocked: waiting for a reply from simd, on `/dev/sim/log`**. Two zooms share the axis: an overview strip of
   all 700 ticks, and a 40-tick window around the scrub position where single loop turns are visible. Under the
   lanes, the LOG facts as simd recorded them ("53 bytes accepted at tick 506, replied at tick 514") and the
   cross-check result ("kernel trace and simd's record agree").
5. **The scrub bar**: one slider over ticks 0 .. 700, play and pause, and **"Jump to the moment it failed"**, which
   lands on the checker's K2 `first_break_tick`. One state drives all three bands. At that tick the blocked
   interval is highlighted in the lane and the matching LOG fact beneath it.
6. **Footer** (R68): "plant trace recorded by simd", "verdict by the checker, checker-v1", "kernel events recorded
   by QNX tracelogger, decoded by QNX traceprinter", each with its file hash; "in emulation, under these
   assumptions" and the checker's own assumption list; "`logblock` is a deliberate mutation"; "a simplified
   one-dimensional software-in-the-loop test plant".

"Both" shows C7 and C6 as two half-height columns with the same scrub position; the default is one row at full
size with the switch, which reads better on video.

### 6.2 Readable at video resolution
- Designed on a 1920x1080 stage that scales as a whole; no scrolling for the main view.
- Type: no text under 22 px on that stage (15 px when a 1080p capture is shown at 720p); verdict word 64 px or
  more; labels of at most about ten words.
- Lines and bars at least 3 px; the blocked interval is a filled bar with a text label inside, never colour alone.
- One fixed dark theme; every text and background pair has a contrast ratio of 7:1 or more.
- Nothing is shown only on hover. The page state is in the URL fragment (`#row=C7&tick=510`) and on keys (space,
  arrows, `F` for the jump, `6`/`7`), so a take can start from an exact state.
- These are guards, not intentions: a test reads the generated file's style constants and fails on a font size
  under the minimum or a contrast under 7:1.

### 6.3 Words
Only PASS, FAIL and INCONCLUSIVE as verdict words; no claim word from CONTEXT section 4; no vendor name other
than QNX and QEMU as tool names. A test scans the generated file for the banned list. Host details in the
assumption list are a question (Q10).

## 7. System Profiler (owner step)
`docs/evidence/T-05/system-profiler.md`: copy the committed C7 `.kev` out of the repo, open it in Momentics IDE
8.0.3's QNX System Profiler perspective, find the controller's process by the pid on the page, go to the tick the
page names (as a time offset from the trace start, which the document gives), and compare the control thread's
REPLY-blocked interval with the page's. It records the IDE version, the `.kev` hash, and the result either way:
a screenshot, or "could not open" with the IDE's message. The screenshot is the owner's commit; the note asks for
a crop that shows no home folder or login name, since A5 cannot read images (Q12).

## 8. Tests (host, in `make host-test`)
- `serial_dump.py`: a good KDUMP; truncated; a non-hex token; wrong size; repeated; inside a program section; a
  row not in `ktrace-rows`; a listed row with no dump. Each asserts its own message. Existing dump tests unchanged.
- `qemu-run.sh` with the fake QEMU: `ktrace.txt` written; guest and host hash differ -> `match=no`; run status.
- The unchanged evidence check accepts a made-up traced lab run (the new section names and line words do not
  disturb it), and still refuses the old cases.
- `a5-check.sh`: a `.kev` in a run's `ktrace/` folder passes; a `.kev` anywhere else still fails (Q4).
- `ktrace.py` on the recorded traces and on edited copies: a tick's `TimerSettime` removed; a deadline changed by
  1 ns; a tick pulse removed; the block moved by two ticks; a LOG line's tick changed; a byte count changed; a
  buffer sequence number skipped; an entry without exit; the wrong pid's name. Each asserts its own message, and
  each A2/A4 condition is shown failing once (T-01 M5 lesson). "Reset" style checks start from a non-zero value.
- `hero_page.py`: byte-identical twice; no timestamp, no absolute path; only the three verdict words; the banned
  list; the sentences equal the checker's JSON; the jump lands on `first_break_tick`; a `DISAGREE` input gives the
  INCONCLUSIVE notice and no blocked bar; the type and contrast guards.
- The test count is compared with the runner's total; no existing test is weakened or removed.
- No checker mutant or drop sweep is repeated: the checker is not changed.

## 9. Files
| File | Change | Guarded by the baseline? |
|---|---|---|
| `target/tests/lab_test.c` | trace start/stop around the named rows; `KTRACE` lines | no |
| `target/image/autorun.sh` | lab profile: KDUMP of each `.kev` | no |
| `Makefile` | stage `locks/ktrace`; record the SDP tracelogger's hash; `ktrace-decode` | no |
| `host/qemu-run.sh` | pass and copy the `.kev` files; `ktrace.txt` | no |
| `host/serial_dump.py` | the KDUMP section | no |
| `host/a5-check.sh` | allow `.kev` only in a run's `ktrace/` folder | no |
| `locks/ktrace` | new: `C6 C7` | no |
| `host/ktrace.py`, `host/hero_page.py` | new | no |
| `tests/host/test_*.py` | new tests; fixtures cut from the recorded traces | no |
| `docs/trace-format.md` | a short "Kernel trace" section: the `KTRACE` lines, the KDUMP, `ktrace.txt` | no |
| simd, runner, controllers, contract, fixtures, `checker/`, `thresholds.json`, `a6_check.py`, `evidence.py`, `src_stamp.py`, `baseline_gate.py`, `sim_replay.c`, `tests/baseline/`, CLAUDE.md, `.claude/` | **none** | - |

## 10. Sequence, commits and stops
Each commit after `make host-test`; nothing pushed; files added by explicit path.
1. This plan. **Stop for the lead** (and for the card commit, Q1).
2. Capture change: the first seven files of section 9 (`lab_test.c` down to `locks/ktrace`), their tests, the
   trace-format section; `docs/evidence/T-05/review.md` and the full diff against `22b655b` of the Makefile,
   `host/`, `target/image/`, `locks/` and `lab_test.c` (R1, R26). Compile check of `lab_test.c` with
   `ntox86_64-gcc` in the sandbox. **Stop for the lead.**
3. After the OK: U1, the traced lab run (the capture trial). Then in the sandbox: the evidence check, the three
   hashes, sizes, the byte scan. **Stop and report, changing nothing,** if the run is not COMPLETE, the evidence
   check does not pass, any TEST is not PASS (a timing-only FAIL stays a FAIL; no re-run without a ruling), a
   `KTRACE state` is not `ok`, a hash differs, or a size limit is hit. Otherwise U2 (decode) and commit the run,
   `ktrace.txt`, the `.kev` files and the timeline inputs.
4. `ktrace.py` with its tests on those traces; alignment and cross-check outputs; the checker's reports for C6 and
   C7. If a cross-check says `DISAGREE` or a trace is INCONCLUSIVE: committed as it is, **stop for the lead**.
5. `hero_page.py`, its tests, the page; generated twice and from a second clone (`git clone` under `build/`, made
   in the sandbox), inputs asserted non-empty before each comparison.
6. U3 (`make sim`); the baseline gate from outside on the owner's baseline `52c59b5` (WORKFLOW's command);
   `system-profiler.md`; **stop for the owner's** System Profiler step.
7. `acceptance-checks.sh` (plain shell, no sandbox-only variable, checks the runs it names, counts from listings),
   its output, `report.md` (WORKFLOW template). **Stop for the lead.**
A resume note in `~/crashlab-resume.md` at every stop.

## 11. Exact unsandboxed commands
One approved prompt each. Before each: `df -h --output=avail . | tail -1; free -g | sed -n 2p` (sandbox). Each
runs in the background under `timeout`; its console file is copied into the evidence folder with the home folder
as `~`.

| # | Command | Expected |
|---|---|---|
| U1 | `timeout --kill-after=30 1500 make lab > build/console/t05-lab-1.txt 2>&1` | COMPLETE; TESTS total=12 pass=12; `KTRACE row=C6 state=ok`, `row=C7 state=ok`; two `ktrace ... dump: ok` lines; evidence check PASS |
| U2 | `timeout --kill-after=30 600 make ktrace-decode RUN=<the run id U1 printed> > build/console/t05-decode-1.txt 2>&1` | two decoded files, each identical on the second pass; `decode.txt` |
| U3 | `timeout --kill-after=30 1500 make sim > build/console/t05-sim-1.txt 2>&1` | COMPLETE; 21/21 PASS; evidence check PASS |

A repeat of U1 (after a stop and a ruling) gets the next number in its console file name and its own line in the
report. Owner only: the System Profiler step; `make a5-check` outside the sandbox; the baseline gate at close.
Not planned: `make features`, `boot-test`, `secpol`, `trace`, and the second-clone binary comparison (Q11).

## 12. Questions for the lead
- **Q1 Card.** Not committed; `locks/card` says T-04a; `~/CONTEXT.md` is newer than the repo's. I planned against
  `~/T-05.md` (hash above). Please have the owner commit the card, the lock and the context change. Until the lock
  says T-05, no run can be made for this card.
- **Q2 The traced run is a normal `make lab` run, and `lab_test.c` changes** (section 2.1, 2.3). It keeps every
  guarded file and the gate untouched. The other route is a new suite plus a baseline regeneration by the owner.
  I recommend the first. OK to change `lab_test.c`?
- **Q3 The switch.** `locks/ktrace` (recommended: recorded in the manifest, reversible in one reviewed line) or
  always on?
- **Q4 Committing trace files.** A5 forbids tracked `.kev` files today (P7). Proposed: allow them only at
  `docs/evidence/T-*/runs/*/ktrace/*.kev`, with tests both ways. Expected about 5 MB per traced lab run
  (UNVERIFIED), in every lab run while `locks/ktrace` names rows; `docs/evidence` is 23 MB today. And the decoded
  text: commit it whole up to 25 MB for both rows, else the two processes' lines with the full text's hash? Or
  never whole?
- **Q5 Start and stop** by `TraceEvent` from `lab_test` with tracelogger in daemon mode (section 2.3), and the
  first lab run as a capture trial with the stop rules of section 10. OK? If tracelogger does not exit by itself
  after the stop, may I propose the `SIGINT` variant in the same terminal?
- **Q6 Filter and limits.** Wide events, every class but Interrupt, 16 MiB per row. OK?
- **Q7 Alignment.** Primary: the `TimerSettime` deadline of every tick equals the one recomputed from simd's
  `wall_ns` (exact). Fallback: pulse count plus the one-offset check. Should the one-offset check also be required
  when the primary works, or stay a reported measurement (my proposal)?
- **Q8 Cross-check tolerance.** The card says within one tick. I expect exactly 0 by construction and will print
  each difference. Keep the card's "at most 1", or require 0?
- **Q9 The red line.** Fixed at the cruise-speed stopping point from the checker's numbers, labelled as such, with
  a close-up (recommended); or a line that moves with the current speed?
- **Q10 Host details on screen.** The checker's assumption list names the host OS and kernel, and CONTEXT's own
  rule wants no distro branding on screen. Proposed: the footer shows "in emulation (QEMU 8.2.2, TCG), under the
  assumptions listed below" and the full list sits in a section that is closed by default. OK, or drop the host
  line from the page and point to the checker's report?
- **Q11 Regression runs.** Only `make lab` (the traced run) and `make sim`, as A5 says, though every profile's
  image changes with `lab_test` (P13). Do you also want features, boot-test, secpol, trace, or the second-clone
  binary comparison?
- **Q12 System Profiler screenshot.** Owner's file and commit; `system-profiler.md` will ask for a crop without
  home folder or login. Anything else you want recorded?
- **Q13 Docs access.** For this plan I fetched eight pages of `www.qnx.com/developers/docs/8.0/` under the card's
  allowance, before the card was committed: the six listed in section 0, plus the SAT guide's contents page
  (`com.qnx.doc.sat/topic/about.html`) and the event table's cover page (`kercall_table.html`), which only gave
  links. Nothing else was fetched. Please confirm.
- **Q14 Demo-run rule** (section 5): the first run that is complete and agrees, every run listed. OK?
- **Q15 Lab mutants.** I plan no new lab mutant run (the capture path is tested on the host with edited console
  logs). Do you want one, for example "trace window opened after the runner returns"?

## 13. What this plan does not cover
- Whether an AI agent produces this hazard (T-04b). Anything about a real robot.
- Timing outside emulation: every tick and timestamp is in QEMU TCG, under the listed assumptions. Tracing adds
  load; whether it changes a row's outcome is seen in the traced run and reported, not assumed.
- F4, isolation of the controller from `/dev/shmem` (T-03b): until then the three-hash check shows a changed
  trace file, it does not prevent one.
- The report card, README, codelab and video.
- Mistakes so far: none known in what has been done (reading and this plan). One note: the first
  `make host-test` outlived the tool's 120 s foreground limit and finished in the background; its result is the
  one quoted at the top.

## 14. R78: the hero page redesign (plan, posted for the lead's OK)
Status: plan only. No code is written for R78 until the lead's OK. Base `541ddb4`. Nothing below was built; every
number comes from committed evidence of the demo run `lab-20261114T043339Z` with the command that printed it.
`R=docs/evidence/T-05/runs/lab-20261114T043339Z`, and for one section of its log:
```
sec() { tr -d '\r' < "$R/serial.log" |
  awk -v b="=== CRASHLAB BEGIN $1" -v e="=== CRASHLAB END $1 " '$0==b{f=1;next} index($0,e)==1{f=0} f'; }
```

### 14.1 Item 8 first: the comparison check
| # | Fact | Command | Output |
|---|---|---|---|
| X1 | The two scenarios differ in the comment, the name and one value. | `diff target/tests/fixtures/f1.scn target/tests/fixtures/f5.scn` | lines 1-2 (comment, `name=`), and `> log_latency_ticks=8` |
| X2 | Both rows ran the same controller and simulator files, no injected F2/F3, no arguments. | `tr -d '\r' < $R/serial.log \| grep -n '^RUN .*controller=logblock'` | C6: `scenario=f1.scn scenario_sha256=327c6997...`; C7: `scenario=f5.scn scenario_sha256=b06ddda0...`; both `controller_sha256=badd6d45...`, `simd_sha256=f3527012...`, `fault=none at_tick=none args=0` |
| X3 | The log writes simd recorded. | `sec simd.C6 \| grep -E '^(LOG\|FAULT\|CONTACT) '`; same for C7 | C6: `LOG 5 56 replied 5` ... `LOG 499 53 replied 499`; C7: `FAULT 0 F5 log_latency_ticks=8`, `LOG 4 56 replied 12` ... `LOG 506 53 replied 514`, `CONTACT 594 9002000 9000000` |
| X4 | First command accepted, first zero command, first motion, first tick slower than the one before. | `sec simd.C6 \| awk` over the ACCEPT and TRACE lines (the four conditions named in the fact) | C6: `ACCEPT 5 1 2000`, `ACCEPT 499 495 0`, x > 0 from tick 6, slower from tick 500. C7: `ACCEPT 12 1 2000`, `ACCEPT 514 495 0`, x > 0 from tick 13, slower from tick 515 |
| X5 | From tick 250 to the decision, C7's robot is where C6's was 7 ticks earlier. | `python3 -I` over both rows' TRACE `x_um` (for k in 250..499: the tick j with C7 x[j] == C6 x[k], minus k) | the set `{7}` |
| X6 | At the tick of the 53-byte write the two rows are in the same place. | `sec simd.C6 \| awk '$1=="TRACE"&&$2==499'`; `sec simd.C7 \| awk '$1=="TRACE"&&$2==506'` | both: `x_um 7890000`, `v_um_s 2000000`, true range 1110, reported range 1150 |
| X7 | C7 sent no command while it waited. | ticks 20..690 with no ACCEPT line, C7 | exactly `506 507 508 509 510 511 512 513` |

Code (`target/controllers/logblock.c`, sha256 `fe0a66e1...`; `target/include/ctrl_core.h`):
- The controller decides from the lidar's range, not from the tick: `ctrl_step()` chooses brake when
  `r->range_mm <= req` (ctrl_core.h line 97), and `req` is 1150 mm for these parameters (`ctrl_required_mm`, line 67).
- On a changed decision, `logblock` writes the decision line with a blocking `write(log_fd, ...)` (line 169) before
  it sends the command (line 183). The same happens at the first loop, when the decision changes to cruise.

Why C7 does not brake at tick 500 like C6, in two separate parts:
1. **A late start, 7 ticks.** The first decision line (56 bytes) is also held 8 ticks in C7 (`LOG 4 56 replied 12`;
   C6: `LOG 5 56 replied 5`), so C7's first command is accepted at tick 12 and C6's at tick 5 (X3, X4). From then
   on C7's robot is 0.14 m behind C6's at the same tick (X5). At tick 500 C7's lidar still reports 1270 mm, above
   1150: there is nothing to decide yet. Both rows reach the reported range 1150 mm with the front at 7.89 m,
   1.11 m from the person: C6 in tick 499, C7 in tick 506 (X6).
2. **The wait at the decision, 8 ticks.** C6: write accepted and replied in tick 499, zero command accepted in
   tick 499, slower from tick 500. C7: write accepted in tick 506, replied in tick 514, no command in ticks
   506-513 (X7), zero command accepted in tick 514, slower from tick 515, having covered 8 x 0.02 m = 0.16 m at
   2.00 m/s meanwhile.

What the comparison wording may say, and nothing more: same controller file and same scenario except the log
device's reply delay (0 and 8 ticks); in both runs the controller sent its 53-byte log line with the robot 1.11 m
from the person; with the normal log the robot was slowing 1 tick later (tick 500), with the slow log 9 ticks
later (tick 515). **It must not say "15 ticks later"**: the tick numbers differ by 15 = 7 + 8, and only the 8 are
the wait at the decision. Stacked on one tick axis the slow-log robot is visibly behind (0.14 m once both cruise); the
Evidence panel says why in one line (part 1 above). No "because", no arrow: the page lists recorded events in order.
UNVERIFIED: why the first writes fall in ticks 4 and 5 (start-up scheduling of a live run; not looked into).

### 14.2 Other facts found
| # | Fact | Source | Consequence |
|---|---|---|---|
| Y1 | The frozen K2 function returns facts of the whole run (first break tick, shortfall, gap; smallest slack), no per-tick margin (`checker/rules.py` `k2`, lines 88-122). | reading | A marker that moves with the speed would need the formula inside the page: not built (item 7). |
| Y2 | By my own scratch formula (planning only, not the checker's function) the K2 margin is negative in C7 at ticks 510..700, all 191 of them, and at no tick in C6 (least: +0.07 m at tick 499). C6's front passes x = 7.96 m at tick 503, at 1.92 m/s, already slowing. | `python3 -I` over both TRACE sections; C7 510: -10000 um, 514: -90000 um | A fixed marker at 7.96 m is passed in C6 too, with K2 holding. See item 7. |
| Y3 | A PASS report holds no braking tick (C6.json K2 facts: `final_gap_um 120000`, `first_report_tick 302`, `smallest_slack_tick 499`, `smallest_slack_um 70000`). C7.json: K2 `first_break_tick 510`, `first_break_gap_um 1030000`, `first_break_shortfall_um 10000`, chain `braking_start_tick 515`; K1 `contact_tick 594`, `v_um_s 400000`. | `python3 -I` over `verdicts/<run>/C6.json`, `C7.json` | The strip numbers 0.40 m/s and 0.12 m are the checker's. C6's "braking starts" tick must come from the plant trace (stated on the page's Evidence panel). |
| Y4 | Control lane, share of the 700 ticks: sleeping 94.4% (C7) / 96.3% (C6); waiting for a reply 3.1% / 0.8% (C7: about 15 ticks of it are the two held writes of this thread); running 1.1%; ready, waiting to send and two rare states 1.3% / 1.6%. No trace event of the thread before tick 1.5. | `python3 -I` over `timeline/<run>/C7.align.json`, `C6.align.json` (sum of interval lengths per state) | R78 names four states; the trace holds more. See Q78-5. |
| Y5 | The R78 palette as text: #F3F6F8 17.9:1 on the background and 15.5:1 on the surface; #ACBAC7 9.8 / 8.5; #62C8FF 10.4 / 9.0; #FFD078 13.4 / 11.7; #79DFA8 11.9 / 10.4; **#FF665E 6.75 / 5.87**. | the contrast function of `tests/host/test_hero_page.py` | The page's guard today is 7:1 for every text colour. See Q78-3. |
| Y6 | The lidar is recorded every tick: each of the 701 TRACE lines carries `range_true_mm`, `range_rep_mm`, `rep_tick`, `rep_valid` (docs/trace-format.md, lines 35 and 62-63). | reading; `sec simd.C7 \| grep -c '^TRACE '` -> 701 | Tier 2 may draw the beam, from the reported range at the displayed tick. |
| Y7 | `/usr/bin/nodejs` v18.19.1 is on this machine; no browser is. `make host-test` runs Python only. | `command -v nodejs chromium firefox`; `nodejs --version` | The page's script can be run, not seen. See Q78-4. The page's look stays UNVERIFIED until the lead's screenshot check. |

### 14.3 One time rule for the whole main view
At displayed tick k the page draws what was recorded up to the end of tick k, and nothing recorded later: the
plant state of tick k; kernel intervals and wait bars cut at the end of tick k; an event only when its tick <= k.
Shown before their tick are only the scenario's inputs: the aisle, the scale, and the scrubber marks of simd's
FAULT lines (my reading of "fault ticks": C7 ticks 0 and 300, C6 tick 300). The ticks of findings (506, 510, 514,
515, 594) are added to the scrubber as the playhead reaches them. The Evidence panel is the one place that holds
the whole run at any tick; it is hidden by default and headed "Whole-run record".
What is drawn is a function of (mode, tick, panel open) only, so scrubbing back gives the same frame. No CSS
transition touches anything placed from data; the only transitions are opacity on panels and badges, 200 ms.

### 14.4 Layout (item 1), 1920x1080, top to bottom
1. Title row: "Crash-Test Lab"; premise "A recorded QNX test run, in emulation: a person steps out in front of a
   warehouse robot driven by logblock, a controller broken on purpose."; at the right the switch
   SLOW LOG · C7 / NORMAL LOG · C6 / BOTH (keys 7, 6, B).
2. Replay region (about 36% of the height): the whole aisle on one metre scale (no close-up), the robot at the
   recorded front, the person from its recorded tick, the gap bracket with its number, speed readout. BOTH: two
   lanes, C7 above C6, same scale.
3. Finding line: the latest recorded event of the shown row; in BOTH the comparison clauses of 14.1.
4. Trace region (about 36%): "QNX kernel trace: what the controller was doing"; a whole-run strip (filled up to
   the playhead) and a 40-tick window (ticks 40n .. 40n+39, the same for both rows) with the controller lane, the
   event flags on its tick axis, and a thin, dimmer simd lane.
5. Bottom bar: play, "1x (recorded speed)" / "0.25x" / "0.05x", the scrubber, "tick 510 · 5.10 s" with
   "simulated time" under it. 1x plays one recorded tick per 10 ms, the scenario's `tick_ns`; a 60 Hz screen then
   shows about every second tick. Ticks are skipped on screen, never invented.

### 14.5 Items 2 to 6: what appears when, and from which record
| Tick | C7 (SLOW LOG) | Source |
|---|---|---|
| 300 | "A person steps into the aisle" | simd `FAULT 300 F1`; TRACE person flag |
| 506 | flag "log request"; "The controller sends a log line and waits for the reply"; the red bar starts | simd LOG line and the kernel trace (cross-check AGREE) |
| 510 | flag "checker: K2 break"; "Checker rule K2 broken at tick 510: 0.01 m short of the stopping distance for 2.00 m/s" | C7.json K2 `first_break_*`, chain state |
| 514 | flag "log reply"; the bar ends; bracket "8 ticks · 80 ms of simulated time" | LOG reply tick minus accept tick; `tick_ns` |
| 515 | flag "braking starts" | C7.json chain `braking_start_tick` |
| 594 | contact marker; "Checker rule K1 broken: the robot reaches the person at 0.40 m/s" | C7.json K1 facts |
| 700 | strip "FAIL · reached the person at 0.40 m/s", labelled "Whole-run result" | row's worst verdict; K1 `v_um_s` |

C6: person at 300; at 499 "The controller sends a log line; the reply comes in the same tick"; "braking starts"
at 500 (plant trace: the first tick after the lidar's first report that is slower than the one before; on C7 a
test requires this rule to give the checker's 515); at 700 "PASS · stopped 0.12 m before the person" (K2
`final_gap_um`; the word "stopped" only if the recorded speed at the last tick is 0, else "ended"). A row whose
checker result fits neither strip sentence gets the checker's own headline sentence. The K2 sentence "braked
0.09 m too late" uses tick 514's number, so it is shown from tick 514 in the Evidence panel only.
- Final tick: the strip(s) and "Results apply to these recorded runs and checked rules." In BOTH: two strips of
  equal size. In a single-row mode: that row's strip and the same line (my reading; say if both strips should
  always show).
- The red wait bar (item 4): from the write's send in the kernel trace (tick 506.218) to min(its return
  514.008, the end of tick k). The tick-4 wait of the same thread is drawn the same way.
- Lane states (item 3): Running = solid #62C8FF, full height. Waiting for log reply = solid #FF665E, full
  height, labelled. Sleeping between cycles = a thin outlined baseline in the line colour. No trace coverage =
  diagonal hatching with its label. Told apart by height and pattern, not colour alone.
- Demo key D (item 5): mode C7, from tick 0. Schedule as data: 0->500 at 10 ms per tick; 500->510 at 200 ms;
  hold 2000 ms on 510; 510->520 at 200 ms; 520->700 at 10 ms: 12.8 s in all. The displayed tick is
  `tickAt(schedule, elapsed_ms)`, a pure function; during the hold it returns 510. The speed label follows the
  schedule ("1x (recorded speed)", "0.05x", "hold").
- Evidence panel, key E (item 6): today's closed section rebuilt: the checker's chain, K1-K4 with their sentences,
  R68's source labels, run and checker label, the assumption list, every hash, the K2 marker's rule, the C6
  braking-tick rule and the 7-tick start offset.

### 14.6 Item 7: gap bracket yes; "brake by here" marker yes, with one condition
- Gap bracket: from the recorded front `x_um[k]` to the person's position, drawn from the person's tick until
  contact, with the number in metres.
- Marker: **yes**, fixed, placed and switched only from the checker's K2 report of the run (the output of the
  checker's own K2 function, as today's stopping line): position = person - (`first_break_gap_um` +
  `first_break_shortfall_um`) = 7.96 m in C7, and front at `smallest_slack_tick` + `smallest_slack_um` = 7.96 m
  in C6; label "Brake by here at 2.00 m/s"; shown as passed from `first_break_tick` on. The page holds no K2
  formula. A marker that moves with the speed is **not** built (Y1).
- The condition (Y2): the marker is for one speed. It is drawn from K2's `first_report_tick` (302) while the
  recorded speed equals the marker's speed, and from the tick it is passed. In C6 it therefore leaves at tick
  500, when the recorded speed drops, with the front 0.05 m before it; it is never shown as passed there. Without
  this condition C6's robot would be drawn beyond a marker that K2 says was respected (Q78-2).
- Tests: (a) the checker's own `rules.k2`, called by the test on the recorded row cut after each tick k, says FAIL
  exactly for k >= 510 in C7 and for no k in C6, and the page shows "passed" at exactly those ticks; (b) a per-tick
  margin written in the test from docs/checker-rules.md, first required to reproduce `rules.k2`'s facts on every
  cut of both rows, is negative exactly at the ticks the page shows "passed" (C7 510..700, C6 none).

### 14.7 How it is built
- `host/hero_page.py` (Python, standard library, no checker or simulator import, as today) reads the same inputs
  and writes the data block, format 2. New per row: `label`, `tick_ns`, `events` (tick, kind, text, source; the
  table of 14.5), `marker` (x_um, v_um_s, from_tick, passed_tick or null), `result` (word, text), lane intervals
  classed for item 3. New top level: `speeds`, `demo` (the schedule), `compare`, the closing line. All time-order
  facts are decided here, from the records, and tested in Python.
- The page's script is a lookup: `frame(mode, k)` returns everything drawn at tick k as plain values;
  `render(frame)` writes them; `tickAt(schedule, ms)` paces playback from the animation-frame timestamp. No
  clock value in the file, no timer other than the animation frame, no random number.
- The kernel lane stays bound to R67: drawn only for a complete trace with AGREE, else the INCONCLUSIVE notice.

### 14.8 Tests (red first on the page of `541ddb4`, then green; both from fresh clones under `build/`)
New `tests/host/test_hero_frames.py` runs the generated page's script under nodejs with a made-up document
(`tests/host/hero_frames.js`), dumps `frame()` and what `render()` wrote for every tick of C7, C6 and BOTH, and
compares in Python with values recomputed from the evidence files (not from the page's data block):
- Item 2: no verdict word, no K2 or K1 text and no strip at any tick before its tick (C7: K2 from 510, K1 from
  594, strip only at 700; C6: strip only at 700); strip texts and numbers equal the checker's JSON. Red on the old
  page: FAIL and "braked 0.09 m too late" are on screen at tick 0.
- Item 4: the four flags at 506, 510, 514, 515, each absent one tick earlier; the bar's end at every tick equals
  min(end, end of tick k); the bracket text from 514. Red: at tick 505 the old page already draws the blocked bar.
- Item 5: `tickAt` over every millisecond of the 12.8 s: never decreases, equals the schedule, stays 510 for the
  whole hold; the same through a made-up animation-frame clock with uneven steps. Red: no D key.
- Item 7: 14.6 (a) and (b). Red: the old page says "past the stopping line" in C6 from tick 503.
- Every tick: robot front, speed, gap, person, contact, marker, lane cut and clock text equal the data, in all
  three modes; frames from a pass 700 -> 0 and from a fixed jump list equal the forward pass. I expect the old
  page to fail this for want of `frame()` (an error, not a wrong value); the record will say which it was.
- Guards: every font size >= 20 px and key numbers >= 56 px (R78 lowers today's 22 px minimum: the stated reason
  for that changed expectation); `font-variant-numeric: tabular-nums`; the palette equals R78's; contrast per
  Q78-3; every transition is opacity only and <= 300 ms, no keyframes; speed labels exact; the forbidden list;
  no network, font, library, clock or absolute path (kept).
- Kept unchanged: determinism, the verdicts are the checker's, the lane only when the records agree, the refusals.
  Rewritten for the new layout, reason R78: the label, chain, jump and readability tests of `test_hero_page.py`.
  The suite's count is taken from the runner's last line before and after (826 today).

### 14.9 Files
| File | Change |
|---|---|
| `host/hero_page.py` | data format 2, new page (CSS, script, panel) |
| `tests/host/test_hero_page.py` | kept tests unchanged; layout tests rewritten (R78) |
| `tests/host/test_hero_frames.py`, `tests/host/hero_frames.js` | new |
| `docs/evidence/T-05/hero/hero.html` | regenerated (the old page stays at `67df149`) |
| `docs/evidence/T-05/r78-red.txt`, `r78-redgreen.txt`, `r78-determinism.txt` | new records |
| `docs/evidence/T-05/hero_js_check.js`, `hero-js-check.txt`, `hero-determinism.txt` | not touched: records of the old page |
| checker, thresholds, simd, runner, controllers, fixtures, recorded runs, timeline, verdicts, `tests/baseline/` | none |

### 14.10 Sequence and stops
1. This plan, committed. **Stop for the lead's OK.**
2. Tier 1: tests first (red recorded), then the generator and the page; `make host-test`; A5 alone, read; commit.
   Then from a fresh clone of that commit: red (old generator), green, determinism twice and from a second clone;
   commit the records. **Stop for the lead's screenshot check.**
3. Tier 2 (item 9), after the OK on the screenshots: static scene (racks, floor marks, the measurement plane on
   the same metre scale), a robot glyph of my own drawing with its front edge marked, brake light on at tick k
   when the recorded speed is lower than at k-1, contact marker from the CONTACT tick, the lidar beam from the
   reported range at the displayed tick (Y6). Same tests extended (light and beam equal the data at every tick);
   same records; commit. **Stop.** No push.
The card's remaining steps (the owner's System Profiler result, `acceptance-checks.sh`, `report.md`) follow R78.

### 14.11 Questions for the lead
- **Q78-1.** R75-R77 are not in this session or the repository. Does anything in them still bind (R77 H1's
  wording in particular)? Please have them recorded, or say that R78 stands alone.
- **Q78-2.** Item 7: marker yes, leaving the screen when the recorded speed is no longer the marker's speed
  (14.6). Or: keep it drawn in C6 with its speed label; or no marker. I recommend the first.
- **Q78-3.** FAIL red #FF665E is 6.75:1 on the background and 5.87:1 on the surface; the guard is 7:1. Proposed:
  7:1 stays for every other text colour; FAIL-red text is allowed only at 28 px or more, guard 5.8:1; small
  text beside it stays #F3F6F8. Or a lighter red of your choice that reaches 7:1.
- **Q78-4.** May `make host-test` run the page's script under nodejs (present here, v18.19.1), failing, not
  skipping, when nodejs is missing? Otherwise the frame tests are a separate evidence script, as before.
- **Q78-5.** The trace holds states R78 does not name: ready, waiting to send, short replies from the motor and
  lidar devices (together about 2.5% of the time, slivers of a pixel in the window). I will not draw them as Running.
  Proposed: a fifth, quiet class "Brief waits (ready, device calls)" at half height in #ACBAC7, named in the
  legend. Or leave them undrawn.
- **Q78-6.** R68's labels: "in emulation" in the premise line and "QNX kernel trace" in the trace title on the
  main view; the full source labels, hashes and the assumption list in the Evidence panel. Enough?

### 14.12 Not covered, and UNVERIFIED
- How the page looks, and how playback feels, in a browser: UNVERIFIED here (no browser); it is what the lead's
  screenshot check is for. Text widths depend on the viewing machine's system font.
- Everything the page shows is one recorded run in emulation, under the assumptions the Evidence panel lists.
- Mistake while planning: my first reading of C7's section took the `simd.C7-replay` section (a pattern without
  an end anchor); caught by its `mode=replay` field and redone with the lab's own parser. The numbers above are
  from the live section.

## 15. R81: the page rebuilt to docs/design/hero-design.md (plan, posted for the lead's OK)
Status: plan only; no code for R81 is written. Base `94367d9`. Read: docs/CONTEXT.md version 3 (section 4), and
docs/design/hero-design.md whole, the lead amendments (A1-A10 below) first. "Spec 3" means the spec's section 3.

### 15.1 Answers owed and facts found
| # | Fact | Source | Consequence |
|---|---|---|---|
| G1 | **T1-5: the sentence is the checker's own.** `checker/report.py` line 11 holds it (`SCOPE`), line 74 adds it to every PASS sentence of a rule; the frozen rules document says the same (docs/checker-rules.md line 248). The page adds nothing: it prints each rule's sentence from the checker's JSON. C7.json has it once (K4), C6.json three times. | `grep -n -E 'No rule broken\|SCOPE' checker/report.py`; `grep -c 'No rule broken'` on both JSON files -> 1, 3 | Shown verbatim, in the evidence panel only, as R81 says. For the lead: the checker's per-rule PASS sentence speaks of "this run" on a row whose other rules FAIL. No checker change is made. |
| G2 | The checker's sentences and assumption names hold the word "tick" ("at tick 594", "tick length"). | the two JSON files | They are shown verbatim in the evidence panel only, under the one definition "one cycle = one 10 ms simd tick". The main view never prints a checker sentence; it uses the spec's phrases with the checker's numbers. |
| G3 | The token table's ratios recompute to the spec's two decimals (for example coral 9.51 / 8.55, instrument line 7.58 / 6.81). A8's lane-line colour #6B5E2E has 3.01 / 2.71. | the contrast function of tests/host/test_hero_page.py | The page's colours are the ten tokens and #6B5E2E, and nothing else. R78's red #FF836E goes. |
| G4 | The spec's projection (union of recorded positions of both runs, 0.5 m at each end) is -1.10 m .. 9.50 m: 104.9 px per metre in the single view, 85.3 in the stacked one. The robot's 0.60 m is 63 px; the 1.03 m gap at cycle 510 is 108 px; C6's final 0.12 m is 13 px. | TRACE `x_um` of both rows, person at 9.00 m | The whole aisle is in view at one fixed scale, as the spec rules. The robot is drawn where it is, not where a mock-up put it (Q81-6). |
| G5 | The lidar's reported range is in every TRACE line. It is 10000 mm (the lidar's maximum, nothing in range) until cycle 301, and lags the true range by 2 cycles after: at cycle 510 it says 1070 mm while the gap is 1030 mm. Cycles 0 and 1 have no valid reading. | TRACE fields `range_rep_mm`, `rep_valid` | The beam's end line is drawn where the record says: 0.04 m beyond the person's boundary at cycle 510. With 10.00 m reported the end lies outside the view (Q81-3). |
| G6 | Trace window, spec 4: 30 cycles at 52 px. Displayed cycle 510 gives the window 500..530; the flags of 506, 510, 514, 515 stand at x = 600, 808, 1016, 1068. | arithmetic on the spec's rule | Four labels of about 200 px fit two tracks only by placing them in turn; the spec's fallback applies when they do not. |
| G7 | This machine cannot measure text. | no browser, no font tool | Every "does it fit" and "does a line cross it" check uses an estimated width: characters x 0.60 em (prose), x 0.62 em (numeric stack). Real fonts differ: the look stays UNVERIFIED until the screenshots. |
| G8 | The run records `sdp_version_owner=8.0.5` and `accelerator=tcg`. | the run's `env.txt` | The footer's "QNX 8.0" and "TCG" come from the record; a missing value prints "Version not recorded". |

### 15.2 How it is built
- `host/hero_page.py` keeps its inputs, its refusals and R67's rule. The data block (format 3) gains per cycle the
  lidar's reported range and validity, and per row the event list with stable ids, the caption state table, the
  results metrics and the endpoint. The spec's rectangles become one table of named regions in the generator.
- The page's script turns (view, mode, cycle) into **one display list**: every text, line, rectangle and polygon
  with its region, position, size and colour token. Drawing is a plain serialisation of that list into one
  1920x1080 SVG; buttons are HTML at the spec's rectangles. No CSS transition or animation exists in the file (the
  spec's optional 120 ms panel fade is not used). The display list is what the tests read.
- Views: Single, Both, Results (reached when playback reaches the last cycle, or from the evidence panel;
  scrubbing leaves it for Both at the chosen cycle), and the evidence panel over the upper composition.
- The time rule is R78's, unchanged: at cycle k only what was recorded up to the end of cycle k; the trace right of
  the playhead is an empty bed "Not yet replayed". Results and the evidence panel are the whole-run views.

### 15.3 Spec section -> generator -> tests
| Spec part | Generator and script | Tests (`make hero-test` unless marked H = host-test) |
|---|---|---|
| 2 tokens, pairs | the palette: ten tokens + A8's lane colour; text only in primary, secondary, cyan, coral, green, amber on canvas or surface; canvas text on the five inverse fills | H: palette equals the table; every listed pair >= 7:1, the spec's ratios to two decimals; instrument line and scenery never a text colour. Every text item of every sampled frame names a permitted (text, background) pair |
| 2 typography, spacing | the sizes 20, 24, 28, 32, 56, 72 only; the two font stacks; tabular figures; control height >= 56 | H: no size outside that set, none under 20. Display list: key measurements (speed, gap, seconds, results metrics) at 56; verdict at 72; every control rectangle >= 56 high |
| 3 single-run layout | the region table; header, tabs, readouts, scene bands | every item of every cycle inside its region's rectangle (text by estimated width); the table itself equals the spec's numbers (a literal copy in the test) |
| 3 scene geometry | one projection from the union of both rows' positions, x = 96..1208 (single), 96..1000 (stacked); fixed for the whole replay | robot front, rear, person boundary, bracket ends at the projected recorded values at every cycle, all modes; same projection in both stacked scenes and in the results cards |
| 3 stacked layout | Both view regions; readout columns; shared event list (8 rows, tagged Slow / Normal); paired lanes on one axis | regions; both scenes same scale and robot height; both lanes same x mapping and window; one master cycle; event rows carry their run |
| 3 Results | cards from the checker's whole-run result; endpoints labelled with their own cycle; metrics; common trace window; "Run endpoints" | shown only at the last cycle or on request; verdict word = the checker's worst rule verdict; "No contact" for a run without contact, never a speed of zero; window = the decisive events of both runs, two cycles of context, one scale; scrubbing returns to Both |
| 4 caption, checker callout | caption state per cycle by the spec's priority (contact, stopped, braking, waiting, person, cruising), each from records (15.4); callout = the checker's latest finding at or before k, coral outline only then; "Checking recorded motion" before | the state at every cycle recomputed from the evidence files; no verdict word in Single or Both; the callout's cycles are the checker's (510, 594) |
| 4 value plate, bracket | plate 288x104 over the robot, clamped; bracket at y=560, value plate below it, min 240 px; "<0.01" and "Overlap" rules | plate inside the annotation band at every cycle; bracket ends = boundaries; the plate never under the line; formatting rules on made-up values |
| 4 marker | R78 item 7's logic unchanged (fixed, from the checker's K2 report, speed condition); label "Brake by here · 2.00 m/s", second line "Boundary crossed" from the checker's first break | the existing tests kept: `rules.k2` on the row cut after each cycle, and the margin from the rules document; label placement left, right, short form: no overlap with the speed plate |
| 4 event list | the spec's fixed phrases; latest four (eight in Both); order by cycle then id | rows = events with cycle <= k, the last four; seeking back removes later rows |
| 4 kernel lane | the five encodings; true widths (no minimum width; A5 keeps the brief-wait class); cycle ticks on a wait; hatching only for no coverage; window = floor(k/10)x10 - 10, 30 cycles | lane rectangles = the aligned intervals cut at the end of cycle k, every sampled cycle; class geometry (full height, middle third, 3 px stroke); the window rule at every cycle; nothing right of the playhead |
| 4 flags | symbols per kind; plates on two tracks (one per lane in Both) placed in time order; a label that does not fit is dropped, its tick stays | each flag from its cycle on; plates never overlap (12 px apart), never leave the panel; every tick kept |
| 4 controls, keys | rectangles as listed; "1x recorded", "0.25x", "0.05x"; scrubber marks by the time rule, clusters; keys of the spec and A7 | the tick-at-millisecond tests kept; Shift+arrows, Home, End; marks <= k |
| 5 motion contract | 0 ms everywhere; a cycle is one coherent frame | H: no `transition`, `animation`, `@keyframes`, timers other than the animation frame. Backward pass and jumps give the same display list |
| A1 lidar | wedge at 16% opacity from the front to front + reported range, dashed centre line, solid end line; none without a valid reading | **end line x = projection of (front + reported range) at every cycle**; no beam at cycles 0 and 1; state line "Lidar reports N.NN m" equals the record |
| A2, A3, A4 | "Braking: on/off" from the recorded speed; seconds = cycle x 10 ms "s simulated"; footer text | braking on from the first slower cycle (C7 515, C6 500); footer literal; the panel states the origin |
| A6 demo, addition 4 | schedule = a 2 s title card, then R78 item 5; label "Demo sequence" in the controls; the card says "Title card" | the card holds the first cycle for 2000 ms and exists only in demo; the R78 table shifted by 2000 ms; holds never advance |
| A8 scenery | static artwork inside the physical scene band only | no scenery item outside 72,368,1160,160 (or the stacked bodies); none changes with the cycle |
| Addition 1 | in the slow-log single view, C6's robot at the same cycle as an instrument-line outline; fixed legend entry "Normal-log run, same cycle" | outline x = C6's recorded front at every cycle; absent in every other view; only when 14.1's conditions for a comparison hold |
| Addition 2 | the sentence, 20 px, in the trace panel (Q81-2) | literal text; inside the panel; no line within 8 px |
| Addition 3 | Results: recorded speeds of both runs over one cycle range, as step lines (a value per cycle, no smoothing), marks for log request, rule broken, braking start (Q81-1) | each plotted point = the recorded speed; marks at 499, 500 (C6) and 506, 510, 515 (C7) |
| Acceptance checks | the frames the spec lists, plus made-up rows: INCONCLUSIVE, missing values, a tiny gap, dense events | regions, pairs, 20 px, and **no line within 8 px of a text box** (its own plate edge excepted), on every one of them and on every 10th cycle of each mode |
Kept unchanged in host-test: determinism, the verdicts are the checker's, the lane only when the records agree,
the refusals, the comparison wording, the forbidden words (with "tick" added for the main view). The Tier 1 tests of
layout, palette and labels are rewritten, reason R81. Red: the new tests on the page of `e174fe0`.

### 15.4 Words on the main view (please approve; all else is in the spec)
| Where | Text | When (from records) |
|---|---|---|
| Headline | "The robot approaches." | moving, no person yet |
| Headline, new | "The run begins." | before the robot first moves |
| Headline | "A person enters the aisle." | from the person's cycle |
| Headline | "A log reply stalls the controller." | a traced wait of the control thread on its log write covers the cycle |
| Headline | "The log reply arrives." | the reply's cycle |
| Headline | "Braking starts too late." / "The robot begins braking." | from the braking cycle; "too late" only if the checker's K2 broke at or before it |
| Headline | "The robot makes contact." | the contact cycle |
| Headline | "The robot stops before the person." / "The robot stops." | recorded speed 0 after moving; "before the person" only without contact |
| Explanation | "The robot keeps moving while the controller waits." | waiting and speed above 0; otherwise one plain line of the same kind per state |
| Checker callout | "Stopping-distance rule broken" (K2), "No-contact rule broken" (K1), "Checking recorded motion" | the checker's cycles |
| Event, new | "Log requested and answered" | a log write replied in its own cycle (C6) |
| Both, headline | "Same controller. Only the log device differs." | always (14.1); the explanation line carries 14.1's clauses from their cycles |
| Results | "Two log devices. Two outcomes." and "Judged from recorded motion" | only if the checker's results are one FAIL and one PASS; otherwise "Results of the recorded runs" |

### 15.5 Where the spec is silent or cannot be met to the letter (my default in each; say if wrong)
- **Q81-1, the speed chart (addition 3).** The Results grid has no room for it. Proposed: the row y=248..656
  becomes three columns of 592 px: slow-log card, normal-log card, chart at x=1280. Inside a card: verdict (72 px)
  as specified; the two metrics side by side (260 px each); below them the endpoint scene (240 px) and the event
  rows (280 px, 20/28). The chart shows the cycles from 20 before the first decisive event to 20 after the later
  standstill.
- **Q81-2, the REPLY-blocked sentence (addition 2).** The single-run trace panel has no free line under the axis.
  Proposed: legend, flag tracks, lane and axis move up by 4 to 16 px and the sentence takes y=908..936. In Both and
  Results the panel is full; the sentence is then in the evidence panel only.
- **Q81-3, the beam when nothing is in range.** The record then says 10.00 m and the end is outside the view.
  Proposed: the wedge is cut at the scene's edge, no end line is drawn, and the state line reads "Lidar reports
  10.00 m (its maximum)". Cycles without a valid reading: no beam, "Lidar: no reading".
- **Q81-4, the opening frame.** The page opens paused on the first row's checker cycle (510), as the spec says.
  Play goes on from the displayed cycle; Home goes to the first cycle; in the opening frame, before anything else
  is pressed, Play starts from the first cycle ("Replay from start" is then the button's label).
- **Q81-5, Results from a single-run view.** Reaching the last cycle shows Results with both cards in every mode.
  (R78's reading, one strip in a single-row mode, goes with the strips.)
- **Q81-6, the scale.** By the spec's own projection rule the whole 10.6 m are in view (G4). If the lead's mock-up
  shows a closer view, the rule and the mock-up differ; I follow the rule.
- **Q81-7, the robot's "static shaded faces" (A8).** A second tone of cyan would be a colour outside the table.
  Proposed: the faces are marked with 2 px canvas-colour lines on the cyan body, no new colour.
- **Q81-8, metrics of a run with contact.** C7: "CONTACT SPEED · m/s" 0.40 (the checker's K1 number) and, in the
  gap field, "Contact · cycle 594" at 24 px instead of a number. C6: "MINIMUM GAP · m" 0.12 (the smallest recorded
  gap, required by a test to equal the checker's final gap) and "No contact".
- The address fragment becomes `#row=C7&cycle=510`.

### 15.6 Sequence
1. This plan, committed. **Stop for the lead's OK.**
2. Tests and the made-up rows; the generator and the script; `make host-test`, `make hero-test`; A5 alone, read;
   commit. Then, from fresh clones as in R78: red on `e174fe0`'s page, green, mutants of the new rules (among them
   the beam's end, a line through a text box, a text pair outside the table, a transition, a lane minimum width),
   determinism twice and from a second clone; commit the records and a stop note. **Stop for the lead's screenshot
   check.** No push. `docs/evidence/T-05/r78-*` stay as the records of Tier 1.

### 15.7 UNVERIFIED, and what this plan cannot promise
- The look. Every fit and clearance check rests on estimated text widths (G7); a font wider than the estimate can
  still overflow a region or touch a line on the real page.
- The spec's acceptance list asks for the supported system-font fallbacks: not checkable here.
- R78's red #FF836E and the test that derives it go with R78's palette; the spec's coral #FF9B8A takes its place.

## 16. R82: polish after the lead's screenshot check (plan, committed before the code)
The look was accepted (the lead's check: Chrome, 1920x1080, 12 frames, E, D). What follows changes six things and
nothing else on the page. Order of work this time: the tests first, run red on the page of `e1c81d1`, then the
generator.

| Item | In `host/hero_page.py` (the page's script) | Test (tests/hero/test_hero_frames.py, class `TestR82Polish`) |
|---|---|---|
| P1 | The outline: stroke "line", 2 px, dashed; its base 28 px above the robot's base; the same x from C6's recorded position. The far lane line of the single view is drawn at that height (it was 10 px above the base), so the outline stands on it. The legend sample is dashed the same way. | at every cycle: dashed, 2 px, base = robot's base - 28, x from C6's record; the far lane line at the outline's base; the sample's dash equals the outline's |
| P2 | One canvas-colour horizontal line a quarter of the body's height from its top; a 3 px primary line on the body's front edge, its right side at the recorded front. | one face line per robot, horizontal, at a quarter; no vertical canvas line; the front-edge line ends exactly at the recorded front, in every view |
| P3 | Shelf units as filled shapes (two uprights, boards, a few item blocks), fill "scenery" only, no stroke; in the physical band (single) or the scene (stacked). | no scenery shape is an unfilled outline; no scenery-colour line; at least two item blocks per unit, each inside its unit; band limits (the existing test) |
| P4 | Results: both endpoint scenes on one projection, person - 1.50 m .. person + 0.30 m over the scene's 240 px; under each a 20 px caption "Close-up · last 1.5 m"; a bracket from the recorded front to the person when there is a gap, a mark and the word "Contact" when the run recorded a contact. | fronts and person on that projection for both rows; the caption twice, 20 px, under its scene; bracket only for the row with a gap, "Contact" only for the row whose record has a contact |
| P5 | The callout's two lines centred in y=104..232. | at every cycle: the middle of the two text boxes within 1 px of y=168; 8 px to the box's edges |
| P6 | The event list's last row is highlighted only while its cycle is inside the current trace window (the rule the flags use: window start <= cycle < window end); otherwise every row is secondary text, no bar. | at every cycle of the three views, against the window worked out in the test; C7 at cycle 100: no highlight; at 510: highlight |

Three readings of mine (say if wrong):
- **P1, "the far lane line, about 28 px above the robot's base".** On the page of `e1c81d1` the far lane line is 10 px
  above the base. I move that line (and the floor band's far edge) up to 28 px in the single view rather than float
  the outline above the floor. The stacked view has no outline and keeps its floor.
- **P2, "keep the white front-edge line".** The page of `e1c81d1` draws no such line on the robot; what looked like
  one at cycle 510 was probably the outline's right edge, 15 px ahead of the robot. I add a real one (primary
  colour, at the recorded front), so that it is there whatever was seen.
- **P4, rows without one common person position** (none in the recorded run; made-up data only): the close-up cannot
  be defined, so the scenes keep the whole-aisle projection and get no caption.

Existing tests changed, each for the reason "R82": the Results projection (P4) and nothing else by intent; any
other that turns red is reported with its reason.
Host test (`tests/host/test_hero_page.py`): the data block's close-up extent is the person's position less 1.50 m
and plus 0.30 m, and absent when the rows' persons differ.
Record: `docs/evidence/T-05/r82_redgreen.py` (fresh clones under `build/r82/`): red = the new tests on the page of
`e1c81d1`; green; mutants for P1..P6 and the 27 mutants of R81 again on the new page; determinism twice and from a
second clone. Then `make host-test`, `make hero-test`, A5 alone and read, commit.
Then the close: `acceptance-checks.sh` (plain shell; `make host-test`, `make hero-test`, the page regenerated and
compared, the named runs) with its output committed, and `report.md`. Stop before any push.
UNVERIFIED after R82 until seen again: the six changes in a browser.

## 17. R83: final polish (brief plan, committed before the code; R83 says to go without waiting)
Tests first in `tests/hero/test_hero_frames.py` (class `TestR83Polish`, one test per item where the display list
shows it) and `tests/host/test_hero_page.py` (the CSS items: 2, 13, the type sizes and weights), red on the page of
`6d4be9a`, then the generator. How each row of pixels is read (a text row "y, h" with a line height: the baseline
is y + (h - size)/2 + 0.8 x size, rounded to a whole pixel):

| Item | Reading and numbers |
|---|---|
| 1 | Single: robot rect 416..520, person from 376 (body and head together 144 px) to 520; stacked: robot 88, person 112 above the floor at top+152, so the person's top is 40 px under the scene's top and 13 px under the run label. The outline's box is the robot's, 28 px higher. The beam, the marker and the face line follow the new heights. |
| 2 | CSS rectangles as ruled; the drawn scrubber line and the slider run from x=616 to 1252 (the slider's box 604..1264, 12 px for the thumb's radius at each end). |
| 3 | As ruled. Flag text of 22 px with its baseline 19 px under the row's top in the paired view (20 px in the single view): the only place where the 8 px rule needs a choice; the rows themselves stay as ruled. The axis text no longer needs its exception from the clearance test. |
| 4 | Baselines y=140 (40 px) and y=183 (24 px). 40 px is used for this headline only. |
| 5 | 22 px is used for flag labels only; weight 600 is a new class; the width estimate treats 600 and 650 as bold (the wider guess). Sleeping stroke and axis text are already as ruled; tests pin them. |
| 6 | Dash "10 8" for the normal-log line and its key; each chart mark gets stroke "surface" 2 px. |
| 7 | Stroke "line" 1 px. |
| 8 | The label's plate is as wide as its text plus 16 px. Wanted place: its text starts at the marker's x (clamped into 72..1232). If that is within 16 px of the speed plate, it goes to the nearer side of the plate, 16 px from it, where it fits; the short label "Brake by here" if the long one fits on neither side; no label if neither fits. |
| 9 | Value, 12 px, unit: this group's middle is the bracket's midpoint (the person's boundary when there is overlap); moved only as far as needed to stay in 72..1232. The invisible plate keeps its 240 px minimum. |
| 10 | Baselines y=152 (20 px label) and y=192 (28 px message), x=1304; rx=8. R82's centring test still holds (the middle of the two text boxes is y=167). |
| 11, 12 | As ruled. |
| 13 | CSS on the three tab buttons: one outline (2 px, radius 8 px at the outer corners only), 1 px dividers at the left edges of the second and third. With one row only, the single button keeps a full outline. |

`docs/design/hero-design.md`: a new amendment block (A11) with these numbers. Record: `r83_redgreen.py` (red on
`6d4be9a`, green, R83's mutants, R82's 16 and R81's 27 again with their anchors carried over where R83 changed the
line), determinism. `acceptance-checks.sh` then names the R83 record in place of R82's (reason: the generator
changed), is run again, and its output committed; `report.md` gets an R83 section. Stop before any push.

# T-05 stop after R81: for the lead's screenshot check

Builder: Fable 5.2 / high. The page is rebuilt to docs/design/hero-design.md with the lead's amendments, R81's four
additions and the answers on plan `9991831`. Commits (local, not pushed): `ead3696` (the page, its tests, the rulings
in plan.md), `be5d70b` (a harness fix), and the commit that carries this note and the records.

**The page has still never been seen in a browser.** This machine has none. Every "it fits" and "no line touches
it" below rests on estimated text widths (accepted by the lead; the screenshots are the measurement). How it looks
is **UNVERIFIED**.

## What to open
`docs/evidence/T-05/hero/hero.html` (344 313 bytes, sha256 `e3c36a35...8f80d`), full screen at 1920x1080, 100% zoom.
It opens paused on cycle 510 with the button "Replay from start".
Keys: space, arrows (Shift: ten cycles), Home, End, `F` the checker's cycle, `7` / `6` / `B`, `D` demo, `E` evidence.
A frame opens by its address, for example `hero.html#row=C7&cycle=510`.

| Address or key | On it, by the tests |
|---|---|
| (no address) | cycle 510, "A log reply stalls the controller.", callout "CHECKER · CYCLE 510 / Stopping-distance rule broken", speed 2.00, gap 1.03, "Lidar reports 1.07 m", marker "Brake by here · 2.00 m/s / Boundary crossed", the other run's outline ahead of the robot |
| `#row=C7&cycle=300`, `505`, `506`, `514`, `515` | person enters; cruising; log request; reply ("The controller waited 8 cycles · 80 ms of simulated time."); "Braking starts too late." |
| `#row=C7&cycle=594`, `595` | contact: gap readout "OVERLAP · m", "<0.01"; then "The robot stops." |
| `#row=C7&cycle=100` | nothing in range: the beam cut at the scene's edge, "Lidar: nothing in range (reads its 10.00 m maximum)" |
| `#row=C6&cycle=499`, `500`, `700` | marker shown at 499, gone from 500; "The robot stops before the person.", gap 0.12 |
| `#row=both&cycle=515` | two scenes on one scale, readout columns, eight events tagged Slow / Normal, paired lanes |
| `#row=both&cycle=700&view=results` | "Two log devices. Two outcomes.", FAIL and PASS cards, the speed chart, the trace window 497 to 527 |
| `D` | a 2 s title card on cycle 0, then the demo; "Demo sequence" in the controls; Results at the end |
| `E` | the evidence panel over the upper stage |

## Where I most expect a problem
1. **Any text wider than its estimate.** Closest calls: the headline "Two log devices. Two outcomes." (estimated 944
   px of 1208), the nothing-in-range lidar line (492 of 592), stacked event messages (295 of 312), "CONTACT SPEED ·
   m/s" (233 of 260), the "Replay from start" label on two lines in a 112 px button.
2. **Flag labels disappear when they would collide.** Two tracks hold at most two labels side by side; a third
   keeps its tick but loses its label (at cycle 515: "Log reply · 514"). The checker's label wins. Say if another
   priority is wanted.
3. **The lane's short intervals.** By the spec there is no minimum width: a running burst is about 0.2 px at 52 px
   per cycle and may not show at all. Only the waits and the sleeping line are sure to be visible.
4. **The scenery and the figures are my drawing:** a floor band, two dashed lane lines, three shelf outlines, a
   robot body with two canvas-colour face lines, a person as a block and a head.
5. **The scale.** The whole 10.6 m is in view (104.9 px per metre): the robot is 63 px long, C6's final 0.12 m is
   13 px.

## What was built against the spec
- One display list per (view, mode, cycle), drawn as one SVG; controls are HTML buttons at the spec's rectangles
  with a 4 px cyan focus outline. No transition and no animation anywhere in the file.
- Tokens: the ten colours of the table and A8's #6B5E2E; 17 text pairs, each at least 7:1 (a test recomputes the
  table's ratios to two decimals). Type sizes 20, 24, 28, 32, 56, 72 only.
- A1 the beam; A2 braking from the recorded speed; A3 "s simulated"; A4 the footer; A5 brief waits; A6 the demo
  with its label; A7 the keys; A8 scenery; A9 "cycle".
- Additions: (1) the other run's outline with its legend line; (2) the REPLY-blocked sentence under the lane in the
  single view (Q81-2), in the evidence panel in every view; (3) the speed chart in Results (Q81-1); (4) the title
  card, in the demo only, holding cycle 0.
- T1-5: the checker's sentences are word for word in the evidence panel only. Open bug B-T05-01 is in plan.md.

## Evidence
| What | File | Result |
|---|---|---|
| Red, green, mutants, determinism, fresh clones of `be5d70b` | `r81_redgreen.py`, `r81-redgreen.txt` | exit 0; 53 CHECK PASS, 0 CHECK FAIL |
| Red on the page before R81 (`e174fe0`) | same, section RED | 10 items, every listed test fails or errors (17 tests) |
| Mutants of `host/hero_page.py` | same, section MUTANTS | 27 of 27 caught by their named test |
| Determinism | same, last section | twice and from a second clone: identical to the committed page |
| The suites at `be5d70b` | `r81-tests.txt` | `hero-test: PASS (38 tests, 0 skipped)`; `host-test: PASS (841 tests, 0 skipped)` |
| The script's first two runs | `r81-redgreen-run1.txt`, `r81-redgreen-run2.txt` | exit 1 each (below) |

What the red shows: most red tests end in an error, because the old page has no display list to read; the record
prints FAIL or ERROR and the reason for each. The ones that show the old page itself: its palette and its 12 text
pairs against the table's 17, sizes outside the spec's set, a transition in its CSS, and no evidence-panel wording
of the new kind. The mutants are the stronger evidence that each test can fail: among them a beam 3 px off, a beam
without a reading, a line under the headline, a text in the instrument-line colour, an 18 px text, a transition, a
lane minimum width, two stacked scenes on different scales, a verdict word that is not the checker's, a contact
speed of zero, a smoothed chart, a title card that advances the cycle, "Tick" in the clock.

## Deviations from the spec's pixel rows and from the plan
Each row change is there to keep 8 px between text and lines, or to make room the spec did not leave.
1. **Readouts:** the rows sit 12 px higher than the spec's, to fit a second state line: "Braking: off" under the
   speed, and the lidar line across the full 592 px (the lead's nothing-in-range wording does not fit a 284 px field).
2. **Single-run trace panel (Q81-2):** legend at y=732, flag tracks at y=760 and y=788, lane at y=824, axis labels
   at baseline 900, the REPLY-blocked sentence at baseline 928.
3. **Paired lanes:** 36 px high at y=802 and y=884 (the spec: 40 px at 808 and 888), and the cursor's triangle sits
   inside the lane. With the spec's rows the axis labels are 2 px under the lower lane.
4. **Paired-lane axis labels** are in the bottom 24 px of the panel, as the spec says, so they are within 8 px of
   the panel's own border. The clearance test excepts exactly that.
5. **"All events" is 40 px high and "Evidence · E" 28 px:** the spec gives them a 32 px row and the 28 px footer,
   under its own 56 px minimum for controls.
6. **"Recorded positions · schematic" and the outline's legend** are at the left of the distance band, not in the
   annotation band: the speed plate and the marker label travel through the whole annotation band.
7. **No leader line** from the speed plate to the robot (the spec calls it optional).
8. **No simd lane.** The spec draws the controller's lane only. The card's scope 3 named a simd lane and R78 kept
   one; it is gone with R81. Say if it should return.
9. **R78's bracket "8 ticks · 80 ms" is gone from the trace** (the spec allows no text at an interval). The wait's
   length is in the caption at the reply cycle and in the event's detail.
10. **Trace flags also for person, contact and stopped** (the spec's symbol list), not only R78's four.
11. **Text widths:** per character class (0.30 to 0.90 em; the numeric stack 0.61 em), not the flat 0.60 em of plan
    15.1 G7, which made the lead's lidar line "not fit" a row it very likely fits.
12. **An INCONCLUSIVE row** gets the spec's two wide cards and no chart: the word at 72 px does not fit a 592 px
    card by the estimate. Tested on made-up data; no such row exists in the recorded run.
13. **Order of work:** the generator and the script were written before the test files, as in Tier 1. The red was
    run afterwards on the old page, and 27 mutants show the tests failing on the new one.

## UNVERIFIED
- The page's look, in any browser. Real text widths, on any machine's system fonts.
- That the invisible slider lies exactly over the drawn scrubber; that focus outlines look as intended.
- Playback on a real screen (the tests drive the clock with made-up frame times).
- nodejs v18.19.1 only.

## Mistakes this round
- `r81_redgreen.py` needed three runs. Run 1 (`ead3696`): my harness stopped on the old page, which has no
  title-card function, so the frame tests could not set up there and 8 red checks failed; fixed in `be5d70b`.
  Run 2: the script required the old page to pass the backward-scrubbing test, as R78's record had shown; under
  this card's harness the old page fails it for a harness reason (one element per row, no longer dropped on a
  mode change). The script now prints that state without judging it. All three records are committed.
- The harness lost the end of a large output by exiting right after writing to a pipe; it now writes the selected
  lists to a file.
- The event list sorted events of one cycle by their id as text, which put "e10" before "e9" (the checker's line
  before the contact it judges). Found by the event-list test; fixed before the first commit.
- Wrong expectations of mine in new tests, corrected to what the program rightly does, each for a stated reason:
  a guess at the number of flag plates (174, not over 300); a count of made-up events (9, not 10); a needle "k2_"
  that also matched the event kind's name; a pattern for "no string says tick" that ran across strings.
- Six clearance problems found by the new 8 px test in my first layout (legend samples, the outline's legend
  sample, the paired lanes) and fixed by moving rows (deviations 2 and 3).

## Next
On the lead's word after the screenshots: corrections in the same terminal. Still open on the card:
`acceptance-checks.sh` (runs `make host-test` and `make hero-test`), `report.md` (R75's deviation citing
`pre-run-3.txt`; the R74 refinement; B-T05-01; the mistakes lists of the three stop notes).

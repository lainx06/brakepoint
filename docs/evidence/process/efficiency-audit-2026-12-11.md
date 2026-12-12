# Loop efficiency audit (lead, 2026-12-11, R405)

## Measured (T-12b, from committed records and hand-off times)
| Item | Value | Source |
|---|---|---|
| Hand-offs / stops in T-12b | 15 / 8 | `_handoff/T-12b-*`, `docs/evidence/T-12b/stop-*.md` |
| Cycle, hand-off to hand-off, 2026-12-11 | 73, 108, 62 min | stop-14, 14b, 14c, 14d hand-off times |
| Full suite (host 2191 tests, serial) | 1 095.6 s = 18.3 min | `readout/suite-stop14c-run1-summary.txt` |
| Suite runs in the 108-min cycle | 2 (36 min) | stop-14c.md, Q-14c-4 |
| QEMU block C (TCG, `locks/accel`) | 179 s | run 23:07:43Z-23:10:42Z |
| NEXT prompt, mean | 297 words (14 NEXTs) | `next-113..126.txt` |
| Read at each compaction (R339) | CLAUDE.md 4 810 w + card 5 140 w + resume note 628 lines | `wc` |
| Avoidable stops today | 3 of 4 (14b: lead plan error; 14c: builder slips; 14d: lead guess) | stop notes |

## Why 100x is not possible (Amdahl's law)
A 100x faster cycle of 62 min is 37 s. Each of these fixed parts alone is longer than 37 s, and none can go without
breaking a rule the project rests on:
- the QNX block: 179 s of TCG emulation (TCG is locked; changing it changes every timing result and its assumptions);
- the full suite: 1 096 s serial; parallel at best divides by the machine's cores, and "the suite before every commit"
  (R317 item 8) stays;
- the builder writing a commit of 7-37 files: thousands of output tokens at the model's speed, minutes;
- the lead reading the stop note and checking it in the mirror, and the owner's commit: minutes.
Even with the lead, the owner and every stop at zero cost, a cycle with one suite run is at least about 20 min: at most
3x. The honest ceiling is about 2-3x per cycle, plus fewer cycles.

## What R405 changes, and the expected gain (estimates, UNVERIFIED until measured)
| Change | Saves |
|---|---|
| Two-tier stops (R405 item 1): about half of the stops become notes | ~4 cycles a card, ~1 h each |
| Fast tests first (item 4): a failure found in seconds, not after 18 min | ~18 min on each failed suite run |
| NEXT 297 -> ~100 words; resume `NOW` <= 60 lines (items 2, 3) | fewer compactions and shorter re-reads |
| Block listed at its stop; build and block one command (item 5, R317 item 2) | one owner hop per block |
| The lead checks predictions in the mirror (item 5) | stops like 14d |
| P-02 `install-ruling.sh` (item 6) | 6-8 owner commands per ruling -> 1 |
| S-03 parallel suite (item 6) | up to ~13 of 18 min per commit, if 4+ cores and the tests allow |
Together: roughly 2x on the rest of the project, with every check kept.

## Above 3x: the ceiling, with the parts that remain (added the same evening)
The 3x above holds for one cycle with a serial suite. The project's speed is (time per cycle) x (number of cycles) /
(cycles that can run at once), so three levers multiply:
| Lever | Best case | Bound by |
|---|---|---|
| Time per cycle | 62-108 -> ~35 min: 1.8-3x | builder's work ~25 min a step (step 14: ~45 min, 18 of it suite) |
| Number of cycles | 15 hand-offs a card -> 6-8: ~2x | R405's notes; NEXTs running several steps to one stop |
| Cycles at once | 1 -> 2 off the critical path: <= 2x | one QEMU at a time; cores; one owner relays both |
The suite falls from 18 to about 5 min only with S-03. Product: about 4-6x in practice, about 10x at most. 100x is ruled
out by the critical path alone: the checker freeze,
the baseline, the judged runs and the numbers in the README must come one after another, each with at least one
builder step (about 25 min) and one suite run, and the QNX blocks one at a time; parallel sessions do not shorten
that chain.

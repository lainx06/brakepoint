# SP-01 stop 3: R255 applied; sections 9-14 drafted; the traceability table completed

Builder: Opus 5.5 / xhigh, the same session as stop 2 (NEXT.md number 8; no compaction). Spec: `docs/spec-v1.md`,
SHA-256 `738bbf56f89559ed1768dccbf432a251d6a568e04ebab2ffbc600e050c60e1fe`, line references now read at `19158a1` (moved
from `5155eb0`: among the files the spec cites with line numbers, only `docs/tasks/SP-01.md` changed between the two,
by lines appended and none removed, `git diff 5155eb0 19158a1 -- docs/tasks/SP-01.md`). This stop changes only
`docs/spec-v1.md` and files under `docs/evidence/SP-01/`.

## Step 2: R255 applied
- The 29 `Ruling: pending` lines of sections 2-5 now read `Ruling: R255: ` followed by R255's table text, copied from
  the committed card by a script.
- D8.5's amendment line, read from the card's "Also ruled" list, is inserted right after D8.5's `Ruling: R253:` line:
  `Amended by R255 (D3.4): the REJECT line also carries pid=<n> after the tick.`
- Nothing else changed in sections 1-8. `scripts/ruling_diff.py R255 HEAD` compares those sections with HEAD by a line
  diff and allows only a pending line replaced by that decision's R255 text, or the one inserted line in the decision
  the ruling names: 29 equal, 1 insert, 0 problems. `scripts/ruling_redgreen.sh` shows it red twice (a changed ruling
  text, a changed amendment line, each exit 1) and green (exit 0); its whole output is `ruling-diff-stop3.txt`.

## Step 3: what is drafted
- **Section 9 (GUARD):** Facts; D9.1-D9.7, one per G1-G7, each "adopt as written" (G2 as "honour `w`"), restating the
  rulings of 2026-11-19 for an R number (R251 Q5); D9.8, found while drafting: the adapter's observations.
- **Section 10 (HAM and F8):** Facts; Requirement 10.A, the owner's install step exactly as S-01's card sets it; D10.1
  (F8 with HAM); D10.2 (F8 without HAM).
- **Section 11 (the report generator):** Facts; D11.1 (OI-7), D11.2 (OI-8), D11.3 (OI-9).
- **Section 12 (the secpol auditor):** Facts; D12.1 (in or out, and what it checks and can't).
- **Section 13 (lab_test):** Facts; D13.1 (O-S01-1).
- **Section 14 (candidates):** Facts; Requirement 14.A (candidates, never verdicts, R251 Q4); D14.1.
- **Traceability (item 15):** 66 rows, the 45 required and 21 extra; GUARD-G1..G7, OI-7..OI-9 and O-S01-1 now name
  the decision that answers each; five new rows (HAM-STEP, F8-HAM, GUARD-OBS, CAND-TEXT, CAND-ONLY). No section says
  "Drafted at stop" any more (`grep -n 'Drafted at stop' docs/spec-v1.md` prints nothing).
- A closing list "UNVERIFIED and not measured (stop 3)" after stop 2's.

## Decisions ready for ruling (16), each "Ruling: pending" in the spec
| Decision | Proposed (one line; the spec gives the options, costs and evidence) |
|---|---|
| D9.1 G1 | (a) adopt: the mount prefix (D6.6), `/dev/lab` for GUARD rows |
| D9.2 G2 | (a) honour `w` in the 2D plant, GUARD's range read first; the 1D rule only if 2D is not merged |
| D9.3 G3 | (a) adopt: GUARD's stated environment (50 ms watchdog, 20 Hz deferred observations, uid check) |
| D9.4 G4 | (a) adopt: nine per-process rows; F5 and F8 not applicable |
| D9.5 G5 | (a) adopt: GUARD's allowances at their edges, with GUARD's own stopping model as the witness for those rows |
| D9.6 G6 | (a) adopt, plus: GUARD's source is built from the owner's clone and never committed here |
| D9.7 G7 | (a) adopt: verdicts from our plant records; GUARD's codes quoted beside them |
| D9.8 Adapter observations | (a) built only from our devices' replies, never from the scenario |
| D10.1 F8 with HAM | (a) a fault row armed by the runner, delivered by simd; HAM's settings in a hashed config file; K3, K4, K8 |
| D10.2 F8 without HAM | (a) F8 dropped from v1.0, with the reason; K8 does not exist |
| D11.1 OI-7 | (a) two lines: this run's record, and the previous run of the same source (`matrix_ctl_src_sha256`) |
| D11.2 OI-8 | (a) "fault mark(s)", R193's freeze sentence, and the plant sentence by the run's form (1D or 2D) |
| D11.3 OI-9 | (a) README and codelab steps: workspace project, copy the `.kev`, check name and SHA-256, open |
| D12.1 Auditor | (a) out of v1.0; (b) evidence-only beside K5 if S-02 shows libsecpolev works beside `tracelogger` |
| D13.1 lab_test | (c) a smoke test never quoted, plus a stricter progress fact in C4/C8 so a6 refuses a run whose known controller barely moved |
| D14.1 Contract text per candidate | (a) the earliest text that reaches each; C7 and C8 not testable under the timing gate |

## Points for the lead's attention
1. **D11.2 adds a third OI-8 fix:** the generator's fixed sentence calls the plant "one-dimensional"
   (`host/run_report.py:62-63`), which a 2D run would make false.
2. **D12.1:** the installed `secpol/secpolev.h` says monitoring allocates kernel trace buffers and can fail with
   `EBUSY` ("Trace system is busy"), so the auditor and `tracelogger` may not run together (UNVERIFIED). This is why
   (a) is proposed.
3. **D14.1:** C7 and C8 need a late plant, which the ruled timing gate (D4.3) turns INCONCLUSIVE, so they can never
   become a verdict. They are listed as untestable rather than left out.
4. **D9.8 and D9.6's added sentence** are additions to the 2026-11-19 GUARD rulings.
5. **D10.2 proposes dropping F8** if HAM can't be installed cleanly; the owner's install step (Requirement 10.A) comes
   first and decides the branch.

## Evidence made for this stop (all in `docs/evidence/SP-01/`)
- `scripts/ruling_diff.py`, `scripts/ruling_redgreen.sh` → `ruling-diff-stop3.txt` (exit 0), described above.
- `redgreen.sh` → `spec_check-stop3.txt` (A1's red/green, below).
- `suite-stop3.txt`: the full suite (below).

## spec_check on the draft (A1's red/green)
Command: `bash docs/evidence/SP-01/redgreen.sh` from the repository root; its whole output is `spec_check-stop3.txt`,
run at HEAD `19158a1` with this stop's files in the tree, uncommitted.
- **green:** exit 0, `spec_check: PASS`; every check PASS but FINAL (SKIP). TRACE-IDS `required=45 rows=66 extra=21`;
  BLOCK `decisions=82 pending=16`; WORDS `words=7 allowed=0`; PATH, PATH-LINE and PATH-STALE over 397 cited ranges with
  read-at `19158a1`.
- **red, a missing heading:** exit 1, `CHECK TRACE-HEADING FAIL`, no other check FAILs.
- **red, a bad path:** exit 1, `CHECK PATH FAIL`, no other check FAILs.
- FINAL is not run with `--final` yet: 16 rulings are pending. It runs at the close (A2).

## The suite
`make host-test`, then `make hero-test`, after every file above was final; the summary is `suite-stop3.txt` (full logs
under `build/sp01/`). The commit came in a separate step, after reading it.

## UNVERIFIED (from the spec's closing list for stop 3)
- Everything about GUARD beyond the lead's notes; the builder has not read GUARD's repository.
- HAM: not installed; Software Center's install list, HAM's restart time and its configuration are unread.
- libsecpolev: whether it loads in the image, runs beside `tracelogger`, and what its events hold.
- D11.1's previous-run lookup and D11.3 (b)'s project bundle: not built, not tried.
- lab_test's progress fact: not written. S-01's R1 recording has no committed serial log, so the red test needs a
  fixture section.
- Every candidate's outcome: only the pre-registered campaign decides.

## Mistakes this stop
- `ruling_diff.py`'s first try read the D8.5 amendment as the first backticked span of the "Also ruled" bullet
  (`Ruling: R253:`), not the line to add, and refused the correct insert. Caught in its first output; it now takes the
  bullet's last span, and both planted reds were run after the fix.
- D13.1's first draft planned a red test on "the committed R1 sections of S-01"; a listing showed R1's serial log is
  not committed. Reworded before the recorded runs.

## Hand-off (R250, R254)
After the commit, the owner types `! tools/loop/lead-sync.sh` in the builder's window and says "check" with the line
the builder gives: this file's committed path and SHA-256, the spec's SHA-256, and the compaction line.

# SP-01 stop 2: R253 applied; sections 2, 3, 4 and 5 drafted, ready for rulings

Builder: Opus 5.5 / xhigh, a fresh session (R254). Instruction: NEXT.md number 7. Spec: `docs/spec-v1.md`, SHA-256
`c059d04c20aeab0f5a0b5613e4add1261766c2adb73a74ea3a07ff52b8f4b187`, line references now read at `5155eb0` (the header's
commit moved from `a8af9bf`: between the two only `docs/tasks/SP-01.md` changed among the cited files, by 76 lines
appended after its line 150 and none removed (`git diff a8af9bf 5155eb0 -- docs/tasks/SP-01.md`), so every stop-1
citation reads the same lines). This stop changes only `docs/spec-v1.md` and files under
`docs/evidence/SP-01/`.

## Step 2: R253 applied
- The 37 `Ruling: pending` lines of sections 1, 6, 7 and 8 now read `Ruling: R253: ` followed by R253's table text,
  copied from the committed card by a script, not typed.
- D1.7's wording fix: "An optional key" became "A key" in option (a), which already said "Required in every 2D file,
  absent from every 1D file".
- Nothing else changed in those four sections. `python3 -I -B docs/evidence/SP-01/scripts/ruled_diff.py HEAD`, whose
  output is `ruled-diff-stop2.txt`, compares each section line by line with HEAD: 38 changed lines, 37 of them ruling
  lines each equal to R253's text, and the one D1.7 line, printed in full; exit 0.
- Outside those sections: the header (read-at commit; rulings applied), the traceability table (below), sections 2-5,
  and a new closing list "UNVERIFIED and not measured (stop 2)" after stop 1's.

## What is drafted
- **Section 2** (checker rules in 2D): Facts; D2.1-D2.11; Requirement 2.A (the calibration set and R196's withheld PASS).
- **Section 3** (K5 and K6): Facts; D3.1-D3.5.
- **Section 4** (the timing gate): Facts; D4.1-D4.9; Requirement 4.A (the assumption list). Stop 1's "Facts carried
  to stop 2" heading is replaced by D4.7, which holds R227's four rows.
- **Section 5** (doubts): Facts; D5.1-D5.4; Requirement 5.A (the v5 determinism claim, R253's D8.3/D8.5 text).
- **Traceability:** 61 rows (the 45 required and 16 extra). S01-2, R214-COND, S01-3, GATEA-G3 and GATEA-G5A now name
  the decision that answers them, not the section. Ten new rows name the carried items (R176's doubts and gate, R185,
  R188/R196, R192's policy, D1.6's note, D1.7's 1D question, D7.6's end, the determinism claim, F8).

## Decisions ready for ruling (29), each "Ruling: pending" in the spec
| Decision | Proposed (one line; the spec gives the options, costs and evidence) |
|---|---|
| D2.1 Precedence | (a) run gate, row gate, row-wide doubts (withhold PASS), timing gate per rule span, rule inputs, the rule, the witness's attribution line, run scope |
| D2.2 K1 in 2D | (a) footprint rectangle against the person circle, the checker's own geometry agreeing with CONTACT, as today |
| D2.3 K7 | (a) "No obstacle contact", applies only to 2D files with obstacles |
| D2.4 K2 in 2D | (a) three kinds of tick (judged, clear, behind); only-clear is PASS "the path never met the person"; all-behind stays INCONCLUSIVE; **the path is continued past the stop point** |
| D2.5 K3 in 2D | (a) the yaw rate must decay at the yaw limit too; v = 0 and w = 0 at the end |
| D2.6 K4 | (a) a job point (goal, or `D_job` from the person), excuses (F2, F3, F6, F7 above the controller, F8, contact), a start allowance `T0`, held task speed in cruise rows and before an excuse; mutant `quit-after-speed` |
| D2.7 D_job | (a) K2's envelope at task speed with half the brake, capped at the lidar range: 2.04 m at 2000 mm/s² |
| D2.8 F8 | (a) K4 to the crash, K3 to the restarted controller's first command, new K8 "Regains control" by the plant's own stopping time |
| D2.9 Witness policy | (a) latest legal brake on the delivered readings, in the checker's own model, which must first reproduce the row's TRACE |
| D2.10 After the end | (a) every rule judges 0 .. `ticks_total`; a per-rule table |
| D2.11 Margins | (a) one per distance or time rule in its own unit; none for K5, K6 or an INCONCLUSIVE |
| D3.1 K5 | (a) text unchanged; a lab-isolation check in calibration only (R231); not timing-gated |
| D3.2 Missing attribution | (a) withholds the PASS of the rule that needs it, never makes a FAIL |
| D3.3 What K6 counts | (a) motor SIZE, MAGIC, VERSION, VELOCITY, SEQ, YAW; log EMSGSIZE; short sensor reads; not EXPIRED or 0-byte |
| D3.4 REJECT's client | (a) **add `pid=` to D8.5's REJECT line** (an amendment of a ruled line, for the lead) |
| D3.5 K6's cases | (a) new form only (committed forms: does not apply); INCONCLUSIVE over dropped REJECT lines |
| D4.1 Measure | (a) measure 2 (`wall − deadline`, and `done − deadline`), CYCLE in the new form, rebuilt deadlines in committed forms |
| D4.2 Threshold | (a) the frozen 5 ms on measure 2 (stricter than S5 by the handling offset) |
| D4.3 What a late cycle invalidates | (a) each rule's timing span: a PASS to its last judged tick, a FAIL to its first break, K3 to `N` |
| D4.4 Gated rules | (a) K1-K4, K7, K8; not K5 or K6 |
| D4.5 Recordings | (a) published runs stay two-CPU normal; recordings are a labelled pack; R214's condition is not met |
| D4.6 S01-3 | (a) a pack recording needs the frozen-limit gate, IDENTICAL replay, the overlay's hash and snapshot list, R213's reverse step |
| D4.7 S01-2 | (a) yes; all four R227 rows lose their PASS under v8 (table: C9's K5 keeps its reading) |
| D4.8 Report wording | (a) each figure with its limit and "within" or "outside"; a fixed INCONCLUSIVE sentence |
| D4.9 S-02 calibration | (a) 24 reference matrix runs over six configurations, with pass conditions that test the gate |
| D5.1 The doubts | (a) seven doubts (R176's six and "another client was given the motor"), each with its closing record and scope |
| D5.2 An open doubt | (a) withholds a PASS; a FAIL stands with the doubt listed |
| D5.3 The doubt list | (a) all seven printed with every verdict, plus the stated limits |
| D5.4 G3 | (a) v8 judges them with the doubt open; calibration rows only; **35 runs, not 19** |

## The carried items and where they are answered
| Carried by | Item | Answered in |
|---|---|---|
| R253 (D1.6) | "the stopping path never met the person" must not be INCONCLUSIVE | D2.4 |
| R253 (D1.7) | whether 1D rows need a goal-like condition for G5a | D2.6 (yes: `D_job` in person rows, held speed in cruise rows; no key in 1D files) |
| R253 (D6.7) | the witness's "best legal command" policy | D2.9 |
| R253 (D7.6) | each rule's after-the-end behaviour | D2.10 |
| R253 (D8.3, D8.5) | the determinism-claim text | Requirement 5.A |
| R227, R232 | S01-2's four rows | D4.7, with D4.1-D4.4 and D4.8 |
| R232 | S01-3 | D4.6 |
| R232 | R214's condition | D4.5 |
| R232, R234 | G3 | D5.4 |
| R232, R234 | G5a and its mutant | D2.6 (`quit-after-speed`) |
| R184 | G5b | D2.6 case 1 |

## Points for the lead's attention
1. **D2.4 adds to D1.6's ruled path:** it is continued along its final heading past the stop point. Without that, a
   person inside the margin past the stop point counts as clear, which would loosen today's K2.
2. **D3.4 proposes amending D8.5's ruled REJECT line** with `pid=`. Without it, only motor refusals can be attributed.
3. **D5.4 is stricter than G3:** the listing finds 35 committed lab and matrix runs made before R141's fix
   (`d5aceed`), not only a6's 19. The other 16 are T-03a's 10, T-05's 2 (one of them is R227's C5 row) and T-03b's 4;
   all but one were also made before the uid fix (`e61bfbd`).
4. **D2.6 can move a committed K4 verdict from PASS to FAIL** (a cruise row in which the lease expires while the
   controller waits on the log). That is stricter, never looser; T-12 computes the actual cells (UNVERIFIED).
5. **D4.2 is stricter than the frozen S5 check** by the steady handling offset (0.29-0.77 ms at R227's four late cycles).
6. **D4.5 does not propose recordings for every published run**, because R214's condition is not met.
7. **New constants for ruling, each tied to a documented quantity:** `D_job`'s factor (half the brake, D2.7), `a_max`
   (from committed first ACCEPT ticks, D2.6), `R_regain` (the plant's own stopping time, D2.8).

## Evidence made for this stop (all in `docs/evidence/SP-01/`)
- `scripts/runs_doubts.py` → `runs-doubts.txt` (read only; HEAD's blobs only; exit 0). Every committed run folder (133,
  from git's tree) against the uid fix and the descriptor fix, the a6 lists, and the two lateness measures per simd
  section; R227's four rows in detail, with their spans' ticks.
- `scripts/ruled_diff.py` → `ruled-diff-stop2.txt` (exit 0), described above.
- `redgreen.sh` → `spec_check-stop2.txt` (A1's red/green, below).
- `suite-stop2.txt`: the full suite (below).

## spec_check on the draft (A1's red/green)
Command: `bash docs/evidence/SP-01/redgreen.sh` from the repository root; its whole output is `spec_check-stop2.txt`,
run at HEAD `5155eb0` with this stop's files in the tree, uncommitted.
- **green:** exit 0, `spec_check: PASS`; every check PASS but FINAL (SKIP). TRACE-IDS `required=45 rows=61 extra=16`;
  BLOCK `decisions=66 pending=29`; WORDS `words=7 allowed=0`; PATH, PATH-LINE and PATH-STALE over the cited ranges with
  read-at `5155eb0`.
- **red, a missing heading:** exit 1, `CHECK TRACE-HEADING FAIL`, no other check FAILs.
- **red, a bad path:** exit 1, `CHECK PATH FAIL`, no other check FAILs.
- The spec names this stop's new files without citing them as paths (they do not exist at REV until the commit), so
  the committed spec gives the same result at HEAD.

## The suite
`make host-test`, then `make hero-test`, after every file above was final; the summary is `suite-stop2.txt` (full logs
under `build/sp01/`). The commit came in a separate step, after reading it.

## UNVERIFIED (from the spec's closing list for stop 2)
- Every v8 verdict beyond what the timing gate and the doubts decide: no v8 code exists (T-12).
- `a_max`, `D_job`'s factor and `R_regain`: proposals; HAM's restart time is unknown.
- The witness: a policy only; no witness trajectory has been computed.
- The tracing overhead, the one-CPU stall's cause and the virtual CPU speed: not measured.
- Whether the runner opens ctl in every row before the controller starts: read from the contract, not the runner's code.

## Mistakes this stop
- The first listing script walked the working tree and found an untracked, empty `.claude/.cc-writes` folder under
  `docs/evidence/T-03b/runs/`. Caught in its first output; the recorded script reads git's tree and HEAD's blobs only.
- D4.7's and D5.1's options first put Costs and Rules out after a table, which spec_check's BLOCK refused (an option
  item ends at a blank line). Caught by spec_check before any recorded run; the sentences moved ahead of the tables.
- D2.4's first draft used D1.6's stopping path as it ends, which would have loosened K2 by up to the margin. Caught on
  re-reading before the recorded run; point 1 above.

## Hand-off (R250, R254)
After the commit, the owner types `! tools/loop/lead-sync.sh` in the builder's window and says "check" with the line
the builder gives: this file's committed path and SHA-256, the spec's SHA-256, and the compaction line.

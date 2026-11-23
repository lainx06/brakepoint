# SP-01 stop 1: the spec skeleton and sections 1, 6, 7 and 8, ready for rulings

Builder: Opus 5.5 / xhigh. Instruction: NEXT.md number 5 (R250, R251). Spec: `docs/spec-v1.md`, line references read at
`a8af9bf`. This stop changes only `docs/spec-v1.md` and files under `docs/evidence/SP-01/`.

## What is in this stop
- The full skeleton: the title block, the traceability table (all 45 required ids plus 6 carried rows, each naming a
  heading that exists), and every section heading 1-14. Sections 2, 3, 5 and 9-14 say "Drafted at stop <n>".
  Section 4 holds only R227's four rows as carried facts, so spec_check's S01-2 check has its rows from the start.
- Section 1 (the 2D plant): facts, Requirement 1.A (the identity condition) and decisions D1.1-D1.13.
- Section 6 (contract v5): facts, Requirement 6.A (v4 controllers unchanged), decisions D6.1-D6.10 and the allowance
  map table (A1-A21).
- Section 7 (the scenario grammar and run termination): facts and decisions D7.1-D7.7.
- Section 8 (one shared record format): facts and decisions D8.1-D8.7.
- `docs/evidence/SP-01/spec_check.py` and its hermetic tests `docs/evidence/SP-01/tools/test_spec_check.py` (R251
  Q2), with `WORDS` (Q3) and `PATH-STALE` (Q7).

## Decisions ready for ruling (37), each "Ruling: pending" in the spec
| Decision | Proposed (one line; the spec gives the options, costs and evidence) |
|---|---|
| D1.1 Integration | (b) midpoint heading `θ_(k−1) + w_k/200`: exact chord direction, error under 1 µm per step; **differs from the study's explicit step** |
| D1.2 Robot width | (a) a constant 500 mm, printed with the other constants |
| D1.3 Scan N and spread | (b) 33 beams at 2^25 units (2.8125°), ±45°; **differs from the study's 3°/±48°**, which is not a whole number of binary-angle units |
| D1.4 Signed coordinates | (a) the quadrant, unsigned inputs, as the study |
| D1.5 Shelf contact | (b) a separate rule (working name K7); K1 stays "never touches the person" |
| D1.6 Person off the path | (a) the swept stopping path; note for stop 2 on today's INCONCLUSIVE clause |
| D1.7 Goal region | (a) `goal=` rectangle, required in every 2D file, entered by the front centre |
| D1.8 Per-beam allowances | (a) none in v1.0 (an exclusion); **the study had them later in v5** |
| D1.9 Trigonometry | (a) the study's polynomial |
| D1.10 Heading resolution | (a) 32-bit binary angle |
| D1.11 Yaw limits | (a) 2000 mrad/s, `yaw_accel_mrad_s2` standard 4000; condition: GUARD's command range is read first |
| D1.12 Obstacles and person | (a) convex polygons, 3-6 vertices, at most 16; person a circle 0-1000 mm; no moving person in v1.0 |
| D1.13 Turning in a 1D run | (a) the yaw limit is 0 in 1D; a nonzero yaw is refused `YAW` and recorded |
| D6.1 Contract versions | (a) `contract_version` key, absent = 4; v4 text carried word for word; "new in v5" labels |
| D6.2 Per-reply log delay | (a) by write index, overrides plus seeded generator, 0-100 ticks, any reply order |
| D6.3 Per-reply lidar age | (a) per tick, 0-50, `measured_tick` never goes backwards |
| D6.4 Motor command v2 | (a) the study's 16-byte command, YAW reason, status v3 (with plant form, yaw limit, D6.8's limits) |
| D6.5 Scan device | (a) `/dev/sim/scan`, attached only in contract-5 runs; lidar v1 = centre beam |
| D6.6 Mount prefix | (a) a launch parameter (G1), recorded by simd and the runner |
| D6.7 Feasibility witness | (c) a computed witness decides attribution; a witness controller run as information |
| D6.8 Brake, accel, latency | (d) tell the controller (status v3) and keep the full range with the witness |
| D6.9 F6 | (a) both variants are faults, never allowances |
| D6.10 The allowance map | (a) the table: 17 rows map to v5 clauses, 4 are excluded (A11, A17, A20, A21) |
| D7.1 2D keys | (a) the study's keys as amended by section 1, plus `contract_version`; heading in mdeg with a stated truncation |
| D7.2 Fault combinations | (a) any set, each fault once, F2/F3 exclusive, fixed order within a tick |
| D7.3 Seeds | (a) `seed` key, SplitMix64 written out, one stream per use |
| D7.4 Schedule syntax | (a) bounds plus override lines, 256 per kind, 16384-byte contract-5 files |
| D7.5 F6/F7 keys, targets | (a) scenario keys; fault targets named by the runner's row definition (G4) |
| D7.6 Run termination | (a) fixed length, as today; after-the-end behaviour stated |
| D7.7 Repeated keys | (a) three repeatable keys in file order |
| D8.1 Record grammar | (a) `<KIND> <tick> key=value`, as CLIENT and DENIED |
| D8.2 TRACE in 2D | (a) positional, 2D fields before `wall_ns`, all 33 beams recorded |
| D8.3 Timing gaps | (a) a CYCLE line per tick (deadline, done, msgs); the table closes gaps 1-8 |
| D8.4 Compliance record | (a) computed by the host from existing LOG and TRACE fields; simd never grades itself |
| D8.5 Refused messages | (a) a REJECT line; section 3 decides what K6 counts |
| D8.6 Buffers and floods | (a) REJECT has its own buffer and an exact total, so a flood can't force INCONCLUSIVE |
| D8.7 Section forms | (a) one new form for every new run, 1D or 2D; 1D SCENARIO and TRACE unchanged |

Points where the proposal departs from the S-01 study, for the lead's attention: D1.1, D1.3, D1.8. Points found while
drafting that stop 2 must answer: D1.6's note (today's "no tick judged" INCONCLUSIVE clause would make every pass-by
INCONCLUSIVE in 2D), D1.7 (whether 1D rows need a goal-like condition for G5a), D6.7 (the witness's policy), D7.6 (each
rule's after-the-end behaviour).

## spec_check on the draft (A1's red/green)
Command: `bash docs/evidence/SP-01/redgreen.sh` from the repository root; its whole output is
`docs/evidence/SP-01/spec_check-stop1.txt` (run at HEAD `a8af9bf` with this stop's files in the tree, uncommitted).
- **green:** `python3 -I -B docs/evidence/SP-01/spec_check.py docs/spec-v1.md` exit 0, `spec_check: PASS`, every check
  PASS but FINAL (SKIP, not requested): INPUT `allowances=21 ids=45 guard=7 words=7`; TRACE-IDS `required=45 rows=51
  extra=6`; PATH `paths=183 placeholders=24`; PATH-LINE and PATH-STALE `ranges=173`; PATH-NEW `new=1`; ALLOW
  `allowances=21 mapped=21 v5_clause=17 excluded=4`; BLOCK `decisions=37 pending=37`; WORDS `words=7 allowed=0`.
- **red, a missing heading:** a copy under `build/sp01/redgreen/` without the heading row R205-A names gives exit 1,
  `CHECK TRACE-HEADING FAIL`, and no other check FAILs.
- **red, a bad path:** a copy whose citation of `docs/evidence/SP-01/plan.md` names a missing file gives exit 1,
  `CHECK PATH FAIL`, and no other check FAILs.
- The script first asserts that each planted pattern occurs once, that each copy is non-empty and differs from the
  spec, and it prints the hashes of the spec and the checker.
- spec_check at the commit (PATH-STALE's read-at commit `a8af9bf` is the parent): the spec cites no file this commit
  adds, so the committed spec gives the same result at HEAD.
- Trials before the recorded run (CLAUDE.md lesson; `build/sp01/`, not committed): the first draft cited
  `docs/evidence/SP-01/spec_check.py`, which does not exist at REV until this commit (PATH FAIL), so the spec now names
  it without citing it; and the script's first planted heading and path tripped BLOCK (a decision heading) and
  PATH-LINE/PATH-STALE (a ranged citation), correct but not a single-check red, so it now plants a non-decision heading
  and an unranged citation.

## How spec_check was written
- A subagent (same model, Opus 5.5) wrote `spec_check.py` and its tests from the builder's brief, which fixed every
  format the spec uses. The builder read the checker in full and the test list, ran the tests (62 PASS), and ran the
  checker on the real tree. The subagent reports a scratch mutant run over its tests (51 one-place mutants of the
  checker, 0 survived; records in `build/sp01/agent/`, not committed). The builder did not re-run it: UNVERIFIED.
- Choices the brief left open, as the subagent settled them (for the lead):
  - a decision-free spec FAILs BLOCK;
  - a table row whose cell count differs from its header FAILs, so an escaped `\|` shows rather than misreads;
  - the spec must be a regular file (a FIFO is refused, so nothing reads stdin);
  - abbreviated options are refused;
  - a git error or an internal error FAILs that check and exits 2;
  - the S01-2 run id is matched as a substring, its row label as a whole word.
- Known limits: a path word ending in `:`, `?` or `!` is neither checked nor flagged bare; a Markdown link target is
  not read as a path; the placeholder count includes shell words in fenced blocks.

## The suite
`make host-test`, then `make hero-test`, after every file above was final: the summary is
`docs/evidence/SP-01/suite-stop1.txt` (full logs under `build/sp01/`). The commit came in a separate step, after
reading it.

## UNVERIFIED (from the spec's closing list)
- Whether today's core lets x go below 0.
- GUARD's turning range and parameters beyond the lead's notes; the builder has not read GUARD's files.
- Whether `target/secpol/lab-policy.txt` names device paths.
- Every arithmetic bound in D1.1 and D1.3, and the bytes-per-tick figures in D8.2 and D8.3: the builder's arithmetic,
  not runs.
- Anything about turning motion: no 2D reference and no 2D C core have run.

## Hand-off (R250)
After the commit, the owner types `! tools/loop/lead-sync.sh` in the builder's window and says "check" with the line
the builder gives (this file's committed path and SHA-256).

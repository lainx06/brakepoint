# T-03c R132: both fixes before the owner's step -- stop for the lead

R132 #4: "Before the owner's step, fix both ... No QEMU runs ... re-run the gate trial and the rehearsal in a /tmp
clone. Full suite before each commit. Stop. No tests/baseline/, no tag, no push." Done, and the builder stops here.
No QEMU run was made, nothing was written in `tests/baseline/`, no tag was made, and nothing was pushed. R132 is
recorded verbatim in `plan.md` section 17 (`eb1de6c`).

## Results
| Step | Result | Record |
|---|---|---|
| Docs first (`0270f31`) | `checker-rules.md`'s checker-v3 paragraph names R115 with R125 Q3, R131 #1 and R132 #4, the row gate's CLIENT form (`device`, `access` `r`/`w`/`rw`/`none`, `pid`, `uid`, `gid`, `type`), and the card from `locks/card`; 3 doc tests, red on `eb1de6c` | `test_t03c_docs.py` |
| Code (`f35a3bc`) | `check.py baseline` reads `locks/card` before judging any row: a regular file, one card id in the Makefile's form `T-[0-9]{2}[a-z]?`, at most one trailing newline; otherwise exit 2 and no record. `report.baseline` takes the card and still opens no file | `checker/check.py`, `checker/report.py` |
| Its tests | The card is the scratch tree's lock (`T-99z` with and without its newline, `T-98`). 14 bad locks are refused, among them CRLF, two lines, a non-ASCII byte, a missing file and a link. The audit hook lists `locks/card` as an input in baseline mode only, and matrix mode is shown not to read it. `test_the_proposed_baseline`'s card moves from `"T-03b"` to the tree's lock (stated reason: R132 #4) | `test_checker_baseline_gate.py`, `test_checker_independence.py` |
| Red/green (`d73540b`) | 125/125 green; with the old checker and docs, exactly the 7 listed tests fail, each for its reason; 17 CHECK PASS | `redgreen-r132.txt` |
| The proposal again, same lab run and command (`d739311`) | `proposed-baseline-r132.json`: `card` `T-03c`, 18 620 bytes, SHA-256 `acc4388a1d58e76ac186082b8481417ce801383fa6893c078822efc8a7228de0`. It differs from `proposed-baseline.json` (kept as committed, superseded) in 4 lines only: the card and the hashes of the three files R132 changed. No row differs | `proposal-r132-diff.txt` |
| Verdicts | checker-v3 (fixed) on `lab-20261116T222413Z` against the owner's 55 cells: cells compared 55, equal 55, differing 0 | `compare-lab-r132.txt` |
| Owner steps | `owner-baseline.md` uses the R132 proposal, its hash, and R132 in the commit message and tag text. `checker-v3-approval.md` has an R132 section with the three new hashes; the other nine required files are unchanged since `38e41ef` | `owner-baseline.md`, `checker-v3-approval.md` |
| Gate trial, plan section 6 (`gate-trial-m1.sh d739311`) | every CHECK passed. R122's red (the gate of `7f0e136` passes an edited `result.txt`) and green (the R132 gate finds it). The scratch baseline on T-03b's run, gated with 32 of 32 (`52c59b5`), 8 of 8 (T-05 matrix) and 55 of 55 (`4552fdc`) cells equal | `gate-trial-r132.txt` |
| Rehearsal (`gate-trial.sh d739311`) | every CHECK passed. `owner-baseline.md`'s blocks 1-3 run as written: step 1 `SAME`, step 2's commit, step 3's gate `exit=0` with 32/32, 8/8 and 55/55, no `GATE FAIL` line; the proposal's card equals the clone's `locks/card` (`T-03c`). Before step 2, the T-03b baseline's gate fails with 16 findings: the eight guarded files T-03c changed, each in HEAD's snapshot and in the working copy | `rehearsal-r132.txt` |

Every step's commit ran `make host-test` and `make hero-test` first. The suite grew from 1072 to 1077 tests: 3 doc
tests and 2 baseline tests. Every run printed PASS with 0 skipped.

## For the lead
1. **Process note (the builder's).** Several commits this card ran the suite and `git commit` in one shell command,
   with the test count written into the message beforehand, and the commit not conditioned on the suite's exit
   status. They are `152c1f8`, `13ff590`, `1302f25`, `128dff7`, `e26cf40`, `c98e4c1`, `3754e84`, `11f49c9`, `dc2e7e4`,
   `eb1de6c` and `0270f31` (from the builder's session). In every case the same command's output shows the suite PASS
   with exactly the stated count (the console logs under `build/console/`), so no message states a result that was
   not printed. But the gate was weaker than the rule means. From `f35a3bc` on, each commit was made in a separate
   step, after the suite's result had been read.
2. **R132 #1** (run 1 stands; a process slip): the lesson goes into the report's CLAUDE.md list. Proposed wording:
   "While a build or QEMU run is in progress, edit no tracked file, even an evidence script; draft under build/ and
   apply after the run (T-03c run 1 of 5)." Item 1's lesson could go with it: "A commit follows the suite in a
   separate step, after its result is read; never chain them in one command."

## Next (after the lead)
- The owner's steps 1-4 of `owner-baseline.md`: the baseline commit, the gate, the tag `checker-v3`.
- Then, by the builder: `acceptance-checks.sh` and `acceptance-checks.txt` (plain shell), and `report.md`. The report
  covers R121's correction, the stale m24 sentence, R124's limits, the not-ruled items, and the CLAUDE.md lessons
  above.

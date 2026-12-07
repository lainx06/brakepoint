# T-11b stop 6: the suite fails at step 5's commit (NEXT 105 item 5)

Builder stop note, committed with step 6's readout (plan section 10 step 6, its first part) on plant-2d, on step 5's
commit `9e61a3c`. NEXT 105 item 5: "If any result differs from the plan or a ruling, commit what is done, write the
facts to docs/evidence/T-11b/stop-<step>.md, hand it off and stop." The result that differs: the full suite before
the readout's commit fails two of T-11b's own tests, and the cause is step 5's commit, not the readout. Nothing under
`target/` or `tests/` is changed here; the rest of step 6 (paths check, baseline gate, identities, report) waits for
the lead's ruling.

## What is done (this commit)
The block the owner ran (`run-block: block exit=0`, guard `execguard: PASS (execs checked: 508; ...)`, run folder
`t11b-20261207T205333Z`, `serial.log` sha256 `c42fcabfce0822ef4f8fc9b0b98b0bf28e25876c4801d609051eec40168a3c65`),
read in the sandbox. Each record below was made by `docs/evidence/T-11b/record.py` (its first lines hold the command,
HEAD, the inputs' status and sha256); the command is the record's `$` line.

| Record (`docs/evidence/T-11b/readout/`) | Command | Last result line |
|---|---|---|
| `copy.txt` | `python3 -I -B docs/evidence/T-11b/copy_runs.py` | `copy_runs=OK (11 files)` |
| `copy-check.txt` | `python3 -I -B docs/evidence/T-11b/copy_runs.py --check` | `copy_check=PASS (11 files)` |
| `readcheck.txt` | `python3 -I -B docs/evidence/T-11b/readcheck.py` | `readcheck=PASS` |
| `readout.txt` | `python3 -I -B docs/evidence/T-11b/readout.py` | `A6=PASS` |
| `tries.txt` | `python3 -I -B docs/evidence/T-11b/readout_tries.py` | `TRIES=PASS (47 of 47)` |

- `runs/` (11 copies, 4.2 MB): `run.txt`, the QEMU lines and their word diff, `serial-excerpt.txt` (every line of
  `serial.log` numbered, the od lines of the program and scenario dumps left out and counted; the two probes' output
  dumps kept whole), the build record and its manifest, the owner's `qnx-target.txt` and `build-t11b-console.txt`,
  run-block's log and guard file. No `ktrace/` folder and no `serial.log` (tests walk every card's `runs/` for those
  names; T-11's lesson). `readcheck.py` ties the left-out dumps to the build record and the files at `9e61a3c`.
- The readout, per row (no verdict; `readout/readout.txt`):

  | Row | RECOMPUTE | log shown / bounded | lidar shown / bounded | REJECT kept (reject_total, lost, complete) |
  |---|---|---|---|---|
  | a-ref1 | SAME | 105 / 0 | 2997 / 4 | 0 (0, 0, 1) |
  | a-ref2 | SAME | 30 / 0 | 3000 / 1 | 0 (0, 0, 1) |
  | a-lb | SAME | 84 / 0 | 2997 / 4 | 1995, motor EXPIRED 1995 (1995, 0, 1) |
  | p-5 | SAME | 0 / 0 | 3000 / 1 | 71: motor SIZE 1, VELOCITY 65, VERSION 2, YAW 2, scan SHORT 1 (71, 0, 1) |
  | flood | SAME | 0 / 0 | 400 / 1 | 4096: log EMPTY 1, log SIZE 1, lidar SHORT 1, scan SHORT 1, motor SIZE 4092 (4204, 0, 1) |
  | c-4 | SAME | 5 / 0 | 499 / 2 | 0 (0, 0, 1) |

  `FLOOD=SAME`: reject_probe saw r01-r04 refused (4) and 4200 `EMSGSIZE` motor writes; SUMMARY `reject_total=4204`;
  4096 kept, the first four log EMPTY 0 bytes, log SIZE 300, lidar SHORT 23, scan SHORT 159, the rest motor SIZE 11.
  `P5=SAME` (information): contract_probe's refused cases give the p-5 counts, and its eight printed refusal events
  each have a motor REJECT of the same tick, seq and reason. Every REJECT line is in `docs/trace-format.md`'s form and
  its pid is the runner's SPAWN `controller_pid`. simd's memory in the flood row, `pidin -p <simd> mem` samples 2-4:
  `code 1096K data 6804K stack 512K/512K` (sample 1: simd not yet started).
- Plan section 11's open items, seen in this block (in emulation, this one boot): a 0-byte log `write()` reaches simd
  on QNX 8.0 (`REJECT 3 ... device=log reason=EMPTY seq=0 bytes=0`; the probe's `r01 ... rc=EINVAL`); the pid on
  every REJECT of a read or write was the controller's (`ctp->info.pid`).

## The result that differs: the suite before this commit
`timeout 3700 bash --norc docs/evidence/T-11b/suite.sh s6read`, then `python3 -I -B
docs/evidence/T-11b/suite_summary.py s6read` (`step6/suite-s6read.txt`):
```
  host: Ran 1876 tests in 832.675s
  host: FAILED (failures=2)
    test_g3_committed_files_as_before (test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before) ... FAIL
    test_committed_files (test_t11b_unchanged.TestUnchanged.test_committed_files) ... FAIL
  hero: hero-test: PASS (56 tests, 0 skipped)
SUITE=FAIL
```
`grep -n 'AssertionError' build/t11b/suite-s6read-host.txt`:
```
2000:AssertionError: G3-allowance: committed files with an allowance key: ['docs/evidence/S-02/scratch/e6_hunt.scn', 'docs/evidence/S-02/scratch/e6_min.scn', 'target/tests/fixtures-t11b/b-1d.scn', 'target/tests/fixtures-t11b/b-2d.scn']
2008:AssertionError: A7-count: 36 committed .scn files compared of 40
```
The host record itself is left uncommitted: it holds the home folder's path on two traceback lines (the summary's
check); its sha256 is `5699dfca6c21d401bd1a706ec6e0ff56744edbf90607915b122a7f1c59c2a46e`.

The cause, from these commands:
- Both tests list the committed scenarios with `git ls-files '*.scn'`, which reads git's index:
  `tests/host/test_t11b_grammar.py:380` and `tests/host/test_t11b_unchanged.py:107`. G3 pins the allowance files to
  S-02's two scratch files (`test_t11b_grammar.py:404`); A7 expects every file but two compared (`:119`).
- `git ls-files '*.scn' | wc -l` -> `40`; `git ls-tree -r --name-only 6ce6646 | grep -c '\.scn$'` -> `37`;
  `git diff-tree --no-commit-id --name-status -r 9e61a3c -- '*.scn'` -> `A target/tests/fixtures-t11b/b-1d.scn`,
  `A ... b-2d.scn`, `A ... b-flood.scn`. b-1d.scn and b-2d.scn are allowance files by design (plan section 6, "The
  block"; b-1d.scn line 11 `seed=20261207`, line 12 `log_delay_min=0`).
- Step 5's suite ran from 20:17:21Z to 20:31:54Z (`step5/suite-step5.txt`) with the fixtures in its hash list but not
  yet in git's index, and both tests printed `ok` (`step5/suite-step5-host.txt`); the commit `9e61a3c` followed at
  20:32:34Z. So `9e61a3c` fails these two tests on its own: the readout adds no `.scn` file
  (`git ls-files -o --exclude-standard | grep -c '\.scn$'` -> `0`).
- This commit's own suite (`step6/suite-s6stop.txt`) is expected to fail the same two tests; its summary is the record.

## Questions for the lead
- **Q-S6-1** (the fix; recommendation (a)). (a) Change the two tests' expected values, with this stop's reason
  (CLAUDE.md: never without a stated reason), red already shown by `s6read`, green from a clean suite: G3's allowance
  list names the two fixtures too, each with its own expected lines (the build before T-11b refuses it with an
  unknown-key line; today's simd and runner take it; the model's `scenario_check` returns None), S-02's two keep
  theirs; G3's `v5` count gains b-flood.scn (contract 5, no allowance key: 17 -> 18 expected, UNVERIFIED: the test
  stops before that line); A7's count compares every file but four. The exact expected lines come from the fix's run,
  and each new expectation is shown failing once on a planted copy. (b) Move the fixtures out of the paths the two
  tests read: not recommended (`target/` is frozen after step 5, NEXT 105 item 4, and the block's records name them).
- **Q-S6-2**: after the fix, continue step 6 as the plan has it (`paths_check.py` from T-11's with this card's paths,
  the baseline gate at `fbc7860`, both identities, `report.md` with section 5's list). A draft of `paths_check.py` is
  under `build/t11b/s6/draft/`, not run and not committed; it adds one stricter rule with seeds: a T-11b commit after
  `9e61a3c` that touches `target/` is refused (NEXT 105 item 4).
- **Q-S6-3**: R380 (the lead's APPROVED line for `block-t11b.sh`, sha256
  `24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75`) is not in git at this commit
  (`grep -c R380 docs/tasks/T-11b.md` -> `1`, the line "Next ruling number: R380."); the only record of it here is
  the owner's `tools/loop/run-block.sh --check-only` output `ok approved`. UNVERIFIED in git until a ruling names it.

## Lesson proposed (owner applies)
- A test that lists files with `git ls-files` sees a file the commit adds only once it is in the index: stage the
  commit's files (`git add` by path) before its suite, or the suite passes and the commit fails it (T-11b step 5).

## Compactions
`python3 -I -B docs/evidence/T-16/compactions.py <this session>` -> `compactions=6 (auto 6, manual 0, other 0)`:
compaction: auto at steps 2, 3, 4, 4b's start, 5 and 6 (`step6/compactions.txt`).

## UNVERIFIED
- G3's `v5` count with the fixtures (17 or 18): not reached by the failing test.
- The expected lines of Q-S6-1 (a): not run.
- R380 in git (Q-S6-3).
- The readout's facts are of one boot in emulation (QEMU 8.2.2, TCG, two virtual CPUs, 1 GiB); nothing here is
  about real hardware timing, and no verdict is given (T-12).

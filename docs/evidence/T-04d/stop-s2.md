# T-04d stop 2: scope 2's runs and checks at LAB_FREEZE 3; the owner's System Profiler step

Builder: Opus 5.5. Nothing is pushed, tagged or baselined. The owner ran the four runs and the three decodes outside
the sandbox (`prerun-scope2.md`, committed before the runs at `644b86e`); the builder ran only host checks. Nothing under
the frozen paths changed: `host/freeze_check.py . T-04d` prints `lab_freeze_changed_files=0` and
`checker_v7_changed_files=0` before and after.

## Commits
| Commit | What |
|---|---|
| `38e7424` | the four run folders, as produced, and the owner's four console outputs (`scope2/console/`, the home folder as `~`) |
| this commit | `scope2/scope2_checks.py` and its output `scope2/checks.txt` (run 2) and `checks-run1.txt` (run 1); `scope2/verdicts/` (checker-v7's matrices); `scope2/timeline/` (the decoder's filter and check); the three decode consoles; `scope2/profiler_numbers.py` and `profiler-numbers.txt`; `system-profiler.md`; this file |

Each commit came after `make host-test` and `make hero-test` passed and their output was read.

The lead's `6f39754` (CONTEXT v4.4, R207: the cold-viewer test before submission) landed after `38e7424`. It changes
only `docs/CONTEXT.md` and nothing in this card; the checks ran at HEAD `6f39754`.

## The runs (the owner, at `644b86e`, PC idle, each once)
| Run | Command | Exit | Result | Traced |
|---|---|---|---|---|
| `lab-20261119T173829Z` | `make lab` | 0 | COMPLETE, `TESTS total=15 pass=15 fail=0 inconclusive=0` | C6, C7 |
| `sim-20261119T174932Z` | `make sim` | 0 | COMPLETE, `TESTS total=21 pass=21 fail=0 inconclusive=0` | - |
| `matrix-reference-20261119T175128Z` | `make matrix CTRL=target/controllers/reference.c NAME=reference` | 0 | COMPLETE, 5 pass | M5 |
| `matrix-logblock-20261119T175705Z` | `make matrix CTRL=target/controllers/logblock.c NAME=logblock` | 0 | COMPLETE, 4 pass, 1 fail (M5, as before) | M5 |

The decodes: `make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<run>` for the lab run and both matrix runs, each
exit 0. Every row was decoded twice with identical text, and traceprinter's consoles are empty
(`scope2/console/t04d-s2-decode-*.txt`).

## The checks: `scope2/checks.txt`
`python3 -I -B docs/evidence/T-04d/scope2/scope2_checks.py docs/evidence/T-04d/scope2` -> exit 0, **74 CHECK PASS,
0 CHECK FAIL**, 7 NOTEs (information; each is printed again in the summary). Each part, as the pre-run record lists it:
- **A6:**
  - a6 gives `A6 PASS run=<run> (acceptance)` with its rule 9 line on each of the four runs;
  - lab 15 of 15, sim 21 of 21;
  - every run was built at `644b86e`, with no tracked file modified and no mutant, and `644b86e`'s frozen paths equal
    LAB_FREEZE 3's (`git diff --quiet f7d7ff4 644b86e -- <LAB_PATHS>`);
  - each matrix manifest names checker-v7 and LAB_FREEZE 3 with 0 changed files.
- **Every verdict against its earlier record:** no difference.
  - **The lab:** checker-v7's 55 cells equal the checker-v7 baseline (`d416d11`) and T-04c's lab run record. The rows,
    controllers, scenarios and faults are the same. Its 15 TEST lines equal T-04c's lab run's.
  - **The sim run:** its 21 TEST lines equal `sim-20261118T223525Z`'s.
  - **reference:** 25 of 25 cells equal its checker-v6 record (T-04c); M5 is PASS on K1, K2 and K4.
  - **logblock:** 25 of 25 cells equal its checker-v6 record; M5 is K1 FAIL, K2 FAIL, K4 PASS.
  - **The matrices' TEST lines:** each equals T-04b's LAB_FREEZE 2 run of the same controller, which is the run those
    records judged.
  - **The checker:** the new verdicts' checker files and thresholds are the baseline's guarded hashes.
- **The kernel traces (A2, R204):** 4 traced rows; markers AGREE on 4, DISAGREE 0, INCONCLUSIVE 0, not run 0. R204's
  "marker check not run" was not needed: the decoder accepted every trace, and T-03c's C6 thread-state refusal did not
  recur.

  | Row | trace | markers | crosscheck | A2 | A4 |
  |---|---|---|---|---|---|
  | lab C6 | COMPLETE (buffers 1..192, 1..186) | AGREE: 701 cycle marks, 1 fault mark (F1 at 300) | AGREE | PASS | PASS no_block |
  | lab C7 | COMPLETE (1..185, 1..187) | AGREE: 701, 2 (F5 at 0, F1 at 300) | AGREE | PASS | PASS block_covers_break |
  | reference M5 | COMPLETE (1..184, 1..188) | AGREE: 701, 2 | AGREE | PASS | no condition applies |
  | logblock M5 | COMPLETE (1..187, 1..184) | AGREE: 701, 2 | AGREE | PASS | PASS block_covers_break |

  - **The hash chain:** for each row it holds from the committed `.kev` to the check. The `.kev` is the file
    `ktrace.txt` and the decode record name; the decode record names the decoded text; the filter record names that
    text and the filtered text; and the check read the filtered text.
  - **reference M5's A4:** neither condition applies. `f5.scn` has log latency, so `no_block` does not apply, and K2 is
    PASS, so `block_covers_break` does not apply.
  - **logblock M5's kernel fact, shown where the markers and the cross-check agree:** the checker's K2 first break is
    tick 511. The control thread's 53-byte write waits from tick 507 to tick 515 in the kernel trace (simd: 507 to
    515), which covers it. It is the same in lab C7.
  - **Measured, not required (a fact for R176):** from a tick's pulse to simd's re-arm, the medians are 22 476 ns (C6),
    22 144 ns (C7), 21 171 ns (reference M5) and 21 488 ns (logblock M5). The trial measured 21 532 and 22 359 ns;
    the traced rows before R166 measured 16 268 to 18 287 ns. That is one run each, in emulation.
- **R198:**
  - **B1:** every simd section of the four runs (35), through its own core (`644b86e`) and `1eb4440`'s: 70 of 70 SAME.
    The seven core headers the replay driver uses have the same blobs at both commits.
  - **B2:** S1, S2, S2-early, S3, S4-replay1 and S4-replay2 against `sim-20261118T223525Z`, and C7-replay against C7:
    7 of 7 SAME, byte for byte (plant lines and accept log).
  - **B3 (reported, decides nothing):**
    - lab against T-04c's: 6 of 15 sections SAME (C3, C6, I1, I2, L2, L3);
    - sim against T-04c's: 6 of 10 (the scripted rows), with S4-live, S4-live-replay, S5 and S6 different;
    - reference against T-04b's LAB_FREEZE 2 run: 1 of 5 (M3);
    - logblock against it: 0 of 5.
    - A fact, with no cause claimed: logblock's first log write is accepted at tick 5 in this card's runs (trial C7,
      lab C7, logblock M5). It is at tick 4 in T-04c's lab C7 (B3's first differing line, `LOG 4 56 replied 12`) and
      in T-04b's logblock M5 (T-04c's kernel check of it), and at tick 5 in T-03c's C7, a run made before the markers.
- **A5 on the four new `.kev` files:** read as bytes, 0 lines with the home folder and 0 with the login name in each.
  The 51 files of `38e7424` were scanned with A5's patterns before that commit.
- **The baseline gate of `d416d11`:** a copy from that commit, run from outside the tree, with the 27 earlier records
  of `owner-baseline.md` step 3. It exits 0 with `baseline gate: PASS (every row equal, every guarded file unchanged
  before and after the checker ran)`, and each of the 27 records has every cell equal.
- **NOTEs (information):**
  - **The lab's controller binaries:** they differ from the baseline's on 10 rows (all but I2). The baseline was made
    from T-03c's run, and T-04c's lab record already differs from it on the same rows. They equal T-04c's lab run's on
    every row.
  - **The matrices' controller binaries:** they equal their records'.

## Harness faults (mine), and the outputs kept
- **`checks-run1.txt`:** run 1 read step 3's `--previous` list with `--previous (\S+)`, which took the block's last
  `;`. So the gate refused the last argument (exit 1), and run 1's two gate CHECKs failed for the script's reason.
  - I fixed the pattern and made two output-only changes: the login line no longer prints the name's length, and the
    controller note names the differing rows.
  - Run 2 is `checks.txt`. All the files both runs wrote are identical (51 verdict files and 23 timeline files:
    `diff -r -q`). The two records' text differs only in the changed lines.
- **`profiler_numbers.py`:** its first try passed `ktrace.tick_of`'s arguments in the wrong order and stopped with a
  TypeError before its last line. Nothing was saved. `profiler-numbers.txt` is the fixed script's only saved run,
  exit 0.

## UNVERIFIED (not run or not checked)
- **System Profiler:** whether it shows the user events, and how. That is the owner's step below; the click path is
  expected, not tried.
- **What R206 left UNVERIFIED stays so:** other event numbers' padding, user string events, and a d0 with no NUL byte.
  The decoder refuses all three, and none was seen in these four traces (the decoder accepted every line).
- **B3's differences:** why a live row lands a command in another tick from run to run. R198 rules that B3 decides
  nothing.

## The owner's step: `system-profiler.md`
- **The step:** open a copy of `docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev` in Momentics IDE 8.0.3's
  System Profiler. The file is 5 994 119 bytes, SHA-256 `d0e9b4ee...`. Look at simd's thread 1 around 5.17-5.27 s
  (cycle marks 507 to 515, during logblock's blocked write), at 3.104 s (the F1 mark) and at 0.104 s (the F5 mark).
- **What to commit:** the filled-in result block, plus a cropped screenshot (`system-profiler-C7.png`) if the markers
  show, or "not shown" as a fact.

After it, scope 5: the run reports, which carry the device-use line on every report (R201), and `report.md`.
`report.md` says that T-04c's acceptance script is valid only at `1eb4440`, and that the unseen event numbers and
string events are UNVERIFIED.

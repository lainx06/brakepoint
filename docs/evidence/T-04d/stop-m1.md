# T-04d stop 1: milestone 1 done (R165, R166, R167, R198's checks); checker-v7 prepared and rehearsed

Builder: Opus 5.5 / xhigh (the card's milestone-1 setting). Nothing is pushed, tagged or baselined. Nothing ran on
QNX or in QEMU. The only QNX tool used was the SDP's `ntox86_64-gcc`, inside the sandbox, as a compile check (qcc's
license check fails there; the compiler it drives does not).

## Commits
| Commit | What |
|---|---|
| `f60f2b5` | the code and its tests: R165 (`host/freeze_check.py`, `host/a6_check.py`), R166 (`target/sim/simd.c`, `target/include/sim_marks.h`, `host/ktrace.py`, `host/run_report.py`), R167 (`host/run_report.py`), R198's checks (`docs/evidence/T-04d/tools/plant_identity.py`); docs (checker-rules, trace-format, isolation) |
| `95ffdf2` | the record scripts; the owner's checker-v7 step (`owner-baseline.md`, `proposed-baseline-v7.json`, `proposal-diff-v7.txt`, `checker-v7-approval.md`, `gate-trial-v7.sh`); two run-1 records |
| `b8c22a0` | the red/green, re-check and rehearsal records; two test fixes the first mutant run found |
| this commit | the final mutant and milestone records, the mutant script's path redaction, this file |

Each commit came after `make host-test` and `make hero-test` passed and their output was read (host-test 1351,
T-04b tools 42, T-04d tools 7, hero-test 56; 0 failed, 0 skipped, at each of the four).

## R165: the run gate learns the newest checker tag (A1, the builder's part)
- **One rule:** `freeze_check.newest_checker_tag`.
  - A run's checker tag is the highest `checker-vN`, N >= 4, whose commit is the run's commit or an ancestor of it.
  - A malformed `checker-v*` name refuses; it is never skipped.
  - A tag on a commit the run does not descend from is passed over.
  - The freeze check uses the rule at HEAD; a6 uses it at the run's commit and requires exactly that tag's lines.
  - `MATRIX_V4_RUNS` stays as a cross-check: those runs must derive checker-v4.
- **Correction to the plan (found by an existing test, before any commit):** the plan said "the newest checker tag".
  Taken literally, that refuses the three earliest committed T-04b matrix runs: `checker-v1`..`v3` already reached their
  commits, and their manifests rightly say `checker_v4=none`. The freeze lines start at checker-v4 (R135 N8), so the
  rule counts tags from v4. `test_t04c_r147`'s pre-freeze record showed it, and `test_red_r165_only_tags_from_checker_v4_count`
  pins it.
- **Red then green:** `python3 -I -B docs/evidence/T-04d/redgreen_r165.py 95ffdf2` -> exit 0, 35 CHECK PASS, 0 CHECK
  FAIL (`redgreen-r165.txt`). Two clean clones: `88b5dc9` with only the new test file copied in, and `95ffdf2`.
  - 7 `test_red_*` cases fail on `88b5dc9` with R165 in their text: a checker-v7 record refused; checker-v5's lines
    printed where v7 reaches; a newer tag off the line refused; a malformed name skipped (freeze check and a6); the
    edit after the newest tag counted against checker-v5; a checker-v4-only record refused.
  - 6 A6 tests are refused on both sides, with R165's reason only on new. On old the record is refused too, because old
    expects the fixed checker_v5 key. Their failure texts list old a6's problems.
  - 2 guards pass on both.
  - All 15 pass on new, and so do the four touched test modules: `test_t04b_r141` (18), `test_t04c_r147` (53),
    `test_a6_matrix` (16) and `test_matrix_target` (22).
  - Run 1 (`redgreen-r165-run1.txt`) failed 13 CHECKs, for two faults of my script (see Mistakes).
- **Re-check, no QEMU:** `python3 -I -B docs/evidence/T-04d/recheck_r165.py 95ffdf2` -> exit 0, 30 CHECK PASS, 0 FAIL
  (`recheck-r165.txt`).
  - a6 old (`88b5dc9`) and new give byte-identical output on every committed runs folder of every card. That includes
    the failing runs T-01, T-03a, T-03b and T-03c keep as records, which both fail alike.
  - Every run of `docs/verify-runs.txt` and all 11 committed matrix runs are A6 PASS on new.
  - `freeze_check.py . T-04d` names `checker_v6=dac28f4...` and the changed run gate, which only the owner's checker-v7
    resolves.
  - `./verify.sh --evidence-only`: exit 0, 8 of 8 SAME.
- **Mutants:** m165-1 to m165-9, one per condition, each caught by its named test (see the mutants section below).

## R166: kernel-trace markers
- **The call, the class and the codes** (plan 1.2; `docs/trace-format.md`, "Markers"):
  - the call is `TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, event, data0, data1)`, class `_NTO_TRACE_USER`;
  - event 1000, the cycle mark: data0 = the cycle, data1 = ticks_total;
  - event 1001, the fault mark: data0 = the FAULT line's tick, data1 = the fault number.
- **Where simd makes them.** `simd.c` calls the read-only `sim_marks.h`: tick 0 after `sim_start`, before the first
  arm; tick k after `sim_tick`, before the re-arm; a live F2/F3 right after its record. The result is ignored and
  nothing is recorded. `sim_core.h` is unchanged.
- **The compile check** (`records-m1.txt`):
  - `ntox86_64-gcc` 12.2.0 with `-std=gnu11 -O2 -g -Wall -Wextra -Werror` compiles and links `simd.c` with no warning;
  - preprocessed, `mark()` holds one TraceEvent call with `_NTO_TRACE_INSERTSUSEREVENT`'s value
    `(((_Uint32t)0x00000004<<28)|30u)`.
- **The core with and without the marks** (`tests/host/test_t04d_r166_marks.py`, through `tests/host/sim_marks_host.c`):
  - On rows C1, C4, C5, C7 and C9 of T-04c's lab run, which cover F1 to F5, the trace printed with the marks equals the
    trace without them, byte for byte, and its plant lines are the committed section's.
  - The marks agree with each trace.
  - Two seeded changes are caught: a mark that writes the plant state, and a dropped F1 mark.
- **The decoder** (`tests/host/test_t04d_r166_decoder.py`, 19 tests, on T-05's real C7 trace with markers written in):
  - M1-M4 are each refused for their own reason, and both printed forms of a user event agree.
  - A `t:0x` line or a USREVENT line in no known form refuses the text.
  - The filter keeps a marker of any process.
  - `PRE_R166_TRACED_RUNS` holds the 33 committed traced runs, checked against each run's simd.c blob.
- **Pre-R166 traces read as before** (`records-m1.txt`):
  - all 11 committed and build-local decodes parse into the same events with `88b5dc9`'s `ktrace.py` and the new one;
  - `ktrace.py check` on the four committed traced rows writes the committed `crosscheck.txt` and `align.json` byte
    for byte.
- **The run report:**
  - for a run after R166, a FAIL row with markers that do not AGREE gets "Kernel facts: INCONCLUSIVE ...";
  - every traced row gets its marker line;
  - every traced row needs its timeline.
- **The source guard changed, with R166 as the stated reason:** `test_simd_source`'s T-03a guard on the tick handler's
  calls now requires exactly the sequence now_ns, sim_tick, sim_marks_cycle, sim_marks_faults, arm_next, fire_fault,
  reply_due_logs. New and stricter:
  - `mark()` makes only that TraceEvent call, and no I/O;
  - `fire_fault` marks after recording;
  - `main` marks tick 0 after `sim_start`, before the first arm;
  - `sim_marks.h` takes the plant as a const pointer, assigns nothing through it, and has no floating point and no
    clock read.
  Each condition is shown failing once.
- **R198's checks, tried on committed runs** (`records-m1.txt`; `tools/test_plant_identity.py`, 7 tests):
  - B1: T-04c's lab run (15 sections) and sim run (10 sections) give SAME through their own core and `1eb4440`'s. The
    7 core headers the driver uses are the same blobs.
  - B2: T-04c's sim rows S1, S2, S2-early, S3, S4-replay1 and S4-replay2 equal T-04b's; T-04c's C7-replay equals its
    C7.
  - B3 is printed and decides nothing; it reproduces the plan's F12 table.
  - A seeded core change, one changed plant byte, and a C7-replay that is not C7 each give DIFFERENT.
  - B2's accept-log comparison cannot differ on its own, because every accept-log line is also a plant line, so it has
    no mutant of its own.

## R167: device use in the run report
- **`device_use` per row:** the controller's opens by device (from CLIENT lines of the SPAWN line's pid), other
  processes' opens, the WRITER open and close counts, and the LOG lines by outcome. One line in `report.md`, as facts,
  for example "log device: never opened, 0 writes" (ai-patch-1's five rows say this; R195's case).
- **Tests** (`tests/host/test_t04d_r167.py`, 13 tests):
  - the made-up rows;
  - A3's own check: on three of T-04c's committed runs, each row's `device_use` equals awk's separate count from
    `serial.log`;
  - remade with this generator, T-04c's reports differ from the committed bytes only by the device lines, the run
    gate's hash (a6 changed) and the output folder.
- **R201:** T-04c's `acceptance-checks.sh` runs `r150_checks.py HEAD`, which remakes T-04c's reports with HEAD's
  generator. It is valid only at `1eb4440`; at this card's commits its A3 part differs by the device lines. The card
  report will say so too.

## The mutants: `mutants-m1.txt`
`python3 -I -B docs/evidence/T-04d/mutants_m1.py b8c22a0`: exit 0, 60 CHECK PASS, 0 CHECK FAIL, 30 of 30 caught.
- Each named test first passes on the unchanged clean clone (and ran).
- Each mutant then makes its test fail as an assertion carrying its tag.
- The mutants: R165 m1-m9, R166 m1-m14 (the decoder's M1-M4, its parsing and filter, the pre-R166 list, `passed`, the
  cycle mark's tick in `sim_marks.h`, the report's gate and timeline), R167 m1-m4, R198 mB-1 to mB-3.
- Run 1 (`mutants-m1-run1.txt`, 28 of 30) found two faults in my tests, fixed in `b8c22a0` (see Mistakes).

## The owner's checker-v7 step: `owner-baseline.md`
- **The proposal:** `checker/check.py baseline` at `f60f2b5`: 18 716 bytes, SHA-256 `3c26d9f7...6b29ff`.
  - Its 55 cells equal the checker-v6 baseline's.
  - It differs from `tests/baseline/verdicts.json` in four places: the card, and the hashes of `docs/checker-rules.md`,
    `host/a6_check.py` and `host/freeze_check.py` (`proposal-diff-v7.txt`).
  - `git diff checker-v6 -- checker/` is empty (`checker-v7-approval.md`).
- **The rehearsal:** `bash docs/evidence/T-04d/gate-trial-v7.sh 95ffdf2` -> exit 0, 43 CHECK PASS, 0 CHECK FAIL
  (`rehearsal-v7.txt`).
  - The checker-v6 baseline's gate does not pass at the milestone's commit; it lists the three changed guarded files.
  - Steps 1-3, as written: step 1 prints SAME; the gate exits 0 with `baseline gate: PASS`; all 27 earlier records are
    equal cell for cell; there is no GATE FAIL line.
  - `rehearsal-v7-repeat.txt` is a second, equal run (see Mistakes).

## Decisions taken under R202, with no change to a checker rule, a threshold, a fixture, a scenario, the contract or the scope
- **Q4:** events 1000 and 1001, simple events, data as planned.
- **Q6:** no change for OI-3, OI-4 or OI-6.
- **Q7:** `CHECKER_PATHS` unchanged.
- **Q8:** TraceEvent's result is ignored when no logger runs.
- **The N >= 4 refinement** above.
- **Stricter only, each with tests:**
  - the decoder's parsing rules;
  - the filter keeping every USREVENT;
  - the marker guards on simd;
  - the float and clock guards on `sim_marks.h`.
- **Test expectations changed, with stated reasons:** `test_simd_source` (R166), `test_t04b_r141` (R165: from now on,
  the newest tag's lines), and `test_t04d_r165`'s rename (an old-code refusal of a valid record is a red).

## Mistakes this round
1. **The plan's R165 rule**, taken literally, would refuse three committed runs. Caught by the existing
   `test_t04c_r147` before any commit, and fixed as above.
2. **I did not look for an existing source guard** on the tick handler's calls before changing `simd.c`. The first full
   suite caught it (`test_simd_source`, the only failure); the guard was updated for R166, stricter.
3. **red/green run 1:** my script required the tag at the start of the failure text, but unittest puts a custom message
   after its diff. It also counted the refused-on-both A6 tests as guards. Both were fixed; run 1 is kept.
4. **records run 1:** my TraceEvent count included `sys/trace.h`'s own inline functions. It was fixed to look inside
   `mark()`; run 1 is kept.
5. **mutants run 1:** two faults in my tests. `test_t04d_r167`'s report class made its folder under `build/`, which a
   fresh clone has none of, so its setup refused and no test ran. `test_t04d_r166_decoder` used a `None` marker result,
   so the m166-10 mutant gave an error, not an assertion. Both were fixed, and run 1 is kept: three traceback lines in
   it held the repository's absolute path, replaced by `<repo>` before its first commit. The script now prints
   `<repo>` itself.
6. **My wait for the rehearsal** matched its inner `exit=1` line (the old checker-v6 gate's) and read the run as
   finished. I moved its output and started a second rehearsal while the first was still running. Both completed with
   every CHECK passed; both are kept.
7. **I started one suite run with `&`** inside a foreground command. It died with an empty output, as my notes warn, and
   was run again properly before the commit.
8. **For `f60f2b5`**, the home-path scan and the commit were one command. The suite had been read before, separately;
   the scan found nothing.

## UNVERIFIED (not run or not checked)
- Nothing of R166 has run on QNX. Still open:
  - whether tracelogger's `-E` records the User class;
  - how traceprinter 1.02 prints a user event, pid and tid included;
  - whether the insert works under the enforcing policy for simd's type;
  - what it returns with no logger;
  - the marks' cost per cycle.
  The R199 trial is for exactly these.
- The decoder's USREVENT parsing is tested on the SAT guide's printed form and on a padded form I made up, not on real
  traceprinter output.
- System Profiler's display of the markers (the owner's step, after the runs).

## Lessons for CLAUDE.md (owner applies)
- A wait for a script's end matches the script's own last line. A line it prints for a child, such as `exit=`, is not
  its end.
- A test that writes under `build/` creates `build/` itself: a fresh clone has none.
- (R201, the owner's ruling) Acceptance scripts are records of their card's close commit.

## The owner's first step
In a plain shell at the repository root, on a clean tree, follow `docs/evidence/T-04d/owner-baseline.md` steps 1-4 (the
checker-v7 baseline and tag). After the tag, the next builder step is the R199 trial (one `make lab` and its decode,
"trial, not evidence of any verdict"): I prepare its pre-run record and commands then.

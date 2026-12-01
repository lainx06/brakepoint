# SP-02 plan: the one-CPU measurement, the `PERM_TEST` search, OR1-OR5, and the S-02 amendment section

Card `docs/tasks/SP-02.md` (the owner's R323 commit, `539e8d3`). NEXT 58 (`next-58.txt` beside this file, byte for byte
the text next.sh printed: SHA-256 `86d98dcc...471417de`, next.sh's). Builder: Opus 5.5 / xhigh. Fresh session; the
shell has not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0). `locks/card` stays `T-04f`. No spec text is
written in this plan; every spec line it names is read at `539e8d3`.

## 1. Facts found while planning (read at `539e8d3`; commands run this session)
- **F1, stop Q4c's image and record are still on disk.** `~/s02-scratch/q4c/` holds `records/build-q4c.txt`
  (`sha256sum`: `cbe6d1e4fa4d5537...`, the prefix NEXT 55 and `S-02/e5c/readcheck.py` give),
  `clone-deploy-manifest.txt`, `image-e5c/`, `runs/` (Q4c's four boots). The record was built at `5d4586b` (R320).
  `git diff --name-only 5d4586b HEAD` lists only `CLAUDE.md`, 2 files under `docs/tasks/` and 177 under
  `docs/evidence/`: no file under `Makefile`, `host/`, `target/`, `locks/` or any other path a build reads has changed
  since. Q4c's two `e5o` boots took 64 s each (`run.txt` start and end).
- **F2, blockcheck and the e5r branch.** A block that calls `S-02/q4c/e5-run-q4c.sh e5o` only still has that uses
  file's e5r `-icount` text (its line 117) checked, and `tools/loop/blockcheck.py:1367` refuses an icount value when
  the block declares no `# icount-ref:`. So a block re-using that file must carry block-q4c.sh's two header lines
  (`# icount-ref: shift=2,rr=record,rrfile=~/s01-scratch/runs/Rn2b/replay.bin`, `# icount-var: rrfile`), though it
  never calls e5r.
- **F3, the readings already exist.** `S-02/scratch/e5c_gate.py` (blob at `dfc5464`) judges `e5o` runs with E5 (a)'s
  readings by loading `S-02/scratch/e5_gate.py` (blob at `0c8112a`, unchanged since): the R212 driver and its
  reproduction of T-04d's matrix-logblock run, measure 2, the 5 ms limit, D4.3 (a)'s spans and "withheld". It prints
  "rows withheld" per configuration and no verdict (`S-02/e5c/readout.txt` line 39: 2 runs, 10 rows, 0 withheld).
  E5 (a)'s c3 reading is `e5_gate.py` lines 582-594 (its docstring, lines 75-77): FAIL when 2 or more readable rows
  are withheld; else INCONCLUSIVE unless exactly 6 runs are given, each with inputs and complete met and all 5 rows
  readable; else PASS.
- **F4, the decode for the `PERM_TEST` search is still there.** `build/ktrace/lab-20261119T173829Z/` holds `C6.txt`,
  `C7.txt` and `decode.txt` (the owner's decode of 2026-11-27: traceprinter SHA-256 `dfbda585...`, each text's bytes and
  SHA-256, two identical passes). The event lines read `t:0x<time> CPU:<nn> <CLASS> :<EVENT> <fields>` (C7.txt's first
  event lines, read for the form only; no search has been run). The decoded header records the capture's arguments:
  `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=C7 -f ...`, `target/include/lab_ktrace.h:27`'s `KT_ARGS`.
- **F5, what the local docs say about that capture.** The tracelogger utility page
  (`com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html`): "-a Enable Security class events"; with `-E` it "clears
  any existing filtering, enables all events in all classes, filters classes as you've specified with any -F options,
  adds security class events if you specified the -a option". The SAT page `events_Security_class.html`: class
  `_NTO_TRACE_SEC`, traceprinter label `PERM_TEST`, emitted when `secpol_check_permission()` is called. So by the docs
  the committed traced rows did not enable the Security class, and a search finding no `PERM_TEST` line is what the
  docs predict. UNVERIFIED until the search runs.
- **F6, F-H1's value in the code now.** `target/include/sim_core.h:1195-1200` writes `access=` `rw`, `w`, `r`, `none`
  (a granted connect with neither read nor write, R131 #1), and `?` for any other value. `none` came with `38e41ef`
  (2026-11-16, "T-03c R131 #1 code: CLIENT access=none"). `T-03c/lab-20261116T212748Z`'s manifest says
  `git_commit=98463ac...`, `mutant=none`; `git merge-base --is-ancestor 38e41ef 98463ac` exits 1, so that run's code
  predates `none`. `docs/trace-format.md:39` and `:73` already document `none` and name that run.
- **F7, nothing pins `docs/spec-v1.md`.** It is not in `host/freeze_check.py`'s `CHECKER_PATHS` (line 49) or
  `LAB_PATHS`, nor named by `host/baseline_gate.py` or `tests/baseline/`. `git grep -l spec-v1` outside S-02's folder
  and `docs/tasks/` names only `docs/CONTEXT.md` and evidence notes, SP-01's scripts and its tools tests; those tests
  run `spec_check.py` on fixtures (`spec_at_rev=absent`), not on the live file. The suite will show it.
- **F8, HAM.** No repository file records an outcome of Requirement 10.A's owner step; `S-02/e3/ham-close.txt` (the
  close's re-run, no QEMU) ends `e3_ham=NOT_INSTALLED`. R256 scheduled the step "after this card [SP-01] closes and
  before the freeze card".
- **F9, where "two CPUs" lives in the spec.** D4.5 (a) (R255) holds "Every published run is a normal-mode run with two
  virtual CPUs" (`docs/spec-v1.md:1010-1011`); D4.9 is S-02's calibration plan, and R255's change to it runs "one busy
  thread per virtual CPU" (`:1118`). On one CPU a busy `SCHED_FIFO` hog above the controller's priority would leave the
  controller no CPU at all (reasoning, UNVERIFIED); R323 gives F7's hog runs to T-07.

## 2. Stop 1, the one-CPU measurement (E5d)
**2.1 Image and record: reuse.** Before stop 1's commit, `e5d/reuse_check.py` (read only, in the sandbox; its output
`e5d/reuse-check.txt`) checks: (1) `build-q4c.txt` has the SHA-256 `S-02/e5c/readcheck.txt` recorded, ends
`build_q4c=OK`, and holds one `trial=SAME`, one `e5c_ktrace_rows=none` and one `commit=5d4586b...` line; (2) the three
image files and `clone-deploy-manifest.txt` have the record's SHA-256s and sizes; (3) `git diff --name-only 5d4586b
HEAD` lists no path outside `docs/` and `CLAUDE.md` (F1), so `locks/host-tools.lock` and `locks/accel` are also
unchanged; (4) `S-02/q4c/e5-run-q4c.sh`, `S-02/scratch/e5c_gate.py` and `S-02/scratch/e5_gate.py` are, at HEAD and in
the working tree, the blobs `S-02/e5c/readcheck.txt` tied to `dfc5464` (`8c99e8e4...`, `a9bb705b...`) and to
`0c8112a` (`77b52010...`). All pass: reuse (no build step, no new image). One fails: stop 1 comes to the lead as a
build proposal, with no block. e5-run-q4c.sh repeats its own record, image, QEMU-lock and accelerator checks before
each boot.

**2.2 The block.** `docs/evidence/SP-02/e5d/block-e5d.sh`, block-q4c.sh's form: six calls of
`bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o`, each followed on the next line by `rc_NN=$?`; every boot runs even if
an earlier one failed; exit 0 only if all six did; nothing built or deleted. Header: `# uses:` that file with
`8c99e8e4...` (unchanged, already read by the lead at R320); block-q4c.sh's `# icount-ref:` and `# icount-var:` (F2;
no e5r is called); `# timeout: 3600` (two boots cut at QEMU's 1210 s plus four at S-01's 124 s estimate is about
2920 s; Q4c's boots took 64 s). The run folders are `~/s02-scratch/q4c/runs/e5o-<UTC>`, beside Q4c's four. Committed
with it: `e5d/block-e5d.diff` (diff against block-q4c.sh) and `e5d/blockcheck.txt` (`tools/loop/blockcheck.py` tried in
the sandbox; only the approval refused, as `S-02/q4c/blockcheck.txt`). The owner's step (R318, R319): Docker Desktop
quit and nothing else heavy running (the `wsl -l -v` answer recorded at the readout); then, in the Ubuntu terminal app,
`tools/loop/run-block.sh docs/evidence/SP-02/e5d/block-e5d.sh`, started before about 22:40 New York time. While it
runs the builder runs no suite, build or test.

**2.3 The readout and the rule, fixed before the run.** `docs/evidence/SP-02/e5d/e5d_gate.py` (new, small). It refuses
to judge unless it, `S-02/scratch/e5c_gate.py` and `S-02/scratch/e5_gate.py` are their blobs at `--rev` (it prints
the last two's SHA-256s beside dfc5464's and 0c8112a's). It loads e5c_gate.py by path (which loads e5_gate.py) and
uses, unchanged, its driver reproduction (R212), `judge_run` per run and `config_lines`. Its own readings:
- **Which runs count:** a `--run` counts only if its `run.txt` says `image=e5o` and its `start_utc` is after the
  `--rev` commit's committer time (the commit that holds this file and this rule). Any other run is named, judged as
  data, and not counted, so Q4c's two `e5o` runs (already seen) never count.
- **E5d.c3_1cpu:** E5 (a)'s c3 reading (F3) word for word, `e5o` for `e5u`: FAIL when 2 or more readable rows of the
  counted runs are withheld (even with a run missing, R314 Q-Q4a-3); else INCONCLUSIVE unless exactly 6 counted runs,
  each with inputs and complete PASS and all 5 rows readable; else PASS (0 or 1 of 30 withheld).
- **R323's rule, the last line:** PASS gives `D4.9=one-CPU` (the lab's normal runs use one CPU; the lab change goes to
  T-07, which also says how F7's hog runs keep their meaning). FAIL gives `D4.9=two-CPU` (D4.9 keeps two CPUs and
  states the measured withholding rate; withheld rows are reported INCONCLUSIVE). INCONCLUSIVE gives `D4.9=open` (R323
  covers no such case: a stop to the lead, no D4.9 text; a rerun is its own stop, chosen on the run's health, never its
  verdicts, R314 Q-Q4a-5) (Q-P3). The 5 ms limit is not changed in any branch.

Tries before the commit (R317 item 4: these readings decide a verdict, so trials and mutants): synthetic run folders
made as `S-02/q4c/readout_trials_c.py` makes them (its helpers imported by path, unchanged), one change per case: six
clean runs (PASS), one row withheld (PASS), two withheld (FAIL), five runs (INCONCLUSIVE), five runs with two withheld
(FAIL), a run started before the rev (not counted, INCONCLUSIVE), an e5r run among six e5o (not counted), a run given
twice (judged once), and a run whose inputs fail (INCONCLUSIVE). Mutants on a copy: the count at 3 for 2, the start
time check removed, e5r counted; each must make a named trial fail. Records `e5d/readout-trials.txt`,
`e5d/readout-mutants.txt`.

**2.4 After the block (the next NEXT).** `e5d/readcheck.py`, `S-02/e5c/readcheck.py`'s form with stop 1's values (the
same build record and commit; six e5o boots; T-04d's matrix-reference line 3 as each boot's reference, the word diff
exactly the `-smp` word and the run folder; the block's log, its `run-block: block exit=0` and run-time check lines and
the owner's summary line; R307's `Checksums:` count 0 in the build's raw listings; R312's shadow lines and
`nofield2` over the new inputs; kernel-log I/O-error lines in the block's window, as data). It is that form, not a new
read check, so no seed try (R317 item 4). Then `python3 -I -B docs/evidence/SP-02/e5d/e5d_gate.py --rev <stop-1
commit> --work build/sp02/e5d/<new> --run <the six folders>` into `e5d/readout.txt`; records as `S-02/e5c/records_c.py`
makes them (run.txt, QEMU lines, word diffs, serial excerpts without the od dumps) into `e5d/records/`; `e5d/e5d.md`
with the verdict, its scope and the assumptions (QEMU 8.2.2, TCG, one virtual CPU, no `-icount`, the WSL2 host, tracing
off, `reference` on M1-M5, checker-v7 rules with the run gate not run (R212), the machine's state).

## 3. Stop 1 also: the `PERM_TEST` search (data, no QEMU)
`docs/evidence/SP-02/perm/perm_search.py` (stdlib, `python3 -I -B`, read only), run as `python3 -I -B
docs/evidence/SP-02/perm/perm_search.py > docs/evidence/SP-02/perm/perm-search.txt`, both rows (C6 and C7):
1. Inputs: `decode.txt` exists; each text file exists, is non-empty, and has decode.txt's `text_bytes` and
   `text_sha256`; HEAD's blob of `docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C<n>.kev` has decode.txt's
   `kev_sha256`. A failed input stops the search (`perm_search=STOPPED <why>`), never a count.
2. The capture's arguments: each text's `TRACE_TRACELOGGER_ARGS` header line, whether `-a` is one of its words, and
   `KT_ARGS` from `target/include/lab_ktrace.h` at the run's manifest `git_commit`.
3. Counts per row: event lines; every class name in the class column with its count (so a Security class line shows
   whatever traceprinter calls the class); lines whose event label is exactly `PERM_TEST`; lines holding `PERM_TEST`
   anywhere; lines holding `perm` in any case (a wider net, with the first 5 as data).
4. Last line: `perm_test=FOUND <n>` or `perm_test=NONE_FOUND security_class_enabled_by_args=<yes|no>`. No verdict.

It is a new read check, so a seed try (R317 item 4): planted texts under `build/sp02/perm-try/` (one with a
`PERM_TEST` line in a Security class line, one with a size that is not decode.txt's, one with `-a` in its arguments)
through a `--root` option that only the try uses, recorded as `perm/perm-try.txt`, marked as tries, not a record.
The stop note says what a NONE_FOUND with no `-a` means: the committed trace cannot show whether the kernel would
record the policy's checks; an auditor reading a row's own trace would need `-a` in lab_test's capture, a lab change
that R323 leaves for a later choice.

## 4. How OR1-OR5 come to the lead (stop 2)
`docs/evidence/SP-02/stop-2.md`, one part per rule. Each: E6's `open_rule` line and the scratch parser's choice
(`S-02/e6/readout.txt` lines 23-27); the spec lines it leaves open, quoted with their numbers; two or three options,
each with what it costs and what it rules out, and what T-11 (the contract-v5 card) would build for it; a
recommendation. Then D7.4's ddmin note (a per-tick `lidar_age` ddmin over C7's 701 ticks needs up to 526 override
lines against 256 per kind) with its options. The candidate options, to be written out there:
- OR1 (F2/F3 have no scenario key; the campaign file has no grammar; `:1662`): the campaign file's row grammar in the
  spec now; or the spec says T-11 keeps the runner's arm list and T-13 defines the campaign file; or `f2_at_tick` /
  `f3_at_tick` scenario keys.
- OR2 (F5 in a v5 file; `log_latency_ticks` beside the `log_delay` keys; D6.2 (a), `:1337`): refused in v5 (F5 is any
  delay of 1 or more by bounds or overrides); kept as the delay of every write with no override when no bounds are
  given, refused beside bounds; kept for v4 files only.
- OR3 (`lidar_latency_ticks` beside D6.3's per-tick ages; `:1364`): the same three shapes for the lidar.
- OR4 and OR5 (no ranges for the F6 and F7 keys; `:1660-1661`): E6's parser's ranges; or ranges tied to the run
  (`f6_at_tick`, `f7_at_tick` after the start allowance; `f7_priority` within a stated band below the runner's);
  OR5's `f7_threads` waits on stop 1's CPU count.
- OR6-OR14 (`needed_by=none`) are listed with E6's choices as T-11's, without options (Q-P11).
The note is written while the block waits or runs (reading and writing only, R318) (Q-P7).

## 5. The amendment section's outline (no text yet)
**Place.** Appended at the end of `docs/spec-v1.md`, after "UNVERIFIED and not measured (stop 3)": `## Amendments from
S-02 (SP-02), <date>`. Nothing above it is edited, so every line number other records cite (`results.md`'s
`spec-v1.md:1662` and the rest) stays true (Q-P8).
**Opening.** It wins over the earlier text where they differ (R323); one paragraph per FAIL or INCONCLUSIVE row of
`S-02/results.md`'s table, each opening with the row's experiment and verdict as R323 closed it, then: the rule or
rules it changes, the change, why, the rulings it rests on, and its record (committed path and the readout's command);
every timing statement "in emulation, under the assumptions in <the note>"; then the section's own UNVERIFIED list.
A sentence names E1 and E7 (PASS) and their decisions as unchanged (Q-P9).
1. **E2 (FAIL).** Rules: D2.10's table, D7.6 (a), D2.6's inputs (`:577-579`), D6.9's S-02 line (`:1509-1510`).
   Change: wording only (R300): where these speak of the lab's committed records they mean runs with `mutant=none`;
   the 16 mutation runs (manifest `mutant=m1` .. `m24`, deliberately broken builds of simd and lab_test) are named
   apart. No rule changes. Why: E2.h's FAILs are all in mutation runs (`mutant=none`: 297 PASS, 0 FAIL, 2
   INCONCLUSIVE from F-H3); E2.q PASS 10 of 10. Data carried: F-H5 (D6.9's REPLY-blocked case is in the 32 L2 rows and
   one M5 row only), F-H6 for T-12's `a_max` (not a value). Records: `e2/e2h.txt`, `e2/readout-q.txt`, `e2/e2q.md`,
   `stop-h.md`.
2. **E3 (INCONCLUSIVE "HAM not installed").** Rules: D10.2 (a) applies (R256), so D10.1 (a) does not; F8 is not in
   v1.0 (the fault table says so, with the reason); K8 does not exist; D2.8 (a)'s K8 shape and `R_regain` stay unused;
   D7.5's reserved F8 keys stay unused. Requirement 10.A per Q-P10. Record: `e3/ham-close.txt` and its command.
3. **E4 (FAIL).** Rules: section 3's facts (`:782-784`) and D5.1's table (`:1154-1162`, its "Committed runs"
   column; "Closed from T-03c's CLIENT form" is line 1156). Changes: (a) the `mutant=none` scoping of item 1 (E4's
   fault and log FAILs are all in mutation runs); (b) F-H1: the lab writes `access=none` for a granted connect with
   neither read nor write (a stat) since `38e41ef`, read from `target/include/sim_core.h:1195-1200` at the SP-02
   commit, and `?` only for a value outside the four; E4's one client mismatch, in `T-03c/lab-20261116T212748Z`
   (`98463ac`, before `38e41ef`; `mutant=none`), is `access=?` in `simd.I1` for that stat: the older form, named as
   such; D5.1's "Closed from T-03c's CLIENT form" holds for its pid, uid, gid and type. F-H3 (two T-03b runs'
   unreadable sections) as recorded. Records: `e4/records.txt`, `stop-h.md` F-H1.
4. **E5 (FAIL).** Rules: D4.9 (a) and, by stop 1's line, D4.5 (a). Content: c3 FAIL (3 of 30, two CPUs), c1 PASS, c2
   FAIL by its reading with E5 (a)'s base rate beside it and no attribution to the hog (Q-P6), d43 PASS so D4.3 (a)
   holds as tested and is unchanged; then the branch e5d_gate.py's last line selects, both written from R323 before
   the data: one CPU (D4.5 (a)'s two virtual CPUs become one, Q-P5; Requirement 4.A then lists one; T-07 makes the lab
   change and says how F7's hog runs keep their meaning) or two CPUs (D4.9 states the measured withholding rate,
   Q-P4; withheld rows INCONCLUSIVE as D4.3 (a) rules). The 5 ms in D4.2 and D4.9 (a) is not relaxed in either. Data:
   Q4c's one-CPU table, E5 (a)'s traced runs (5 withheld, why only traced UNVERIFIED), the tracing overhead
   (+0.104 ms p99). Records: `e5/readout-a.txt`, `e5b/readout.txt`, `e5c/readout.txt`, `SP-02/e5d/readout.txt`, each
   with its note's assumptions.
5. **E6 (INCONCLUSIVE).** Rules: D7.4, D7.5 (`:1660-1662`), D6.2 (a) and D6.3 (a) for OR1-OR5, as ruled at stop 2,
   one part per rule; D7.4's ddmin note as data and the ruling's choice. Records: `e6/readout.txt`,
   `e6/redgreen.txt`, `stop-h.md` F-H4.
6. **E8 (FAIL).** Rule: D12.1 (b)'s condition is not met, so (a) applies by R256's own clause and the owner's R323
   decision: no libsecpolev auditor in v1.0; the README names it future work; the rogue-process test (unauthorized
   motor access, graded from the plant's own DENIED records since checker-v2) stays and is featured. Data for a later
   choice: the first record's EACCES; the copy's three changes (type, learned part A, the attach from the docs);
   init rc=0 with the copy beside tracelogger in both runs; E8a no event of C9's processes with drop count 0
   (F-Q5b-2); E8b's exchanged names (F-Q5b-1, cause UNVERIFIED; nothing relies on E8b's names, R323 Q-E8-1);
   `pidin -f a_n` prints a process's type (R322); the `PERM_TEST` search's result with F5's `-a` fact. Section 12's
   fact "whether both can run in one run is UNVERIFIED" gets E8's data beside it. Records: `e8/e8.md`,
   `e8q5/e8q5b.md`, `e8q5/readout.txt`, `SP-02/perm/perm-search.txt`.

## 6. Acceptance
- **A1:** `e5d/readout.txt`: six counted runs' `inputs=PASS` and `complete=PASS`, and its `E5d.c3_1cpu=` line.
- **A2:** `docs/evidence/SP-02/a2_check.py`: reads `S-02/results.md`'s table from HEAD's blob, keeps the rows whose
  Verdict cell holds FAIL or INCONCLUSIVE (E2, E3, E4, E5, E6, E8), finds the section's paragraphs by their opening
  `**E<n> (`, and for each row needs exactly one paragraph that names every D-rule of the row's last cell, has a
  `Change:` part, and names a record path that exists at HEAD. It prints the rows and the paragraphs, then
  `a2=PASS|FAIL`. New, so seed tries on planted copies: a paragraph removed, a rule name removed, a record path that
  does not exist; each must give FAIL.
- **A3:** `docs/evidence/SP-02/a3_check.py`, S-02's `a4a5_close.py` way of telling builder commits (subject starting
  `SP-02 `, not a ruling commit `SP-02 R<n>:`): `git show --name-only` of each lists only `docs/spec-v1.md` and paths
  under `docs/evidence/SP-02/`. A seed counts an owner commit as the builder's and must FAIL.
- **A4:** before each commit, `make host-test` and `make hero-test` exit 0, run as S-02 ran them (a scratch wrapper
  under `build/sp02/`, `timeout`, stdin from /dev/null; `compgen -e` checked for `QNX_` names first), copied into
  `suite-<step>{,-host,-hero,-times}.txt` with the home folder written as `~`. R305: a crash or corruption reruns once,
  both recorded; `git fsck --full` before the close.
- **A5:** `docs/evidence/SP-02/report.md` per WORKFLOW's template.

## 7. Order and stops
1. **Now (NEXT 58):** this plan and `next-58.txt`; the suite; commit by explicit path; the owner's
   `! tools/loop/handoff.sh docs/evidence/SP-02/plan.md`. STOP.
2. **Stop 1 (after the OK):** sections 2.1-2.3 and 3: reuse check, block, diff, blockcheck try, readout with trials
   and mutants, the `PERM_TEST` search and its try and record; `stop-1.md` (and `stop-2.md` if Q-P7 says so); suite;
   commit; hand-off. STOP for the listing; then the owner's block.
3. **The record (and stop 2, if separate):** section 2.4; suite; commit; hand-off. STOP for the OR1-OR5 ruling (or
   the close, by Q-P7). If `D4.9=open`, STOP there.
4. **The close:** the section in `docs/spec-v1.md`; SP-01's `spec_check.py` run on it as data (its citations and
   banned words; the section's own line references read at its commit); A2 and A3 with their seeds; `git fsck --full`;
   `report.md`; suite; commit; hand-off.

## 8. Questions for the lead (each with a recommendation)
- **Q-P1 Reuse.** Reuse Q4c's image and record when 2.1's checks pass (F1: no lab file has changed since its build);
  a failed check brings a build proposal instead. Recommended: yes.
- **Q-P2 Counted runs.** Only the six new runs count (started after the readout's commit); Q4c's two `e5o` runs (0 of
  10 withheld, seen) never count. Recommended: yes.
- **Q-P3 An INCONCLUSIVE E5d.** R323's rule names PASS and "more withheld" only. Recommended: `D4.9=open`, a stop, no
  D4.9 text; a rerun is its own stop on health.
- **Q-P4 "The measured withholding rate"** in the two-CPU branch. Recommended: both, the two-CPU rate D4.9 keeps
  (3 of 30, E5 (a)) and the one-CPU count beside it.
- **Q-P5 D4.5 (a).** In the one-CPU branch the amendment names D4.5 (a)'s "two virtual CPUs" as changed to one
  (published runs follow the lab's normal runs) and Requirement 4.A lists one. Recommended: yes.
- **Q-P6 E5.c2.** Written as FAIL by its fixed reading with E5 (a)'s base rate beside it, attributed to nothing, no
  number changed; F7's hog-between meaning under the chosen CPU count is T-07's (R323). Recommended: yes.
- **Q-P7 Fewer hops.** Commit `stop-2.md` with stop 1 and hand both off in one round (two hand-off commands), so the
  OR1-OR5 ruling comes while the block waits; the record, the section and the report then go in one close round
  (unless `D4.9=open`). Recommended: yes; otherwise the card's order (stop 2 after stop 1's record).
- **Q-P8 Place.** Appended at the end, nothing above edited (no pointer lines, no Status-line change), so cited line
  numbers stay true. Recommended: yes; the other choice is one pointer line under each amended decision.
- **Q-P9 E1 and E7.** One sentence naming them unchanged. Recommended: yes.
- **Q-P10 Requirement 10.A.** The amendment says D10.2 (a) applies on S-02's record; R256's schedule for the owner's
  10.A step (before the freeze card) is unchanged, and an installed HAM would bring D10.1 back only by a new
  amendment. Recommended: yes; the other choice closes F8 for v1.0 outright.
- **Q-P11 OR6-OR14** (E6's open rules no file needed): listed in stop 2 with E6's choices as T-11's, no options.
  Recommended: yes.
- **Q-P12 Rulings in the section.** Each paragraph names the rulings it rests on (R300, R323, the stop rulings); no
  `Ruling:` line is left pending. If the close ruling changes words, they are applied word for word by script and
  checked by a diff that allows only the ruled lines (SP-01's lesson). Recommended: yes.

## 9. What this plan does not answer
- E5d's result, and so which D4.9 branch is written. Why two-CPU TCG runs stalled here (UNVERIFIED, R321).
- Whether the kernel records `PERM_TEST` with `-a`: no traced row with `-a` exists, and making one is a lab change.
- How F7's hog runs keep their meaning on one CPU (T-07, R323), and OR1-OR5's answers (stop 2's ruling).
- Whether HAM can be installed (Requirement 10.A, the owner's step).

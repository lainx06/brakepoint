# T-03a review package (R1, R26; R50: commits 1-8, then stop)

Builder: Opus 5.5. Base `47503a4` (lead: T-03a card). Plan `f79d574`, approved by R50 (recorded verbatim in
`plan.md`). Nothing has run on the target yet: every result below is from the host, inside the sandbox. Not pushed.

## What the lead reviews
- `review-r1-r26.diff`: `git diff 47503a4 0773e0b -- Makefile host/ target/image/ locks/`, 786 lines, SHA-256
  `e9ab048855541d784ab57eb9a5c17730b8404a6c06e678b269909caf624b8b36` (`sha256sum docs/evidence/T-03a/review-r1-r26.diff`).
  Files (`git diff --numstat`, added/removed lines): `Makefile` +35/-18, `host/a6_check.py` +316/-18,
  `host/evidence.py` +40/-14, `host/qemu-run.sh` +7/-3, `target/image/autorun.sh` +13/-1; 5 files, 411 insertions,
  54 deletions. `locks/` is unchanged.
- The lab mutants: `mutants/m16.patch` .. `m21.patch` (what each must make FAIL: the table of commands below).
- The frozen numbers: `host-model-sweep.txt` (R50 Q7).
- `compile-check.sh` and its output `compile-check.txt` (sandbox, `ntox86_64-gcc -Werror`): `compile check: PASS`,
  62 OK lines (20 programs; m1-m21 each apply to a clean copy of `target/`, without fuzz, and the patched program
  builds).
- `a5-sandbox.txt` (`make a5-check` in the sandbox): every item PASS except `git status --porcelain is empty`, which
  lists only the sandbox's placeholder files (`.bashrc`, `.gitconfig`, ... and `tests/baseline`); outside the sandbox
  that item is the owner's check.

## Commits
| # | Commit | Content | `make host-test` |
|---|---|---|---|
| 0 | `f79d574` | plan | 379 |
| 1 | `399d23c` | R50 in plan.md; contract v3, `sim_log.h`, `sim_ctl.h`; scenario and trace formats; controller guide | 386 |
| 2 | `889e13f` | core: log rule, FAULT records, replay and print, SUMMARY's T-03a form, optional key; trace reader | 411 |
| 3 | `51c7e93` | simd: `/dev/sim/log`, `/dev/sim/ctl`, F2/F3 at the armed tick; source guard | 412 |
| 4 | `f30cafe` | runner; its source guard | 415 |
| 5 | `17b66a7` | `ctrl_core.h`, the three controllers, `log_client`, fixtures, host model (numbers frozen) | 432 |
| 6 | `7f376cf` | `lab_test`, `lab_judge.h`; Makefile, autorun, qemu-run; m16-m21; compile check | 448 |
| 7 | `0773e0b` | evidence.py, a6's lab rules (8, 9, 10, 11, Q12), features_table refuses lab runs | 461 |
| 8 | this | review package | 461 |
Each count is the `host-test: PASS (N tests, 0 skipped)` line of the run made just before that commit. Commit 5's
message says 434; the run printed 432 (corrected in commit 6's message).

## Points for the lead (deviations from the plan, and what the code decided)
1. **Close of a waiting log writer** uses `io_close_dup` (the resource-manager guide's page, matching `scoid`/`coid`,
   `MsgError()` with `EBADF`); the plan said `close_ocb`. Recorded in plan.md's R50 notes.
2. **lab_test's judgments are portable C** (`target/include/lab_judge.h`), run on the host by
   `tests/host/lab_judge_host.c`: `test_lab_judge.py` gives each row a PASS case on core-printed traces of the real
   fixtures and shows each condition of its PASS expression failing once (T-01 M5 lesson). Not in the plan; stricter.
3. **R50 Q12 and Q18 built**: each TEST line ends `trace_sha256=<hex>` of the trace file it judged, and a6 requires
   the printed section to have that hash (every lab run, mutant runs included); row **D1** replays C7's accept log on
   the target with `simd --replay` and compares plant, accept log, LOG, FAULT and CONTACT lines. So lab_test has 12
   rows: C1-C8, L1-L3, D1.
4. **a6 rule 11** (the matrix re-judged in Python from the documents) and rule 8-lab are tested on a made-up lab
   acceptance log built from core-printed sections (`tests/host/test_a6_lab.py`; rule 9 replayed it through
   `7f376cf`'s core). They meet a real lab run folder first in the lab run (U8).
5. **T-02's committed L2 patch** (`docs/evidence/T-02/l2-prefix-map.patch`) must keep reverse-applying
   (`test_l2_patch.py`): the new groups are a separate `GROUPS += runner controllers` line outside its context, not an
   edit of the `GROUPS :=` line.
6. **Tests changed, each with its reason in the file**: two `test_sim_core` format lines (the T-03a SCENARIO and
   SUMMARY form, R50 Q5); `test_sim_replay` compares T-03a cores with T-02 cores after `sim_model.to_t02_form()`, which
   removes only the T-03a additions and refuses anything else, and checks both forms were compared; two message needles
   (`test_a6_sim`: the accept log holds more than WRITER/ACCEPT; `test_a6_check`: the CLI names lab runs); two
   `test_simd_source` mutation needles moved to `on_tick`'s new text (same intent) and its allowed call list gained
   step 10's `fire_fault` and `reply_due_logs`; `test_mutants`' unknown example moved from m16 to m22. Extended, not
   weakened: the fixture-folder list, the R42 wall-gap sweep (19 inputs: the 8 lab fixtures with made-up LOG/FAULT
   logs), the mutant lists.
7. **kill() cleanup priority** (the kill() page): a process killed by a signal is cleaned up at the sender's priority,
   here simd's 40. C4 and L3 (F2) may therefore show one late tick; L3 keeps its no-STALL condition (stricter). In
   emulation, UNVERIFIED until U8.
8. **The host model's loop phase** has no effect (one 10 ms loop per 10 ms tick reads that tick's one reading); drift
   into a skipped tick is what the lateness sweep covers. The reference keeps a gap at up to 5 ticks of lateness at
   the critical moment; contact from 6 (`host-model-sweep.txt`).
9. **m1-m15** apply to the new simd with line offsets only (no fuzz, none regenerated) and their simd builds; not
   re-run on `sim` (R50 Q11: UNVERIFIED in the report).
10. **UNVERIFIED until the target runs** (no qcc or QEMU in the sandbox): that a SIGKILLed waiting writer comes back
    `unblocked` (the docs say so; L3 accepts `closed` too); that `write(fd, buf, 0)` reaches simd and gets `EINVAL`
    (L1 checks it strictly; if QNX's libc does not send a 0-byte write, L1 FAILs and I report it); that
    `POSIX_SPAWN_SETSCHEDULER`/`SETSCHEDPARAM` start both children at `SCHED_RR` 10; the reference's thread priorities
    (30, 10) and the runner's 35; every timing figure (in emulation, under the assumptions in the report).

## The 15 approved commands (R50 Q15), after the lead's OK on this package
Each outside the sandbox as one approved command, in the background:
`timeout --kill-after=30 1500 make <target> > build/console/t03a-<name>.txt 2>&1`; its console output copied into the
run folder as `make-output.txt` with `$HOME` replaced by `~`; free disk and memory recorded before each.

| # | Command | Expected (the mutant's own run is its red) |
|---|---|---|
| U1 | `make lab MUTANT=m16` | FAIL: C7 (no contact), L1 (write blocked < 50 ticks; log rule), L2 (replied at the accept tick), L3 (replied at once) |
| U2 | `make lab MUTANT=m17` | FAIL: C4, C5, L1, L3 (no FAULT F2/F3 line) |
| U3 | `make lab MUTANT=m18` | FAIL: every row whose controller lives to the end (C1-C3, C5-C8, L2): its group is left running |
| U4 | `make lab MUTANT=m19` | FAIL: L1, L2 and every row with LOG lines (C6, C7, C8): replied at tick + L + 1 |
| U5 | `make lab MUTANT=m20` | FAIL: L3 (the killed writer's write is replied at its due tick, not unblocked) |
| U6 | `make lab MUTANT=m21` | FAIL: L2 (STALL lines, ticks late while simd waits); L1 |
| U7 | `make lab MUTANT=m1` | FAIL: C5 (no EXPIRED; the frozen controller's robot reaches the person) |
| U8 | `make lab` | COMPLETE; TESTS total=12 pass=12; a6 PASS (rules 1-11, Q12) |
| U9 | `make sim` | COMPLETE; 21/21 PASS; a6 PASS |
| U10-U13 | `make features`, `make boot-test`, `make secpol`, `make trace` | COMPLETE with their results; `features_table.py` on the new features, secpol and trace runs: exit 0, 9 PASS rows |
| U14-U15 | `make target`; `make -C build/clone2 target` (`build/clone2`: a `git clone` of this repository at the same commit, made in the sandbox) | L2: every binary identical |

About 50-60 minutes in all (a lab run: about 3-4 minutes; m18 adds about 5 s per row while the runner waits to reap
the group it did not kill; m21 adds simd's own waits). Stop rules (R34, R38): stop and report, with no re-run and no
fix, if a run times out or is not COMPLETE, a mutant makes no row FAIL, any U8 row is FAIL or INCONCLUSIVE (a
timing-only FAIL stays a FAIL), U9 is not 21/21, or U14/U15 differ. The order is the card's: the lab mutant reds,
then the lab run, then the sim regression run.

After the runs: a6 and trace-hashes on the runs; `mutation.md`, `determinism.md`, `acceptance-checks.sh`; `report.md`.

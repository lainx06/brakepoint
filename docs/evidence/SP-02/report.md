## SP-02 report

`docs/spec-v1.md` has one new dated section at its end, "Amendments from S-02 (SP-02), 2026-12-01" (183 lines added,
none removed). It wins over the earlier text where they differ (R323). It has one paragraph for each S-02 FAIL or
INCONCLUSIVE row (E2, E3, E4, E5, E6, E8), and each paragraph names its rules, its change, the rulings it rests on and
its record. D4.9 follows the one-CPU measurement by R323's rule, fixed before the run. **E5d gave `E5d.c3_1cpu=FAIL`: 2
of 30 rows withheld, so the lab keeps two virtual CPUs (`D4.9=two-CPU`).** As R324 ruled, OR5's `f7_threads` bound comes
from that line: 1 .. 2. This card changed no lab, checker, fixture, threshold, baseline, image or committed run, and no
file outside `docs/spec-v1.md` and `docs/evidence/SP-02/`. The builder ran no QEMU and built nothing; the six boots were
the owner's one command (R324). Nothing is pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan (`bc71f06`; NEXT 58) | 0 (suite) | accepted, Q-P1..Q-P12 as recommended (NEXT 59) |
| Stop 1 and stop 2 (`f59f710`; NEXT 59): reuse check, block, readout with trials and mutants, the `PERM_TEST` search, OR1-OR5 options | 0 (reuse check, trials, mutants, search and its tries, suite) | accepted by R324: block `bd2b9671...` listed, OR1-OR5 ruled |
| The owner's block (`5b31e28`, 2026-12-01T19:56:52Z) | 0 (`run-block: block exit=0`, run-time check PASS) | six `e5o` boots, each `qemu_rc=0 stop_how=guest done_lines=1` |
| E5d record (`39afeb1`; NEXT 60 step 1) | 0 (readcheck, readout, records, nofield2, suite) | `readcheck=PASS (80 checks)`; `E5d.c3_1cpu=FAIL`; `D4.9=two-CPU` |
| Close A (`555bee9`; NEXT 60 step 2): the section, A2's and A3's scripts, the quote check | 0 (tries on the draft, suite) | the section committed |
| Close B (the commit that adds this file): the records at `555bee9` and this report | 0 (A2, A3, quote check and their seeds, spec_check as data, fsck, suite) | below |

Acceptance (every command from the repository root):
- **A1 PASS:** `docs/evidence/SP-02/e5d/readout.txt`
  (`python3 -I -B docs/evidence/SP-02/e5d/e5d_gate.py --rev f59f710 --work build/sp02/e5d/r1 --run <the six folders>`,
  exit 0): `grep -c '\.inputs=PASS'` -> 6 and `grep -c '\.complete=PASS'` -> 6 (one per counted run; every run counted);
  its last two lines: `E5d.c3_1cpu=FAIL 2 rows withheld (at most 1 in 30)` and
  `D4.9=two-CPU (R323's rule, fixed before the run: ...)`. Before it, the read check
  `python3 -I -B docs/evidence/SP-02/e5d/readcheck.py` -> `readcheck=PASS (80 checks)` (`e5d/readcheck.txt`).
- **A2 PASS:** `python3 -I -B docs/evidence/SP-02/a2_check.py` at `555bee9` (`a2-check.txt`) -> exit 0,
  `a2=PASS (6 rows: E2 E3 E4 E5 E6 E8)`: each row's one paragraph names every rule of its last cell, holds `Change:`,
  and every repository path it names exists at `555bee9` (E1 and E7 are kept out: their bold verdict is PASS). Seeds:
  `python3 -I -B docs/evidence/SP-02/a2_seed.py` (`a2-seed.txt`) -> exit 0, `a2_seed=PASS (7 cases)`: the copy unchanged
  PASS; a paragraph removed, a rule name removed, a record path that does not exist, "Change:" removed, a paragraph
  given twice and an opening line broken each FAIL, naming exactly the planted row.
- **A3 PASS:** `python3 -I -B docs/evidence/SP-02/a3_check.py` at `555bee9` (`a3-check.txt`) -> exit 0,
  `a3=PASS (4 builder commits)`: `bc71f06` (6 paths), `f59f710` (23), `39afeb1` (45), `555bee9` (9), each listing only
  `docs/spec-v1.md` and paths under `docs/evidence/SP-02/`; R324's `5b31e28` is not counted. Seed:
  `... a3_check.py --seed` (`a3-seed.txt`) counts R324's ruling commit too and FAILs on it alone
  (`docs/tasks/SP-02.md`). This commit (close B) is not in that range: `git status --short --untracked-files=all` before
  it (`suite-close.txt`'s last header line) lists only paths under `docs/evidence/SP-02/`.
- **A4 PASS:** `make host-test` and `make hero-test` exit 0 before each builder commit of this card (`suite-plan*`,
  `suite-stop1*`, `suite-e5d*`, `suite-closeA*`, `suite-close*`): host-test PASS 1575 tests with every tools folder
  PASS, hero-test PASS 56, 0 skipped, each time. Each ran in the builder's sandboxed shell with the SDP not loaded
  (`compgen -e` checked for `QNX_` names first); 0 kernel fault lines after each; none faulted (R305).
- **A5:** this file.

Also shown at the close:
- **The quoted words** (Q-P12; SP-01's lesson): `python3 -I -B docs/evidence/SP-02/quote_check.py` (`quote-check.txt`)
  -> exit 0, `quote_check=PASS (23 quotes, 0 not found)`: each of the section's double-quoted strings is word for word
  in the committed file it quotes (R324's rulings in `docs/tasks/SP-02.md`, R323's and R300's in `docs/tasks/S-02.md`,
  the spec's own text above the section, results.md, the read check, `38e41ef`'s message). Seed (`quote-seed.txt`): one
  word of the first R324 quote changed -> that quote alone FAILs.
- **SP-01's spec_check as data:** `bash --norc docs/evidence/SP-02/spec_check_close.sh` (`spec-check-close.txt`): at
  `555bee9`, `--final`: every check PASS (FINAL `spec_at_rev=same`, WORDS `words=7 allowed=0`, PATH `paths=455`,
  PATH-BARE `bare=0`, HEADING-UNIQUE `headings=124`) but PATH-STALE, which FAILs with 32 failures; the spec as it was
  before the section (`5b31e28`'s blob) gives the same 32 against the same tree, so `path_stale_new=0`.
- **`git fsck --full`** (R305, before the close): exit 0, 236 lines, every one `dangling`, no other line
  (`fsck-close.txt`).

Tests: the suite before every builder commit passed, each exit 0 (A4). No test was added or changed: the card's scripts
are evidence scripts with their own seed tries.

Tool versions and exact command lines:
- Host: WSL2, `Linux 6.18.58.1-microsoft-standard-WSL2` x86_64; Python 3.12.3 (`/usr/bin/python3`); git 2.43.0
  (`/usr/bin/git`; the scripts run it by that path with an environment built for it, read commands only).
- The owner's block: QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`),
  TCG, `-smp 1`, 1 GiB, no `-icount`; stop Q4c's image, built with QNX SDP 8.0 (`ntox86_64-gcc` 12.2.0, SDP make 4.4.1)
  at `5d4586b` (build record `cbe6d1e4...`). The builder used no SDP tool, qcc or QEMU.
- Every command line is in the evidence file it produced (its first lines) and in `e5d/e5d.md` section 2.

Hashes (SHA-256):
- `docs/spec-v1.md` at close A: `1bfd5e33f8311d7b30930f3b767e372ecbe249b4a194968a2b94b67f0870dd65`; before this card:
  `a2350568c680a952d3027c415a0a634933d400a7812cf3dc11744c1afa8742a5`.
- The E5d readout's scripts: `e5d/e5d_gate.py` `23d4091ab83c010d8ab1068b3747375a69cd314233fdeda20ff133eadf440c74`;
  `S-02/scratch/e5c_gate.py` `a9bb705b53e51088ce460d9de15e8415a0aea85204a64510adf91b08b0059b60`;
  `S-02/scratch/e5_gate.py` `77b52010d0b25bbb499fcb4ff84ef5d97efdadd601e9678b96bb407d87da00ee`; the checker-v7 archive
  `394396e7f245f84d423cf11ac4ab902d97d6ef404b09c72d693227dd1d1aabbc`.
- The block `e5d/block-e5d.sh` `bd2b9671a336e3a6cdf08d18326c8ae2b152562da464cf394d00e037dcde3ba7`; its uses file
  `S-02/q4c/e5-run-q4c.sh` `8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4`; the build record
  `cbe6d1e4fa4d5537310af0d702a5bb79777b159fc9db8804b8e04c590f4685c9`; the booted image files `e5c_ifs`
  `2bfdd3d6f61e9fad...`, `e5c_vmdk` `75cd44cc1fd900a8...`, `e5c_disk` `e185f2b9f2210c34...` (each run's run.txt).
- The close scripts: `a2_check.py` `35cef63e520745da75b9d8874e6eedca25df72db0df59b37b0e1da9cd7182cec`; `a2_seed.py`
  `fa891cf953c48a7687ae825b5f5413c0c3f3a4298c2147b52002a645ea11aa6a`; `a3_check.py`
  `a88441d8cb3758897897fc364ad688a64b88409d148cdf769b358939b86a467c`; `quote_check.py`
  `13e411e60e8b08a68daf7cf2275c56d5b473a14f6fde6a74d7980fdb9c92cb8d`; `spec_check_close.sh`
  `16ff326d0d600b05ab758401f0ff98f36616ef50e5b994f7a9460b59dbf5c891`.
- Every other file of step 1 is in `e5d-files.sha256` and every file of close B in `close-files.sha256` (each checked by
  `sha256sum -c` after its suite); close A's five files are the hashes above.

Commit: `39afeb1` (E5d record), `555bee9` (close A) and the commit that adds this file (close B); not pushed.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout, no escalation. At stop 1, two forks of the
builder's session (same model) drafted `perm/` and `stop-2.md`; the builder read both in full. This session (NEXT 60)
used no agent. Compaction: none.

Assumptions every verdict depends on: E5d's verdict is in emulation, under the assumptions in `e5d/e5d.md` section 1:
QEMU 8.2.2, TCG, one virtual CPU, 1 GiB, no `-icount`, no `sleep=`, the WSL2 host on the owner's PC (memory with EXPO on
Auto, R306), Docker Desktop quit (NEXT 60), the guest's `CLOCK_MONOTONIC` read by simd with no host time per cycle, the
virtual CPU speed UNVERIFIED, tick 10 ms, measure 2 against 5,000,000 ns, tracing off, `reference` on M1-M5,
checker-v7's rules with the run gate not run (R212). The spec section states rules; it gives no verdict on a controller.
The amendments rest on S-02's records as R323 closed them and on R324's rulings.

UNVERIFIED (not run or not checked):
- The section's own list (its last paragraph): why two-CPU TCG runs stall on this host; what made E5d's two late cycles
  (both M2) and whether the journal's clock step during run 3 relates to its 10.020 ms cycle; whether a longer series
  gives the same rates; what a hog at a tied priority does, and that more busy FIFO threads than CPUs add no load; how
  F7's hog runs keep their meaning on two CPUs (T-07); whether `-a` records `PERM_TEST`; F-Q5b-1's and F-Q5b-2's causes;
  whether HAM can be installed; OR1-OR14 in any reader.
- The host's other load during the block; NEXT 60 holds no `wsl -l -v` output.
- The kernel log's times are mapped by the journal's boot list; the one cross-check (the "Time jumped backwards" line)
  puts the mapping about 2.8 s off there; no other line was cross-checked.

Deviations from the card and open questions:
1. **Three commits this round, not one close.** Step 1 was committed on its own (`39afeb1`, the stop point NEXT 60 names
   (R218)). The close has two commits (SP-01's lesson): A2, A3, the quote check and spec_check's `--final` read the
   committed section, so they ran after close A.
2. **Checks stricter than the plan:** A2 needs every repository path a paragraph names to exist at the commit (the plan
   asked for one record path); a quote check (`quote_check.py`, with a seed) was added for Q-P12's "word for word". A3's
   script prints each commit's suite files as A4 data.
3. **The read check's kernel-log clock:** it maps kernel times by the journal's boot list (S-02's lesson), not the clock
   minus `/proc/uptime` as stop Q4c's form did; it prints the old estimate beside it (877 s earlier). Data only.
4. **Records:** stop Q4c's build record, manifest and step logs are not copied again into `e5d/records/`; `records_d.py`
   shows each committed copy under `S-02/e5c/records/` equal to its source today.
5. **Plain line numbers in the section.** It cites this file's own lines without a path ("lines 577-579"): spec_check
   checks a `path:line` against the spec's read-at commit (`19158a18`), where the spec's lines are not today's. Its one
   `path:line` (`target/include/sim_core.h:1195-1200`) is unchanged since `19158a18`.
6. **spec_check FAILs at HEAD on PATH-STALE** with 32 failures that were there before this card (the files it cites
   moved after `19158a18`); the section adds none (`path_stale_new=0`). Whether the read-at line should move is for the
   lead.

Mistakes this round:
- **E5's paragraph first said "Change, by R323's rule"** with no "Change:"; A2's first try on the draft caught it.
- **A2's first version took `target/include/sim_core.h:1195-1200` as a missing path** (the line range not left out); its
  first try showed it, fixed before any record.
- **Requirement 4.A misread in the draft:** it asks for "the number of virtual CPUs" and names no number; caught on
  re-reading, reworded.
- **E8's pass condition was first quoted not word for word** (the text dropped "CUSTOM_PERM" and its parenthesis);
  caught while writing the quote check, before it ran.
- **The read check's first try printed the journal's monotonic times mapped by the boot list** as if they were the
  kernel log's clock; they are another clock (about 809 s apart here). Data lines only; fixed before the record.

Lessons for CLAUDE.md (owner applies):
- The journal's own monotonic timestamp is not the kernel log's clock on this WSL host (about 809 s apart): to place a
  kernel line, map it by the boot list and check one line against the journal's stored wall time for the same message
  (SP-02 E5d).
- A spec check that reads backtick spans one line at a time needs every span on one line: wrap a spec draft with spans
  kept whole (SP-02 close).

The owner's first step: type `! tools/loop/handoff.sh docs/evidence/SP-02/report.md` in the builder's window and give
the lead the line the builder gives.

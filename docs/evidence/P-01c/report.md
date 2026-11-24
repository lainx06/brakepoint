## P-01c report

Card `docs/tasks/P-01c.md` (rulings R258-R261). Builder: Opus 5.5 / xhigh, one session (NEXT 10-13), compaction: none
(the connection dropped once during scope 3; the tree was checked and nothing was lost). Not pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan (edd1acf), R258 | suite 0 | accepted, Q1-Q7 (a); T1 and T2 added |
| Scope 7 (ba858f9), 6 (dbd91e9), 9 (05ae035), 4+5 (58cbb46), 1 (7e319cf), 2 (dade126), 3 (b721cd2) | suite 0 each | green; stop 1 (63dc40d) accepted (R259) |
| Scope 10 (38c7053), R260 | suite 0 | green; stop 2 (c4593a8) accepted (R261) |
| O1 guard tests, owner, outside the sandbox | 0 | `P-01c owner: PASS (31 tests, 0 skipped)` |
| O2 mirror trial, owner, real mirror (9p) | 0 | `O2: 4 PASS, 0 FAIL` |
| T1 replay trial, owner, QEMU traced | 0 | every PASS condition met (below) |
| T2 matrix trial | not run | moved out of this card (R260) |

Acceptance:
- **A1 PASS:** `python3 -I -B docs/evidence/P-01c/scripts/redgreen_table.py docs/evidence/P-01c` → the table in
  `redgreen.md`, ending `Rows not as A1 needs (a finding test not red, or any test not green): 0` (29 tests; red run
  `red.txt`: `P-01c red: FAIL (76 failures, 0 errors)` on 1887d2d's loop files; `red-s1-guard-rerun.txt` for the one
  test file fixed after it; each item's `green-<item>.txt`). Scope 10: `red-s10.txt` → on 1887d2d's files
  `FAILED (failures=18)`, on 63dc40d's `FAILED (failures=13)` (exactly the coproc and here-document rows); `green-s10.txt`
  → `P-01c s10: PASS (31 tests, 0 skipped)`, `exit=0`. Scope 9's test (C8) is in the table.
- **A2 PASS:** `python3 -I -B docs/evidence/P-01c/scripts/deferred_table.py build/p01c-red/base/tools/loop .` →
  `deferred.md`: the 29 deferred forms of R242 (6 in block-1d.sh, 23 in s01-rr-1d.sh) before and after; after: 15 `ok`
  (resolved to a system path, checked as that command), 14 deferred, 0 refused with `host/serial_dump.py` declared;
  `**Not kept: none.**` (row 616 needs `host/serial_dump.py` declared, as the run-time check already did). Re-made at
  scope 10: no row changes.
- **A3 PASS:** the owner's O1: `timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools "P-01c owner"
  2>&1 | sed -e "s#$HOME#~#g" > docs/evidence/P-01c/guard-owner.txt; echo "exit=${PIPESTATUS[0]}" >> ...` →
  `guard-owner.txt`: `Ran 31 tests in 15.498s`, `OK`, `P-01c owner: PASS (31 tests, 0 skipped)`, `exit=0`.
- **A4 PASS:** the owner's O2: `bash docs/evidence/P-01c/scripts/mirror_trial.sh 2>&1 | tee
  docs/evidence/P-01c/mirror-owner.txt` → `file system of <trial>: 9p`; `O2-1: PASS` (link(2) publishes), `O2-2: PASS`
  (the same name refused, sha256 `70943685…` before and after), `O2-3: PASS (5 of 5 trials: one copy, one refusal)`,
  `O2-4: PASS (5 refused with the writer's text kept, 0 inconclusive, 0 replaced)`, `O2: 4 PASS, 0 FAIL`. The real
  hand-offs of stop-1.md and stop-2.md also published through link(2) on the real mirror.
- **A5 PASS:** `timeout 1500 make host-test` and `timeout 600 make hero-test` before every commit (`suite-<item>.txt`);
  at stop 2 (`suite-stop2.txt`): lab 1368, P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b 42, T-04d 7, each PASS with 0
  skipped, `make host-test exit=0`; `hero-test: PASS (56 tests, 0 skipped)`, `make hero-test exit=0`. Every P-01 and
  P-01b test passes, with R258 Q1's and Q2's edits only. At this report's tree (`suite-report.txt`, every run kept):
  the first run had one failure, outside P-01c's files, in `tests/host/test_checker_baseline_gate.py`
  (`RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded`): the real gate's snapshot `git clone` of the test's
  scratch clone failed (`fatal: did not receive expected object 8ceea1fc…`, `fatal: fetch-pack: invalid index-pack
  output`). The object is in the repository (`git cat-file -t 8ceea1fc…` → `blob`); that module alone then passed
  (`Ran 63 tests`, `OK`); the next full run passed (`make host-test exit=0`, `make hero-test exit=0`); a third run,
  after this text was written, is the file's last block. P-01c changed no LAB_PATHS file (A6). The clone fault's cause
  is UNVERIFIED (once in 14 full runs this card).
- **A6 PASS:** `git diff --exit-code 1887d2d -- Makefile checker host target tests/host tests/hero tests/baseline locks
  docs/device-contract.md docs/controller-guide.md docs/checker-rules.md docs/scenario-format.md docs/trace-format.md
  docs/isolation.md` → exit 0; `git status --porcelain --untracked-files=all --` the same paths → 0 lines (inside the
  sandbox, at 35a6b9e plus this report's files).
- **A7:** this report; the loop files' SHA-256 below.

**T1, the replay trial (R258 Q3), the owner's run** (`trial/t1-console.txt`, `trial/t1-guard.txt`): `== block-t1
summary`: `Sn2q tests: tests=TESTS total=5 pass=4 fail=1 inconclusive=0`, the same for `Qn2q`, `compare:
compare=IDENTICAL Sn2q Qn2q`, `decode: result=ok ...`, `G: reverse_step=PASS ...`; the guard's verdict `execguard: PASS
(execs checked: 1864; pinned QEMU programs traced (locks/host-tools.lock): 6; QEMU-named programs kept traced (not the
pinned binary): 0; signals passed on to QEMU programs: 0; killed 0 processes left by the block; QEMU still running at
the end and stopped: 0; command exit 0)`. **PASS** by plan section 3's condition: in emulation, under the assumptions
below, the replay results S-01 part 1d recorded are reproduced with the pinned QEMU traced. Recorded, not compared:
health `health_frozen=PASS` and `health_select=PASS` (part 1d: FAIL and FAIL; live timing); wall times Sn2q 141741 ms,
Qn2q 605291 ms, G 438274 ms (part 1d: 135352, 627795, 419085); gdb's `No executable has been specified` warning and its
closing `Remote communication error ... Broken pipe` (both also in part 1d's pre-guard `records/G-Sn2q/gdb.log`, lines 1
and 28). Part 1d's six run folders were kept as `<name>-1d` in `~/s01-scratch/runs/` (not committed; nothing deleted).

**Q7's counts (R258, R261), as the owner gave them:** in O1's shell, `env | grep -c '^BASH_FUNC_'` and `env | grep -cE
'^(PY|QEMU|QEMU_IMG|tp|conv|cmpd|cmps|rawc|img_create|S)='` both printed 0; in T1's shell, after `. ~/qnx800/qnxsdp-env.sh`,
both printed 0.

Tests: `make host-test` (lab 1368, P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b 42, T-04d 7: 0 failed, 0 skipped) and
`make hero-test` (56), in the builder's sandbox at every commit; the P-01c folder also by the owner outside it (O1).

Tool versions and exact command lines: Ubuntu 24.04.5 LTS on WSL2, kernel 6.18.58.1-microsoft-standard-WSL2; GNU bash
5.2.21; dash (Ubuntu 24.04); Python 3.12.3; coreutils 9.4; glibc 2.39; gcc 13.3.0 (C3's stand-in); gdb 15.1; QEMU 8.2.2
(`1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64`, the lock's sha256 8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854);
QNX SDP 8.0 (`~/qnx800`, loaded by the owner for T1; its build string not recorded by this card). No qcc build ran.
Commands: as in each `green-<item>.txt`, `suite-<item>.txt`, `stop-1.md` and `stop-2.md` section 3/4.

Hashes (loop files now; 1887d2d's in brackets where changed): handoff.sh
`697a5c4a30de689ed63471376e6c8f4abc4f393c3fe11d0568196a6e9bfa2e6b` [65dc6f28], next.sh
`9ec546598397b417164555a30b1b633899401dbe4344ffc428586f6cf475950a` [019017a3], execguard.py
`96bc55bc193870b825bbc4f603875cca7792177d16a90d959b8ae2430e6bb0f1` [c729ebae], blockcheck.py
`db77a724e5b95304407f9cce24aeb5cc53de51aab6b46b09f9ca9cdc4c02d18b` [758e20c9]; unchanged: common.sh 0feefff5, lead-sync.sh
2662f91b, review.sh 3423a4c8, run-block.sh d864ebc6, post-commit 3942511a, hooks/compact-stop.sh 384f7114,
hooks/time-guard.sh 4b1503b2. What the owner steps ran: mirror_trial.sh 9de6233b, block-t1.sh 9113d75c, s01-rr-1d.sh
b990699c, s01-1b.py 2958bd0a, host/serial_dump.py 8f19ed36, the P-01c tool files as `stop-2.md` section 3. The owner's
records: guard-owner.txt 936170a3, mirror-owner.txt 88022e99, trial/t1-console.txt 22773f79, trial/t1-guard.txt d7a22fbc.

Commit: this report's (not pushed); the card's commits are the table's.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation.

Assumptions every verdict depends on: the loop guards against mistakes, not a hostile lead, owner or builder (R228);
shell text can't be fully known from the text, so the text check is a first pass and the run-time guard decides at
each exec (plan 1a, 1b); a file can change between its check and its read (stated limit); T1 is one run, in emulation,
under icount record/replay at shift 2, TCG, one CPU, on this machine (R213/R214's configuration of S-01 part 1d).

UNVERIFIED (not run or not checked):
- "QEMU traced keeps normal-mode timing" (the published two-CPU configuration): T2 moved out of this card (R260); it
  is the first step of the first lab card that runs a matrix in that configuration under the guard.
- Concurrent `next.sh` in the real home folder (unchanged since P-01b).
- Ubuntu's bash reading `~/.bashrc` in the SSH case (modelled, not measured); gdb 15.1's pipe going through `/bin/sh -c`.
- Code built from a variable's value at run time (arithmetic on a value, PS4 with `set -x`): plan 1a's stated limits.
- The cause of the one `git clone` fault in the baseline gate test's snapshot during this report's first suite run (A5).

Findings this card (all fixed or recorded, none open in this card):
- p01b-r1's seven (R242-R248): fixed, scopes 1-7 (R259).
- **P01c-L1 `coproc`** and **P01c-L2 an unquoted here-document's body** (the lead's, R260, both present at 1887d2d, high):
  fixed, scope 10 (38c7053, R261).
- Found while planning (F6): a source inside `(( ))`/`$(( ))`, brace and glob command words, `compgen -C`, `rbash -c`:
  fixed with scope 1 (Q4, kept).
- **P01c-F7** (R258 Q6, recorded, not changed): a block that declares `s01-1b.py` is refused by the icount text check
  (its line 377 `icount=%d` in a format string), so S-01's steps that run it can't go through run-block.sh; T1 ran the
  guard directly. Goes to the first card that runs an S-01 step through run-block.sh.

Deviations from the card and open questions:
- R8 after a program that execs its argument (exec, env, timeout, nohup, setsid, nice, stdbuf, xargs, find -exec): an
  unresolvable word is deferred to run time, a word right after env deferred (accepted, R259).
- P-01b test edits: T7 R8 and T8 (R258 Q1), T10's detach case and T12's pinned case (R258 Q2), each with its reason in
  the test; no other P-01b or P-01 test changed.
- R258 Q4: 29 committed shell scripts (history, none re-run) are now refused somewhere, 57 lines, listed in
  `q4-newly-refused.txt`; scope 10 adds none.
- T2 moved out of the card (R260).

Mistakes this round:
- A `&&` chain ending in `( ... ) &` was backgrounded whole, and the sandbox killed it, leaving an empty `green-s2.txt`;
  redone (stop 1).
- A draft written into `docs/evidence/P-01c/` while a suite ran; moved out, and the suite re-run with every file in
  place (stop 1).
- C2f's marker sat in its own attack text, so a refusal that printed the argv looked like the attack running; fixed and
  re-run red (stop 1).
- The green helper compared scope 10's test files with a red run that predates them and printed "DIFFERS"; corrected to
  the comparison with `red-s10.txt` (stop 2).

The WORKFLOW "loop tools" text, a proposal for the lead (replace the parts named):
- **Lead to builder:** after "refuses a number not greater than the last one printed", add: "and a print whose time is
  earlier than the latest recorded print, naming both (P-01c, R247)".
- **Builder to lead:** replace "handoff.sh never overwrites: an existing `_handoff/<card>-<name>` is refused, and a
  repeat hand-off of a file uses `--as <new name>` (P-01b)." with: "handoff.sh reads its source once and checks the
  opened file (a regular file with one link, inside the repository), takes every check and the copy from that one
  read, and publishes with link(2), so a name that holds anything is never replaced; a repeat hand-off of a file uses
  `--as <new name>` (P-01b, P-01c). Card ids have one or two capital letters (SP-01, R250)."
- **QEMU blocks:** after "and text it can't read (P-01b)", add: "A command word that is not literal must be `"$N"`,
  `"${N}"` or `"${N[@]}"` of a variable assigned in the same file, and every value it can take must be a path, then
  checked as that command; after a program that execs its argument it may stay deferred (P-01c R8). The command after
  `coproc`, an unquoted here-document's body, arithmetic and trap actions are read too." Replace "Only the QEMU pinned
  in `locks/host-tools.lock` runs untraced (R239)." with: "QEMU is traced like every program, so the programs it starts
  are checked too; the verdict counts the pinned QEMU and the signals passed on to QEMU (P-01c, R258 Q2 option (a)).
  At run time a shell's `-c` code is read with the text check's reader, Python `-c` code must occur byte for byte in
  the block or a declared uses file, Python `-m` is refused, each shell's startup files (`--rcfile`, `~/.bashrc`,
  profiles, `ENV`) get the script check, and a shell whose environment imports a function is refused (P-01c)." Add:
  "Until P01c-F7 is ruled, a block that runs `s01-1b.py` can't pass run-block.sh."

Lessons for CLAUDE.md (owner applies):
- A marker a guard test checks for must not appear in the attack's own text: a refusal that prints the argv shows it
  (stop 1).
- In a sandboxed command, `a && b && ( c ) &` backgrounds the whole chain and the sandbox kills it when the command
  returns: start long runs with the tool's background option, never with `&` after a chain (stop 1).
- A check that a test file is the one a red run used compares it with the red run that held that file, not an older
  one (stop 2).
- A text check over a language is listed from the manual's grammar (every reserved word and expansion place), not
  from attacks: two holes (coproc, here-document bodies) were past seven review findings and a 20-form probe (R260).

The owner's first step: read this report in the mirror after the hand-off; the card closes with the lead's ruling.

# P-01c stop 1: scopes 1-7 and 9 green; the owner steps for the lead to approve

Builder: Opus 5.5 / xhigh, the plan's session (NEXT 10 and 11; R258). Compaction: none. The connection dropped once,
during scope 3; the work in the tree was checked (`git status`) and carried on, nothing lost.
**Stop (R258, NEXT 11 step 4): the lead reads `tools/loop/` and approves O1, O2 and T1 before any of them runs. T2 is
not given: a matrix run needs what this card does not hold (section 5), so it waits for the lead's ruling.**

## 1. What changed (one commit per item, each with its tests, its green output and the full suite)
| Item | Commit | Change |
|---|---|---|
| scope 7 (B2) | ba858f9 | `skip_test()` reads a `[[ ]]` across lines, with the line count; a `#` word inside is a comment, as bash reads it (F5); an unclosed `[[` still refused. Also the red run of every test (`red.txt`) |
| scope 6 (C1) | dbd91e9 | next.sh refuses a print earlier than the latest recorded one, naming both times; a malformed `next_print` record is refused; the 200-record window stays (P-01's test keeps the earlier day's 12 records, plan F10) |
| scope 9 (R250) | 05ae035 | card ids `^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$` |
| scopes 4, 5 (D1, D2) | 58cbb46 | handoff.sh opens the source once (`O_NOFOLLOW`, `O_NONBLOCK`), checks the opened file (regular, one link, inside the repository, not `build/`), snapshots it into `_handoff/` (mode 600); the home check, git state, sha256 and copy come from the snapshot, and the copy's bytes after the header are hashed again. Published with `ln -T` (link(2)); no reservation, so the publish fails if the name holds anything |
| scope 1 (B1, A2) | 7e319cf | blockcheck R8 (plan 1b), arithmetic `$( )` read, trap's action read, `enable`/`fc`/`bind -x`/`-C` callbacks refused, rbash and realpath names, Python `-c` code literal; execguard reads a shell's `-c` string with blockcheck's reader, needs Python `-c` code byte for byte in the approved text, refuses Python `-m`. P-01b's T7 R8 and T8 edited (R258 Q1) |
| scope 2 (A2) | dade126 | blockcheck: a literal `--rcfile`/`--init-file` must be declared, a login shell refused; execguard: each shell's startup files (plan 2b), `BASH_FUNC_` imports (R258 Q7), zsh/ksh/ksh93/mksh refused, an `ENV`/`BASH_ENV` value with `$` or a backtick refused |
| scope 3 (A1) | b721cd2 | option (a): nothing is detached; QEMU traced like every program; the verdict counts pinned and other QEMU programs (the lock read for that count only) and the signals passed on to QEMU; a QEMU left at the end gets SIGTERM, then SIGKILL after 10 s. P-01b's T10 detach case and T12 pinned case edited (R258 Q2). `deferred.md`, `redgreen.md` |

**Loop files, SHA-256 now** (1887d2d's in brackets where changed):
`handoff.sh 697a5c4a30de689ed63471376e6c8f4abc4f393c3fe11d0568196a6e9bfa2e6b` [65dc6f28],
`next.sh 9ec546598397b417164555a30b1b633899401dbe4344ffc428586f6cf475950a` [019017a3],
`execguard.py 96bc55bc193870b825bbc4f603875cca7792177d16a90d959b8ae2430e6bb0f1` [c729ebae],
`blockcheck.py 64d10a7e9cf59791e1e9932ecb90fd66989982d211535137e537fbc4d3fa7850` [758e20c9].
Unchanged: common.sh 0feefff5, lead-sync.sh 2662f91b, review.sh 3423a4c8, run-block.sh d864ebc6, post-commit 3942511a,
hooks/compact-stop.sh 384f7114, hooks/time-guard.sh 4b1503b2. `git diff --stat 1887d2d HEAD -- tools/loop` → 4 files.

## 2. Results
- **Red/green (A1):** `redgreen.md`, made from the records by `scripts/redgreen_table.py`: 29 tests; every finding test
  red on 1887d2d's files (`red.txt`: 76 failures, 0 errors, 0 skipped) and green at its item and at scope 3
  (`green-s3.txt`: `P-01c s3: PASS (29 tests, 0 skipped)`); controls pass on both; "rows not as A1 needs: 0".
- **Deferred forms (A2):** `deferred.md`, made by `scripts/deferred_table.py`: the 29 deferred forms of R242 (6 in
  block-1d.sh, 23 in s01-rr-1d.sh), before and after. After: 15 `ok` (resolved to a system path, checked as that
  command), 14 still deferred (a file or option named by a variable, or `<unknown>/traceprinter`), 0 refused with
  `host/serial_dump.py` declared. **Not kept: none.** Row 616 needs `host/serial_dump.py` declared, as the run-time
  check already does; the qnxsdp-env.sh source (block-1d 38) stays refused.
- **Suite at each commit:** `suite-<item>.txt`, each `make host-test` exit 0 (lab 1368, P-01 56, P-01b 35, P-01c 4 to
  29, SP-01 62, T-04b 42, T-04d 7, 0 skipped) and `make hero-test` exit 0 (56).
- **A6:** `git diff --exit-code 1887d2d -- Makefile checker host target tests/host tests/hero tests/baseline locks
  docs/device-contract.md docs/controller-guide.md docs/checker-rules.md docs/scenario-format.md docs/trace-format.md
  docs/isolation.md` → exit 0; `git status --porcelain --untracked-files=all --` the same paths → 0 lines (in the sandbox).
- **R258 Q4:** `q4-newly-refused.txt`: 29 committed shell scripts (history; none is a block, none re-run), 57 lines the
  new text check refuses that 1887d2d accepted: mostly `"$PY" -I host/serial_dump.py` undeclared, `"$@"` and
  unquoted `$git`/`$PY` command words, `cc=ntox86_64-gcc` (a name, not a path), one `python3 -c` with expanded code.
- **P01c-F7 (R258 Q6):** recorded, not changed: a block can't declare `s01-1b.py` and pass the icount text check.

## 3. Deviations from the plan, with reasons (for the lead)
- **R8 after a program that execs its argument.** The plan's R8.1 refuses every unresolvable non-literal command word.
  As built, a word after `exec`, `env`, `timeout`, `nohup`, `setsid`, `nice`, `stdbuf`, `xargs` or `find -exec` is
  resolved when it can be (and then checked as that command), and deferred to run time when it can't: those exec a
  file, so bash never looks the word up as a builtin or function (bash(1) COMMAND EXECUTION) and the guard sees its
  exec. A non-literal word right after `env` is deferred, since env decides at run time whether it is NAME=VALUE.
  Without this, P-01b's T8 BASH_ENV test (`env "$e" bash attack/y.sh`) would have needed a third P-01b edit, which
  R258 Q1 does not allow. Every refusal C9 tests is in bash's own command position; the s01 rows are as predicted.
- **The pinned-QEMU lock is still read** (option (a)), only for the verdict's counts, so T12's other two cases keep
  their exact wording (R258 Q2: "T12's other two cases stay").
- **C2f's test was fixed after the red run** (a harness fault, not a loop fault): its code held its own marker, which
  the guard's refusal line printed. That file alone was re-run red on 1887d2d's files (`red-s1-guard-rerun.txt`).

## 4. The owner steps (each one command; the lead approves each before it runs)
In the Ubuntu terminal app, from the repository root, outside the sandbox. Before O1 and T1:

**Q7's two counts (names only, R258), in the shell O1 and T1 run in (for T1, after the SDP environment is loaded):**
`env | grep -c '^BASH_FUNC_'` and `env | grep -cE '^(PY|QEMU|QEMU_IMG|tp|conv|cmpd|cmps|rawc|img_create|S)='`.
A count above 0 stops the card for a ruling. (In the builder's sandbox both are 0.)

- **O1, the guard tests where ptrace works (A3):**
  `timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools "P-01c owner" 2>&1 | sed -e "s#$HOME#~#g" > docs/evidence/P-01c/guard-owner.txt; echo "exit=${PIPESTATUS[0]}" >> docs/evidence/P-01c/guard-owner.txt`
  PASS: `P-01c owner: PASS (29 tests, 0 skipped)` and `exit=0`. Runs (SHA-256): p01ckit.py 514be2b8, test_p01c_s1_guard
  ef8278f6, s1_text a7c2fc67, s2_startup 28ad5453, s3_qemu d92e75db, s45_handoff 31804409, s6_next bef6d7d2, s7_test
  c4598bc7, s9_cards a87f0617 (all in `docs/evidence/P-01c/tools/`), P-01b's p01bkit ff8d3149 and P-01's loopkit, and
  copies of the loop files above. Writes only under `build/p01c-tests/` and the one record. About 15 seconds
  (`green-s3.txt`: `Ran 29 tests in 12.593s`).
- **O2, scope 5 on the real mirror (A4):**
  `bash docs/evidence/P-01c/scripts/mirror_trial.sh 2>&1 | tee docs/evidence/P-01c/mirror-owner.txt`
  mirror_trial.sh `9de6233b17e07a83f0c43fe52c5115a9692eddef315e4e617d32baa0f991cf37`; it runs handoff.sh 697a5c4a on the
  committed plan.md into a sibling folder `<mirror>-p01c-trial` it makes and removes (refused if it exists; the real
  `_lead/` and `_handoff/` are not touched; no path printed). PASS: `O2: 4 PASS, 0 FAIL` (link(2) publishes; a second
  hand-off of a name refused with the copy unchanged; 5 concurrent same-name pairs, one wins each time; 5 writer
  trials, the writer's text kept and the hand-off refused). Tried once in the sandbox on ext4 under `build/`: 4 PASS.
  If O2-1 fails (no hard links on drvfs), every hand-off fails closed and the lead rules (scope 5).
- **T1, the replay trial (R258 Q3; plan section 3).** First, the owner's own step as for every SDP block (R237 Q3):
  `. ~/qnx800/qnxsdp-env.sh`. Then, before 22:00 New York time (5400 s + 60 s, hard stop 23:40):
  `timeout --kill-after=60 5400 python3 -I tools/loop/execguard.py --block docs/evidence/P-01c/trial/block-t1.sh --verdict build/p01c/t1-guard.txt -- bash docs/evidence/P-01c/trial/block-t1.sh </dev/null 2>&1 | sed -e "s#$HOME#~#g" | tee docs/evidence/P-01c/trial/t1-console.txt`
  Runs (SHA-256): block-t1.sh `9113d75c16a7d138fd7dd134bbbae1147a64cba247e4875e51c4b397a1394b2b`, execguard.py 96bc55bc
  (it imports blockcheck.py 64d10a7e), and what the block declares: s01-rr-1d.sh b990699c (its `~/s01-scratch/bin` copy
  checked by hash), s01-1b.py 2958bd0a, host/serial_dump.py 8f19ed36; QEMU `/usr/bin/qemu-system-x86_64`, the lock's
  8a35ccba (QEMU 8.2.2), traced. The block refuses unless it is traced, the SDP environment is loaded and the copies'
  hashes match; it renames part 1d's six run folders under `~/s01-scratch/runs/` to `<name>-1d` (nothing deleted), runs
  part 1d's six steps, and prints the verdict lines. Its icount references list every item (P-01b Q5:
  `...,rrsnapshot=$snap`). PASS: the console's summary shows `Sn2q tests: tests=TESTS total=5 pass=4 fail=1
  inconclusive=0`, the same for Qn2q, `compare: compare=IDENTICAL Sn2q Qn2q`, `decode: result=ok ...`, `G:
  reverse_step=PASS ...`, and the guard's last line `execguard: PASS (...)`. Health lines recorded, not compared. About
  25 minutes (part 1d's wall times) plus tracing. Not tried: it runs real QEMU (owner block only); `bash -n` passes.

## 5. T2 (R258 Q3) needs what this card does not hold: stopped for the lead's ruling
- The newest committed matrix run of `reference` made after d5aceed (2026-11-17T19:45Z) is
  `docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z` (`git ls-tree -d -r HEAD docs/evidence`; T-04b's
  `matrix-reference-20261117T223046Z` is older).
- A matrix run is `make matrix CTRL=... NAME=reference`: it runs `host/freeze_check.py "$(CURDIR)" "$(CARD)"` with the
  card from `locks/card` (now `T-04d`), builds with the SDP (`make target`, `matrix-ctl`, `image`), and writes its run
  under `RUNS_DIR := docs/evidence/$(CARD)/runs` (Makefile 36): a T-04d run folder, outside the paths this card may
  change, under a lab card's lock (R211: a P card takes no lock).
- Under the guard: the Makefile has `SHELL := /bin/bash` and `.ONESHELL:`, so each recipe reaches the guard as one
  `bash -c` string, which the new run-time check reads; every host script make, `host/qemu-run.sh` and the SDP run
  (host/*.py, qemu-run.sh, the SDP's script tools) would have to be a declared uses file. Not tried.
- So, by R258: the builder stops on T2, and the lead rules (for example, a lab card's labelled run, or a T2 that
  declares that set).

## 6. The hand-off of this note
The owner types `! tools/loop/handoff.sh docs/evidence/P-01c/stop-1.md`. It is the new handoff.sh's first run on the
real mirror (link(2) on drvfs, UNVERIFIED): if it refuses or fails (`cannot publish ... link failed`), nothing is
published and R250's route carries this note (the owner's `! tools/loop/lead-sync.sh`, then "check" with the path and
the SHA-256). R258 Q5: this hand-off runs the new loop files with the owner's rights before the lead has read them.

## 7. UNVERIFIED
- The guard tests outside the sandbox (O1); link(2) and the writer race on the real mirror (O2); QEMU traced (T1).
- T2 (section 5). The owner's environment counts (Q7).
- Ubuntu's bash reading `~/.bashrc` in the SSH case (modelled, not measured); gdb 15.1's pipe going through `/bin/sh
  -c` (either way its string is read or its programs are checked).
- Concurrent `next.sh` in the real home folder (unchanged since P-01b).

## 8. Mistakes this round
- A command backgrounded a whole `&&` chain (`... && ( suite ) &`), so the scope 2 green run was killed when the
  sandboxed command returned and left an empty `green-s2.txt`; both were redone in the foreground and with the tool's
  background run. Caught by checking the file at once.
- During scope 3's first suite run I wrote `scripts/deferred_table.py` into `docs/evidence/P-01c/` (a draft belongs
  under `build/` while a run goes, lesson of T-03c run 1); moved out at once (21:45:18Z). That run passed, but it was
  not used: the suite was run again with every file in place, and that run is `suite-s3.txt`.
- C2f's marker sat in its own code (section 3): a harness fault, seen at the first green try, re-run red.

## 9. Lessons for CLAUDE.md (owner applies)
- A marker a guard test checks for must not appear in the attack's own text: a refusal that prints the argv shows it.
- In a sandboxed command, `a && b && ( c ) &` backgrounds the whole chain; start long runs with the tool's background
  option, never with `&` at the end of a chain.

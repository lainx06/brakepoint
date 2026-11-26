# T-04f stop A7: the edits are committed but for two docs (finding F2); the owner's A7 run (plan section 4, steps 2-3)

Card `docs/tasks/T-04f.md` (R292, plan ruling R293). NEXT 34 (2026-11-26). Builder: Opus 5.5 / high, fresh session
(compaction: see the hand-off line). Start commit for A1: `bc407d7` (holds R291-R292); plan `4931724`; ruling `e7ed3ae`.
Edits commit: `1d3b261`. This note's commit: the one that adds it, with `a7.sh` and its trial.

No code, `docs/checker-rules.md`, CONTEXT.md, threshold, committed run, verdict, report or `tests/baseline/` file was
changed. Nothing was pushed or tagged; QEMU was not run; no network was used.

## 0. Stop finding F2: two scope docs are copied, byte for byte, into a committed agent package

The first suite after all of plan section 1's edits failed: `make host-test`'s main run passed (1560 tests), then
`host-test (docs/evidence/T-04b/tools)` failed, 2 failures, both
`test_tools.PackageCheck.test_the_committed_packages_pass` (`kind='contract-only'`, `copy=False` and `copy=True`):
```
CHECK FAIL controller-guide.md is docs/controller-guide.md, byte for byte
CHECK FAIL device-contract.md is docs/device-contract.md, byte for byte
package check (contract-only): a CHECK failed
```
`docs/evidence/T-04b/packages/contract-only/` is what T-04b's contract-only agent attempt was given (its run:
`docs/evidence/T-04b/contract-only-1`). `docs/evidence/T-04b/tools/package_check.py` (SOURCES, lines 42-43; the
comparison, 134-138) requires each copied file to equal its source in the working tree, so any edit to
`docs/controller-guide.md` or `docs/device-contract.md` fails it. My plan's section 1.5 missed this test: it listed the
tests that open the docs by name, and this one opens them through a table of paths. `make host-test` then stopped, so
`docs/evidence/T-04d/tools` was run directly (PASS, 7 tests). That run's output files were then overwritten by the
next suite run (my slip: the same file names); the lines above are from this session's printout. The failure is
therefore shown again, from a clean clone of the edits commit with `proposed-c-d.diff` applied, in `f2-red.txt`
(its commands are in its header).

The plan says that in this case I stop and report before changing any test, so I changed none, and I did not
change the package (a committed record of what an agent was given). Instead:
- the edits of `docs/controller-guide.md` (C1-C11) and `docs/device-contract.md` (D1) are **held back**, as
  `docs/evidence/T-04f/proposed-c-d.diff` (GNU `diff -u` against HEAD; applied with `patch -p1` to HEAD's two files
  it gives the edited files exactly, SHA-256 `bb9872c4...` and `41b49863...`), and both files are HEAD's in this
  commit (the package check passes again: `package check (contract-only): every CHECK passed`);
- the edits commit holds the rest of section 1 (README, trace-format, isolation, build-chain, `locks/card`).

**QF2 for the lead**, with my recommendation first:
- (a) *Recommended:* a ruling lets T-04f change `package_check.py` so a package's copied doc is compared with its
  source **at the commit that committed the package** (`git show <commit>:docs/...`), not with the working tree. The
  check stays as strict about the package as a record (the package also still equals its committed SHA-256 listing,
  `contract-only.sha256`), and drops only the claim that the package is today's docs, which stops being true for a
  record once the docs move on. The change would be shown red first (a planted edit to the package's copy fails), then
  green, with the docs edited. It is a change to a T-04b tool, outside this card's A5 file list and its "no code"
  rule, so it needs the ruling (or a small card before T-04f closes).
- (b) Keep both docs as they are in this card: scope items 2 (contract version 4, F4, confinement, where verdicts
  come from) and 4 (device-contract's `secpol_resmgr_attach()`) stay undone until a later card; the README then cites
  docs that still say "contract version 3" (controller-guide line 5) and "ticks".
- (c) Rebuild the package from today's docs: refused by me, since it changes a committed record of what an agent run
  was given.
A2 at the edits commit shows controller-guide's old "tick" hits (13 lines, `a2-edits.txt`; README.md none); with the
diff applied, only the quoted records and the runner's option remain (`a2-proposed.txt`, section 2). A2 is judged
after QF2.

## 1. What the edits commit holds (plan section 1, without C1-C11 and D1: section 0)

README.md (R1-R8 with sections 2.1-2.3), `docs/trace-format.md` (T1-T4), `docs/isolation.md` (I1),
`docs/build-chain.md` (B1-B10 and the five plain-word changes), `locks/card` = `T-04f`, and `docs/evidence/T-04f/`:
`a2-edits.txt`, `freeze-edits.txt`, the suite records. No test changed.

R293's answers and conditions, where each landed:
- **Q2 (which steps need the pinned tools):** the "Build and run" table has a last column, "Needs the pinned git or
  QEMU". What I checked for steps 3-6, by reading (no other computer was tried):
  - 3 `make check-prereqs`: no. It prints the version of whatever `qemu-system-x86_64` is on PATH and runs no git
    (`Makefile` 247-258).
  - 4 `make host-test`: git yes. Test T20 asserts the lock's git line is this computer's `/usr/bin/git`
    (`tests/host/test_t01c_build_chain.py` 364-371). QEMU no: no test runs QEMU itself; the QEMU tests use stand-ins
    (`tests/host/fakeqemu.py`, P-01b/P-01c's stand-in programs), and `test_qemu_run.py` only uses the pinned hash as
    text.
  - 5 `make hero-test`: no (nodejs and python3; `tests/hero` names neither git nor QEMU).
  - 6 `./verify.sh --evidence-only`: no. It runs the git found on PATH (`verify.sh` 87; `host/src_stamp.py` 197-198,
    `path_git`, "the judge path"; `host/a6_check.py` 377) and no QEMU; a run's QEMU identity is compared with the
    lock's text (`host/evidence.py` 298-302, 364-367).
  - 7 `make lab`: both (`Makefile` 222-226, the git pin in the build; `host/qemu-run.sh` 152-154, QEMU's hash).
  - 8 `make a6-check`: it runs no pinned file; it reads step 7's records and runs the git on PATH.
- **Q3:** item 7 says "a separate checker ... frozen as the tag `checker-v7`"; no freeze-before-the-fix sentence.
- **Q5:** build-chain B5 states the nine names (Makefile 22-33). The Makefile change goes to a later card (R293).
- **Condition 1:** status item 7 cites `tests/host/test_checker_independence.py` (controller-guide C11 too, in the
  held-back diff).
- **Condition 2:** status item 5 now reads: "Each row names the plant facts the lab expects for it, and in two rows a
  deliberately mutated controller is expected to reach the person (C3, `buggy-fast`; C7, `logblock` with the slow
  log). In the latest committed lab run each row's plant facts were the ones the lab expects for that row, those two
  rows included: `TESTS total=15 pass=15 fail=0 inconclusive=0` (...line 98)".
- **Condition 3:** `a7.sh`, below, for the lead to read in full before the owner's run.

Changes from the plan's text, each for a reason found while writing (for the lead to accept or refuse; the
controller-guide items are in the held-back diff):
- README "Where QNX is": the resource-manager row also cites `simd.c` 398 (`iofunc_open_default()`, named in the row);
  the `secpol_resmgr_attach()` row cites `lab-policy.txt` 457-459 (the section header and its two lines) for 458-459;
  `traceprinter` cites `Makefile` 430-438 (from the line that limits it to the trace image) and says "on the target in
  T-01's trace image"; the opening line names the three host steps instead of "the last three rows".
- README "Build and run" row 2: "The SDP's own script: sets `QNX_HOST` and `QNX_TARGET`, puts the SDP's tools (its make
  included) first on PATH"; it ends with "it prints `QNX_HOST=`, `QNX_TARGET=` and `MAKEFLAGS=` lines; exit 0". I read
  `~/qnx800/qnxsdp-env.sh` for this (its `PATH=$QNX_HOST/usr/bin:...` and three `echo` lines); this resolves the plan's
  UNVERIFIED item "step 2 puts the SDP's make first on PATH" by reading only. The script also sources a
  `license-env.sh` beside it when present; I did not read that file. Step 2's exit 0 is UNVERIFIED until A7.
- README rule 2 reads "The build refuses a terminal that sets `GIT_*` variables" (the plan: "is refused"): `verify.sh`
  removes `GIT_*` variables rather than refusing them (`verify.sh` 84-86), so only the build refuses.
- README item 8 cites `verify-plan.txt` for its numbers until the close's `verify-close.txt` exists (plan section 4,
  step 4); the close changes the citation if the numbers differ.
- trace-format T3: "Runs made before T-03b's R94 #2 (commit `b891b9a`)" for "Runs committed before": the 13 shorter-form
  runs were added in commits before `b891b9a` (the two T-03b runs at 11:42 and 12:24, `b891b9a` at 13:02, all
  2026-11-15 -05:00; the T-05 runs on 2026-11-13).
- isolation.md I1: a paragraph after the confinement list (after the descriptor bullet), not a bullet after line 23:
  as a bullet it read as one more thing the runner "launches the controller with".
- controller-guide C5 also cites `docs/scenario-format.md` and the device contract; C6 also cites `docs/isolation.md`
  for the stdin/stdout/stderr statement, which runner.c 358-368 does not show; C7's trace-format citation is 229-230
  (the lines moved by two with T4).
- Paragraphs whose lines I lengthened were refilled to 120 columns (by a script, `build/` only, not committed); the
  words are as listed.

## 2. A2, A3 and the suite at the edits

- A2 at the edits commit (`a2-edits.txt`): README.md none; `docs/controller-guide.md` 13 lines, its text at HEAD
  (held back, section 0). With the diff applied (`a2-proposed.txt`, a scratch copy): `docs/controller-guide.md` 60-63
  (the record forms `FAULT <tick> ...` and `DENIED <tick> ...` in the fault table) and 63, 76 (the runner's option
  `--at-tick`): quoted records and a command, as the plan expected.
- A3 (`freeze-edits.txt`): `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f` printed
  `lab_freeze=none`, `lab_freeze_changed_files=none`, `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909`,
  `checker_v7_changed_files=0`, exit 0.
- Suite at the edits commit's tree (`suite-edits.txt`, `suite-edits-host.txt`, `suite-edits-hero.txt`):
  `host-test: PASS (1560 tests, 0 skipped)` and PASS for each of the 7 `docs/evidence/*/tools` folders,
  `host-test exit=0`; `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`. This note's commit: section 6.
- The words of CLAUDE.md's list in the added lines: only `--secpol=secure` (mkqnximage's option value, quoted) and
  `safe.directory` (git's key name, quoted).

## 3. a7.sh and its sandbox trial (this commit)

`docs/evidence/T-04f/a7.sh` (SHA-256 `4263c95f9aaa550931034ef2176a5fdb15cf1f664f7ab437e656599769844ade`). Its header states what it does; in short:
- Refuses, before writing anything (exit 2): `QNX_HOST` or `QNX_TARGET` set; any `GIT_*` variable; SRC not a clean
  checkout (`git status --porcelain --untracked-files=all` not empty); OUT present, or its path with a character
  outside `A-Z a-z 0-9 _ . / + -`; **under 20 GB free** where OUT will be or **under 4 GiB of available memory**
  (`MemAvailable`); `~/qnx800/qnxsdp-env.sh` missing (owner run); or any of the eight README rows not found word for
  word at SRC's HEAD (`| <n> | <command cell> |` at a line's start, exactly once), or a row without "exit 0".
- Runs steps 1-8 in one shell, from the clone's top folder, stdin `/dev/null`; step 2 is sourced; steps 1 and 3-8 run
  under `timeout --foreground --kill-after=60 <limit>` as a backstop (600, 300, 3600, 900, 3600, 4800, 900 s). QEMU is
  stopped by `host/qemu-run.sh`'s own limit (`make lab`: `--timeout 1200`, Makefile 611). Before step 7 it prints
  `df -h` and `free -g` and checks disk and memory again; step 7 is not run under the limits.
- Writes only into OUT: the clone `OUT/crashlab` and `OUT/a7-log/` (`a7.txt`, and `step<n>.txt` with the command, its
  output and `exit=`), apart from the temporary folders the steps make and remove (verify.sh's, the tests').
- Prints `A7 <n> exit=<rc> expected=0 PASS|FAIL` per step, `A7 7 record:` lines (the new run folder, its result.txt
  `status=` line and its `TESTS` line: information, not judged by a7.sh), and `A7 PASS`, `A7 FAIL` or
  `A7 INCONCLUSIVE` (a step not run and none failed). Exit 0 only for PASS.

**My reading of condition 3's memory limit, for the lead (QA1):** CLAUDE.md caps the run's use at 20 GB of memory; it
sets no minimum. This machine has 20483284 kB in all (`/proc/meminfo` MemTotal), so a refusal "under 20 GB available"
would refuse every run here. a7.sh refuses under 4 GiB available instead: the lab's QEMU is given 1 GiB (`Makefile`
156, `--ram=1G`), and nothing else in the steps is known to need more than a few hundred MB (UNVERIFIED: no step's peak
memory has been measured). If the lead wants another floor, it is one constant (`MIN_MEM_KIB`).

Tried before committing (`a7-branches.txt`, made by `a7-branches.sh`, both committed): each refusal above on scratch
repositories, the trial path and the owner path (steps 1-8) on a stub repository whose Makefile targets print and exit 0
and whose `qnxsdp-env.sh` is a stub, the two README-row refusals, and both disk refusals (at the start, and before step
7 only, giving `A7 INCONCLUSIVE`), each on a test copy with a raised limit. One fault found and removed there: a count
of `qemu-system-x86_64` processes with `pgrep -x` could never match (process names are cut to 15 characters).

The sandbox trial (`a7-trial.txt` and `a7-trial-log/`): `env -i HOME="$HOME" PATH=/usr/bin:/bin TMPDIR="$TMPDIR"
LANG=C.UTF-8 bash build/t04f/a7.sh --trial . build/t04f/a7-trial`, at the edits commit, with this file and the other
step-3 files still under `build/t04f/` (so the tree was clean). Its lines:
```
A7 room: disk_free_bytes=950333968384 (needed 20000000000) mem_available_kib=19165500 (needed 4194304)
A7 1 exit=0 expected=0 PASS
A7 2 not run (trial)
A7 3 exit=0 expected=0 PASS
A7 4 exit=0 expected=0 PASS
A7 5 exit=0 expected=0 PASS
A7 6 exit=0 expected=0 PASS
A7 7 not run (trial)
A7 8 not run (trial)
A7 TRIAL steps 1,3-6 PASS
A7 log: ~/dev/crashlab/build/t04f/a7-trial/a7-log
a7.sh exit=0
```
`a7-trial-log/a7.txt` records `src_head=1d3b261b07a449b307a910592dfd04544ee4fbd2`, the a7.sh hash above, git 2.43.0 at
`/usr/bin/git` and GNU Make 4.3 at `/usr/bin/make`. Times, from the step logs' modification times: step 4 11 min 13 s,
step 5 9 s, step 6 26 s. Step 3 printed `MISSING` for qcc, mkqnximage and mkifs and `qcc: command not found` (no SDP in
the sandbox) and still exited 0, as its `|| true` lines say. Step 6 printed the same totals as the plan's run: `PASS
117, FAIL 10, INCONCLUSIVE 0 (does not apply 88)`, exit 0. The logs are copied with the home folder as `~`.

## 4. The owner's A7 (in the Ubuntu terminal app, not VS Code's; after the lead has read a7.sh)

One command per line:
```
cd ~
git -C ~/dev/crashlab status --porcelain
bash ~/dev/crashlab/docs/evidence/T-04f/a7.sh ~/dev/crashlab ~/t04f-a7
```
The second line must print nothing. The third takes about 11 minutes for `make host-test`, under a minute for
`verify.sh` (in the trial), and the lab run's build and boot (QEMU's limit is 1200 s); it needs QNX's licence (step 7) and
changes nothing outside `~/t04f-a7`. Please paste its `A7` lines back. After it, I copy `~/t04f-a7/a7-log/`
into `docs/evidence/T-04f/a7/` with the home folder as `~` (plan section 4, step 4).

QA2 for the lead: the lab run that step 7 makes lies in the clone
(`~/t04f-a7/crashlab/docs/evidence/T-04f/runs/lab-<UTC>/`). I recommend copying it whole into
`docs/evidence/T-04f/a7/run/` at step 4, so the README's `make lab` row has its record in the repository; the plan names
only a7's output.

## 5. UNVERIFIED (not run)

Steps 2, 7 and 8 of "Build and run" at this commit (A7 is their first run). Any step on a computer other than this one.
Step 2's exit status. The peak memory of any step. Scope items 2 and 4 (QF2).

## 6. This note's commit

Files: `a2-proposed.txt`, `proposed-c-d.diff`, `f2-red.sh`, `f2-red.txt`, `a7.sh`, `a7-branches.sh`,
`a7-branches.txt`, `a7-trial.txt`, `a7-trial-log/`, `suite-stop*.txt`, this note. The suite before it: `suite-stop.txt` (its result lines, written after the run).

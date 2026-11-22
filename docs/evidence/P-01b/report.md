## P-01b report: the loop tools refuse what their approval does not cover
Card `docs/tasks/P-01b.md` (rulings R236-R239). Builder: Opus 5.5 / xhigh, one session, 2026-11-22. Not pushed.
Evidence: this folder. The plan: `plan.md` (sections 0-8). The stop note: `stop-1.md`.

| Step | Exit code | Result |
|---|---|---|
| Plan, sections 0-7 (d86cc0d) | suite 0 / 0 | accepted with R236, R237 |
| Plan section 8 (855e8c5) | suite 0 / 0 | R238: O1 stays, item 6 closes with no code |
| Tests, red on the base (1f764a0) | P-01b red (intended), every other folder 0, hero 0 | T1-T6 red for the attack's reason (`red.txt`) |
| Item 1, B01 text check (f8d41dd) | P-01b 18 failures (items 2-4), others 0 | T1, T2, T7 green (`green-item1.txt`) |
| Item 2, the exec guard (23c63ab) | P-01b 4 failures (items 3-4), others 0 | T3, T4, T8-T10 green (`green-item2.txt`) |
| Item 3, next.sh's lock (20702ab) | P-01b 3 failures (item 4), others 0 | T5 green, 0 of 20 trials wrong (`green-item3.txt`) |
| Item 4, handoff.sh (8801c10) | host-test 0, hero-test 0 | T6, T11 green; R237 Q2's P-01 test edit (`green-item4.txt`) |
| Stop 1 (ef58aac) | host-test 0, hero-test 0 | R239: items 1-4 accepted, one tightening |
| R239, detach only the pinned QEMU (fe88bd4) | host-test 0, hero-test 0 | T12 red on 8801c10's code, then green (`red-r239.txt`, `green-r239.txt`) |
| This report (the next commit) | host-test 0, hero-test 0 (`suite-report.txt`) | |

Acceptance:
- **A1 PASS** (red then green for each test of scope item 5).
  - `timeout 600 python3 -I -B tests/host/run.py docs/evidence/P-01b/tools 'P-01b red'` at 855e8c5, with
    `tools/loop/` unchanged and the scratch removed first. T1-T6 failed for the attack's reason; the red.txt header
    and its summary line give the details.
  - The same command at each item's tree: `green-item1.txt` to `green-item4.txt`.
  - R239's T12: `red-r239.txt` on 8801c10's `tools/loop/` (`git diff --quiet 8801c10 -- tools/loop`: identical) gave
    `AssertionError: '0' != '6599' : T12 no lock: the QEMU-named stand-in ran untraced`. Then `green-r239.txt`:
    `P-01b R239 green: PASS (35 tests, 0 skipped)`.
- **A2 PASS.**
  - Codex's source block gives `blockcheck: REFUSED` naming `attack/payload.sh` (T1).
  - The icount block is refused before the stand-in prints its argv: by the text check (T2: an undeclared stand-in,
    and `icount+=`), and at run time when the text check can't see the value (T3 `printf -v`; T4, an ELF found on
    PATH).
  - The race prints the instruction once in each of 20 trials (T5: `T5 B03-race: 0 of 20 trials wrong`).
  - The second handoff refuses, naming `_handoff/P-01-note.md`. The first file's SHA-256 is
    `55754f7ba14c4994080640278fcc99979f91dcaa6bee41c367acf9673c925c15` before and after (T6, `green-item4.txt`).
- **A3 PASS:** `python3 -I -B tests/host/run.py docs/evidence/P-01/tools ...` → `PASS (56 tests, 0 skipped)` with
  R237 Q2's one edit (`green-item4.txt` quotes the failure before the edit, and the pass after it). The same 56 pass in
  every suite run since.
- **A4 PASS:**
  - `timeout 1500 make host-test` → exit 0 (lab 1368, P-01 56, P-01b 35, T-04b 42, T-04d 7);
  - `timeout 600 make hero-test` → exit 0 (56);
  - at the R239 commit's tree (`suite-r239.txt`) and again before this report's commit (`suite-report.txt`).
- **A5 PASS, with R237 Q2's exception.** `git show --name-only` for each builder commit (listing in `stop-1.md`, and
  fe88bd4 below) shows only `tools/loop/` and `docs/evidence/P-01b/` paths. The one exception is 8801c10's
  `docs/evidence/P-01/tools/test_loop_handoff.py` (R237 Q2). fe88bd4: `tools/loop/execguard.py` plus files in
  `docs/evidence/P-01b/`. This report's commit: `docs/evidence/P-01b/` only (the owner's re-run checks it).
- **A6:** this file.

Tests:
- `make host-test` exit 0: lab 1368, P-01 56, P-01b 35, T-04b 42, T-04d 7. Passed 1508, failed 0, skipped 0.
- `make hero-test` exit 0: 56 passed, 0 skipped.

Tool versions and exact command lines:
- No QNX build, no QEMU run and no SDP tool in this card. `/usr/bin/qemu-system-x86_64` was hashed, never run (T9,
  and the R239 check below).
- Host: `uname -sr` → Linux 6.18.58.1-microsoft-standard-WSL2. GNU bash 5.2.21, Python 3.12.3, flock (util-linux
  2.39.3), git 2.43.0, Claude Code 2.1.330. Everything ran in the builder's sandbox.
- The suites: `timeout 1500 make host-test`, `timeout 600 make hero-test`. During the red commits, `make host-test`'s
  folder loop stops at the first failing folder, so T-04b and T-04d were run directly:
  `timeout 300 python3 -I tests/host/run.py docs/evidence/<card>/tools 'host-test (...)'`.

Hashes (SHA-256 at fe88bd4; the unchanged loop files equal `docs/evidence/P-01/hashes.txt`):
- `tools/loop/blockcheck.py` `758e20c94c99af3baf40a8bf73522e5d053588e5b07f03fb71ae4f78d287229f` (changed or new in P-01b)
- `tools/loop/execguard.py` `c729ebae6b36375a863f624c08d3d3b1841ee7d874e6fc77189d036afbebe6f6` (changed or new in P-01b)
- `tools/loop/run-block.sh` `d864ebc6e5ab8154db7f9cbf7d0915664b0261518ef4581987a7c5aa937a5c47` (changed or new in P-01b)
- `tools/loop/next.sh` `019017a3f7975501925e3eb1de6ebcc7634c3aa7df7e9d1c793cc47f87d81204` (changed or new in P-01b)
- `tools/loop/handoff.sh` `65dc6f2842499bef6b8aa19205ff563c6c052c746b5c5a42ccbd97df7a4c769a` (changed or new in P-01b)
- `docs/evidence/P-01b/tools/p01bkit.py` `ff8d31492b445d4eed800b5a921b109cfc3da6e746a4797f795932eae0ae05ae` (changed or new in P-01b)
- `docs/evidence/P-01b/tools/test_p01b_attacks.py` `50326af0859febbfdfc00019ad4a21e02bdb7cd2ec02b582dd8ee32699c56021` (changed or new in P-01b)
- `docs/evidence/P-01b/tools/test_p01b_forms.py` `5458a5f817c898f0647a60f92a497e30564ef828d4293f98c7378f66a96cd030` (changed or new in P-01b)
- `docs/evidence/P-01b/tools/test_p01b_guard.py` `36d6d0e7d575295ffe8b1354407e2a51c618490c7a666c38bfcacca9c3d5487b` (changed or new in P-01b)
- `docs/evidence/P-01/tools/test_loop_handoff.py` `a5c93737f837ed8f716ac7a25bd3d22b5faae1c14532e93c32a59c1b33d3fbb3` (changed or new in P-01b)
- unchanged since P-01, equal to `docs/evidence/P-01/hashes.txt`: `common.sh` 0feefff5…a0de, `lead-sync.sh` 2662f91b…9d6e, `post-commit` 3942511a…a2bf, `review.sh` 3423a4c8…510e, `hooks/time-guard.sh` 4b1503b2…915d, `hooks/compact-stop.sh` 384f7114…fe6e (sha256sum, this session)
- The pinned QEMU, as the guard reads it: `pinned_qemu_sha256()` on the real `locks/host-tools.lock` →
  `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`, equal to `sha256sum
  /usr/bin/qemu-system-x86_64`. So a real block's QEMU would be detached. UNVERIFIED by a run.
- Codex's attack files, read in its clone and not copied: see `plan.md` F12.

Commit: fe88bd4 (R239) and this report's commit (not pushed).

Model / effort used, and any escalation: Opus 5.5 / xhigh for every step. No escalation.

Assumptions every verdict depends on:
- The loop guards against mistakes, not a hostile lead or builder (R228). Every check here is a check of text or of
  what a process asks the kernel to run. None proves anything about a script's behaviour.
- The tests run in the builder's sandbox, on ext4 under `build/`, with scratch HOME folders and the noon New York
  test clock (`CRASHLAB_LOOP_TEST=1`).
- ptrace behaves the same outside the sandbox (same kernel, Yama ptrace_scope 1): UNVERIFIED (below).

### Item 6: the loop tools from the builder's sandbox (R236, ruled R238)
| # | Fact (plan 8a) | R238's reason for keeping O1 |
|---|---|---|
| S1 | next.sh can't write `~/.crashlab-loop-state` from the sandbox (`Read-only file system`, nothing printed) | the owner's `! tools/loop/next.sh` is the "go" itself |
| S2 | handoff.sh can't write the mirror (`Read-only file system`, `copy failed`) | the owner's `! tools/loop/handoff.sh <file>` comes before each "check": one line |
| S3 | auto mode refused the unsandboxed retry of both (`Undermining Oversight`) | the denial was right (O3 rejected, next row) |
| S4 | the installed hook equals `tools/loop/post-commit` (`3942511a…a2bf`) | — |
| S5 | a sandboxed commit's sync leaves no trace (no `~/.crashlab-loop.log` line for d86cc0d) | the lag stays: each hand-off syncs the mirror |
| S6 | the binary's own text for `excludedCommands` and auto mode's allow rules | O3 would let the builder start code it can edit (next.sh, handoff.sh, lead-sync.sh, git config) outside the sandbox with no per-call owner action; it would also remove the owner's "go" |

The other options:
- **O2** is rejected for the builder's reasons: every sandboxed command could rewrite the state and the mirror.
- **O4** (a broker) goes to P-02, only as owner-installed code that reads the repository as data and runs no git
  command the repository's config can change, with a Codex round.
- **No item 6 code was written.** The `--state`/`--mirror` lock-down was O3's condition and is not built.
- **Finding P01b-L1 (pre-existing, R238).** The owner's `!` hand-offs and the owner's own commits run code the builder
  can change, with the owner's rights (handoff.sh 63; the installed hook runs the repository's lead-sync.sh,
  post-commit 9). This goes to P-02.
  - Until P-02, a builder commit that changes `tools/loop/` is read by the lead before the owner's next commit or `!`.
  - P-01b's stop-1 hand-off ran its own new handoff.sh, which R238 accepted.
  - The R239 commit changes only `tools/loop/execguard.py`, which run-block alone runs. So the report hand-off runs
    handoff.sh and lead-sync.sh as the lead read them at ef58aac.

UNVERIFIED (not run or not checked):
- **The guard outside the sandbox** (the Ubuntu terminal app, or the unsandboxed run-block route): never run there.
  R239's card-close step (the owner's full suite in the Ubuntu terminal app) is its first run.
- **A real QEMU under the guard:** not run (Don't list). R237 Q1: the first real QEMU block after P-01b is a labelled
  trial, compared with a committed pre-guard run of the same steps. A recording and its replay run under the same
  run-block version.
- **That the detached QEMU behaves as it did before the guard:** its parent processes stay traced, which is a new
  variable compared with every earlier block.
- **noclobber (O_EXCL) on the real mirror folder** (a Windows folder): the tests used ext4. R239's close step (the
  owner's second `tools/loop/handoff.sh docs/evidence/P-01b/stop-1.md`, which must refuse) checks it.
- **next.sh's lock in the real home folder:** first used by the owner's `! tools/loop/next.sh` for NEXT 3, which
  printed once. `ls -la ~/.crashlab-loop-state.lock` shows the lock file, 0 bytes, 18:38, and the state holds
  `next_last=3` with 3 `next_print` lines. A concurrent call there was not tried.
- **Guard behaviour not tested:** job-control stops of traced programs, exec from a non-main thread, setuid programs
  (they run without their privileges under ptrace), a ptrace-based tool inside a block, and the guard's time cost on a
  long block.
- **The text check's stated limits (plan 1a, 1b):**
  - code inside a string argument;
  - a `cd` before a relative path;
  - interpreters other than sh, bash, dash and Python;
  - programs that read program files (make, gdb -x, awk -f);
  - what Python code does, beyond the programs it starts;
  - programs on PATH, beyond the scripts they start (checked at run time);
  - a file changed between the guard's hash and the interpreter's read.

Deviations from the card and open questions:
- **Changes made with a reason** (in the commit messages and `stop-1.md`):
  - P-01's `test_a3_file_state_committed_and_changed` (R237 Q2);
  - T10's fail-closed test runs the outer guard directly: as a uses file, the guard's own text is refused by the text
    check (accepted, R239);
  - T10's detach test pins its stand-in in a scratch `locks/host-tools.lock`, since R239 detaches only the pinned
    QEMU (this commit; T12 covers a QEMU not pinned).
- **Added without a red claim:** `T7RealScripts` (item 1): every committed shell script is readable, and
  `block-1d.sh` is refused at line 38, as plan 1c says.
- **R239 tightening:** the guard detaches a `qemu-system-*` program only when its SHA-256 equals the lock's
  `qemu-system-x86_64` line. The hash is taken from the image being run, `/proc/<pid>/exe`. A missing lock, or one
  without exactly one such line, detaches nothing. The verdict line counts both "pinned QEMU programs run untraced"
  and "QEMU-named programs kept traced".
- **Codex's attacks were rebuilt** in our own tests from its report; nothing was copied from its clone.
- **Open, for the owner:** R239's recommended short breaker round `p01b-r1` on the close commit, aimed at the guard
  and `blockcheck.py`. It is a spend, so the owner decides.

Mistakes this round:
- **The first fail-closed test** declared the guard as a uses file, and the text check refused the guard's own
  messages. The test run caught it, and the test was redesigned (above).
- **Two shell-reader faults** (`$"` inside double quotes; a `[[ =~ ]]` regex holding `( | )`) were caught by a smoke
  run over the 78 committed scripts, before item 1's commit.
- **`bash "$0"`** was first read as "named by a variable". T7's R8 row caught it, before item 1's commit.
- **A `grep -c` that found zero matches** exited 1 and stopped an `&&` chain before item 3's commit. Nothing was
  committed; the commit was re-run as its own step.
- **The guard printed a refusal line twice.** Seen by reading real output in a scratch demo, and fixed before item 2's
  commit.
- **The first guard detached any `qemu-system-*` by name.** The lead caught it (R239); fixed here, red then green.

Lessons for CLAUDE.md (owner applies):
- A guard that lets a program run unchecked must recognise it by its hash, never by its name. A name-only rule let a
  QEMU-named stand-in run untraced (R239).
- Before a shell-text reader is trusted, run it over every committed script. Two reader faults were found that way
  (P-01b).
- `make host-test` stops at the first failing evidence folder. During a red phase, run the later folders directly, so
  the suite record covers them (P-01b).
- A Python program that starts others passes down an ignored SIGPIPE. Reset SIGPIPE and SIGXFSZ to their defaults
  before exec (P-01b T10).

### Proposal for WORKFLOW's "The loop tools" (the lead drafts the text, R238)
- **Lead to builder.** Unchanged, plus:
  - the owner types `! tools/loop/next.sh` in the builder's window, and that is the "go" (R238; the builder's sandbox
    can't write the state file);
  - next.sh holds a lock (`<state>.lock`) from reading NEXT.md until it has printed it, so two calls never print one
    number twice (P-01b B03).
- **Builder to lead.**
  - The owner types `! tools/loop/handoff.sh <file>` before each "check", because the sandbox can't write the mirror.
  - handoff.sh never overwrites: an existing `_handoff/<card>-<name>` is refused, and a second hand-off of the same
    file uses `--as <new name>` (P-01b B04).
  - Until P-02 (P01b-L1), a builder commit that changes `tools/loop/` is read by the lead before the owner's next
    commit or `!`.
- **QEMU blocks**, replacing "Its check reads source text; the run's own records stay the after-the-fact check":
  - The text check also refuses any file a block or a shell `uses` file runs that is not a declared `# uses:` file
    (sources, shells and Python with a file, paths run directly). A system program may be run.
  - It also refuses `sh -c`, a shell reading a pipe, `python -m`, `eval`, `env -S`, BASH_ENV, `icount+=`, `--icount`
    outside the reference, `-readconfig`, and text it can't read.
  - Forms named by a variable are checked at run time.
  - Every block runs under `tools/loop/execguard.py`. It checks each program at its exec, before it runs: the final
    argv (no sleep option, `-icount` within the reference, no `-readconfig`) and each script's SHA-256.
  - Only the QEMU pinned in `locks/host-tools.lock` runs untraced. The guard fails closed, and its verdict decides.
  - The limits are plan 1a, 1b and 2.
- **SDP steps:** a block that needs the SDP runs as an owner block, with the environment loaded in the owner's shell
  first, and checks `QNX_HOST` (R237 Q3).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/P-01b/report.md`

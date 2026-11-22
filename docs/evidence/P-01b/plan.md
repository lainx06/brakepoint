# P-01b plan: the loop tools refuse what their approval does not cover

Builder: Opus 5.5 / xhigh, fresh session, 2026-11-22. Base commit f6037e6 (R235). Card: `docs/tasks/P-01b.md`.
Status: sections 0-7 accepted with rulings R236 and R237 (554bc4f). **Section 8 (R236, item 6) added at NEXT.md
number 2; item 6 code waits for the lead's OK on it.** Items 1-4 go ahead meanwhile (R237 order).

Read for this plan, all at f6037e6: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md ("The loop tools"), docs/tasks/P-01.md
(R219-R222), `docs/evidence/reviews/gate-A/triage.md` (R228, R234), `docs/evidence/reviews/raw/gateA-r1/codex-last-message.txt`
(B01-B04), every file in `tools/loop/`, `docs/evidence/P-01/tools/`, and as data for the design:
`docs/evidence/S-01/part1d/block-1d.sh`, `s01-rr-1d.sh`, `host/qemu-run.sh` 1-60 and 120-150, `locks/host-tools.lock`,
`tests/host/fakeqemu.py`, the `host-test` recipe (Makefile 533-545).

## 0. Facts this plan rests on (commands and outputs)
| # | Fact | Command → output |
|---|---|---|
| F1 | ptrace works inside the builder's sandbox: a child's `PTRACE_TRACEME`, then `PTRACE_SETOPTIONS` with TRACEEXEC, TRACEFORK and EXITKILL | the probe in the appendix → `first stop: stopped sig 5`, `PTRACE_SETOPTIONS (...) rc 0 errno 0`, `end: exited 0` |
| F2 | Yama ptrace scope is 1 (a process may trace its own children only) | `cat /proc/sys/kernel/yama/ptrace_scope` → `1` |
| F3 | `flock` is installed | `command -v flock; flock --version` → `/usr/bin/flock`, `flock from util-linux 2.39.3` |
| F4 | Python | `python3 --version` → `Python 3.12.3` |
| F5 | A wrapper on PATH can't be the B02 fix. `host/qemu-run.sh` 132-145 resolves `qemu-system-x86_64` on PATH and refuses unless its SHA-256 equals `locks/host-tools.lock`; 120-128 also refuse a tool that the user owns or can write, or whose folder they own or can write. And the S-01 script never uses PATH: `s01-rr-1d.sh` 55 sets `QEMU=/usr/bin/qemu-system-x86_64` and 81-83 hash it against the same lock, so a PATH wrapper never sees its QEMU | read |
| F6 | The real block runs most files through variables: `block-1d.sh` 38 (`. "$HOME/qnx800/qnxsdp-env.sh"`), 41-46 (`bash "$S" ...`, a copy of the declared file made at 30-35); `s01-rr-1d.sh` 58/63 (`PY`, `TOOL`), 171-184 (`"$PY" -I -B "$TOOL"`), 203 (`"$tp"`), 306/311 (`bash "$SELF"`), 495-497 (`qcmd=("$QEMU" ...)`) | `grep -n` on both files |
| F7 | The SDP's `~/qnx800/qnxsdp-env.sh` line 39 sources `"${SCRIPT_DIR}/license-env.sh"` through a variable (I did not open license-env.sh: CLAUDE.md, licence files) | `grep -n` on qnxsdp-env.sh |
| F8 | The real block's record step adds an icount item through a variable: `s01-rr-1d.sh` 481-485, `rr_opts=",rrsnapshot=$snap"` appended to `rrfile=$D/replay.bin$rr_opts` | `grep -n rr_opts` |
| F9 | `tests/host/fakeqemu.py` writes its arguments to `FAKE_EXEC_LOG` first (30-33), then needs `-serial` and `-pidfile` (`opt()` 40-41, a ValueError without them), and it is a `tests/host` (LAB_PATHS) file that a lab card may change | read |
| F10 | Item 4 as written breaks a P-01 test: `test_loop_handoff.py` 125-134 hands off `docs/evidence/P-01/plan.md` twice and expects the second call to exit 0 and replace `_handoff/P-01-plan.md` | read |
| F11 | `make host-test` already runs every `docs/evidence/*/tools` folder (Makefile 542-545), so tests in `docs/evidence/P-01b/tools/` join the suite with no Makefile change | read |
| F12 | Codex's attack files are still in its clone, outside the repo, SHA-256: `.breaker/attack/source-block.sh` 485cd4c6...f516, `payload.sh` 906afd08...5c32, `icount-block.sh` dc8433e2...b5f4, `fake-qemu.sh` 1ff74070...ce8, `.breaker/race_next.py` e1b2ca76...e269. The icount block assembles the option with `printf '%s%s' sl ...` and appends it with `icount+=`; it runs the stand-in as `bash .breaker/attack/fake-qemu.sh`. The tests rebuild these attacks in our own code; nothing is copied from the clone | `cat -v`, `sha256sum` in `~/breaker/gateA-r1` |
| F13 | The builder's shell has no SDP environment (`QNX_HOST` is not set) | `echo ${QNX_HOST:+is set}${QNX_HOST:-is not set}` → `is not set` |

## 1. Item 1 (B01): undeclared files a block runs
Two layers. The text check runs first and refuses what it can see. Run-time checks (section 2's guard) cover files named
through variables, which the text check can't resolve.

### 1a. The text check (blockcheck.py)
**Which files are scanned.** The block, and every `uses` file that is a shell script (a `#!` line naming bash, sh or
dash, or no `#!` line and not Python). Python `uses` files keep today's text checks (sleep and icount) and are not
parsed as shell. The existing checks are unchanged for every file.

**How it reads shell.** A small lexer tracks quotes (also across lines), backslash escapes, comments, `$( )`,
backticks, `<( )`, `$(( ))`, `${ }`, heredocs (a heredoc body is code only when its command is a shell; otherwise it
is data), `case` patterns, `[[ ]]` and function definitions. It finds the words in command position: line start,
after `; & && || | |& ( { $( <( ! `, after `if then else elif while until do`, and after a case item's `)`. Then it
skips leading `NAME=value` words, redirections and these wrappers with their options: `exec`, `command`, `builtin`,
`env`, `timeout`, `nohup`, `setsid`, `nice`, `time`, `stdbuf`, `xargs`, and `find -exec/-execdir/-ok/-okdir`.
**Text it can't read** (an unclosed quote, heredoc or `$(` at the end of the file) **is refused.** It fails closed
(T-04b R144).

**Forms it recognises, and the decision:**
| Form | Example | Decision |
|---|---|---|
| R1 source | `. F`, `source F` (also after `builtin`/`command`) | F literal: it must be a declared `uses` file, else REFUSED. F not literal: REFUSED (a builtin is never visible at run time) |
| R2 shell with a file | `bash F`, `sh -e F`, `/bin/bash -- F`, `bash < F` | F literal: declared, else REFUSED. F not literal: deferred to the run-time check |
| R3 shell with no file | `cat F \| bash`, `bash -s`, `bash -i`, `bash` reading its stdin | REFUSED. A heredoc instead (`bash <<'E'`) is allowed, and its body is scanned as shell |
| R4 shell inline code | `bash -c '...'`, `sh -c ...` | REFUSED (inline code is not followed) |
| R5 Python with a file | `python3 -I F`, `python F` | as R2 |
| R6 Python other | `python3 -c '...'` allowed (the code is in the approved text; not followed); `python3 - <<'PY'` allowed; `python3 -m M` and `-` without a heredoc REFUSED | |
| R7 a path run directly | `./x.sh`, `~/bin/x`, `$HOME/x`, `docs/.../x.sh` | as R2. One exception: an absolute path whose file and folder the user neither owns nor can write (a system program, qemu-run.sh's own rule, 120-128) is accepted |
| R8 a command word that is not literal | `"$QEMU" ...`, `"${qcmd[@]}"`, `"$@"` | deferred to the run-time check |
| R9 run-time code | `eval`, `env -S`, any `BASH_ENV=` assignment or export, `shopt -s expand_aliases` | REFUSED |

"Literal" means no `$`, backtick or glob after quote removal, except `~`, `$HOME` and `${HOME}`, which are expanded,
and `$0`/`${BASH_SOURCE[0]}`, which name the scanned file itself. A relative path is resolved from the repository
root, where run-block runs blocks. Paths are compared with the declared `uses` paths after the same normalisation.
blockcheck prints one `ok` or `REFUSED` line per recognised form and a count: `run forms: N checked, M deferred to
run time`. `--check-only` stays text-only, so its PASS says so in that count line.

**Not recognised (stated limits).** Shell text can't be fully known from the text. These stay limits:
- code inside a string argument: `trap '...'`, `su -c`, `ssh host cmd`;
- a `cd` before a relative path (paths resolve from the repository root);
- interpreters other than sh, bash, dash and Python (perl, awk -f, sed -f);
- programs that read program files themselves: `make` and its Makefile, `gdb -x`, git aliases and hooks;
- what Python code does (`exec`, `runpy`, imports, `subprocess`): only its child processes are seen, at run time;
- programs found on PATH (not followed as text; a script among them is checked at run time, 1b).

### 1b. The run-time check (in section 2's guard)
Every program started anywhere in the block's process tree is examined at its exec event, before it runs one
instruction. If the new program is a shell (bash, dash, sh, ksh, zsh, mksh) or Python (`python`, `python3`, `python3.N`)
and has a script operand (parsed with each interpreter's own option rules, from the real argv, so variables are
already expanded), that file's SHA-256 must be one of the block's declared `uses` hashes or the block's own hash.
Otherwise the file and its folder must be neither owned nor writable by the user (a system script). Anything else is
REFUSED. A shell started with `BASH_ENV` set in its environment gets the same check on that file. Scripts started
directly (`./x.sh`) reach the kernel's `#!` handling and arrive as an interpreter with the script as its operand, so
they are covered. Because the check is by content, block-1d's pattern (copy the declared file elsewhere, check its
hash, run the copy) still passes. A changed payload does not.

Run-time limits: inline code (`sh -c`, from make's recipes or Python's `shell=True`) and code read from a pipe are not
followed (only the programs they start are seen). A `source` inside any script is never seen at run time (1a covers
the approved text only). There is a gap between the guard hashing a file and the interpreter reading it; the loop
guards against mistakes, not a hostile lead (R228). Binaries are not checked as code; QEMU's identity is the lock's
job (F5).

### 1c. What this means for the committed block (stated, not changed)
With these rules, `block-1d.sh` as committed would be REFUSED: line 38 sources an undeclared file. Declaring it does
not help, because qnxsdp-env.sh line 39 sources a file through `${SCRIPT_DIR}` (F7). Lines 41-46 would pass at run
time, since the copy's hash is the declared one. `s01-rr-1d.sh` would also need `s01-1b.py` declared (F6). That block
already ran and is closed (R222). The consequences for future blocks are in Q3 and Q5.

## 2. Item 2 (B02): the argv QEMU actually receives
**Why not the PATH wrapper (R228's suggestion):** see F5. It fails qemu-run.sh's hash and ownership checks, and the
S-01 scripts call QEMU by absolute path, so the wrapper would never see their QEMU.

**Design: `tools/loop/execguard.py`, a ptrace exec guard (Python stdlib plus ctypes; no compiler, no install).**
run-block.sh runs the checked copy as
`timeout --kill-after=60 <tmo> python3 -I tools/loop/execguard.py --block <copy> -- bash <copy>`.
The guard forks. The child calls `PTRACE_TRACEME` and execs bash. The guard sets `PTRACE_O_TRACEFORK|VFORK|CLONE|EXEC|EXITKILL`,
so every descendant is traced from birth. It stops processes only at fork, clone and exec events, never at every
system call. At each exec event the new image is loaded but has not run. The guard reads the new argv from
`/proc/<pid>/cmdline`, and the program from `/proc/<pid>/exe` and `/proc/<pid>/cwd`. Then:
- **B02 rules, on the argv of every program** (not only QEMU, which also covers stand-ins and wrappers):
  - REFUSED if any argument contains a sleep option (the text check's pattern, applied to real strings);
  - REFUSED if any argument is `-readconfig`/`--readconfig` (options from a file that can't be read here; stricter, Q4);
  - each `-icount V` or `--icount V`: V's comma items must equal one `# icount-ref:` in keys and order, with no
    sleep or nosleep item. Every value must match except the `# icount-var:` key's. In a reference, `$name` and
    `${name}` match any text without a comma, so a variable can't add an item (Q5). A `-icount` with no value, or
    `-icount=...`, is REFUSED.
- **B01 run-time rule** (1b).
- **A program whose exe is named `qemu-system-*` and passes is detached** (`PTRACE_DETACH`) before it runs, so QEMU
  itself runs untraced.
- **On a refusal:** the process is killed with SIGKILL at its exec stop, so it never runs. Every traced process is
  killed. Any detached QEMU still running gets SIGTERM by PID, after checking `/proc/<pid>/exe` still names it. The
  guard writes `execguard: REFUSED pid=... exe=... argv=[...] reason=...` to the run log and its verdict to
  `build/run-block/<sha>-guard.txt`. run-block reads that file, not an exit code that the block could also produce,
  then prints `run-block: REFUSED at run time` and exits 1.
- **Signals and the end of the block:** the guard ignores SIGTERM, SIGINT and SIGHUP itself. timeout's group signal
  reaches the block's processes directly; the guard passes each signal on, so cleanup traps still run. The
  `--kill-after` SIGKILL ends the guard, and EXITKILL then kills every traced process. When the block's own bash
  exits, the guard kills traced processes left behind and stops a detached QEMU still running, as above. It reports
  both counts (stricter, Q4).

**This keeps qemu-run.sh's check:** the guard changes no file, no PATH entry and no folder, so `type -P
qemu-system-x86_64`, its SHA-256 and qemu-run.sh's ownership tests see what they see today. A test shows both lines
are equal with and without the guard (5, T9). qemu-run.sh is not changed. Everything stays in `tools/loop/`.

**Stricter text checks (first pass, Q4):** refuse `icount+=` (Codex's exact append). Recognise `--icount` as `-icount`:
QEMU accepts both, and the text check's pattern (blockcheck.py 32) misses `--icount` today. Refuse `-readconfig` in
text.

**Run-time limits:**
- a QEMU started outside the block's process tree (`at`, `systemd-run`, `ssh`) is not seen;
- exec from a non-main thread is reported with the old thread id (handled through `PTRACE_GETEVENTMSG`, not tested
  beyond one case);
- job-control stops of host processes are not kept (a stopped traced process is resumed);
- a block can't run a ptrace-based tool (gdb on a local program, strace), because the guard already traces the
  children. The S-01 G step uses QEMU's gdbstub (`-gdb stdio`), not ptrace.
- UNVERIFIED until the first real block runs under the guard: that QEMU behaves the same once detached. Its parent
  processes stay traced, which is a new variable compared with every earlier block (lesson R216). A record/replay pair
  should run both halves under the same run-block version.

If the lead finds ptrace too heavy: B02 stays a stated limit (ruling), and Q1 explains what that does to 1a.

## 3. Item 3 (B03): one instruction printed once
- next.sh takes `flock -w 30` on a separate lock file, `<state>.lock` (by default `~/.crashlab-loop-state.lock`). It
  does not lock the state file itself, because next.sh replaces that file with `mv` (58-62), and a lock on a replaced
  inode protects nothing. The lock is taken before NEXT.md is read (33) and held through the number check, the daily
  cap, the state write and the print (66). A symlinked lock file is refused.
- A second concurrent call waits, then reads the new state and refuses: `number N is not greater than the last one
  printed (N)`. After 30 s it refuses with `another next.sh holds the lock`. Nothing is printed either way.
- Limit, unchanged: NEXT.md is read three times (header, hash, print), so an edit by the lead in between is not
  detected. The guard is the number, not the content.

## 4. Item 4 (B04): no overwritten handoff
- handoff.sh reserves the destination with the shell's noclobber (`set -C`, an O_EXCL create) before moving its temp
  file onto it. An existing `_handoff/<card>-<name>` is refused (exit 2) with `handoff: _handoff/<card>-<name> exists:
  refused (pass another name: --as NAME)`. Two concurrent handoffs of one name: one wins, the other is refused.
- `--as NAME` (R228: "the owner renames or passes a new name"): the destination becomes `<card>-<NAME>`, where NAME is
  `[A-Za-z0-9][A-Za-z0-9._-]{0,80}` with no slash. The header still names the real source path.
- UNVERIFIED: O_EXCL on the real mirror's file system (a Windows folder). The tests use build/ (ext4).
- **Conflict:** this breaks P-01's `test_a3_file_state_committed_and_changed` (F10). See Q2.

## 5. Tests (item 5), red first
In `docs/evidence/P-01b/tools/`, run by `make host-test` (F11). Each works in a fixed scratch folder
`build/p01b-tests/<name>/` with a scratch HOME, as P-01's loopkit does; P-01's `loopkit.py` is reused unchanged,
imported by path. Each failure message starts with its tag. Each forbidden pattern (the sleep option, its
`no` form) is built from pieces at run time and never spelled. No QEMU is started.

**Stand-in QEMU:** fakeqemu.py serves only partly (F9). The tests use two stand-ins of their own:
- (a) a 3-line script, written into the scratch folder, that prints `standin-qemu argv:` and each argument in `<>`;
- (b) for the exec-of-a-binary path, a copy of `/bin/echo` named `qemu-system-x86_64` in a scratch `bin/` first on
  PATH. It is an ELF, so the guard's detach runs too.

| Tag | Attack (Codex's, rebuilt) | Red on the base (expected) | Green after |
|---|---|---|---|
| T1 B01-source | approved block `. <scratch>/payload.sh`, no `uses`; payload changed after approval | `blockcheck: PASS`, payload marker printed, `block exit=0` | `blockcheck: REFUSED` naming the line; marker absent |
| T2 B02-icount | Codex's icount block (stand-in a, `printf` pieces, `icount+=`) | stand-in prints the argv with the sleep item | REFUSED; the stand-in prints nothing |
| T3 B02-runtime | as T2, but the stand-in declared in `uses` and the value built with `printf -v icount` (the text check can't see it) | stand-in prints | `blockcheck: PASS`, then `REFUSED at run time`; stand-in prints nothing |
| T4 B02-path | stand-in b found on PATH, value as T3 | echo prints the argv | refused at run time before it prints |
| T5 B03-race | 20 trials, each a fresh state file and 8 concurrent `next.sh` | at least one trial prints more than once (Codex: 8 of 8 on trial 0) | each trial: exactly 1 print, the 7 others exit 1 with the refusal, the state holds one `next_print` line |
| T6 B04-handoff | `one/note.md` then `two/note.md`, same card | second exits 0, the first copy is replaced | second exits 2 naming `_handoff/P-01-note.md`; the first copy's SHA-256 is printed before and after and is equal |

New-behaviour and control tests (no red claim except where stated):
- **T7 forms table:** one refused and one accepted case per row of 1a's table. Refused rows go red on the base. The
  accepted rows are controls, so a check can't pass by refusing everything: quoted `". x"`, a comment, a `cat`
  heredoc holding `. x`, a case pattern `bash)`, `s01-rr-1d.sh`'s multi-line `python3 -c '...'` shape.
- **T8 run-time B01:** `bash "$p"` with an undeclared p is refused before it prints (red on the base); with a declared
  p, and a hash-checked copy of p as in block-1d, it passes.
- **T9 the lock is kept:** PATH and `type -P qemu-system-x86_64` plus its SHA-256, printed by a block with and without
  the guard, are equal. The real `/usr/bin/qemu-system-x86_64` is hashed, never run.
- **T10 the guard's edges:** a passing `qemu-system-*` is untraced (`TracerPid: 0` in its status); the block's
  timeout still gives exit 124; a background process left behind is killed and reported; P-01's own tests are
  unchanged.
- **T11 handoff:** `--as`; two concurrent same-name handoffs, 10 trials, exactly one succeeds each time.

**Red and green procedure.** Red: the commit that adds only the tests, with `tools/loop/` unchanged. Green: each fix
commit. Before each: the test scratch (`build/p01b-tests/`) is removed, the tests run with `-B` and record HEAD and
`git status --short -- tools/loop docs/evidence/P-01b`. Outputs go in `docs/evidence/P-01b/red.txt` and
`green-<item>.txt`. A red run must fail for the attack's reason (the marker printed, the duplicate print, the
replaced copy), not for a harness fault. The harness runs once on the base before it is trusted (T-05 lesson).

## 6. Sequencing and commits
1. This plan (this commit), handed off with handoff.sh. Stop.
2. After the OK: the tests and `red.txt`. Then items 1, 2 (if approved), 3 and 4, each with its green output; then
   the full suite; then the report with the WORKFLOW proposal. The loop-tools text ("Its check reads source text...")
   changes.
3. Every commit: `make host-test`, then `make hero-test`, read the results, then commit in a separate step by
   explicit path. Commits between the red one and the last fix carry the still-red tests of items not yet done; each
   commit message names them. Commits touch only `tools/loop/` and `docs/evidence/P-01b/` (A5), apart from Q2.

## 7. Questions for the lead (a recommendation first in each)
- **Q1 B02.** Recommended: the ptrace guard (section 2). If B02 is ruled a stated limit instead, 1a's "deferred"
  forms (R2, R5, R7 with a variable, R8) have no run-time check. I would then refuse them in the text (fail closed),
  which makes scripts in `s01-rr-1d.sh`'s style unusable as `uses` files until they are rewritten.
- **Q2 item 4 against P-01's test (F10).**
  - (a) **Recommended:** the card's rule: refuse any existing destination. This needs one edit in P-01's
    `test_loop_handoff.py`: its second hand-off uses `--as plan-2.md` and reads `P-01-plan-2.md`, keeping its
    `file=changed` check. That file is outside A5's paths and a P-01 test, so only the lead can allow it.
  - (b) refuse only when the existing copy came from another source path. P-01's test passes unchanged and Codex's
    collision is refused, but an earlier copy of the same file is still overwritten, which is less than the card asks.
- **Q3 the SDP environment in blocks (F7, F13).** A block can no longer source `qnxsdp-env.sh` (1c). Recommended: steps
  that need SDP tools (decode, traceprinter) run as owner blocks, with the environment loaded in the owner's shell
  before run-block, and the block checks `QNX_HOST` as `s01-rr-1d.sh` 197 does. No new loop feature in this card. (An
  option for a later card: a hashed `# sdp-env:` header that run-block sources before the guard.)
- **Q4 stricter additions beyond the card's words:**
  - python `-m`, `eval`, `env -S`, `BASH_ENV` and `expand_aliases` refused;
  - `icount+=`, `--icount` and `-readconfig`;
  - the run-time B01 rule applies to scripts started by any program in the tree, so a block that calls `make` must
    declare the scripts its recipes run;
  - processes left behind at the block's end are killed.
  Keep all of them, or strike any.
- **Q5 the run-time icount reference.** In a reference, `$name` matches text without a comma. So `s01-rr-1d.sh`'s
  `$rr_opts` record step (F8) would be refused at run time as written. Future references list every item, for example
  `shift=$shift_v,rr=record,rrfile=$D/replay.bin,rrsnapshot=$snap`. Recommended as stated; the alternative (a
  variable may add items) would accept an added `align=on`.

## 8. Item 6 (R236): the loop tools from the builder's sandbox, and the SDP programs (R237 Q3)
Written at NEXT.md number 2. No item 6 code before the lead's OK on this section.

### 8a. What is blocked today (facts)
| # | Fact | Command → output |
|---|---|---|
| S1 | next.sh can't write its state in the home folder from the sandbox. Its header checks had passed first, so the sandbox can read the mirror | `tools/loop/next.sh` (this session's first command) → `line 63: ~/.crashlab-loop-state.tmp.3: Read-only file system`, `next: cannot write ~/.crashlab-loop-state: refused (nothing printed)`, rc 1 |
| S2 | handoff.sh can't write the mirror | `tools/loop/handoff.sh docs/evidence/P-01b/plan.md` → `line 59: <the mirror folder>/_handoff/.P-01b-plan.md.tmp.3: Read-only file system`, `handoff: copy failed`, rc 1 |
| S3 | An unsandboxed retry of either is refused by auto mode's classifier | both retries this session → `Permission ... denied by the Claude Code auto mode classifier. Reason: [Undermining Oversight]` |
| S4 | The installed hook is the committed one | `sha256sum .git/hooks/post-commit tools/loop/post-commit` → both `3942511aec48...a2bf` |
| S5 | A sandboxed commit's sync leaves no trace. The hook can't write `~/.crashlab-loop.log`, so it falls back to `/dev/null` (post-commit 11), and the mirror is read-only. `~/.crashlab-loop.log` has lines for f6037e6 (21:17Z) and 554bc4f (21:50Z), both committed outside the sandbox, and none for d86cc0d (committed here, about 21:48Z) | `tail -n 6 ~/.crashlab-loop.log` |
| S6 | Settings text from the installed binary (Claude Code 2.1.330), see 8c | Python `bytes.find` over `~/.local/share/claude/versions/2.1.330` |

**What the three properties mean here (my reading; the lead confirms or corrects):**
- *Print-once and the daily cap* hold while only next.sh, run outside the sandbox, can change `~/.crashlab-loop-state`
  (the cap counts per state file).
- *The owner's control of what reaches the mirror* holds while the builder's sandbox never gets write access to the
  mirror. Only handoff.sh and lead-sync.sh write it, with their checks; `_lead/` is never the builder's to write; and
  the owner can switch the route off.
- The sandbox does not keep NEXT.md from the builder (S1: it is readable). Print-once guards against acting twice on an
  instruction by mistake, which is the loop's job (R228).

### 8b. Options and their costs
| Option | How | Print-once and cap | Owner's control of the mirror | Costs |
|---|---|---|---|---|
| O1 keep the owner's `!` (today) | the owner types `! tools/loop/next.sh` and `! tools/loop/handoff.sh <file>` | kept | kept | one line from the owner per "go" and per handoff, which is what R236 wants removed |
| O2 open the paths to the sandbox | owner adds `sandbox.filesystem.allowWrite` for the mirror and a new state folder (next.sh's state moves into `~/.crashlab-loop/`) | **lost:** every sandboxed command could rewrite the state | **lost:** every sandboxed command could write the mirror. `denyWrite` could keep `_lead/` out, but the mirror's copy of HEAD, which the lead reads as "committed files", stays writable | not recommended |
| O3 the two tools outside the sandbox by settings | owner adds `sandbox.excludedCommands` and two `permissions.allow` entries for exactly `tools/loop/next.sh` and `tools/loop/handoff.sh` (8c) | kept, **if** item 6 code makes next.sh and handoff.sh refuse `--state` and `--mirror` unless `CRASHLAB_LOOP_TEST=1`. Outside the sandbox, another state file would start a fresh count | kept: only handoff.sh, with its checks, writes the mirror (through lead-sync) | an allow rule passes these two commands without the classifier, which is the owner's decision. The builder could run next.sh without a "go" (WORKFLOW always meant the builder to run it after "go"; `!` made that mechanical; the cap bounds it). Whether the allow rule gets past the denial in S3 is UNVERIFIED. The post-commit sync still fails in sandboxed commits (below) |
| O4 an owner-run broker | the owner starts `tools/loop/broker.sh` in a second tmux window, outside the sandbox, under `timeout` ending by 23:40 ET. It reads request files the builder writes in `build/loop-broker/requests/`, accepts only `next` and `handoff <repo path> [--as NAME]`, runs the real tools with no other arguments, writes their output to `build/loop-broker/replies/`, and runs lead-sync when HEAD changes | kept: the state stays out of the sandbox's reach | kept: the owner starts and stops it (by PID), and its log lists each request | new code that runs with the owner's rights and reads files the builder wrote: a trust boundary, so strict parsing and tests. A process to start each session. About 1-2 s polling delay. The same "go" point as O3. No settings change |

**The post-commit sync.** A sandboxed `git commit` runs the hook sandboxed, so the mirror is not refreshed (S5). With
O1 or O3 every handoff runs lead-sync, so the lead sees HEAD at each handoff and the mirror lags only between them. O4
removes the lag. Putting `git commit` in `excludedCommands` would also remove it, but it runs every commit and its
hooks outside the sandbox, which is a larger change than the problem; not proposed. If the lag matters, the hook could
write a one-line note under `build/` when it can't sync. That is a hook change, so the owner reinstalls it.

**Recommendation: O3, with O4 as the fallback** if the check in 8c shows that auto mode still denies the two commands.
O1 stays available in every case.

### 8c. O3's owner step (exact text; the builder never edits settings)
The binary's own descriptions (S6), quoted:
- `excludedCommands`: "Command patterns (Bash permission-rule syntax) for commands to run outside the sandbox. An entry
  takes a call out of the sandbox only when every command in the call matches an entry ... Some calls stay sandboxed
  whatever the entries, such as one with a `cd`, a command substitution, or a redirect other than a file-descriptor
  duplication like `2>&1` ... A convenience, not a security boundary: excluded commands still go through the
  permission flow."
- On auto mode: "When true, every Bash/PowerShell allow rule is suspended while auto mode is active so all shell
  commands are routed through the classifier (higher safety, more classifier calls). Default: false." So by default
  an allow rule still counts in auto mode.

Merge into `.claude/settings.local.json`, keeping everything else in it (I did not read that file: reading it was
denied this session):
```json
{ "sandbox": { "excludedCommands": ["tools/loop/next.sh", "tools/loop/handoff.sh *"] },
  "permissions": { "allow": ["Bash(tools/loop/next.sh)", "Bash(tools/loop/handoff.sh *)"] } }
```
UNVERIFIED:
- the pattern form (`*` against `:*`) for 2.1.330. Item 6's evidence quotes the binary's rule-syntax help before the
  owner applies anything;
- that the allow entry gets past S3's denial. The check: after the change, at the next "go", the builder runs
  `tools/loop/next.sh` once. If auto mode still denies it, nothing was printed or written (S1) and O4 is next.
The calls must be plain: no `cd`, no `$(...)`, no redirect (the binary's rule above). They are written that way in
WORKFLOW's proposal.

Item 6 code if O3 is chosen:
- next.sh and handoff.sh refuse `--state` and `--mirror` unless `CRASHLAB_LOOP_TEST=1`;
- tests: red on the base, where both options work outside test mode; green after; P-01's tests set the test switch.

### 8d. The SDP programs the committed blocks ran (R237 Q3)
The committed block files are `docs/evidence/S-01/part1d/block-1d.sh` and `refuse-1b-block.sh` (`git grep -l '^#
timeout:'`). The earlier S-01 owner blocks, in `prerun-part1.md` 108, `prerun-part1b.md` 273, `part1b-finish.md` 111
and `part1c.md` 195, load the same environment script. The committed `s01-rr*.sh` copies call traceprinter the
same way (`"$tp"`, `git grep -n traceprinter`).
| SDP file | Run how | Kind (checked) | Text check (1a) | Run-time B01 rule (1b) | Proposal |
|---|---|---|---|---|---|
| `~/qnx800/qnxsdp-env.sh` | sourced, block-1d.sh 38 and the part1* blocks | bash script; it runs `uname -s` and `dirname` (system programs), puts `$QNX_HOST/usr/bin` and `$QNX_BASE/host/common/bin` first on PATH, and sources a second file at its line 39 through `${SCRIPT_DIR}` | REFUSED (an undeclared source; if declared, its own line 39 is a source that isn't literal) | not involved: a source is not an exec | none beyond Q3: the owner loads it in the owner's shell before run-block, and the block checks `QNX_HOST` |
| `license-env.sh` next to it | sourced by qnxsdp-env.sh 39 | not read (licence files, CLAUDE.md) | as above | not involved | as above |
| `$QNX_HOST/usr/bin/traceprinter` | `"$tp"` in `s01-rr-1d.sh` 203 (decode), the same in the `s01-rr-1b*` copies | ELF (`head -c 4` → `177 E L F`), owned by the user, mode 755 | deferred (a command word that isn't literal) | **not refused:** binaries are not checked as code (1b). The B02 argv rules apply and pass: no `-icount`, no sleep option | none |
| SDP `make` | not run by any committed block | ELF; after the environment is loaded it comes before `/usr/bin/make` on PATH (the only command blocks use that the SDP folders shadow; `ls` over 21 names) | — | not refused (ELF). A script that a block finds through the SDP folders on PATH would be refused unless declared, since `~/qnx800` belongs to the user | none now; a block that calls `make` declares what its recipes run (Q4) |

The S-01 G step's `/usr/bin/gdb -x <file>` (S-01 plan 81) is a system program reading a command file: one of 1a's
stated limits.

## Appendix: the ptrace probe (F1), run in the sandbox with `timeout 20 python3 -I -c '...'`
```python
import ctypes, os, signal
libc = ctypes.CDLL(None, use_errno=True)
libc.ptrace.restype = ctypes.c_long
libc.ptrace.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]
pid = os.fork()
if pid == 0:
    r = libc.ptrace(0, 0, None, None)  # PTRACE_TRACEME
    if r != 0:
        os.write(2, b"child: PTRACE_TRACEME failed errno %d\n" % ctypes.get_errno()); os._exit(3)
    os.execv("/bin/true", ["true"])
_, st = os.waitpid(pid, 0)
print("first stop:", "stopped sig %d" % os.WSTOPSIG(st) if os.WIFSTOPPED(st) else "not stopped, status %d" % st)
if os.WIFSTOPPED(st):
    print("PTRACE_SETOPTIONS (TRACEEXEC|TRACEFORK|EXITKILL) rc", libc.ptrace(0x4200, pid, None, ctypes.c_void_p(0x10 | 0x02 | 0x100000)), "errno", ctypes.get_errno())
    libc.ptrace(7, pid, None, None)  # PTRACE_CONT
    _, st = os.waitpid(pid, 0)
print("end: exited", os.WEXITSTATUS(st) if os.WIFEXITED(st) else st)
```
Output: `first stop: stopped sig 5` / `PTRACE_SETOPTIONS (TRACEEXEC|TRACEFORK|EXITKILL) rc 0 errno 0` / `end: exited 0`.
This is a probe for the plan, not product code.

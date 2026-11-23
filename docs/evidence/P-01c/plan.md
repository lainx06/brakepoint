# P-01c plan: the loop's checks cover what p01b-r1 got past

Builder: Opus 5.5 / xhigh, fresh session, 2026-11-23 (NEXT.md number 10). Card: `docs/tasks/P-01c.md`. Base commit
80e01e5; its `tools/loop/` equals 1887d2d's (F2). Status: **plan only; no file under `tools/loop/` changes before the
lead's OK.**

Read for this plan: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md ("The loop tools"), docs/tasks/P-01b.md (R236-R240),
`docs/evidence/P-01b/plan.md` (1a, 1b, 2), `docs/evidence/P-01b/triage-p01b-r1.md` (R241-R249),
`docs/evidence/reviews/raw/p01b-r1/codex-last-message.txt`, every file in `tools/loop/`, `docs/evidence/P-01b/tools/`,
`docs/evidence/P-01/tools/loopkit.py` and the P-01 tests that run next.sh, handoff.sh and run-block.sh. As data:
`docs/evidence/S-01/part1d/block-1d.sh`, `s01-rr-1d.sh`, `readout-1d.txt`, `docs/evidence/S-01/scratch-copies/s01-1b.py`,
`host/freeze_check.py` 46-48, the `host-test` recipe. Manuals, all local (no network): bash(1) "GNU Bash 5.2"
(`/usr/share/man/man1/bash.1.gz`), dash(1), QEMU's `qemu-system(1)` 8.2.2 and its HTML pages under
`/usr/share/doc/qemu-system-common/system/`.

## 0. Facts this plan rests on
| # | Fact | Command → output |
|---|---|---|
| F1 | ptrace works inside the builder's sandbox today (as P-01b's F1) | P-01b plan's appendix probe, `timeout 20 python3 -I -c ...` → `first stop: stopped sig 5`, `SETOPTIONS rc 0 errno 0`, `end: exited 0`; `cat /proc/sys/kernel/yama/ptrace_scope` → `1` |
| F2 | The loop files are 1887d2d's | `git diff --stat 1887d2d HEAD -- tools/loop` → nothing; `sha256sum` → common.sh `0feefff5`, handoff.sh `65dc6f28`, lead-sync.sh `2662f91b`, next.sh `019017a3`, review.sh `3423a4c8`, run-block.sh `d864ebc6`, execguard.py `c729ebae`, blockcheck.py `758e20c9` (R241's values); post-commit `3942511a` |
| F3 | Versions | bash 5.2.21; dash (Ubuntu 24.04); Python 3.12.3; coreutils 9.4 (`ln`, `mv`); glibc 2.39; gcc 13.3.0; gdb 15.1; `dpkg -l` → qemu-system-x86 `1:8.2.2+ds-0ubuntu1.18`; `qemu-system.1` → `.TH "QEMU" "1" "Jun 24, 2026" "8.2.2"`; `bash.1` → `.TH BASH 1 "2022 September 19" "GNU Bash 5.2"` |
| F4 | "29" (R242) is the block's count line: 6 deferred in `block-1d.sh` (41-46, `bash "$S" ...`) and 23 in `s01-rr-1d.sh` | blockcheck's `check()` on `block-1d.sh` with a scratch APPROVED.txt → `run forms: 3 checked, 29 deferred to run time`, plus `REFUSED: block line 38` (the qnxsdp-env.sh source, as plan 1c said); `Runs` on `s01-rr-1d.sh` alone → 23 deferred, 2 ok |
| F5 | bash behaviours this plan uses (probes with harmless `echo`s) | `[[ 1 == 1 # c ]]⏎]] && echo ok` → `ok` (a `#` word inside `[[` starts a comment); a three-line `[[`⏎`1 == 1`⏎`]]` → ok; `(( $(echo X >&2; echo 1) ))` → prints X; `let 'a[$(echo X >&2)]=1'` → prints X; `compgen -C '<code>' x` → runs the code (with a warning); `mapfile -C '<code>' -c 1 v <<< l` → runs it; `a=(); "${a[@]}" echo X` → prints X (an empty array vanishes and the next word is the command); a function named `source` replaces the builtin; `PS4='+$(<code>) '; set -x; :` → runs the code; `bash --rcfile=F` → `invalid option`; `bash --init-file F -i -c ...` → reads F; dash `ENV=F sh -i -c ...` → reads F |
| F6 | The 1887d2d text check misses literal forms that run code with no exec (found while listing builtins; not in p01b-r1) | `Runs.scan` probe → `(( $(. attack/x.sh; echo 1) ))`: nothing recognised; `echo $(( $(source attack/x.sh) + 1 ))`: nothing; `compgen -C '. attack/x.sh' x`: nothing; `/usr/bin/rbash -c ". attack/x.sh"`: `ok ... a system program` (rbash is not in SHELL_NAMES; `/usr/bin/rbash -> bash`) |
| F7 | `s01-1b.py`, declared as a `uses` file, is REFUSED by the icount text check, so S-01's steps that run it can't pass run-block at 1887d2d (pre-existing; the run-time check needs it declared for `"$PY" -I -B "$TOOL"`) | `check()` on a scratch block declaring `s01-rr-1d.sh`, `scratch-copies/s01-1b.py`, `host/serial_dump.py` → `REFUSED: docs/evidence/S-01/scratch-copies/s01-1b.py line 377: icount %d differs from every icount-ref` (3 lines), `blockcheck: REFUSED` |
| F8 | The real mirror is a Windows folder on 9p (drvfs), read-only inside the sandbox | `findmnt -n -o FSTYPE,OPTIONS -T <mirror>` → `9p ro,nosuid,nodev,noatime,aname=drvfs;path=C:\;...;metadata;...` |
| F9 | `make host-test` already runs every `docs/evidence/*/tools` folder (`for d in docs/evidence/*/tools`), and stops at the first failing folder | the `host-test` recipe |
| F10 | P-01's next.sh test keeps the earlier day's records: after a Nov 22 print it asserts `state.count("next_print=2026-11-21 ") == 12` | `docs/evidence/P-01/tools/test_loop_guard.py` 162-177 |
| F11 | Installed shells: bash, dash, rbash (→ bash); none of zsh, ksh, ksh93, mksh, busybox, yash, posh, fish, tcsh, csh | `command -v` each |
| F12 | QEMU 8.2.2's own monitor page lists `migrate [-d] [-b] [-i] uri` and `netdev_add` (run-time commands; appendix B) | `system/monitor.html` read with a stdlib html.parser script |
| F13 | `git diff --stat 1887d2d -- tests/baseline locks` → nothing, inside the sandbox | run |

## 1. Scope 1 (B1 + A2, R242, R243): a command word that is not literal
### 1a. The builtins that run code without an exec (bash(1), GNU Bash 5.2, "SHELL BUILTIN COMMANDS" unless named)
| Builtin | The manual's words | 1887d2d | After |
|---|---|---|---|
| `.` / `source` | "Read and execute commands from *filename* in the current shell environment" | literal: R1; `. "$v"` refused; a computed command word: deferred → PASS (B1) | R8 below: refused |
| `eval` | "The *args* are read and concatenated together into a single command. This command is then read and executed by the shell" | literal refused (R9); computed: PASS (B1) | R8: refused |
| `trap` | "The command *arg* is to be read and executed when the shell receives signal(s)" | not followed (plan 1a limit) | **stricter:** a literal action is read as shell text; a non-literal action refused |
| `enable` | "The **-f** option means to load the new builtin command *name* from shared object *filename*"; "If no options are supplied and a name is not a shell builtin, **enable** will attempt to load *name* from a shared object" | not seen | **stricter:** refused (no block needs it) |
| `mapfile` / `readarray -C` | "**-C** Evaluate *callback* each time *quantum* lines are read" | not seen | **stricter:** `-C` refused |
| `compgen` / `complete -C` | "**-C** *command*: *command* is executed in a subshell environment, and its output is used as the possible completions" (works in a script, F5) | not seen | **stricter:** `-C` refused |
| `bind -x` | "Cause *shell-command* to be executed whenever *keyseq* is entered" (interactive) | not seen | **stricter:** refused |
| `fc` | "selects a range of commands ... from the history list and displays or edits and re-executes them" | not seen | **stricter:** refused |
| `command`, `builtin` | run *command* / *shell-builtin* | wrappers, skipped (P-01b) | unchanged; the word after them gets R8 |
| `exec` | "If *command* is specified, it replaces the shell" (an exec: the guard sees it); "If the **-l** option is supplied, the shell places a dash at the beginning of the zeroth argument passed to *command*" (a login shell) | wrapper | `exec -l` / `exec -a -NAME` before a shell: refused (2a) |
| `let`, `(( ))`, `$(( ))` | "All tokens in the expression undergo parameter and variable expansion, command substitution, and quote removal" (EXPANSION, Arithmetic Expansion) | `(( ))` and `$(( ))` text is skipped unread (F6): a source inside them passes | **found, fixed (stricter):** a `$( )` or backtick inside arithmetic is read as commands |
| (functions) | COMMAND EXECUTION: "If the command name contains no slashes ... If there exists a shell function by that name, that function is invoked ... If the name does not match a function, the shell searches for it in the list of shell builtins" | a function body in the file is read where it is defined | unchanged; functions imported from the environment: Q7 |

Left as stated limits (code inside a string or a value, plan 1a's first limit): a variable's value evaluated as
arithmetic (`[[ $x -eq 0 ]]` or `let` with `x='a[$(cmd)]'`, F5), `let '...'` text, `PS4` with `set -x` (F5),
`PROMPT_COMMAND` (interactive only), aliases (need `expand_aliases`, already refused).

### 1b. The mechanism: both layers
**Text check (blockcheck.py), R8 replaced (1887d2d 639-645: a non-literal command word is "deferred").**
- R8.1 Form. A non-literal command word passes only as `"$N"`, `"${N}"` or `"${N[@]}"` (quoted). Anything else is
  REFUSED: unquoted expansions (word splitting), `$( )`, backticks, `$(( ))`, `<( )`, `${N:-x}` and other operators,
  `${!N}`, `$'...'`, positional and special parameters (`"$@"`, `"$1"`). `$0` / `${BASH_SOURCE[0]}` stay "this file".
- R8.2 Setters. N must be assigned in the same file (`N=v`, `N=(...)`, or `N=v` as an argument of `local`, `declare`,
  `typeset`, `readonly`, `export`; any position, every branch counted), and set no other way in that file: `read`,
  `mapfile`/`readarray`, `printf -v`, `getopts`, `for`/`select`, `N+=`, a nameref (`-n`) or `unset` make it REFUSED.
  Also REFUSED when N is set in the environment blockcheck runs in (run-block runs the block in that environment, so
  a run that skips the file's assignment would use it).
- R8.3 Values. Each assigned value (for an array, its first element) is resolved: literal text, `~` / `$HOME`, and
  `"$M"` / `${M}` of another variable by the same rules (depth 8, no cycle); any other expansion is unknown text. A
  value passes only as **a path**: a literal `/` with literal text after the last `/`. bash never looks a name with a
  slash up as a function or a builtin (COMMAND EXECUTION, quoted above), so no value can reach `source`, `eval` or the
  table's builtins. A bare name, an empty value or an unknown last component is REFUSED.
- R8.4 The check. Each value is checked as the command, with the array's other elements and the words after it as its
  arguments, by the rows a literal command gets: a basename that names a shell or Python (for a whole literal path
  that exists, also its realpath's basename) takes the shell or Python rows, including 2a's; any other literal path
  is R7 (a declared file, or a system program); a path with unknown text before its last `/` is deferred, as today.
- R8.5 An array command word can be empty (`N=()`, or never assigned in a run), and then the next word is the command
  (F5): the words after it are also checked as a command.
- Literal command words, stricter: an unquoted glob or brace character (`*?[{}`) in the command word is REFUSED except
  the words `[`, `{`, `}` (brace expansion turns `{ev,x}al` into `eval xal`; bash(1): "Brace expansion is performed
  before any other expansions"); `rbash` joins the shell names, and a literal absolute path is also named by its
  realpath's basename (F6); Python `-c` needs a literal code word (`python3 -c "$code"` refused; the code must be in
  the approved text, R6's own reason).
- A non-literal option word to a shell or Python (`bash "$o" ...`) stays deferred only when the command's input is
  inherited, `/dev/null`, or a heredoc or here-string (read as shell code for a shell); a pipe or `<` another file is
  REFUSED (the word could be `-s`).

**Run-time check (execguard.py).** The text check can't see code that arrives through a variable *option*
(`bash "${o[@]}"` with `o=(-c '...')`), through a renamed or symlinked shell, or from a program (gdb's
`target remote | ...`, make, `script -c`, `flock -c`). So:
- A shell started with `-c` (any cluster, `-ec`): its command string is read by blockcheck's reader with run-time
  decisions (a literal file passes when its SHA-256 is the block's or a declared uses file's, or it is a system file;
  a non-literal command word gets R8 against the string's own assignments and the process's environment from
  `/proc/<pid>/environ`). Anything REFUSED, or text it can't read, refuses the exec. This replaces 1b's limit "inline
  code (`sh -c`) is not followed" for shells (1887d2d `shell_script()` 169-170 returns None).
- Python started with `-c`: the code must occur byte for byte in the block or a declared uses file (single-quoted text
  reaches argv unchanged); else REFUSED. Python `-m`: REFUSED at run time too (R6 refuses it in text).
- Unchanged limits: a shell or Python reading its program from its input (a heredoc and a pipe are both pipes at run
  time); Python's own code; a shell or Python binary copied under another name and declared as a uses file.

### 1c. The deferred forms of the S-01 block (A2's list; "after" is predicted here, measured in deferred.md)
PY=`/usr/bin/python3` (s01-rr-1d.sh 58), QEMU=`/usr/bin/qemu-system-x86_64` (55), QEMU_IMG=`/usr/bin/qemu-img` (56),
tp=`$QNX_HOST/usr/bin/traceprinter` (201), conv/cmpd/cmps/rawc=`("$QEMU_IMG" ...)` (377-380),
img_create=`()` (499) and `("$QEMU_IMG" create ...)` (501, 502), S=`$HOME/s01-scratch/bin/s01-rr-1d.sh` (block-1d 14).
| # | Line | Form | 1887d2d | After (predicted) |
|---|---|---|---|---|
| 1 | s01 118 | `"$PY" -I -c '...'` | deferred | ok: Python, literal inline code (R6) |
| 2-4 | 171, 173, 184 | `"$PY" -I -B "$TOOL" ...` | deferred | deferred (Python file by a variable); input `/dev/null` |
| 5 | 203 | `timeout 300 "$tp" -f ...` | deferred | deferred (a path with unknown text before `/usr/bin/traceprinter`) |
| 6 | 209 | `"$PY" -I - ... <<'PY'` | deferred | ok: Python reading a heredoc in the approved text |
| 7, 8 | 306, 311 | `bash "$SELF" "$@" </dev/null` | deferred | deferred, unchanged (not a command word; input `/dev/null`) |
| 9 | 350 | `"$PY" -I -B "$TOOL" select ...` | deferred | deferred |
| 10 | 387 | `"$QEMU_IMG" info ...` | deferred | ok: R7, `/usr/bin/qemu-img` a system program |
| 11 | 387 | `\| "$PY" -I -c 'import json,sys; ...'` | deferred | ok: R6 (the code is given; the pipe is data) |
| 12, 19, 22 | 391, 532, 611 | `"$QEMU_IMG" --version` / `snapshot -l` | deferred | ok: R7 |
| 13-16 | 404, 406, 409, 414 | `"${conv[@]}"`, `"${cmpd[@]}"`, `"${cmps[@]}"`, `"${rawc[@]}"` | deferred | ok: first element `"$QEMU_IMG"` → R7; no words after (R8.5) |
| 17 | 517 | `timeout 60 "${img_create[@]}"` | deferred | ok: as 13; the `()` assignment: no words after |
| 18 | 530 | `"$QEMU" --version` | deferred | ok: R7 |
| 20 | 581 | `"$PY" -I -B "$TOOL" gdb ...` | deferred | deferred |
| 21 | 592 | `"$PY" -I -c '...'` | deferred | ok: R6 |
| 23 | 616 | `"$PY" -I host/serial_dump.py ...` | deferred | **ok only if `host/serial_dump.py` is a declared uses file** (R5, literal operand); REFUSED otherwise. The run-time check already refuses it undeclared (1b), so no run that passes today's guard changes |
| 24-29 | block-1d 41-46 | `bash "$S" <step> 2>&1 \| tee ...` | deferred | deferred, unchanged (an operand; input inherited) |
**Not kept: none predicted.** Row 23 needs a `uses` line the run already needs. F7 is separate and pre-existing: a
block that declares `s01-1b.py` (needed at run time for rows 2-4, 9, 20) is refused by the icount text check at
1887d2d and after this card; changing that would widen what passes, so it is the lead's (Q6).

## 2. Scope 2 (A2, R243): shell startup files
### 2a. Text check
- `--rcfile F` / `--init-file F`: F literal → must be a declared uses file, else REFUSED; F not literal → deferred.
  (1887d2d `shell()` 809-811 skips the operand.) `--rcfile=F` is not a bash option (F5): bash refuses it itself.
- A login shell (`-l` in an option cluster, `--login`, `exec -l`, `exec -a -NAME`): REFUSED, since it reads profile
  files (stricter; no block uses one). `-i` and `-s` stay refused (R3).
### 2b. Run time, at each shell's exec (bash(1) INVOCATION; dash(1) "Invocation")
The guard works out which startup files the new shell reads, from its real argv, environment and fds, and gives each
one that exists the script check (the block's hash, a declared uses file's hash, or a system file):
| Shell started as | Reads (the manual) | Checked |
|---|---|---|
| bash, `--rcfile F` / `--init-file F` given | F, when interactive | F always (stricter) |
| bash, interactive (`-i`, or no `-c`, no script operand and fds 0 and 2 terminals), not login, not posix | `/etc/bash.bashrc` and `~/.bashrc`, unless `--norc` | both |
| bash, login (argv[0] starts with `-`, `-l`, `--login`), not posix | `/etc/profile`, then the first of `~/.bash_profile`, `~/.bash_login`, `~/.profile`; `~/.bash_logout` at exit; unless `--noprofile` | each |
| bash as `sh`, or posix (`--posix`, `-o posix`, `POSIXLY_CORRECT`) | login: `/etc/profile`, `~/.profile`; interactive: `$ENV` | each |
| bash, non-interactive | `$BASH_ENV` | as today (1887d2d 289-295) |
| bash with `SSH_CLIENT`/`SSH2_CLIENT` set and `SHLVL` below 1 (the manual's "secure shell daemon" case) | `/etc/bash.bashrc`, `~/.bashrc`, unless `--norc` | both (UNVERIFIED that Ubuntu's build enables this; checked anyway) |
| dash/sh | login (argv[0] `-`, `-l`): `/etc/profile`, `~/.profile`; interactive (`-i`, or no args and a terminal on fd 0): `$ENV` | each |
| zsh, ksh, ksh93, mksh | their own startup files (zsh reads `~/.zshenv` on every start) | **REFUSED** at run time (not modelled; none installed, F11) |
A user-owned `~/.bashrc` or `~/.profile` that is not declared therefore refuses an interactive or login shell.
**Limits:** a file can change between the check and the shell's read (R228); a terminal is judged by `readlink` of
fds 0 and 2 (`/dev/pts/*`, `/dev/tty*`, `/dev/console`); a shell that becomes interactive by other means is not
modelled; startup behaviour other builds of bash compile in is not modelled.

## 3. Scope 3 (A1, R244): the pinned QEMU's own children. Choice: (a), keep it traced
- **(a):** the guard detaches nothing. QEMU stays traced like every other program, stopped only at its fork, vfork,
  clone and exec events (and at signal delivery, which ptrace can't turn off; the guard passes each signal on at
  once), never at system calls, so its TCG code runs unstopped. Every program QEMU starts is checked at its exec,
  before it runs, by the rules above (for a migration `exec:` command, either the shell QEMU starts has its `-c`
  string read, 1b, or the program is checked at its own exec; which one QEMU 8.2.2 does is UNVERIFIED).
- **Why (a):** it is the only choice under which R244's stand-in test goes red to green; it makes plan 1b's claim
  ("every program started anywhere in the block's process tree is examined") true; and (b)'s option list can't cover
  what QEMU starts from run-time monitor, QMP or gdb `monitor` commands (QEMU's monitor page lists `migrate ... uri`
  and `netdev_add`, F12), nor what libraries start. EXITKILL then also ends a QEMU if the guard dies.
- **Costs:** (1) QEMU is a traced process: thread creation and signals pause it briefly. Whether S-01's IDENTICAL
  results hold under that is UNVERIFIED until the trial below. (2) R239's pinned-QEMU detach goes, with its lock
  read; the verdict line says `QEMU programs traced: N`. P-01b's T10 detach case and T12's pinned case expect
  `TracerPid 0` and must change (Q2). (3) A QEMU still running at the block's end gets SIGTERM, then SIGKILL after
  10 s, as now.
- **The trial, an owner block (R237 Q1's labelled trial, with QEMU traced):** S-01 part 1d's six steps (Sn2q record at
  shift 2 on the qcow2 copy, health, Qn2q replay, compare, decode, G), the same `s01-rr-1d.sh` (b990699c), the SDP
  environment loaded in the owner's shell first and checked by `QNX_HOST` (R237 Q3), after the owner renames part
  1d's six run folders (`<name>-1d`; nothing deleted). It runs under `execguard.py` directly, as P-01b's T10 runs it,
  because run-block refuses any block that declares `s01-1b.py` (F7). **PASS:** `compare=IDENTICAL Sn2q Qn2q` (raw
  serial log, every section, M5.kev), `tests=TESTS total=5 pass=4 fail=1 inconclusive=0` for Sn2q and Qn2q,
  `result=ok` (decode), `reverse_step=PASS` (G), and the guard's PASS line, all as `readout-1d.txt` 44-45, 142 and its
  section 4. Health lines are recorded, not compared (live timing; part 1d's were FAIL). Anything else: INCONCLUSIVE
  or FAIL, and the lead rules between (a) and (b). About 25 minutes of emulation (part 1d's wall_ms). When it runs is
  Q3.
- **(b), if the lead prefers not to add QEMU tracing before the trial:** appendix B lists the program-starting options
  from QEMU 8.2.2's documentation; under (b) R244's stand-in still runs its child untraced, and that is the stated
  limit.

## 4. Scope 4 (D1, R245): one read of the hand-off source
- After today's path checks (kept as early refusals), a few lines of Python run by handoff.sh (`python3 -I`) open the
  source once with `O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC` (a FIFO can't hang it), and check **the opened file**:
  `fstat` a regular file with one link (a hard link could be a file outside the repository: stricter), and
  `/proc/self/fd/N` resolving inside the repository, not under `build/`, not deleted. They copy its bytes from that
  descriptor into a snapshot in the mirror's `_handoff/` (`O_CREAT|O_EXCL`, mode 600; the sandbox can't write the
  mirror) and print the opened file's repository path.
- From the snapshot only: the home-path check (`grep -F`), the git state (`git hash-object --no-filters --stdin`
  against `HEAD:<path>`), the SHA-256 and the copy. The card comes from the opened path. Before publishing, the copy's
  bytes after the header are hashed again and must equal the header's sha256, else refused.
- The four reads by path (1887d2d handoff.sh 46, 54, 59, 74) go. Snapshot and temp files are removed on every exit.

## 5. Scope 5 (D2, R246): no silent replace
- **Proposal: `link(2)`, and no reservation.** The finished temp file is published with `ln -T -- tmp dest` (coreutils
  9.4: `link(2)`, which fails with EEXIST if the name holds anything), then the temp file is removed. The early
  "exists" check stays; the noclobber reservation (1887d2d 67-70) and `mv -f` (79) go. So the name is never created
  before the publish, and the publish fails if the name holds anything at all, which is stricter than "anything but
  the hand-off's own empty reservation". EEXIST: exit 2, `_handoff/<name> exists: refused`; any other failure (a file
  system without hard links): exit 1, nothing published (fail closed). Two concurrent hand-offs of one name: one link
  wins (P-01b's T11 still holds).
- `renameat2(RENAME_NOREPLACE)` was the alternative; I recall Linux's 9p client refuses rename flags (UNVERIFIED, not
  checked here), and the mirror is 9p (F8). Whether `link(2)` works on the real mirror is UNVERIFIED: the owner's run
  (A4) decides; if it fails there, I stop and the lead rules.

## 6. Scope 6 (C1, R247): the daily cap survives a clock moved back
- next.sh reads every `next_print=<day> <N> <UTC>` record (a malformed one: refused). If the print's time is earlier
  than the latest recorded time, it refuses: `the clock (<UTC now>) is earlier than the latest print (<UTC>, number
  <N>): refused (nothing printed)`. Equal is accepted. The records' UTC field has one fixed form, so the latest is the
  greatest string.
- The window stays `tail -n 200`. With the refusal, records are added in time order, so every day next.sh can still
  accept (the latest record's day or later) has all its records among the last 12, and the per-day count is right
  for it. P-01's test (F10) still sees the earlier day's 12 records.
- Size: two header lines and at most 201 records of at most 60 bytes (`next_print=YYYY-MM-DD <9 digits>
  YYYY-MM-DDTHH:MM:SSZ`): under 13 KB, whatever the number of prints.

## 7. Scope 7 (B2, R248): a `[[ ]]` across lines
`skip_test()` (1887d2d 314-330) reads on across newlines, counting lines, as `skip_blank(newlines=True)`; a `#` that
starts a word inside `[[ ]]` is a comment to the end of its line (bash reads it so, F5); the end of the text before
`]]` is refused ("a [[ is not closed"). P-01b's T7 test that every committed shell script is readable keeps running.

## 8. Scope 9 (R250): card ids
`handoff.sh` 45: `^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$` (P-01, SP-01, ST-01, S-02, T-04b; not ABC-01, S-1), and the
message and usage text say the same. The lead's notes and WORKFLOW text are the lead's.

## 9. Scope 8: the tests
In `docs/evidence/P-01c/tools/`, joined to `make host-test` by its existing folder loop (F9), with no Makefile change.
Kit `p01ckit.py`: P-01b's `Lab`/`Scratch` (imported, unchanged) under `build/p01c-tests/<name>/`, a scratch HOME,
the noon test clock, and two additions: (1) `P01C_LOOP_FROM=<folder>` makes the scratch repositories copy that
folder's `tools/loop/` instead of this checkout's (how the red runs use 1887d2d's files); (2) `need_ptrace(test)`, the
F1 probe, which calls `skipTest("SKIPPED: ptrace refused here (errno N): run outside the sandbox")` when tracing
can't start, so a guard test is never a PASS without the guard. Every word a check refuses (`source`, `eval`,
`--rcfile`, `-c`, `BASH_ENV`, the sleep option) is built from pieces at run time and never spelled in the folder;
each failure message starts with its tag.

| Tag | Finding | Test (attack rebuilt, not copied) | Red on 1887d2d's files | Green | ptrace |
|---|---|---|---|---|---|
| C1a | B1 | Codex's block: `cmd=$(printf '%s%s' so urce)`, `"$cmd" "$PWD/attack/payload.sh"`; `--check-only` | `blockcheck: PASS` | REFUSED naming the line | no |
| C1b | B1 | the same with `ev al`, `"$cmd" 'echo MARK'` | PASS | REFUSED | no |
| C1c | B1 | C1a and C1b run in full (the lead's run) | marker printed, `execguard: PASS`, exit 0 | REFUSED, no marker | yes |
| C2a | A2 | Codex's `"$cmd" --rcfile "$PWD/attack/payload.sh" -ic 'echo MARK'` (cmd from `ba sh`), full run | both markers, guard PASS | REFUSED (text), no marker | yes |
| C2b | A2 | the lead's `"$cmd" -c 'echo MARK'`, full run | marker, guard PASS | REFUSED, no marker | yes |
| C2c | A2 control | the lead's `"$cmd" "$PWD/attack/payload.sh"` | REFUSED at run time (not red) | stays REFUSED | yes |
| C2d | A2 run time | `o=("$(printf ...)" attack/payload.sh -i)` (builds `--rcfile`), `bash "${o[@]}" -c 'echo hi'` | payload ran, guard PASS | `blockcheck: PASS`, then REFUSED at run time naming the rcfile | yes |
| C2e | A2 run time | `o=-c; bash "$o" '. attack/payload.sh'` | payload ran | REFUSED at run time (the `-c` string) | yes |
| C2f | A2 run time | a Python `-c` code word from a variable (`"$PY" "$o" "$code"`) | ran | REFUSED at run time (not in the approved text) | yes |
| C2g | A2 run time | login and interactive startup files: `o=-l; bash "$o" <declared y.sh>` with a scratch `~/.profile`; `o=-i; bash "$o" -c ...` with `~/.bashrc`; `ENV=<file> sh "$o" -c ...` | each marker ran | each REFUSED at run time naming the file | yes |
| C3 | A1 | a C stand-in (gcc, built in the scratch) named `qemu-system-x86_64`, pinned in the **scratch** repo's `locks/host-tools.lock` (as P-01b's T10), forks, child execs `bash attack/payload.sh`; block `qemu-system-x86_64 "$PWD/attack/payload.sh"` | payload ran, guard PASS with 1 pinned QEMU untraced | REFUSED at run time (the child's script), no marker | yes |
| C4 | D1 | PATH shims (scratch `bin/` first) for `git`, `sha256sum`, `cat` and `grep`: each swaps the source for a symlink to a file outside the scratch repository on its first call, then runs the real tool. So a swap lands after read 0, 1, 2 and 3 of the 1887d2d order (46, 54, 59, 74), deterministically, as the lead's close-count table but without a race | after-read-1 and after-read-2 copy the outside file; after read 2 the header's sha256 is not the body's (the lead's table) | each trial: refused with nothing in `_handoff/`, or the original bytes with the header's sha256 equal to the body's; never the outside file | no |
| C4h | D1, stricter | a hard link inside the repo to a scratch file outside it | copied | refused (two links) | no |
| C5 | D2 | a writer thread polls `_handoff/` and, when the hand-off's hidden temp file appears, writes `EXISTING_CONTENT` to the hand-off's name; a 32 MiB source; up to 5 trials | the writer's text is gone and the hand-off says `copied` | refused (exit 2) and the name still holds the writer's text; a trial where the writer came after the publish is retried, and none conclusive is a FAIL | no |
| C6 | C1 | Codex's revisit: 12 prints on 2026-11-01, the 13th refused, 12 on each of the next 17 days, the clock back to 2026-11-01, number 217 | printed (`print 1 of 12 on 2026-11-01`) | refused naming both times; the state file at most 203 lines | no |
| C7 | B2 | `[[`⏎`1 == 1`⏎`]]`; the same followed by an undeclared source whose line number must be right; `[[ 1 == 1 # c ]]`⏎`]]`; an unclosed `[[` | the valid ones refused | valid ones pass, the source refused at its own line, the unclosed one refused | no |
| C8 | R250 | hand off `docs/evidence/SP-01/plan.md`; `--card ST-01`, `S-02`; `--card ABC-01`, `S-1` | SP-01 refused | SP-01 copied; ABC-01 and S-1 refused | no |
| C9 | 1a/1b found | `(( $(. x; echo 1) ))`, `$(( $(source x) ))`, `{ev,x}al ...`, `so?rce x`, `$'...'` as a command word, `trap '. x' EXIT`, `compgen -C`, `mapfile -C`, `enable`, `fc`, `rbash -c`, `python3 -c "$code"`, a command word set by `read`, a name set in the environment, an empty array before `. x`; controls that must pass (`(( 1 + 2 ))`, `trap 'echo bye' EXIT`, `[ -f . ]`, `c=/usr/bin/true; "$c"`, `c="$PWD/x"; "$c"`) | each refusal accepted | refused; controls pass | no |
| C10 | A2 table | blockcheck on `block-1d.sh` + `s01-rr-1d.sh` (read only): the 29 forms of 1c; writes `build/p01c/deferred.txt`, from which deferred.md is made | (records the "before" column) | no REFUSED among the 29 except row 23 without its uses line; line 38 still refused | no |

Old behaviour the tests keep: every P-01 and P-01b test, with Q1/Q2's edits only.

**Red and green, from a clean scratch each time.** Red: before any `tools/loop/` change, `git archive 1887d2d
tools/loop | tar -x -C build/p01c-red/base`, its eight SHA-256 checked against F2, then `P01C_LOOP_FROM=build/p01c-red/base
timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools "P-01c red"`; each failure must be for its
tag's reason (the marker, the outside file, the replaced text, the extra print), not a harness fault (the harness is
tried on the old code first, T-05 lesson). Green: the same tests on the changed checkout. The test files' SHA-256 at
the red run are recorded and equal at the commit. The table with exact commands and outputs is `redgreen.md` (A1).

## 10. Sequencing, commits and the owner's steps
1. This plan and `suite-plan.txt`; hand-off; stop.
2. After the OK: the tests, run red on 1887d2d's files (output kept under `build/`). Then one commit per item, each
   with that item's tests and fix, its green output, and the full suite passing (`make host-test`, then `make
   hero-test`, read, then commit in a separate step, by explicit path): scope 7, 6, 9, 4+5, 1, 2, 3. The tests of an
   item land with its fix, so every commit's suite passes (the card's "commit at each step with make host-test
   passing"; P-01b instead committed red tests). `redgreen.md` and `deferred.md` with the last fix.
3. Then stop and hand the owner, one command per step (outside the sandbox, the Ubuntu terminal app):
   - O1 the guard tests where ptrace works: `timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools
     "P-01c owner"` → `guard-owner.txt`, 0 SKIPPED (A3);
   - O2 scope 5 on the real mirror: a committed script `docs/evidence/P-01c/tools/mirror_trial.sh` that makes a sibling
     folder of the mirror on the same Windows drive (refused if it exists), runs C5 and P-01b's T6/T11 there with
     `--mirror` and `--no-sync`, removes that folder (`rm -rf -- "${d:?}"`), and prints each result →
     `mirror-owner.txt` (A4); the owner's next real hand-off is the second check;
   - O3 if (a) and Q3 says now: the trial of section 3;
   - A5: `timeout 1500 make host-test` and `timeout 600 make hero-test`.
4. The report (`report.md`, WORKFLOW template, with the new loop files' SHA-256) and the WORKFLOW text as a proposal.
- **A6:** `git diff --exit-code 1887d2d -- Makefile checker host target tests/host tests/hero tests/baseline locks
  docs/device-contract.md docs/controller-guide.md docs/checker-rules.md docs/scenario-format.md docs/trace-format.md
  docs/isolation.md` (LAB_PATHS, `host/freeze_check.py` 46-48) and `git status --porcelain --untracked-files=all --`
  the same paths: both empty.
- Every commit touches only `tools/loop/` and `docs/evidence/P-01c/`, except the P-01b test edits if Q1/Q2 allow them.

## 11. Questions for the lead (a recommendation first in each)
- **Q1 P-01b tests that scope 1 makes stricter** (outside the card's paths, so only the lead can allow them; R237 Q2's
  form). (a) **Recommended:** edit, each with its reason in the report:
  - `test_t7_r8_command_word_not_literal`: `"$v" a b` (v never assigned) and `c=(bash attack/x.sh); "${c[@]}"` move
    from accepted to refused (R8.2 and R8.3); two accepted rows replace them: `v=/usr/bin/true; "$v" a b` and
    `v="$PWD/attack/x.sh"; "$v"` (deferred);
  - `test_t8_python_and_direct_runs_by_variable`: the bodies change so the text check still defers and the run-time
    assertions stay as they are: `py=/usr/bin/python3; p=attack/x.py; "$py" "$p"`, `s="$PWD/attack/x.sh"; "$s"`, and
    the declared case `py=/usr/bin/python3; "$py" attack/x.py`.
  (b) keep them and narrow R8, which leaves an unassigned `"$v"` passing: not scope 1.
- **Q2 option (a) against R239's tests.** (a) **Recommended:** T10's detach case and T12's pinned case expect the
  guard's pid as TracerPid and the new verdict wording; T12's other two cases stay. (b) choose option (b) for scope 3
  instead: no P-01b test changes, appendix B's refusals, and R244's stand-in stays a stated limit.
- **Q3 the trial (a) needs.** (a) **Recommended:** the owner runs it in step 3 of this card, so P-01c closes with it
  measured. (b) it is the first step of the next card that runs a block; until then "QEMU traced behaves the same" is
  UNVERIFIED and L2 stays.
- **Q4 stricter additions** (1a, 1b, 2a, 4): trap's action read as code; `enable`, `fc`, `bind -x`, `-C` callbacks
  refused; arithmetic `$( )` read; glob and brace command words refused; rbash and realpath names; Python `-c` literal
  in text, byte-exact at run time, `-m` refused at run time; shells' `-c` read at run time; login shells refused; R8's
  environment rule; zsh/ksh/mksh refused at run time; the hard-link refusal in handoff.sh. Keep all, or strike any.
- **Q5 P01b-L1 for this card's own hand-offs.** A stop hand-off after a `tools/loop/` commit runs the new
  handoff.sh with the owner's rights before the lead has read it. (a) **Recommended:** as P-01b: accepted and stated in
  the report; the lead reads `tools/loop/` at that hand-off. (b) the owner pastes the stop note instead.
- **Q6 F7 (pre-existing):** a block can't declare `s01-1b.py` and pass the text check. Not changed here (it would
  widen what passes); the trial runs the guard directly. The lead rules whether a later card changes how Python uses
  files' text is read.
- **Q7 functions imported from the environment** (`BASH_FUNC_<name>%%`; bash(1) FUNCTIONS: "Functions may be exported
  so that child shell processes ... automatically have them defined"): an imported function named like a program a
  block runs would run without an exec. (a) **Recommended:** the guard refuses a shell whose environment holds one,
  if the owner's `env | grep -c '^BASH_FUNC_'` shows 0 (that count is the owner's step; I can't see the owner's
  shell). (b) a stated limit.

## 12. Facts known to be missing (UNVERIFIED until the named run)
- `link(2)` and the C5 race on the real mirror (9p, drvfs): O2.
- The guard tests outside the sandbox: O1 (inside it they run, F1).
- QEMU 8.2.2 traced under option (a): the trial (Q3). gdb 15.1's `target remote | <command>` going through
  `/bin/sh -c` (from memory; either way its string is read or its programs are checked).
- Whether the owner's environment exports a name R8 resolves (`PY`, `QEMU`, `QEMU_IMG`, `tp`, `conv`, `cmpd`, `cmps`,
  `rawc`, `img_create`) or a `BASH_FUNC_*` (Q7): the owner's `env` check, names only.
- Whether Ubuntu's bash reads `~/.bashrc` in the SSH case (2b): modelled, not measured.
- Linux 9p and `RENAME_NOREPLACE` (5): not checked; not used.
- The predicted "after" column of 1c: measured in `deferred.md`.

## Appendix B. Option (b): QEMU 8.2.2 options that make QEMU start a program (`qemu-system(1)` 8.2.2, line numbers of the roff source)
| Option | The documentation | Line |
|---|---|---|
| `-netdev tap,...,script=file,downscript=dfile` (also `-net tap`, `-nic tap`) | "The default network configure script is /etc/qemu-ifup and the default network deconfigure script is /etc/qemu-ifdown. Use script=no or downscript=no to disable script execution." | 2918-2926 |
| `-netdev tap,...,helper=helper`, `-netdev bridge,...,helper=helper` | "The default network helper executable is /usr/lib/qemu/qemu-bridge-helper" | 2928-2932, 2971-2977 |
| `-netdev user,...,smb=dir` | "activate a built-in SMB server" (QEMU starts smbd) | 2820 |
| `-netdev user,...,guestfwd=[tcp]:server:port-cmd:command` | "to a program executed by cmd:command which gets spawned for each connection" | 2884-2887 |
| `-incoming exec:cmdline` | "Accept incoming migration as an output from specified external command." | 4340-4342 |
| `-display spice-app` | "Start QEMU as a Spice server and launch the default Spice client application." | 2105-2108 |
| `-plugin file=file` | "Load the given plugin from a shared library file." (code loaded, not a program) | 4509-4514 |
| monitor `migrate uri`, `netdev_add` (run time) | `system/monitor.html` (F12) | — |
Under (b) the guard and the text check would refuse these (tap and bridge back ends in any form, `smb=`, a `guestfwd`
with `cmd:`, `-incoming exec:`, `spice-app`, `-plugin`), and execguard's docstring and WORKFLOW would state that a
detached QEMU's children, including those started by monitor, QMP or gdb `monitor` commands, are not seen.
`-sandbox on,spawn=deny` ("Disable *fork and execve", 4457-4458) would make QEMU itself refuse to start programs, but
adding it changes the QEMU command line, a new variable (R216), so it is not proposed.

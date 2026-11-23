# p01b-r1 triage (R241-R249, 2026-11-22; lead, on 875df38)
Destination: `docs/evidence/P-01b/triage-p01b-r1.md`. Raw output: `docs/evidence/reviews/raw/p01b-r1/` (875df38).

## R241 The round is valid; the lead re-ran every finding
- Reviewed commit `1887d2d` (from `commands.txt`). Prompt SHA-256 `804bbd7d…2811` equals
  `docs/evidence/P-01b/codex-prompt-p01b-r1.md` at 875df38. The SHA-256 of all eight loop files at 875df38 equals the
  P-01b close values (common.sh `0feefff5`, handoff.sh `65dc6f28`, lead-sync.sh `2662f91b`, next.sh `019017a3`,
  review.sh `3423a4c8`, run-block.sh `d864ebc6`, execguard.py `c729ebae`, blockcheck.py `758e20c9`), so the findings
  apply to the closed P-01b code. `1887d2d` is the R240 commit (owner's `git log --oneline -3`, 2026-11-22:
  `875df38 review: p01b-r1 raw output`, `1887d2d (origin/master) lead: P-01b close (R240), ...`, `0a7d97a P-01b:
  report`); 1887d2d is pushed.
- Scrub: no home-folder path in any raw file (lead's grep for `/home/<name>`, `C:\Users`, `/mnt/c/Users`: no match).
- Codex's limit: `PTRACE_TRACEME` was refused in its sandbox, so the guard never ran and A1/A2 stayed SUSPICION.
- **Lead's fact-check host:** a scratch Linux VM (Linux 6.8, bash 5.1.16, Python 3.10.12, gcc 11.4; ptrace
  allowed), a copy of the mirror's `tools/loop/` and `locks/` at 875df38, a scratch git repo, a scratch mirror with
  its own `_lead/APPROVED.txt`, test clock `CRASHLAB_LOOP_TEST=1 CRASHLAB_LOOP_NOW=1795280400` (2026-11-21 12:00 New
  York). Nothing ran in the owner's repo or the real mirror. All seven findings reproduced: **7 of 7 CONFIRMED**.
  Two that Codex rated SUSPICION and one CONFIRMED text-check finding were taken through the full guarded run.
- Levels are within R228's frame (the loop guards against mistakes, not a hostile lead): **high** = the guard's own
  PASS is wrong; **medium** = a check is bypassed by a concurrent process or a lead-approved lock change; **low** =
  needs the test switch or a clock change, or loses only data the hand-off did not own, or fails closed.

| ID | Codex | Lead | Effect shown by the lead's run | Level | Where |
|---|---|---|---|---|---|
| B1 | CONFIRMED | **Accepted** | undeclared file ran, `execguard: PASS` | high | P-01c |
| A2 | SUSPICION | **Accepted, CONFIRMED by the lead** | undeclared rcfile and inline code ran, `execguard: PASS` | high | P-01c |
| A1 | SUSPICION | **Accepted (mechanism CONFIRMED with a stand-in)** | a pinned program's child ran an undeclared script, `execguard: PASS` | medium | P-01c |
| D1 | CONFIRMED | **Accepted** | a file outside the repo copied into `_handoff/`; header sha256 not the body's | medium | P-01c |
| D2 | CONFIRMED | **Accepted** | content written into the reserved name replaced, no error | low | P-01c |
| C1 | CONFIRMED | **Accepted** | 13th print on one New York day after the clock went back 17 days | low | P-01c |
| B2 | CONFIRMED | **Accepted** | a valid multiline `[[ ]]` refused (fails closed) | low | P-01c |

## R242 B1: a computed command word reaches `source` and `eval` (accepted, high)
- Blocks (each approved by hash in the scratch APPROVED.txt): `cmd=$(printf '%s%s' so urce)` then
  `"$cmd" "$PWD/payload.sh"`; and the same with `ev al` and `"$cmd" 'echo P01B_EVAL_RAN'`. `payload.sh` is not declared.
- Text check: `deferred block line 3: runs "$cmd" ... checked at run time`, `blockcheck: PASS` (both).
- **Full guarded run (beyond Codex's report):** `P01B_PAYLOAD_RAN` / `P01B_EVAL_RAN` printed, then
  `execguard: PASS (execs checked: 1; ...)`, `run-block: run-time check: PASS`, exit 0.
- Why: plan 1a row R8 defers a non-literal command word to the run-time check, but `source`, `.` and `eval` are
  builtins: no exec happens, so the guard has nothing to check. Every text-check refusal (source by variable, eval,
  inline code, BASH_ENV) can be undone this way.
- Precondition: the lead approves such a block by hash. The guard exists so that approval does not depend on the lead
  spotting this; the effect is a wrong PASS of the guard's own claim.
- Constraint for the fix: the deferred form can't simply be banned. `s01-rr-1d.sh` uses it 29 times (`"$QEMU"`,
  `"$PY"`, `"$QEMU_IMG"`, `"${cmps[@]}"`, `"$tp"` ...).

## R243 A2: a deferred shell's startup file and inline code are not checked (accepted, CONFIRMED by the lead, high)
- Block: `cmd=$(printf '%s%s' ba sh)` then `"$cmd" --rcfile "$PWD/payload.sh" -ic 'echo P01B_INTERACTIVE_RAN'`.
  Guarded run: `P01B_PAYLOAD_RAN`, `P01B_INTERACTIVE_RAN`, `execguard: PASS (execs checked: 3; ...)`.
- Variant (lead): `"$cmd" -c 'echo P01B_INLINE_RAN'`: printed, `execguard: PASS (execs checked: 2; ...)`. The text
  check refuses `sh -c` only when the shell is literal; the guard does not follow inline code (its stated limit). A
  deferred shell joins the two limits into a pass.
- Control (lead): `"$cmd" "$PWD/payload.sh"`: `execguard: REFUSED at run time: ... script ... is not the block or a
  declared uses file`. The script-operand check works; startup files and inline code are the gap.
- Code: `execguard.py` `shell_script()` (158-175) skips the `--rcfile`/`--init-file` operand and returns None on
  `-c`; `check()` hashes `BASH_ENV` but no startup file.

## R244 A1: a pinned, detached program's children run untraced (accepted; mechanism CONFIRMED, real-QEMU path UNVERIFIED)
- Stand-in (C, named `qemu-system-x86_64`, prints argv, forks, child `execl("/bin/bash", "bash", argv[1])`), its
  SHA-256 written to the **scratch** `locks/host-tools.lock`. Block: `qemu-system-x86_64 "$PWD/payload.sh"`.
  Guarded run: `P01B_PAYLOAD_RAN`, `execguard: PASS (execs checked: 2; pinned QEMU programs run untraced ...: 1; ...)`.
- Control (real lock restored): `... is not the pinned QEMU ...: it stays traced`, then
  `execguard: REFUSED at run time: ... payload.sh ... is not the block or a declared uses file`.
- Precondition as reproduced: the lock pins the stand-in (a lock change needs the lead's OK). The real question is the
  real pinned QEMU 8.2.2: QEMU has options that make QEMU itself start a program (for example a migration
  `exec:` URI, tap `script=`/`downscript=`, bridge `helper=`, user-net `smb=`). **UNVERIFIED** on 8.2.2: no QEMU in
  the lead's VM; P-01c's plan must list them from QEMU 8.2.2's own documentation, with cited pages.
- This is wider than plan 1b's "every program started anywhere in the block's process tree is examined". execguard's
  stated limit ("a program started outside the traced tree is not seen") does not say a detached QEMU's children are
  outside it.

## R245 D1: a source swapped during a hand-off copies a file from outside the repository (accepted, medium)
- Lead's watcher (inotify on the source's read-closes, then rename + symlink to `/etc/hostname`), after close 1, 2, 3:
  | Swap after close | `_handoff/` body | Header sha256 |
  |---|---|---|
  | 1 | the outside file | the outside file's |
  | 2 | the outside file | **the original file's** (header and body disagree) |
  | 3 | the original | the original's |
- Effect: a process that can change files in the repo while the owner's `!` hand-off runs (the builder's session
  shares the repo) can put a file from outside the repo into the mirror, past the inside-the-repo check and the
  home-path check. The mirror is what the lead reads.
- `handoff.sh` reads the source by path four times (grep 46, `git hash-object` 54, `sha256sum` 59, `cat` 74; the publish `mv -f` is 79).

## R246 D2: the final `mv -f` replaces whatever was written into the reservation (accepted, low)
- Lead's watcher wrote `EXISTING_CONTENT` into `_handoff/P-01-ow.md` right after the noclobber create; a 4 MiB
  hand-off then reported `copied ...` and the file holds 0 `EXISTING_CONTENT` lines.
- The reservation stops a second hand-off; it does not stop another writer, and the replacement is silent.
- Constraint: the real mirror is a Windows folder. Whether a no-replace publish (`link(2)`, `renameat2` with
  `RENAME_NOREPLACE`) works there is UNVERIFIED; an owner run on the real mirror decides.

## R247 C1: the 200-record window lets a clock moved back reopen a full day (accepted, low)
- Lead's run: 12 prints on 2026-11-01 (New York), the 13th refused (`12 NEXT instructions were printed on
  2026-11-01 ...: refused`), 12 prints on each of the next 17 days, clock back to Nov 1: `print 1 of 12 on
  2026-11-01`, printed. The state file then had 1 `next_print=2026-11-01` line of 201.
- Precondition: the test switch, or a system clock set back 17 days or more. `next.sh` 64 (the count) and 71 (`tail -n 200`).

## R248 B2: a valid multiline `[[ ]]` is refused (accepted, low; fails closed)
- Block `[[` / `1 == 1` / `]]`: `REFUSED: block line 2: cannot read the shell text here (a [[ is not closed on its
  line)`; plain bash exit 0. `blockcheck.py` `skip_test()` 314-330 stops at a newline. No wrong pass: a false refusal.

## R249 Follow-up card P-01c, and the lead's interim approval rule L2
- All seven go to one card, **P-01c** (`docs/tasks/P-01c.md`, drafted with this triage). Its place in R234's order
  is the owner's decision.
- **L2 (lead rule, until P-01c closes):** before listing a block's SHA-256 in `_lead/APPROVED.txt`, the lead runs
  `run-block.sh --check-only` on it and refuses to approve unless, for every `deferred` line, the variable is assigned
  on a checked line of the same file only from a literal path or a literal program name that is not a shell builtin
  (no command substitution, no other variable); no shell gets `--rcfile` or `--init-file`; and no QEMU argv in the
  block or its `uses` files holds `exec:`, `script=`, `downscript=`, `helper=` or `smb=`. The lead names the lines read
  in the approval note. L2 is a reading rule, not a mechanism: it ends when P-01c's checks replace it.
- **Tried without a finding (Codex, not re-run by the lead):** changed `-icount`, `-readconfig` and a sleep item,
  refused; 8 concurrent `next.sh` for one number gave 1 print and 7 refusals; an existing hand-off name, `--as
  ../escape` and `/etc/hostname` as a direct source, refused.
- Next ruling number: **R250**.

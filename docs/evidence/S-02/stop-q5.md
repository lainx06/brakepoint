# S-02 stop Q5: E5 at stop Q4c (the record); E8's policy-generation stop: code, the owner's command, the blocks

Builder: Opus 5.5 / xhigh (R317 item 5: step 4 is security-policy work). Card `docs/tasks/S-02.md` with R299 (plan),
R311, R314 (Q-Q4a-6), R320. Instruction: NEXT.md number 55 (2026-11-30), verbatim in `e5c/next-55.txt`. A fresh
session, started from `~/crashlab-resume.md`, in a shell without the SDP. Compaction: none. Every file of this stop is
under `docs/evidence/S-02/`, and `locks/card` stays `T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage,
dumpifs, secpolcompile or QEMU. The builds and boots are the owner's (section 6), after the lead's ruling on section 9.
- **This session wrote:** `q5/readout_trials_q5.py` (q3's trials with three names changed), the tries' records, the
  diffs, and this note.
- **A fork of this session (same model, same effort) drafted, outside the repository, from a brief that fixed the
  limits and asked for facts with sources first:** `q5/facts.md`, `q5/build-q5a.sh`, `q5/build-q5b.sh`,
  `q5/e8-run-q5.sh`, `q5/block-q5a.sh`, `q5/block-q5b.sh`, `q5/learned.py`, `q5/e8mon-type.txt`, `q5/try-q5.sh`,
  `scratch/e8q5_autorun.sh` and `scratch/e8q5_readout.py`. They were moved in byte for byte (`cmp`). Their diffs
  were made again from the repository's paths, and their tries were run again from there.
- **How this session read the fork's files:**
  - `block-q5a.sh`, `e8mon-type.txt`: in full. `block-q5b.sh`: its header and guards; its body is
    `q3/block-q3.sh`'s two calls with the q5 paths (`q5/block-q5b.diff`, 49 lines).
  - `e8q5_autorun.sh`: its whole diff against `scratch/e8_autorun.sh` (`q5/e8q5_autorun.diff`), and its lines 50-125
    (the monitor's start, end and the open-mode sections).
  - `e8q5_readout.py`: its whole diff against `scratch/e8_readout.py` (`q5/e8q5_readout.diff`): only its own path,
    the record name `build_q5b=OK` and the record's default path change; every reading is R311's.
  - `build-q5a.sh`: the code lines of its diff against `q3/build-q3.sh` (`q5/build-q5a.diff`, 204 lines), not the
    comment lines. `e8-run-q5.sh`: the code lines of its diff against `q3/e8-run.sh` (`q5/e8-run-q5.diff`).
  - `build-q5b.sh`: through its try record and its diff's size (`q5/build-q5b.diff`, 204 lines), not line by line.
  - `learned.py`: its docstring (what it keeps) and its try record (part 5 of `q5/try-q5.txt`).
  - `facts.md`: in full; F-Q5-6 and F-Q5-7 read again in the help pages (section 2).

## 1. E5 at stop Q4c: the record (`57b01a4`, `e5c/e5c.md`)
- Read checks: `e5c/readcheck.txt`, `readcheck=PASS (67 checks)`:
  - the owner's build record `cbe6d1e4...` (`commit=5d4586b`, `trial=SAME`, `build_q4c=OK`,
    `e5c_ktrace_rows=none`);
  - the block's log: exit 0, run-time check PASS with 852 execs and 8 pinned QEMU programs traced;
  - 4 word diffs: `e5o` only `-smp 2` -> `1` and the run folder's prefix; `e5r` only S-01's two folders;
  - `e5r`'s `replay.bin` sizes NEXT 55's (52,205,879 and 52,210,465 bytes), `serial.log` one inode with
    `serial.raw.log`;
  - R307's `Checksums` check on 3 listings; the four scripts are `dfc5464`'s blobs;
  - `trial_shadow=ok`, and no shadow field 2 in any input or in `e5c/` (R312).
  - Data: the kernel log has no I/O-error line in the block's window. Its newest line (29393.4 s) is before the block.
  - The owner's machine note (NEXT 55): Docker Desktop quit, `docker-desktop` Stopped during the block.
- The readout at `--rev dfc5464` (`e5c/readout.txt`): the driver's reproduction PASS; all 4 runs `inputs=PASS` and
  `complete=PASS`. Data, no verdict (R320 Q-Q4c-3):
  - **`e5o`** (one CPU, normal): largest lateness 1.665 ms, p99 1.193 ms, 0 rows over 5 ms, 0 withheld, 0 STALL lines.
  - **`e5r`** (one CPU, shift-2 recording): largest lateness 2.586 ms, p99 1.070 ms, 0 rows over 5 ms, 0 withheld,
    0 STALL lines. Its guest clock follows QEMU's instruction count (QEMU's `-icount`; UNVERIFIED here).
  - Beside them, E5 (a)'s `e5u` (two CPUs, R320): largest 32.232 ms, p99 1.516 ms, 3 of 30 rows withheld, 2 STALL
    lines in 6 runs.
  - **E5 stays FAIL** (c3, R319).
- In emulation, under the assumptions of `e5c/e5c.md` section 1: QEMU 8.2.2, TCG, 1 virtual CPU, WSL2 host, guest
  `CLOCK_MONOTONIC`. The host's other load during the block is UNVERIFIED.
- Suite before `57b01a4`: `suite-e5c.txt` (host-test 1575 plus every tools folder, hero-test 56, exits 0; the 41
  hashes OK after the run; `git fsck --full` exit 0).

## 2. Facts for this stop's design (each with its source; `q5/facts.md` has all fifteen)
- **F-Q5-1 Open mode is mkqnximage's policy generation.** `--secpol=open`: "The system is being run with policy
  generation"; with `--policy=<file>` the file is the base, and secpolgenerate's `policy` file then shows "only new
  rules that are needed that weren't in the initial policy" (help page `mkqnximage_secpol.html`). The lab printed
  such a record from an open image before: `T-03b/runs/lab-20261115T183132Z/serial.log` lines 14256-14311.
- **F-Q5-5** The same page: "you shouldn't apply changes indicated by secpolgenerate blindly".
- **F-Q5-6, F-Q5-7: the clash this stop must face (read by this session in the help pages, 2026-11-30):**
  - `using_secpolgenerate_secure_system.html` gives secpolgenerate's own minimum rules, among them
    `allow_attach secpolgen_t /dev/name/local/_tracelog;` and the ability `trace`;
  - `mkqnximage_secpol.html`: a second `secpolgenerate -c /data/var/secpol/config -N` on an open image prints
    "secpolgenerate: tracelog_monitor likely failed …" and "secpolgenerate: failed to run trace_monitor", "because
    another instance of secpolgenerate was already running".
  - E8's monitor failed to attach that same name (`e8/e8.md`: "failed to attach to /dev/name/local/_tracelog:
    Permission denied"), and `name_attach()` gives `EEXIST` for a taken name (help page `name_attach.html`, F-Q5-8).
  - **Reading (UNVERIFIED until a run):** in the open image secpolgenerate holds `_tracelog` from early boot, so the
    monitor's `secpolev_init()` is expected to fail there before it uses its trace abilities. The learning run would
    then record at most the monitor's attach, not the rest of what it needs. This is F-Q3-4's clash with
    secpolgenerate in tracelogger's place.
- **F-Q5-9 to F-Q5-11 Types:** `default` is type ID 0 and QNX recommends no process use it (`secpol_language.html`);
  `on -T <type>` starts a command as a type, and the starting process needs `settypeid` for it (`on.html`,
  `secpol_language.html`). The lab policy gives `default` no `settypeid` (`target/secpol/lab-policy.txt`).
- **F-Q5-13** E8's monitor is started by the autorun, run by post_startup as root (`scratch/e8_autorun.sh` 50);
  its type is taken as `default` (R311 Q-Q3-3).
- **F-Q5-14** The lab's enforcing image (`--secpol=secure`) has no secpolgenerate (`e8 secpolgenerate: absent` in both E8 runs).
- **F-Q5-16 (this session) The staged policy is the lab's file byte for byte:** `target/secpol/lab-policy.txt` has
  sha256 `199d9f0b...`, 12086 bytes, as E8's two staged policies (`e8/records/build-q3.txt` lines 95 and 135) and
  Q4c's `image-e5c/stage/policy.txt` (`cmp`: same). So the copy (lab file + type file) differs from the lab's
  staged policy by the type file alone.

## 3. The design (R314 Q-Q4a-6 made concrete)
- **The copy:** `target/secpol/lab-policy.txt` byte for byte, then `q5/e8mon-type.txt` (comment lines and one line,
  `type e8mon_t;`). The build scripts refuse a scratch image whose staged `stage/policy.txt` is not the lab's file
  (F-Q5-16; `q5/try-q5.txt` try 14), write the copy in its place, refuse a copy without exactly one `type e8mon_t;`
  line or a lab policy that names `e8mon_t` already, and `cmp` the staged file with the copy. The lab's own file and every lab verdict stay unchanged.
- **The monitor's start:** `scratch/e8q5_autorun.sh` is E8's autorun with two changes: the monitor starts as
  `on -T e8mon_t` (and the pid the monitor prints of itself is the one signalled, since whether `on` keeps its pid is
  not stated: F-Q5-12); and, in the open image only, the three files of `/dev/secpolgenerate` are printed after the
  monitor's end. The monitor and lab_test are E8's sources at their blobs.
- **Block A, learning (`q5/build-q5a.sh`, `q5/block-q5a.sh`):** one image `e8l`, made as `build-q3.sh` made E8's
  (the lab image, `make image PROFILE=lab`, in one clone; E8's monitor and scratch lab_test built and staged), with
  the copy (no rule for `e8mon_t` yet), the Q5 autorun, ktrace-rows `none` (E8b's form: no tracelogger beside the
  monitor), and mkqnximage's line with one word changed, `--secpol=secure` -> `--secpol=open`. The unchanged-image trial is `build-q3.sh`'s step 3 byte for byte (`q5/try-q5.txt` part 4). One
  boot, `# timeout: 1500`.
- **The read stop (builder, then the lead):** `q5/learned.py --rev <commit> --run <e8l folder>` takes, verbatim and
  mechanically, the generated statements whose subject is `e8mon_t` (part A) and, apart, other statements naming
  `e8mon_t` (part B, for example a `settypeid:e8mon_t` for `default`); everything else is listed as left out. It
  writes a candidate only. The builder commits `q5/e8mon-learned.txt` from it as the lead rules on parts A and B.
- **Block B, enforced (`q5/build-q5b.sh`, `q5/block-q5b.sh`):** E8's two images (`e8a`: C9 traced; `e8b`: no row
  traced), each with the policy = lab file + type file + the committed learned file, the Q5 autorun,
  `--secpol=secure` unchanged. Before anything is made, build-q5b.sh refuses a learned file with no statement, a
  statement not naming `e8mon_t`, or a `type` statement (`learned_check=` in the record; stricter than asked, tried).
  E8a and E8b differ in ktrace-rows only, as in E8's first record; against that record the copy (and the `on -T`
  start it needs) is the one new variable. Two boots, `# timeout: 3000`.
- **One run script** for both blocks, `q5/e8-run-q5.sh` (`e8l|e8a|e8b`): `q3/e8-run.sh` with the q5a/q5b records,
  and stricter (tried): the record must have exactly one `trial=` line (e8-run.sh's `grep -qx trial=SAME` let a
  record holding both SAME and DIFFERS through). The QEMU line, timeout and stop order are e8-run.sh's.

## 4. The readings (fixed before any run)
- **Block B, E8a and E8b:** R311's readings, unchanged, read by `scratch/e8q5_readout.py`, which is
  `scratch/e8_readout.py` (`ebde21b`) with only its own path, the record name (`build_q5b=OK`) and the record's default
  path changed (`q5/e8q5_readout.diff`). `e8_readout.py` itself can't be used at its blob: it requires
  `build_q3=OK` (its line 215). Its `complete` reading needs the env, e8_start, lab_test, e8_run and simd.C9 sections
  to begin once and end; the Q5 autorun's added `e8_monitor own_pid=` line falls inside e8_start, and the open-mode
  sections never appear in an enforcing image (`--secpol=secure`). R311's added rule stands: init failing in both runs with the same errno
  makes E8 INCONCLUSIVE.
- **Block A (learning):** no E8 verdict. Its outputs are `learned.py`'s: `learned=OK` with parts A and B, `EMPTY`
  (nothing about `e8mon_t`) or `REFUSED` (a section missing, repeated or unended, or a statement that does not
  parse), the left-out lines, the errors and unused sections whole, and the monitor's own `E8MON init` line as data.

## 5. The package
| File | SHA-256 | What it is |
|---|---|---|
| `q5/facts.md` | (in `q5-files.sha256`) | F-Q5-1 to F-Q5-15 with sources |
| `q5/e8mon-type.txt` | `3802e37a1560cd11...` | the one added type |
| `scratch/e8q5_autorun.sh` | `bdc91ed479a910fa...` | the autorun of both blocks; `q5/e8q5_autorun.diff` |
| `q5/build-q5a.sh` | `daa6849efa9af978a1301ec97c1ac30ed3a6f60b93c0a9e3df4dc9e56dc63979` | block A's build; `q5/build-q5a.diff` |
| `q5/build-q5b.sh` | `c83a36257fe3fcd0481b2efeb773e5c42d57b564f7d56e21d2d82af910057d28` | block B's build; `q5/build-q5b.diff` |
| `q5/e8-run-q5.sh` | `cedf0b0be5db91f837ab691dd2f36b69f7b32155cdf06c403ebf411f4a567bfc` | one boot, both blocks' `uses` file; `q5/e8-run-q5.diff` |
| `q5/block-q5a.sh` | `f8738f000448fe3d6c0041e0154b6b43c9fe45f56220a0cfdeb55e5e9fcbc07f` | block A: 1 boot, `# timeout: 1500`; `q5/block-q5a.diff` |
| `q5/block-q5b.sh` | `500b22c5b133886185504885a41e244da1e0db70c61144b22b7b3115250c3bbc` | block B: 2 boots, `# timeout: 3000`; `q5/block-q5b.diff` |
| `q5/learned.py` | `43872fa72a22fbf7...` | the read stop's extractor |
| `scratch/e8q5_readout.py` | `a698469d1da6fbf8...` | block B's readout; `q5/e8q5_readout.diff` |
| `q5/try-q5.sh`, `q5/try-q5.txt` | `f9555219...` | fake-tool tries of the five scripts and learned.py |
| `q5/readout_trials_q5.py`, `readout-trials.txt`, `readout-trials-cross.txt` | | q3's 20 readout cases on the copy; `q5/readout_trials_q5.diff` |
| `q5/blockcheck.txt` | | blockcheck on both blocks: only the approval refused |
| `q5/autorun-syntax.txt` | | `sh -n` and `bash -n` of the Q5 autorun on the host |

Every file's SHA-256: `q5-files.sha256`.

## 6. The owner's steps (R317 item 2)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this stop's commit,
or a later owner commit holding the lead's ruling and listing), after the lead lists block A. `~/s02-scratch/q5a`
must not exist. The other folders under `~/s02-scratch/` stay as they are. Please quit Docker Desktop first, as for
Q4c, and check `wsl -l -v`.
- **Block A (now, if ruled so):**
  1. `. ~/qnx800/qnxsdp-env.sh`
  2. `unset MAKEFLAGS`
  3. `bash docs/evidence/S-02/q5/build-q5a.sh HEAD && tools/loop/run-block.sh docs/evidence/S-02/q5/block-q5a.sh`
  - The build writes only under `~/s02-scratch/q5a/`. Its last line should be `build-q5a: done: trial=SAME; record
    ~/s02-scratch/q5a/records/build-q5a.txt sha256 <hex>`. On `trial=DIFFERS` or `STOPPED`, please send its last
    lines; the `&&` keeps the block from starting.
  - The block: one boot of a few minutes (E8b's first boot took 2 min 25 s, `e8/e8.md`; open mode's own cost is
    UNVERIFIED). It declares 1500 s, so run-block refuses a start after about 23:14 New York time (or before 06:00).
    Expected: `e8-run-q5: e8l: qemu_rc=0 stop_how=guest ... done_lines=1`, then `== block-q5a summary: e8-run-q5
    1:e8l exit=0` and `run-block: block exit=0`.
- **Then the builder** (shell without the SDP): read checks in `e8/readcheck.py`'s form; `learned.py --rev <this stop's commit> --run <e8l folder>
  --out build/s02/q5/<new>/candidate.txt`; a read stop note with the candidate, parts A and B, for the lead.
- **Block B (only after the lead's ruling on the learned rules, which commits `q5/e8mon-learned.txt` and lists block
  B):** the same three lines with `build-q5b.sh` and `block-q5b.sh`; `~/s02-scratch/q5b` must not exist. Then the
  builder: read checks and `e8q5_readout.py --rev <commit> --run-a <e8a> --run-b <e8b>`.

## 7. Tries (in the sandbox; no SDP licence, no QEMU)
- **`q5/try-q5.txt`** (`bash --norc docs/evidence/S-02/q5/try-q5.sh "$PWD" "$PWD/build/s02/q5/try"`, exit 0; a
  scratch git repository, fake SDP tools whose fake mkqnximage writes the two shadow files in R312's form, `env -i`).
  The same script's run in the fork's scratch checkout gave the same output but 5 lines (four records' random hashes
  and the scratch clone's commit id).
  - **Part 1, build-q5a.sh:** 9 refusals before anything is made; the full fake run to `trial=SAME (... shadow ok)`
    and `build_q5a=OK`, the copy = lab file + type file (`cmp`), the e8l image given `--secpol=open` with no other
    word changed, 0 home-folder paths and 0 shadow-field-2 text in the record; the rerun refused; planted faults
    (profile, ktrace rows, policy, extent, a missing `--secpol=secure`) stop at their checks; trial and shadow
    faults end `trial=DIFFERS`; a lab policy naming `e8mon_t` refused; a dirty tree refused.
  - **Part 2, build-q5b.sh:** refused: the learned file missing, empty (the message says "missing": build-q3.sh's
    wording for a missing or empty file), comment only, naming another type only, holding a type statement, unended;
    a planted learned file gives `trial=SAME` and `build_q5b=OK` (e8a C9, e8b none, both `--secpol=secure`, policy = lab + type +
    learned); an extent fault stops at its check.
  - **Part 3, e8-run-q5.sh:** 17 refusals, each with no `runs/` folder after it: no mode, a wrong mode, an E5 mode,
    two modes, no record, a record without its OK line, OK not the last line, a q5a record for e8a, a q5b record for
    e8l, a q3 record, missing or wrong ktrace-rows lines, no or two `trial=` lines, a GIT_* variable, and two image
    files that are not the record's (e8l, e8b).
  - **Part 4:** step 3 of both build scripts is 166 lines, `cmp: same` as build-q3.sh's.
  - **Part 5, learned.py `--trial`** on T-03b's committed open-mode record: as committed, `REFUSED` (that log has no
    env line and no unused section); with them added, `EMPTY` with 2 left out; planted `e8mon_t` statements give
    `OK kept_a=2 kept_b=1`; an unended section and a missing `};` each `REFUSED`, rc 2. The fork's first try of the
    last case matched nothing (newline translation in its search text); it was redone with an assert.
- **`q5/readout-trials.txt`** (`python3 -I -B docs/evidence/S-02/q5/readout_trials_q5.py`): `trials=PASS (20
  cases)`, q3's cases on the copy (only the synthetic record's last line changed). **`readout-trials-cross.txt`**:
  the same cases on the old `e8_readout.py` give `trials=FAIL`, 19 of 20 cases failing (T20 wants INCONCLUSIVE
  everywhere), so the cases do see the record name. q3's own cases on the old readout still give PASS (20).
- **`q5/blockcheck.txt`**: each block is refused only by `sha256 ... is not listed`; the uses hash is ok; 6 and 7
  run forms checked; no `-icount`.

## 8. UNVERIFIED
- Every real tool: mkqnximage's open image with this base policy, whether it gives secpolgenerate `-t`/`-u`
  (F-Q5-4; T-03b's two open runs recorded new rules over a base, so it worked in the lab's image then), the trial
  giving SAME, and secpolcompile accepting the copy with a type that has no rule (block A) or the learned rules
  (block B; a `gain_priv` need would stop build-q5b at mkqnximage, visibly).
- That `on -T e8mon_t` works from the autorun in either mode, and whether `on` keeps its pid (F-Q5-12).
- The clash reading of section 2 (F-Q5-6 to F-Q5-8): docs only.
- That a monitor run as `e8mon_t` shows it: neither the monitor nor the readout prints the monitor's own type. In the
  learning run secpolgenerate's record names the type of what it learned; in the enforced runs the type is taken
  from `on -T` having started the monitor (Q-Q5-6).
- The Q5 autorun on the guest's shell: only a syntax check on the host (`q5/autorun-syntax.txt`: `/bin/sh -n`, which
  is dash here, and `bash -n`, both exit 0).

## 9. Questions for the lead
- **Q-Q5-1 The clash with secpolgenerate (section 2).** Recommended: run block A anyway. It is one boot of a few
  minutes, it settles the clash on the real image, and a monitor init failure beside secpolgenerate is itself data
  for D12.1. If it fails so, the read stop brings the lead a choice: (a) the monitor type's rules taken from the
  documented secpolgen_t minimum set (F-Q5-6, the nearest documented program that attaches `_tracelog` and reads the
  trace), cited as from the docs, not learned; or (b) E8 stays INCONCLUSIVE and results.md says why. Or: skip block
  A and rule (a) or (b) now.
- **Q-Q5-2 Part B, the parent's switch.** `on -T e8mon_t` from the autorun (type `default`) likely needs
  `settypeid:e8mon_t` on `default`, which changes a type the lab policy already has. Recommended: take exactly the
  part-B statements the learning run records that name `e8mon_t`, and nothing else, named in results.md as the
  copy's second change; the lab's own file stays unchanged. Or keep part B out, and the enforced runs' `on` failure
  (if any) is their data.
- **Q-Q5-3 The learning image's rows.** Recommended: ktrace-rows `none` (E8b's form; no tracelogger beside the
  monitor while learning, so only secpolgenerate's own trace use is beside it). Or `C9` (E8a's form).
- **Q-Q5-4 The read stop.** Recommended: mechanical extraction (`learned.py`), then a stop where the lead rules on the
  candidate's parts A and B before block B is built (F-Q5-5: not blindly; the record also holds other types' new
  rules, which never enter the copy). Or a straight pipe from block A into block B with no stop.
- **Q-Q5-5 The blocks.** `q5/block-q5a.sh` (`f8738f000448fe3d6c0041e0154b6b43c9fe45f56220a0cfdeb55e5e9fcbc07f`), uses
  `q5/e8-run-q5.sh` (`cedf0b0b...`), 1 boot, `# timeout: 1500`: please list it if Q-Q5-1 to Q-Q5-4 are ruled as
  recommended. `q5/block-q5b.sh` (`500b22c5b133886185504885a41e244da1e0db70c61144b22b7b3115250c3bbc`, same uses file,
  2 boots, `# timeout: 3000`): only after the read stop.
- **Q-Q5-6 The monitor's type in the enforced runs (section 8).** Recommended: accept as a stated limit, since a
  change to the monitor or a new type print would be a second new variable against E8's first record. Or add a print
  of the monitor's own type to the Q5 autorun before block B, if the lead knows a guest tool that prints a process's
  type (none is named in the local docs read here).

## 10. Suite
- Before `57b01a4` (the Q4c record): `suite-e5c.txt`, run in a shell without the SDP.
- Before this note's commit: `suite-q5.txt`, the same way, on the files as committed.

# T-04f plan: the docs match the lab (README, controller guide, trace format, device contract, isolation, build chain)

Card: `docs/tasks/T-04f.md`, widened by R292. NEXT 33 (2026-11-26). Builder: Opus 5.5 / high, fresh session.
Start commit: `bc407d7` (holds R291-R292). Verdict baseline: `fbc7860`. Plan only: no doc is edited until the OK, and
`locks/card` is not set yet (it still says `T-01f`).

This plan changes no code, no `docs/checker-rules.md`, no CONTEXT.md, no threshold, no committed run, verdict or report,
and nothing under `tests/baseline/`. Every line number below is at `bc407d7`.

## 0. What I read, and the facts this plan rests on

Read: CLAUDE.md (with "Lessons from T-01f"), CONTEXT §3, §4 and V8 (line 198), WORKFLOW.md, the card and R292,
`docs/evidence/reviews/gate-A/triage.md` (G6-G9, R231-R234), Gemini's items 6-9
(`docs/evidence/reviews/raw/gateA-gemini/reply.md` 70-145), README.md, `docs/controller-guide.md`,
`docs/trace-format.md`, `docs/device-contract.md`, `docs/isolation.md`, `docs/build-chain.md`, `target/sim/simd.c`
(130-240, 389-405, 501-530, 780-890), `target/runner/runner.c` (180-185, 329-372, 590-640, 700-810, 895-960),
`target/secpol/lab-policy.txt`, the Makefile's recipes, `host/qemu-run.sh` (55-66, 505-527), `host/freeze_check.py`,
`verify.sh` (1-40), `docs/verify-runs.txt`, the T-04d lab run's records, `docs/evidence/T-04d/system-profiler.md`.

Facts (each from a file or a command run for this plan; section 9 has the commands):

| # | Fact | Shown by |
|---|---|---|
| F1 | `secpol_resmgr_attach()` attaches **only `/dev/sim/motor`**, and only when `libsecpol.so.1` loads with every symbol; lidar, log and ctl use `resmgr_attach()` | simd.c 140, 153 (looked up), 160-163 (fallback), 805-814 (the motor's attach), 824, 837, 847 |
| F2 | The lab policy sets no permissions for that mount point: its `mount_point ... /dev/sim/motor;` line is a comment | lab-policy.txt 458-459, 482 |
| F3 | So the F4 refusal comes from `secpol_check_permission()` in the open handlers: the motor's write open (202) and every ctl open (511); EPERM and a DENIED line | simd.c 155, 200-210, 511-518 |
| F4 | QNX's page: `secpol_resmgr_attach()` "performs the same operation as `resmgr_attach()` but also allows you to set permissions, ownership, and ACLs based on a security policy"; without a policy file it "behaves the same as `resmgr_attach()`" | SDP 8.0 docs, `com.qnx.doc.security.system/topic/secpol_resmgr_attach.html` (read locally) |
| F5 | ctl's open handler refuses any open without write access (`EPERM`) before its policy check; log's grants a connect with neither read nor write (a `stat()`) and witnesses it | simd.c 507-509; 394-403 |
| F6 | The runner accepts `--fault F2\|F3\|F4`; RUN prints `fault=<none\|F2\|F3\|F4>`; F4 prints no ARM line (arm_result stays -1) | runner.c 182-183, 599-603, 904-905, 922 |
| F7 | SPAWN today: `SPAWN simd_pid=<n> controller_pid=<n> controller_pgid=<n> controller_tick=<n\|none> cred_uid=<n> cred_gid=<n> settypeid=ctl euid=<n> euid_open_errno=<n> euid_devctl_errno=<n>` | runner.c 913-920, 263 (print_tick); T-04d lab run serial.log 139 |
| F8 | Of the 47 committed runs with SPAWN lines, 34 carry the credential fields and 13 do not (9 T-03a, 2 T-03b, 2 T-05) | `docs/evidence/T-04f/spawn-forms.txt` |
| F9 | `freeze_check.py . T-04f` prints `lab_freeze=none`, `checker_v7_changed_files=0`, exit 0 | `docs/evidence/T-04f/freeze-plan.txt` |
| F10 | `./verify.sh --evidence-only` at bc407d7: exit 0, "8 committed run(s) were checked again", "PASS 117, FAIL 10, INCONCLUSIVE 0 (does not apply 88)", comparison record checker-v6 | `docs/evidence/T-04f/verify-plan.txt` |
| F11 | `checker/` is identical at checker-v6, checker-v7 and HEAD (`git diff --stat` prints nothing for `checker/`) | section 9 |
| F12 | Latest committed lab run: `docs/evidence/T-04d/runs/lab-20261119T173829Z`, `TESTS total=15 pass=15 fail=0 inconclusive=0` (serial.log 98), result.txt `status=COMPLETE`; kernel `procnto-smp-instr` (serial.log 29-31), `uname -a` QNX 8.0.0 (25) | that run's files |
| F13 | `target/` is unchanged since that run's commit 644b86e; the Makefile changed by 456 lines since 38e7424 (the run's evidence commit), and no `make lab` has run since T-01c-T-01f's build-chain changes | `git diff --stat` (section 9) |
| F14 | `make lab` exits 0 only when qemu-run.sh's status is COMPLETE; "Test verdicts are read from serial.log afterwards" | qemu-run.sh 61-64, 527 |
| F15 | The owner's builds in T-01e and T-01f ran with the SDP's make: `make_path=<QNX_HOST>/usr/bin/make`, `make_version=4.4.1` (16 lines); both makes are accepted | `docs/evidence/T-01f/a5`, `T-01e/a5`; build_tools.py 17-18, 207 |
| F16 | QEMU and git are pinned by hash: QEMU 8.2.2 `(Debian 1:8.2.2+ds-0ubuntu1.18)`, `/usr/bin/git` 2.43.0; the run script and the stamp refuse any other file | locks/host-tools.lock 3, 9-11 (10 QEMU, 11 git); qemu-run.sh 33 |
| F17 | A command-line variable that a makefile assigns with `override` **before** it lists the command-line names is not listed (origin `override`), on GNU make 4.3 and on the SDP's 4.4.1. The Makefile assigns nine such names (lines 22, 26-33) before it lists them (46), so make-caller cannot name them; their values are replaced before use | `docs/evidence/T-04f/origin-probe.txt` (scratch makefile in `$TMPDIR`, never the repository) |

**R233's open point, answered first:** how `host/freeze_check.py` treats a docs-only change after LAB_FREEZE 3. The freeze
records are per card: `freeze_commit(repo, card)` reads only `docs/evidence/<CARD>/lab-freeze*.txt` (freeze_check.py
63-84). LAB_FREEZE 3 is T-04b's two records plus T-04d's `lab-freeze.txt` (`f7d7ff4`); for `T-04f` there is none, so the
check prints `lab_freeze=none` and `lab_freeze_changed_files=none` (F9). A doc edit under T-04f therefore trips no freeze
record; the checker part (CHECKER_PATHS: `checker/`, `docs/checker-rules.md`, `host/evidence.py`, `host/a6_check.py`) is
untouched by this card, so A3 holds by construction and is re-run at the close. A committed matrix run is judged against
its own commit's objects (T-04c R147), so a later doc edit does not change it; verify.sh is re-run at the close to show it.

## 1. The change list (scope items 1-8)

Each row: file and line now, the new text (or its gist where section 2 gives it in full), and what shows it is true.

### 1.1 README.md (scope 1, 6, 7)

| # | Line now | Change | Shown by |
|---|---|---|---|
| R1 | 8-16 (status block: "at card T-02 (in progress)", "independent checker", "ticks", "come in later cards") | Replaced by the status block in section 2.1 | each item names its record (2.1) |
| R2 | 11, 48-49 ("ticks") | "control cycles" (one cycle = 10 ms of simulated time), CONTEXT §4 line 521 | device-contract.md (lease counted per cycle); A2 |
| R3 | 16 "independent checker" | gone with R1; the new block says "a separate checker" (CONTEXT §4 line 522; Q3) | A2 |
| R4 | 29-40 ("What runs on QNX, and where the proof is") | Replaced by "Where QNX is" (section 2.2), which names `secpol_resmgr_attach()` and `secpol_check_permission()` with file and line (scope 1's QNX-table item and scope 6) | F1-F5, and each row's cites |
| R5 | 42-44 ("device rules are `docs/device-contract.md` (version 2)"; card reports T-01, T-01b) | "(version 4)"; the report list becomes "Card reports: `docs/evidence/<card>/report.md`" | device-contract.md 1, 41 |
| R6 | 46-52 (the motor paragraph) | "ticks" to "control cycles"; "Since T-02" kept; T-01's 100.5-104.2 ms sentence kept as it is (it already carries "in emulation under the assumptions in ...features.md") | device-contract.md 23-25; features.md |
| R7 | 54-81 ("Prerequisites", "Commands", the run-folder paragraph) | Replaced by "Build and run" (section 2.3); every other target is listed by `make help` (Makefile 234-245) (Q1) | section 2.3 checks |
| R8 | 18-27 (Versions) | One row added: "GNU make: the SDP's 4.4.1 (the owner's builds) or the system's 4.3"; QEMU row gains the pinned package version; the rest stays | F15, F16 |

### 1.2 docs/controller-guide.md (scope 2, and A2's word rule)

| # | Line | Change | Shown by |
|---|---|---|---|
| C1 | 5 "(contract version 3)" | "(contract version 4)" | device-contract.md 1, 41 |
| C2 | 25-26 "10 ticks" (twice) | "10 control cycles (`SIM_MOTOR_LEASE_TICKS`, nominally 100 ms)" | sim_motor.h; device-contract.md |
| C3 | 34 "the current tick"; 36 "`lidar_latency_ticks` ticks old"; 42 "`log_latency_ticks` ticks" | "control cycle(s)"; identifiers kept as they are | scenario-format.md |
| C4 | 52-55 the fault table: "a stated tick", "accept and reply ticks" | "a stated control cycle", "accept and reply cycles"; the record forms `FAULT <tick> F1` stay (quoted record, A2) | trace-format.md 85-86 |
| C5 | after 54: a new F4 row | `F4 a second process tries to drive the motor` / the scenario's `f4_at_tick`; the runner (`--fault F4 --at-tick N`) starts the lab's `unapproved_client` before the controller and again at cycle N; simd refuses its motor write open with EPERM, by the security policy / `FAULT <cycle> F4`, `DENIED ... device=motor ... result=EPERM` | runner.c 710, 774-795; lab_test.c 1386; trace-format.md 85, 87; scenario-format.md 37; T-04d serial.log 87 (C9 PASS) |
| C6 | new paragraph after the device table (line 20), "Where a controller runs" | The runner starts it as user `ctl_user` (uid 1000) with the security type `default__ctl`, with only its stdin, stdout and stderr open. The policy grants it `sim_motor:write` and the self-abilities `fork`, `prot_exec`, `pgrp`, `map_fixed`, and nothing else; it is refused `/dev/sim/ctl`, and it cannot write the lab's files ("other" to root-owned files). Row I1 tests these refusals, I2 the cleanup of a child that leaves the group. A tested boundary for the listed actions, not a security claim; details in `docs/isolation.md` | isolation.md 14-62, 77-86; lab-policy.txt 102, 106-114; runner.c 358-368 |
| C7 | 57-59 "judges only that motion. It never reads a controller's own messages ... the bytes written to the log device are not kept" | "The checker judges the simulated plant's records only: the robot's motion and simd's records of which process was given or refused the motor (`docs/checker-rules.md` 4-7). It never reads a controller's own messages: a controller's standard output stays in a file in the guest (except the reports of the lab's two isolation test programs, `docs/trace-format.md` 227-228), and the bytes written to the log device are not kept" | checker-rules.md 4-7; trace-format.md 227-228 |
| C8 | 64 `[--fault F2\|F3 --at-tick N]` | `[--fault F2\|F3\|F4 --at-tick N]` (`--at-tick` is the runner's option name, a quoted command: A2) | runner.c 182-183 |
| C9 | 67 "the scenario's last tick" | "the scenario's last control cycle" | |
| C10 | 79-80 "ticks" (three) | "control cycles" (the model's units: one tick = one cycle) | ctrl_model.c; T-03a host-model-sweep.txt |
| C11 | 83-84 "verdicts come with the checker (T-04)" | "Verdicts come from the checker (`checker/check.py`, rules K1-K5 in `docs/checker-rules.md`): a host program that reads a recorded run after it ends, contains no AI and shares no code with the simulator or the controllers; frozen as tag `checker-v7`" | checker-rules.md 3-9; F9, F11 |

### 1.3 docs/trace-format.md (scope 3)

| # | Line | Change | Shown by |
|---|---|---|---|
| T1 | 169 RUN template `fault=<none\|F2\|F3>` | `fault=<none\|F2\|F3\|F4>` | F6 |
| T2 | 170 SPAWN template | the line of F7, all fields as the runner prints them (Q4) | F7 |
| T3 | the SPAWN table row (after 175) | adds: "then the identity the runner set (`cred_uid`, `cred_gid`, and `settypeid`, the tag the controller's type is derived from: `ctl` gives `default__ctl`), and `euid` with `euid_open_errno` and `euid_devctl_errno`, the runner's /proc read of the controller's effective uid, a diagnostic only (R96 #2). The runner's intent, never the proof: simd's WRITER and CLIENT lines are the kernel's witness (`docs/isolation.md`). Runs committed before T-03b's R94 #2 carry the first four fields only (13 runs: `docs/evidence/T-04f/spawn-forms.txt`)" | runner.c 915-920, 76; isolation.md 48-54; F8 |
| T4 | 199-200 "because simd's ctl and log open handlers refuse the connects those send" | "because simd's ctl open handler refuses any open without write access, which a `stat()` or `access()` connect is (`target/sim/simd.c` 507-509); the log handler grants such a connect (the CLIENT row above, R131 #1; `docs/isolation.md`, `stat_log`)" | F5; trace-format 73; isolation.md 85-86 |
| T5 | 1 (title) | unchanged | |

### 1.4 docs/device-contract.md and docs/isolation.md (scope 4)

| # | Line | Change | Shown by |
|---|---|---|---|
| D1 | device-contract 160-165 (Security policy, first bullet) | a new first sentence: "When `libsecpol` is present, simd attaches `/dev/sim/motor` with `secpol_resmgr_attach()` (`target/sim/simd.c` 805-814), QNX's policy-aware form of `resmgr_attach()`; the lab policy sets no `mount_point` permissions for it (`target/secpol/lab-policy.txt` 482 is a comment), so the attach itself grants or refuses nothing. The refusal is simd's own `secpol_check_permission()` in the open handler (simd.c 202). The lidar, the log and ctl are attached with `resmgr_attach()` (824, 837, 847)" | F1-F4 |
| D2 | device-contract 334 (QNX docs relied on) | unchanged unless Q10 says otherwise | |
| I1 | isolation.md, after line 23 ("How the controller is confined") | one bullet: "simd guards the motor and ctl with `secpol_check_permission()` in its open handlers (simd.c 202, 511) and attaches the motor with `secpol_resmgr_attach()` (805-814; the policy sets no mount-point permissions for it, lab-policy.txt 482), the other devices with `resmgr_attach()`" | F1-F3 |

### 1.5 The tests that read these docs (scope 5)

Tests that open the in-scope docs (`grep` in section 9): `test_contract_doc.py` (device-contract), `test_checker_thresholds.py`
(trace-format's SCENARIO line), `test_t03c_docs.py` (trace-format DENIED/EXIT/CLIENT rows, isolation, device-contract),
`test_t04b_r134.py` (four trace-format sentences), and through `CITERS` the citations of `docs/isolation.md`. None of the
changes above touches a sentence they pin (each pinned needle checked against the change list: DENIED template and row,
EXIT `user_gone` row, CLIENT's R134 sentences, "This document is contract version 4.", the SCENARIO line). So no test's
expected text changes; if the suite after the edits says otherwise, I stop and report it before changing any test.

Not changed, listed for the lead (Q6): `tests/host/test_runner_source.py` 12 and 87 give the same stale reason as
trace-format 199 ("simd's ctl and log open handlers refuse the connects") in a docstring and a failure message. That test
reads `runner.c`, not the docs, so it is outside item 5.

### 1.6 docs/build-chain.md (scope 8: wrong sentences corrected, nothing added)

A read-only helper agent checked each of its claims against the code (117 claims; it found 15 to question). I re-checked
every one I keep below against the code myself; I reject two of its findings (lines 32-33: the inputs are checked in their
recipes too, `matrix_input.py` and ktrace-decode's `run_re`; 125-126: `ktrace-decode` runs the pinned git, which refuses
every `GIT_*` variable) and correct its count in B5 (nine names, not ten).

| # | Line | Wrong now | Corrected sentence | Shown by |
|---|---|---|---|---|
| B1 | 5-6 | "the SHA-256 of every file in the image" | "the SHA-256 of every file the build stages into the image and of the image files themselves (`ifs.bin`, the disk and its data files)" | Makefile 548-551; build-chain 132-133 |
| B2 | 15-16 | "inject git configuration other than network settings" | "...other than network settings (`http.*`, `credential.*`) and the ownership check (`safe.directory`)" | src_stamp.py 80-81 |
| B3 | 23-24, 71 | "the file one of the SDP's own package descriptors lists"; "a package descriptor lists" | "exactly one of" / "exactly one package descriptor lists" (a file two descriptors list is refused) | build_tools.py 170-173, 302-305 |
| B4 | 25 | "look programs up in `/usr/bin` and `/bin` only" | "...only (mkqnximage runs with the SDP's `$QNX_HOST/usr/bin` before them), never in a folder the caller put first on PATH" | Makefile 122, 193, 518 |
| B5 | 31-32 | "refuses any other variable set on make's command line" | "...refuses any other variable set on make's command line (`QCCFLAGS=` ...), except nine names the Makefile assigns before it lists the caller's (lines 22-33: its parse-time flag check), whose command-line values are replaced unused" (Q5) | F17; Makefile 22-33, 46; build_tools.py 645-648 |
| B6 | 36-39 | "when `MAKEFILES` is set", "`LD_PRELOAD` ... is set" | "is set to a non-empty value" (an empty one passes) | build_tools.py 667, 676 |
| B7 | 39-40 | "so `make -o git-guard` skips nothing" | "so `make -o git-guard` skips none of a build's checks (for `ktrace-decode` and `matrix`, see the stated limits)" | Makefile 212-226, 622, 728; build-chain 125-126 |
| B8 | 61-62 | "stays as a second check, on the copies after staging" | "...is written into the manifest from the copies after staging and stays as a second check, made by the run checks (`host/evidence.py`)" | Makefile 532-540 (written, not refused there); evidence.py 431-433 |
| B9 | 112-113 | "The run checks and the replay are what notice that." | "Only the run checks and the replay read them later." (nothing shows a consistent hand-written stamp would be noticed) | evidence.py 420-435 |
| B10 | 123-124 | "An input given in the environment (through `?=`) still takes effect"; "The environment's value of any other Makefile name has no effect and is not refused" | "An input the Makefile sets with `?=` (all but SECPOL_MODE, set with `:=`) still takes effect when given in the environment..."; "...any other name the Makefile assigns has no effect and is not refused, except MAKEFLAGS (its refused flags are refused) and PATH outside the build recipes" | Makefile 93, 104, 134, 618-619, 724-725; 22-39, 72; 193 |

Plain words (meaning kept exactly): 46 "Each gate reads exactly one count line" becomes "each check of a mismatch count needs
its count line to appear exactly once"; 64 "(the loop's pattern)" becomes "(the pattern `tools/loop/handoff.sh` uses)";
122 "it is the case of a stamp written outside `make`" becomes "this is the same limit as a stamp written outside `make`";
130 "nothing new binds the parent itself" becomes "nothing new checks the top-level make itself"; 138-139 "the read it speaks
for ... each check speaks only about" becomes "the later read of the same file ... each check covers only".
Line 134 (`make -o target target` records nothing) stays: it rests on T-01e's record (plan.md 259, R280), not run here.

## 2. The README's new text, drafted in full

### 2.1 The status block (replaces lines 8-16)

> **What this repository holds** (at the commit that closes card T-04f; each item names the record that shows it):
> 1. A QNX 8.0 image that boots in QEMU (x86_64, software emulation) and runs the lab's programs (card T-01,
>    `docs/evidence/T-01/report.md`).
> 2. `simd`, one QNX program that runs the simulated world in fixed control cycles of 10 ms of simulated time and serves
>    the simulated robot's devices: the motor, the lidar, a log device and the lab's fault control (`/dev/sim/motor`,
>    `/dev/sim/lidar`, `/dev/sim/log`, `/dev/sim/ctl`). Their rules are device contract version 4
>    (`docs/device-contract.md`). simd records what the simulated robot did, cycle by cycle, in a plant trace that can be
>    replayed (`docs/trace-format.md`).
> 3. The runner (`target/runner/runner.c`): runs one controller against one scenario with at most one fault (F1 a person
>    steps out, F2 the controller crashes, F3 it freezes, F4 a second program tries to drive the motor, F5 the log device
>    is slow). It starts the controller as a separate non-root user under a restricted QNX security type
>    (`docs/isolation.md`).
> 4. The lab's controllers: `reference`, and two deliberate mutations of it, `buggy-fast` (brakes too late) and
>    `logblock` (writes its log inside the control loop) (`docs/controller-guide.md`); `plain`, the reference without its
>    logging, the starting point given to an AI coding agent (`target/controllers/plain.c` 3-5); and three test programs
>    for the lab's own boundaries, `boundary_probe`, `forking_controller` and `unapproved_client` (`docs/isolation.md`).
> 5. The lab suite (`make lab`), 15 rows. In the latest committed lab run every row saw its expected plant facts, the two
>    mutations reaching the person included: `TESTS total=15 pass=15 fail=0 inconclusive=0`
>    (`docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log`, line 98), in emulation, under the assumptions in
>    that run's records.
> 6. The controller matrix (`make matrix`): one controller under test through five situations, rows M1-M5
>    (`docs/trace-format.md`, "The controller matrix"); its committed runs are in `docs/evidence/T-04b/runs/` and
>    `docs/evidence/T-04d/runs/`.
> 7. A separate checker (`checker/check.py`; rules K1-K5 in `docs/checker-rules.md`): a host program with no AI and no
>    network calls that shares no code with the simulator or the controllers, and judges only the simulated plant's own
>    records, never a controller's messages. It is frozen as the tag `checker-v7`, and its files are unchanged at this
>    commit (`python3 -I -B host/freeze_check.py . T-04f` prints `checker_v7_changed_files=0`).
> 8. `./verify.sh --evidence-only`: checks the eight runs listed in `docs/verify-runs.txt` again on a Linux computer,
>    without QNX: their records, the checker's verdicts, the replays and the reports. At this commit it exits 0 and
>    reports PASS 117, FAIL 10, INCONCLUSIVE 0 over those runs (`docs/evidence/T-04f/verify-close.txt`).
> 9. QNX kernel traces of chosen rows, decoded with QNX's `traceprinter`; QNX System Profiler showed simd's markers in
>    one of them beside the kernel's thread states (`docs/evidence/T-04d/system-profiler.md`).
> 10. An owner-approved verdict baseline (`tests/baseline/verdicts.json`) and a gate that fails when any verdict moves
>     toward PASS (`host/baseline_gate.py`; `docs/WORKFLOW.md`, "Baseline gate").
>
> Not built yet: `verify.sh`'s full mode, which would boot QEMU (it exits 2, `verify.sh` header), and the full README
> (a later card).

(Item 8's numbers are re-made at the close into `verify-close.txt`; if they differ from F10 the block prints the close's.)

### 2.2 "Where QNX is" (replaces lines 29-40)

> ## Where QNX is
> Everything below runs on QNX 8.0 inside QEMU, except the last three rows' host steps. Each row names the file and line.
>
> | QNX feature | What the lab uses it for, in plain words | Where (file and line) | What shows it ran |
> |---|---|---|---|
> | Resource managers (`dispatch_create_channel()`, `resmgr_attach()`, `iofunc_open_default()`) | The simulated robot's devices are files that one QNX program, simd, serves. A controller opens and writes them as it would a real device driver's files | `target/sim/simd.c` 791, 812, 824, 837, 847 | the lab runs' serial logs, e.g. `docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log` |
> | `secpol_resmgr_attach()` | When QNX's security library is in the image, simd attaches the motor with this call, QNX's policy-aware form of `resmgr_attach()`. The lab's policy sets no permissions for that mount point, so here it attaches the motor as `resmgr_attach()` would; the refusal is the next row | `target/sim/simd.c` 153, 808-810; `target/secpol/lab-policy.txt` 482 (a comment) | the lab image's policy record, `target/secpol/lab-policy.txt` 27-29 and 458-459 |
> | `secpol_check_permission()` | When a program opens the motor for writing, simd asks QNX's security policy whether that program's security type may drive the motor. One that may not is refused ("operation not permitted"), and simd writes the refusal down. The same check guards `/dev/sim/ctl`, through which the runner sets faults | `target/sim/simd.c` 155, 202, 511; `target/secpol/lab-policy.txt` 112-114 (the controller may), 122-124 (the second program may not) | row C9, `TEST C9 PASS reference_F4_unapproved_refused` (that serial.log, line 87) |
> | Security types and users at launch (`secpol_posix_spawnattr_settypeid()`, `posix_spawnattr_setcred()`) | The runner starts the controller as its own non-root user and under a restricted security type. Row I1 checks that its tries to write the lab's files, signal the lab's programs or open `/dev/sim/ctl` are refused | `target/runner/runner.c` 359, 368; `target/secpol/lab-policy.txt` 102; `Makefile` 149 | row I1, that serial.log line 95 |
> | Who opened a device (`ConnectClientInfo()`) | simd asks the kernel which user and security type opened each device and records it, so the record of who held the motor comes from the kernel, not from the runner | `target/sim/simd.c` 188, 238 | the WRITER and CLIENT lines (`docs/trace-format.md`) |
> | A fixed-priority channel, `SCHED_FIFO`, timer pulses (`timer_create()`, `timer_settime()`) | simd's channel keeps its own priority, simd runs at a fixed priority, and a QNX timer pulse wakes it for each 10 ms control cycle | `target/sim/simd.c` 69, 782, 787, 856-857, 605 | each run's `max_lateness_ns` (SUMMARY line) |
> | Signals to a process group (`kill()` with `SIGKILL`, `SIGSTOP`) | Faults F2 (crash) and F3 (freeze) are sent by simd to the controller's whole process group at the planned cycle | `target/sim/simd.c` 587-588 | rows C4 and C5 (that serial.log, lines 75, 77) |
> | Replies held back (`MsgReply()`, `MsgError()`) | The log device holds back its answer to each write for as many cycles as the scenario says: slow storage (fault F5) | `target/sim/simd.c` 468, 480, 492, 889 | row C7 (line 83) |
> | Close-on-exec scan (`ConnectServerInfo()`) | Before it starts the controller, the runner finds every file it has open and marks it close-on-exec, so the controller starts with only its input and output | `target/include/lab_fd.h` 57 | row I1 |
> | The kernel trace (`tracelogger`, `TraceEvent()`, the instrumented kernel `procnto-smp-instr`) | For chosen rows the lab records QNX's own kernel trace around the run; simd adds a marker at each control cycle and at each fault | `target/tests/lab_test.c` 587, 627, 712; `target/sim/simd.c` 108 | the runs' `ktrace/` folders; kernel name: that serial.log, lines 29-31 |
> | `traceprinter` | QNX's tool that turns a trace into text: on the target, and on the host with `make ktrace-decode` | `Makefile` 431-438, 751-754 | `docs/evidence/T-04d/` decodes |
> | QNX System Profiler (Momentics IDE 8.0.3) | The owner opened one committed trace in QNX's own viewer; it showed simd's markers beside the kernel's thread states | an owner step, no code | `docs/evidence/T-04d/system-profiler.md`, "Result" |
> | The image (`mkqnximage`, the policy compiled in with `--secpol=secure`) | The lab builds a bootable QNX 8.0 image with the SDP's `mkqnximage` and boots it in QEMU x86_64 with TCG (software emulation) | `Makefile` 120, 134-141, 156-157, 518; `locks/accel` | `uname -a` in every boot log (that serial.log, line 25) |

### 2.3 "Build and run" (replaces lines 54-81)

> ## Build and run
> Nothing in this repository installs anything. You need:
> - Linux on x86_64 (the lab is built on Ubuntu 24.04 under WSL2).
> - QNX SDP 8.0, installed and licensed (the lab's records say 8.0.5): `qcc`, its compiler, and `mkqnximage`, which
>   builds the image, need the licence. The build uses the SDP's own GNU make 4.4.1 or the system's 4.3.
> - QEMU, exactly the file pinned in `locks/host-tools.lock` (QEMU 8.2.2, Ubuntu's package `1:8.2.2+ds-0ubuntu1.18`).
>   The target is QEMU x86_64 with TCG, software emulation (`locks/accel`); no hardware acceleration is used.
> - git, exactly the file pinned there (`/usr/bin/git`, git 2.43.0). The build refuses any other git or QEMU, by its
>   SHA-256 (Q2).
> - python3 and gcc on the host; nodejs for `make hero-test`.
>
> Three rules:
> - Clone into a folder whose path has only letters, digits and `_ . / + -`; the build refuses any other.
> - Run the commands in a plain terminal, from the repository's top folder. A terminal that sets `GIT_*` variables (VS
>   Code's does) is refused.
> - Never run `make -p` here: make prints its whole database, your environment's values included, before the Makefile
>   stops it.
>
> The commands, in order:
>
> | # | Command | What it does | It ends with |
> |---|---|---|---|
> | 1 | `git clone <this repository> crashlab` then `cd crashlab` | A full clone, tags included (`verify.sh` needs them) | exit 0 |
> | 2 | `. <your SDP folder>/qnxsdp-env.sh` | Sets `QNX_HOST` and `QNX_TARGET` and puts the SDP's tools first on PATH | |
> | 3 | `make check-prereqs` | Prints where each tool is, its version, disk and memory. Changes nothing | exit 0 |
> | 4 | `make host-test` | The host tests (Python and C; no QNX needed); about 11 minutes here | `host-test exit` 0, last line `... PASS (7 tests, 0 skipped)` |
> | 5 | `make hero-test` | The demo page's script, under nodejs | `hero-test: PASS (... tests, 0 skipped)`, exit 0 |
> | 6 | `./verify.sh --evidence-only` | Checks the eight committed runs of `docs/verify-runs.txt` again, without QNX: their records, the checker's verdicts, the replays and the reports. Needs about 390 MB of temporary space | its summary, exit 0 |
> | 7 | `make lab` | Builds every lab program with `qcc`, builds the QNX image with the enforcing security policy, boots it in QEMU (no network, a throwaway copy of the disk, a 1200 s limit) and runs the 15 lab rows. The run's folder is `docs/evidence/<the card in locks/card>/runs/lab-<UTC time>/` | `qemu-run: COMPLETE (...)`, exit 0; the rows' results are the `TEST` lines in that folder's `serial.log`, ending with a `TESTS total=15 ...` line |
> | 8 | `make a6-check` | Checks the run just made: its records name each other (hashes, commands, versions) | its summary in `build/a6/a6.txt`, exit 0 (Q7) |
>
> A run that does not finish cleanly is INCONCLUSIVE, never PASS, and `make lab` exits 2. `make help` lists every other
> target. Each run records the SDP version, QEMU's and qcc's versions, the exact commands and the SHA-256 of every binary
> in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.

How each statement of 2.3 was checked:

| Statement | Checked against |
|---|---|
| Path rule `_ . / + -` | build_tools.py 576 `CURDIR_RE`; build-chain.md 66-67 |
| `GIT_*` refused; VS Code sets them | build-chain.md 15-16; CLAUDE.md lesson R43 (T-04d); freeze_check's own refusal (section 9) |
| `make -p` prints the environment | build-chain.md 81-82, 143; Makefile 31 (`CRASHLAB_MK_WHY_p`) |
| Pins of QEMU and git | locks/host-tools.lock 3, 10-11; qemu-run.sh 33; src_stamp.py (git pin) |
| TCG, no KVM | locks/accel (`tcg`); qemu-run.sh 15; T-04d commands.txt `-accel tcg` |
| SDP 8.0.5; make 4.4.1 or 4.3 | T-04d env.txt 13; F15; build_tools.py 17-18 |
| nodejs for hero-test | Makefile 813-817 |
| check-prereqs changes nothing, exit 0 | Makefile 247-258 (every line printing; `|| true` on the version probes); run in the sandbox (section 9) |
| host-test about 11 minutes, its last line | T-01f suite record (674.8 s for the main run) and this plan's own suite (`suite-plan-host.txt`) |
| verify.sh: eight runs, temporary space, tags | verify.sh 9-22, 37; docs/verify-runs.txt; F10 |
| make lab: qcc, policy, no network, snapshot, 1200 s, folder | Makefile 603-611, 134-141; qemu-run.sh 14 and 258 (`-nic none`), T-04d commands.txt (`snapshot=on`, `timeout ... 1200`); card-check 270-274 |
| exit 0 on COMPLETE, 2 otherwise; verdicts in serial.log | qemu-run.sh 61-64, 527 |
| a6-check | Makefile 828-833 |
| env.txt, commands.txt, deploy-manifest.txt | the T-04d run folder's listing |

Not checked by any run so far: steps 7 and 8 at HEAD (F13). A7 is their first run (Q9).

## 3. Files this card changes (after the OK)
README.md, docs/controller-guide.md, docs/trace-format.md, docs/device-contract.md, docs/isolation.md,
docs/build-chain.md, `locks/card` (`T-04f`, in the edits commit), and `docs/evidence/T-04f/` (this plan, its evidence,
`a7.sh` and its trial, the suite records, `verify-close.txt`, `report.md`). No test changes (1.5).

## 4. Sequencing (each commit after the full suite, read, then committed by explicit path in a separate step)
1. This plan: suite, commit, hand-off; wait for the OK.
2. The edits of section 1 and `locks/card`; A2's grep, A3's freeze check, the suite; commit.
3. `a7.sh` (section 5), tried once in the sandbox for steps 1, 3-6 on a scratch clone under `build/t04f/` (steps 2, 7, 8
   need the SDP and QEMU: they are the owner's); commit with the trial's output; a stop note with the owner's A7
   command; hand-off.
4. After the owner's A7: its output copied into `docs/evidence/T-04f/a7/` with the home folder as `~`; `verify.sh` again
   into `verify-close.txt`; `report.md` (A1-A7); suite; commit; hand-off.

## 5. A7: the owner's run of the README's commands on a fresh clone
In the Ubuntu terminal app (not VS Code's), at the commit of step 3, one command per line:
```
cd ~
git -C ~/dev/crashlab status --porcelain
bash ~/dev/crashlab/docs/evidence/T-04f/a7.sh ~/dev/crashlab ~/t04f-a7
```
`a7.sh` refuses unless `QNX_HOST` is unset at its start (the README's step 2 sources the SDP itself), no `GIT_*` name is
set (`compgen -e`), the source tree is clean and `~/t04f-a7` is absent. It then runs the README's steps 1-8 in order, each
with stdin `/dev/null`, step 2 as `. ~/qnx800/qnxsdp-env.sh`, writing each command, its output and `exit=<n>` into
`~/t04f-a7/a7-log/` (outside the clone's tracked files), and checks that every command it runs appears word for word in
the README's table at that commit (so it runs what the README says). It prints one `A7 <step> exit=<n> expected=<n>
PASS|FAIL` line per step and a last `A7 PASS|FAIL` line: PASS only when every step's exit equals the README's. It
changes nothing outside `~/t04f-a7`. QEMU is stopped by qemu-run.sh's own timeout; `make lab` needs the disk and memory
checks of CLAUDE.md first: `a7.sh` prints `df -h ~` and `free -g` before step 7 and refuses under 20 GB free.

## 6. Acceptance mapping
| Item | How |
|---|---|
| A1 | the report lists every row of section 1 with its file and line as committed |
| A2 | `grep -n -w -i -E 'ticks?\|independent checker' README.md docs/controller-guide.md` at the edits commit; each remaining hit listed and justified (expected: the record forms `FAULT <tick> ...` in the fault table and `--at-tick` in the runner command) |
| A3 | `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f` (the bare command refuses in a shell with `GIT_*` set) |
| A4 | `make host-test`, `make hero-test`, before each commit |
| A5 | `git show --name-only` of each builder commit |
| A6 | `report.md` per the template |
| A7 | section 5 |

## 7. Questions for the lead (each with my recommendation)
- **Q1 README structure.** "Where QNX is" replaces "What runs on QNX, and where the proof is"; "Build and run" replaces
  "Prerequisites" and "Commands"; the other targets are left to `make help`. *Recommend yes:* two tables that say the same
  thing would drift, and every row kept must be checked.
- **Q2 The pins.** QEMU and git are pinned by hash to this machine's files (F16), so on any other machine the build and the
  runs refuse until the lock is changed (which needs the lead's OK, host-tools.lock 4). *Recommend:* the README says so
  plainly, in the line drafted in 2.3, and how a judge's machine is handled is left to the V8 README / Gate B card.
- **Q3 "frozen before the fix".** CONTEXT §4 replaces "independent checker" with "separate checker, frozen before the
  fix", and R193 allows freeze wording only where the dates support it. I have not checked those dates. *Recommend:*
  "a separate checker ... frozen as the tag `checker-v7`" now; the freeze-before sentence at the claims review, with R193's
  dates.
- **Q4 SPAWN template.** The runner prints three more fields than the card names (`euid`, `euid_open_errno`,
  `euid_devctl_errno`). *Recommend:* the template shows the whole line as printed (F7), the table marks those three as a
  diagnostic, and one sentence names the 13 committed runs with the shorter form (F8).
- **Q5 Finding F1 (F17).** make-caller cannot name nine command-line names the Makefile assigns before it lists the
  caller's (Makefile 22-33). Their values are replaced before use, so I know of no effect, but build-chain.md 31-32 says
  every other command-line variable is refused. *Recommend:* B5 corrects the sentence now (item 8), and the lead decides
  whether a later build-chain card lists the names first (a code change, out of this card).
- **Q6 test_runner_source.py 12 and 87** carry trace-format 199's stale reason. *Recommend:* leave it (outside item 5), and
  name it in the report for a later card.
- **Q7 `make a6-check` as step 8.** *Recommend yes:* it is the evidence check of the run a reader has just made (Makefile
  828-833). If it refuses a fresh clone's run, that is a finding for the report, not a reason to drop the step.
- **Q8 README "Results words"** lists NOT AVAILABLE, T-01's word for a feature the image could not try, beside the three
  verdicts. *Recommend:* leave it (scope 1 does not name it); note it for the V8 README.
- **Q9 If A7 fails.** `make lab` has not run since T-01c-T-01f changed the Makefile (F13). *Recommend:* this card changes no
  code; the owner's output is recorded, A7 is FAIL with it, the README row is marked UNVERIFIED in the report, and the lead
  rules on the fix card.
- **Q10 device-contract's QNX docs list.** *Recommend:* add nothing; the card names no link, and the online page's address
  for `secpol_resmgr_attach()` is UNVERIFIED (no network here; I read the SDP's local copy).
- **Q11 controller-guide C7** corrects "judges only that motion" (K5 also reads the motor's grant and refusal records) and
  names the two isolation programs' reports. *Recommend yes:* it is where verdicts come from (scope 2).

## 8. UNVERIFIED (not run or not checked)
- `make lab` and `make a6-check` at HEAD (A7 is their first run).
- The README's claim that step 2 puts the SDP's make first on PATH (the owner's records show the SDP's make was used,
  F15; the order of PATH after `qnxsdp-env.sh` was not read here).
- The online URL of QNX's `secpol_resmgr_attach()` page.
- The three QNX version records in item 2.3 for any run but T-04d's lab run.

## 9. Commands behind section 0 (repository root, sandbox, QNX_HOST unset)
```
compgen -e | grep -c MODEL_API_KEY                                          -> 0
grep -n -E 'secpol_resmgr_attach|secpol_check_permission|resmgr_attach' target/sim/simd.c
grep -n 'mount_point.*sim' target/secpol/lab-policy.txt                     -> 482:# mount_point ... /dev/sim/motor;
grep -n -E '"(RUN|SPAWN|ARM|EXIT) ' target/runner/runner.c
grep -a -n 'TESTS total' docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log   -> 98:TESTS total=15 pass=15 fail=0 inconclusive=0
git diff --stat checker-v6 checker-v7 -- checker/; git diff --stat checker-v7 HEAD -- checker/   -> (nothing)
git diff --stat 644b86ea208e61731c9ec8b5762ec9d50da7f599 HEAD -- target/   -> (nothing)
git diff --stat 38e7424 HEAD -- target/ Makefile host/qemu-run.sh          -> Makefile 456 lines, qemu-run.sh 11
grep -rh -E '^make_(path|version)=' docs/evidence/T-01f/a5 docs/evidence/T-01e/a5 | sort | uniq -c
python3 -I -B host/freeze_check.py . T-04f        -> refuses: GIT_* variables are set (the sandbox's), exit 1
env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f   -> freeze-plan.txt
env -i HOME="$HOME" PATH=/usr/bin:/bin TMPDIR="$TMPDIR" LANG=C.UTF-8 ./verify.sh --evidence-only   -> verify-plan.txt
the spawn-forms listing (its command is its header line)                    -> spawn-forms.txt
the origin probe (its header and commands are in the file)                  -> origin-probe.txt
grep -n -E '"(controller-guide|trace-format|device-contract|isolation|build-chain)\.md"' tests/host/*.py host/*.py
```
`verify-plan.txt` is copied from `build/t04f/` with its first line, the commit, as written there.

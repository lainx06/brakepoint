# T-01 plan (builder, Opus 5.5 / high)

Status: plan approved by the lead 2026-11-09 with rulings R1-R22 (below). The R9 version disagreement (§0.2) is
settled by R17. Makefile and host/qemu-run.sh approved at 32d4c44 (R1); later changes are shown as a diff before the
next unsandboxed run. Current work: M0, then M1.

## Rulings received
Recorded verbatim as relayed by the owner. Contract rulings (R4, R5, R6, R10) also go into
`docs/device-contract.md` when it is written.

- **R1** Compile/image outside the sandbox: option (b). Limits: only the make targets named in the plan (target,
  image, deploy PROFILE=..., boot-test, features, target-test, trace, secpol, qemu). Before the first unsandboxed run,
  show me the full Makefile and host/qemu-run.sh. If either changes later, show the diff before the next unsandboxed
  run. No network commands in any recipe; QEMU always -nic none. Never read or print ~/.qnx contents. I approve each
  prompt.
- **R2 (owner, 2026-11-09): accelerator.** `/dev/kvm` exists on the host (root:kvm, mode 660); the owner's user is not
  yet in the `kvm` group. The owner adds it after this plan is committed, then restarts WSL. **Until the owner
  confirms, no timing runs.** If the owner confirms KVM works, all timing runs (expiry trials, 10 ms timer, priority
  inheritance) run outside the sandbox with KVM. Otherwise all runs use TCG. **Never mix the two.** The accelerator is
  recorded in `env.txt` for every run. The builder makes no sudo or group changes.
  - **R2 confirmation (owner, 2026-11-09):** "KVM confirmed: id -nG now includes kvm; /dev/kvm is root:kvm 660.
    Apply R2: all timing runs use KVM, outside the sandbox." Mechanical guard: `docs/evidence/T-01/accel` holds `kvm`;
    `host/qemu-run.sh` refuses any other accelerator and never falls back to TCG.
- **R3** dup/fork: document the limitation in the contract (command expiry still stops the motor). Build nothing for
  it in T-01.
- **R4** DCMD_SIM_MOTOR_EVENTS: approved, read-only, documented. If a test needs events that were overwritten, it is
  never PASS: report INCONCLUSIVE (events lost).
- **R5** IDLE state: approved. Start state IDLE (v = 0). New writer opens -> IDLE. IDLE -> OK on an accepted command.
- **R6** EXPIRED latches. While EXPIRED, every command on that connection is rejected with ETIMEDOUT (reason EXPIRED,
  rejected +1), v stays 0. Recovery only by close + reopen -> IDLE, with seq restarting. Add tests: after EXPIRED, a
  valid next-seq command -> ETIMEDOUT and v = 0; reopen -> IDLE -> accepted -> OK. SIGSTOP test: EXPIRED inside
  [100, 120] ms, then after SIGCONT the client's next command -> ETIMEDOUT and v = 0.
- **R7** 10 ms timer: PASS = FIFO/20 readback, all 500 pulses, median period 10 +/- 0.5 ms. Min/p99/max reported, not
  judged. Record ClockPeriod().
- **R8** Secpol mode only in the secpol profile image. Every result row records which image (profile + manifest hash)
  produced it.
- **R9** SDP version: 8.0.5, read by the owner from the installed SDP 8.0 entry in QNX Software Center. Record that
  source in env.txt. If you also find a version record in the SDP tree outside ~/.qnx, record it too; if the two
  disagree, stop and report.
- **R10** Expiry check period 5 ms: approved as a named constant, documented in the contract with the expected window
  [100, 105] ms plus clock granularity plus scheduling delay.
- **R11** LICENSE: MIT, "Copyright (c) 2026 [holder name, as written in LICENSE]". This is the only place a personal
  name appears. A5 bans local user names and absolute paths, not the license holder.
  (Builder's note: the holder's name is replaced by a bracketed reference here so that LICENSE stays the only
  committed file with a personal name, as R11 itself requires. Otherwise verbatim. Lead to confirm.)
- **R12** QNX docs: allowlist www.qnx.com only, read-only pages under /developers/docs/8.0/. No downloads, no other
  hosts. Every page you rely on becomes a doc link in features.md or the contract.
- **R13** Mutation run, after the step-4 tests pass: clean rebuild per mutant. m1 no expiry; m2 a rejected command
  renews the lease; m3 seq check off; m4 second writer allowed; m5 no latch after EXPIRED. Each must make at least one
  step-4 test FAIL; any mutant that survives gets a new test or a one-line justification. Mutants live as patch files
  under docs/evidence/T-01/mutants/, never in target/. Results table in the report.
- **R14** Notes outside the repo: ~/crashlab-resume.md and your memory note are convenience copies only. Rulings and
  state live in committed files; if they differ, the repo wins. Never edit the repo's .claude/ or CLAUDE.md.
- **R15** Expired writer keeps the slot: accepted. While its connection is EXPIRED, other writers get EBUSY until it
  closes; v stays 0. The T-02 runner handles frozen controllers.
- **R16** Mutants (clarifies R13): patch files committed under docs/evidence/T-01/mutants/; each mutant built from a
  clean tree into build/mutants/<id>/ (gitignored); never applied to target/ in a commit.

Lead review of 32d4c44: Makefile and host/qemu-run.sh approved for unsandboxed runs (R1).

- **R17** SDP version: 8.0.5, from two sources: (1) the owner's reading of the installed entry in QNX Software Center;
  (2) ~/qnx800/.packages/metadata/com.qnx.qnx800.host.linux.x86_64.gcc/*/ResourceDescriptor.afd contains
  "buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)". QNX's release notes say 8.0.5 installs only as a
  new baseline, so the tree record "8.0.0.00141T202311271501L" is the base package's own version. Record all three in
  env.txt (add sdp_version_packages, path written with ~) plus target uname -a at first boot. Public text may say
  "QNX SDP 8.0 (8.0.5)".
  - Builder check (2026-11-09): `grep -o 'buildversion: [^"]*'` on that file (package folder
    `12.2.0.00500T202604231841L`) → `buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)`. Matches. The
    release-notes statement was not checked by the builder (UNVERIFIED).
- **R18** MUTANT= on target-test: approved under R1.
- **R19** Convert the fake-QEMU check into committed tests under tests/host/, including regression tests for both bugs
  it found. From M0 on, make host-test must pass before every commit, and an empty test set must fail.
- **R20** Mutant labelling: make target writes a stamp (mutant id or none, git commit, dirty count) next to the
  binaries; make image copies it into the manifest instead of reading $(MUTANT). qemu-run.sh refuses suite target-test
  if the manifest's mutant != none, and target-test-mN unless it is mN. Tests for both refusals. Due before M4.
- **R21** a6-check fails any run cited as acceptance evidence whose manifest has git_modified_tracked_files > 0.
- **R22** Committed serial.log: replace each od dump section with one line "dump <file>: <bytes> B, sha256 <hash>,
  matches manifest: yes|no" and record the SHA-256 of the raw log; the raw log stays in build/. Due before the first
  evidence commit.

Lead review of 32d4c44..ff6036e: approved; run make boot-test. A1 is judged on the log, not on COMPLETE: it needs
"hello from crashlab: QNX ..." and "=== CRASHLAB END hello rc=0" in the condensed serial.log, plus status=COMPLETE
and dump check OK.

- **R23** During M1 bring-up only, you may change MKQNXIMAGE_ARGS, the data_files/post_start snippet formats, and
  autorun.sh without a lead review, provided each change is committed with host-test passing and listed in the
  report. Any other change to Makefile recipe logic or to host/qemu-run.sh still needs the lead's review before the
  next unsandboxed run. If the same error happens twice, stop and report (escalate per the card).

KVM check by the owner (Windows 11 build 26200, Ryzen 7 7800X3D, after nestedVirtualization=true and wsl --shutdown):
grep -cw svm /proc/cpuinfo -> 0; no kvm entry in /proc/misc; no kvm module loaded. Consistent with QEMU issue 3177
(AMD Zen 4 on Windows 11 25H2: SVM not exposed to WSL2). KVM is not available on this machine.

- **R24** accelerator: switch the whole card to TCG. Set docs/evidence/T-01/accel to tcg and the Makefile to override
  ACCEL := tcg. README: "QEMU x86_64 (TCG emulation)". No KVM run exists, so nothing is mixed. You may raise suite
  timeouts up to 2x for TCG; show the values in the diff. Every timing result lists TCG among its assumptions. If any
  timing acceptance fails under TCG, report it as FAIL; thresholds don't change.
  - Builder note: R24 replaces R2's choice of KVM. Where sections below say KVM (§3, §4, §6, §6.1, §10, §11), read
    TCG. Timeouts set: boot-test 300 → 600 s; features, target-test, trace, secpol 600 → 1200 s; `make qemu` stays
    3600 s (the script's maximum).
- **Fixes accepted by the lead**, each with a test, inside the sandbox:
  - **a.** The manifest and qemu-run.sh's image check cover both the .vmdk descriptor and the disk data file it
    points to (parse the descriptor; refuse if a referenced file is missing or its hash differs).
  - **b.** Refuse (exit 1) before boot if accel is kvm and either /proc/misc has no kvm entry or /proc/cpuinfo has no
    svm/vmx flag. Keep this even though we use TCG now.
  - **c.** dump_check_rc=skipped when there is no serial log.
  - Builder implementation: `host/vmdk_extents.py` parses the descriptor (FLAT extents only, plain file names in the
    same folder, file at least (offset + sectors) × 512 bytes); the Makefile hashes each extent into the manifest;
    `qemu-run.sh` requires exactly one manifest line per image file (ifs.bin, descriptor, each extent) and checks
    them all. Fix b reads `misc` and `cpuinfo` from `CRASHLAB_PROC_DIR` (default `/proc`) so tests can drive both
    branches. Red/green: `docs/evidence/T-01/fixes-abc-red-green.md`.

Lead review of 9b548e3: A1 PASS accepted (scope: one boot, TCG). The owner re-runs all acceptance commands at card
close.

- **R25** sshd crashes at boot and networking fails (no NIC). In M2, check mkqnximage --help for options that leave
  sshd and networking out of the image. If they exist, use them (MKQNXIMAGE_ARGS change allowed under R23-style
  latitude, listed in the report). If not, record both as known image noise. Add "TCG CPU model lacks PCID (kernel
  warning at boot)" to the assumption list for every timing result.
  - Builder check (2026-11-10): no such options. `mkqnximage --help` lists none for sshd or networking, and the
    image's `inputs/startup.sh` starts `io-sock` + `start_net.sh` and `ssh-keygen` + `sshd` with no `#if` around
    them (lines 103-125). `--sshd-pregen=yes` only moves host-key generation to build time and stores private keys
    in the image; not used ("never put keys anywhere"). Both are recorded as **known image noise**: the
    `Memory fault (core dumped)` after `---> Starting sshd` (cause unknown; ssh-keygen or sshd) and the
    `ifconfig: interface vtnet0 does not exist` networking failure.
- Lead's M2 instructions: the seven cheap feature checks (§6) in a features profile; timing rows under TCG (R24);
  R23 latitude continues for MKQNXIMAGE_ARGS, snippet formats and autorun.sh; other Makefile recipe or
  qemu-run.sh changes need the lead's review first; doc links www.qnx.com only (R12).

Lead review of 8dd855d: M3, M4 and the mutation run accepted; A3, A4, A6 PASS confirmed from the committed evidence;
the FAIL-vs-INCONCLUSIVE rule and the EXPIRED-first validation order accepted. Lead notes for T-02 (nothing done
about them in T-01): L1 the motor channel uses default priority inheritance, so it can run at a low-priority
client's priority while handling its write (T-02: _NTO_CHF_FIXED_PRIORITY plus a busy-loop test); L2 build path
changes binaries (T-02: -ffile-prefix-map); L3 IDLE status keeps the previous writer's last_accept_ns.

- **R26** host/serial_dump.py, host/vmdk_extents.py, host/a6_check.py and host/features_table.py are part of the
  evidence chain. Like the Makefile and qemu-run.sh, any change to them needs the lead's review before the next
  unsandboxed run.
  - Builder plan for M5/M6: every M5 unsandboxed run happens before any change to these files; a change to
    `features_table.py` for the step-5 rows comes in M6, after the last run, and is listed for review.
- Lead's M5 notes: keep the trace small (short duration or filters); a decode by the target's traceprinter, printed
  to serial, is enough for PASS; trace data must not use the DUMP markers; a box that runs out is NOT AVAILABLE with
  exactly what's missing and what was tried.

Lead review of b7b97ad: M5 and M6 accepted except the two items below. Secpol PASS accepted (final run: types read
back, allowed permitted, rogue EPERM, policy enforced); the run-2 PASS is correctly recorded as invalid. policy.txt
accepted as tool-generated output. "secure" is accepted only as QNX's literal option value; never in user-facing
text. features_table.py (R26) accepted. A5 will be run by the owner outside the sandbox.

- **R27** trace decode: pre-approved, narrow Makefile change. For PROFILE=trace only, the image recipe stages
  traceprinter from the SDP target tree (and any shared library it needs, e.g. libtraceparser) into stage/bin (or a
  stage/lib with the matching data_files line and LD_LIBRARY_PATH in autorun.sh), so it is hashed in the manifest and
  dump-checked like our binaries. fc_trace also searches /data/crashlab/bin. No other recipe change; show the exact
  diff in the report. PASS needs the target decode to contain the check's MsgSend/MsgReceive events. This is within
  the remaining tracing time box. If it still can't decode, NOT AVAILABLE stands with exactly what's missing, and the
  card closes anyway.
  - Builder check: `ntox86_64-readelf -d` on the SDP's `x86_64/usr/bin/traceprinter` (177832 bytes) lists only
    `libc.so.6` and `libgcc_s.so.1` as NEEDED, the same two our own programs need and already load on the target,
    so only `traceprinter` is staged (into `stage/bin`); no library and no LD_LIBRARY_PATH are needed.
- Lead's README ruling: replace "If the controller freezes or crashes, the motor stops." with "In the tests, when the
  controller was frozen (SIGSTOP) or killed (SIGKILL), the motor stopped."; recheck for other sentences that state a
  general fact from one run's evidence.

### Timing assumption list (every timing result, R24/R25)
In emulation, under these assumptions: QEMU 8.2.2, TCG (`-accel tcg -cpu max`), TCG CPU model lacks PCID (kernel
warning at boot), 2 vCPUs, 1 GiB, WSL2 host (Windows 11 build 26200, Ryzen 7 7800X3D), one run unless stated,
`ClockPeriod()` as recorded by the run.

### How R17-R22 are implemented (builder)
- R17: `env.txt` gets `sdp_version_owner`, `sdp_version_packages` (the gcc package's `buildversion`, path with `~`)
  and `sdp_version_tree` (base package). `autorun.sh` prints `uname -a` in every boot's `env` section.
- R20: done in M0 together with R17 and R22, so the R1 diff is shown once. Stamp: `build/target/build-stamp.txt`
  (beside `build/target/x86_64/`, so it is not deployed as a binary). `make image` refuses if the stamp's commit is
  not `HEAD`. `qemu-run.sh` also refuses non-target-test suites on a mutant image (stricter, tested).
- R22: `host/serial_dump.py` condenses the log; a dump that is missing, truncated, or does not match the manifest
  makes the run INCONCLUSIVE. The raw log's SHA-256 is in `serial-raw.sha256`.
- R19 test-speed hooks in `qemu-run.sh`: `--timeout` minimum lowered from 30 s to 10 s, and the post-marker wait
  can be shortened (never lengthened) with `CRASHLAB_POST_MARKER_WAIT_S` (1-30, default 30). Both only make a run
  give up sooner, which can only produce more INCONCLUSIVE results.
- R21: in `host/a6_check.py` when it is written (M4/M6).

### M1 detail (from reading the image tool, 2026-11-09)
- The image's `post_startup.sh` runs as root at the end of boot and pulls in `local/snippets/post_start.custom`
  through a C-preprocessor `#include`, so the snippet holds one command and no `#` lines.
- Tools `autorun.sh` uses are in the image (mkqnximage `inputs/ifs.build`, `inputs/system.build`): `ksh` as `sh`,
  `pidin`, `cat`, `ls`, `grep` (IFS); `od`, `wc`, `uname`, `sed`, `sleep` (toybox), `shutdown` (system).
- `shutdown` with no options reboots ("The default is reboot",
  https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/s/shutdown.html); with QEMU's
  `-no-reboot`, that reboot makes QEMU exit.

## 0. Prerequisite checks (print only, inside the sandbox, 2026-11-09)
| Check | Result |
|---|---|
| `which qemu-system-x86_64` | found; `qemu-system-x86_64 --version` → `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` |
| `qcc -V` | inside the sandbox: `license check failed` (`~/.qnx` is read-denied there). Outside: recorded in `env.txt` at the first run |
| Image tool | `mkqnximage` at `$QNX_HOST/../../common/bin/mkqnximage`; `mkifs`, `ntox86_64-gcc`, host `secpolcompile` and `traceprinter` present |
| Target tools in the SDP | `tracelogger`, `traceprinter`, `on`, `od`, `pidin`, `/sbin/shutdown` present; no `base64`, `sha256sum` or `cksum` |
| `ls -l /dev/kvm` | not visible inside the sandbox; outside: root:kvm 660, owner in `kvm` (R2 confirmation) |
| Host | gcc 13.3, python3 3.12.3, make 4.4.1; disk and memory well under the 20 GB caps |
| Network in the image tool | `grep` of `mkqnximage` and its scripts for curl/wget/ssh/scp/rsync/git fetch/apt/pip: no host-side network command. One hit, `bin/curl=usr/bin/curl` in `inputs/system.build`, is a file the tool puts into the guest image; the guest has no NIC (`-nic none`) |

### 0.1 Default kernel (asked by the lead)
`mkqnximage --help=proc`, verbatim:
```
--proc=no|<procnto>
 Set the name of the procnto executable to use. If not set then the name
 is either procnto-smp-instr for the standard build or
 procnto-smp-instr-safety for the safety build.
```
`ls "$QNX_TARGET/x86_64/boot/sys/" | grep -i procnto` → `procnto-smp-instr` (the only procnto in the SDP for x86_64).
So, per the tool's help, the instrumented kernel is the default for the standard build. The Makefile does not pass
`--proc`. The running guest's kernel is recorded at M1 (target `ls /proc/boot` and `pidin info` in the boot log);
until then it is UNVERIFIED that the built image actually boots `procnto-smp-instr`.

### 0.2 SDP version (R9): the two sources disagreed; settled by R17 (8.0.5, three records in env.txt)
- Owner source (R9): 8.0.5, from the installed SDP 8.0 entry in QNX Software Center.
- SDP tree source (outside `~/.qnx`): `.packages/metadata/com.qnx.qnx800/8.0.0.00141T202311271501L/ResourceDescriptor.afd`
  under the SDP install folder says `"name": "QNX Software Development Platform 8.0"`,
  `"version": "8.0.0.00141T202311271501L"`, `"com.qnx.marketingVersion": "8.0 Build 141 - November 27, 2023"`.
  No `8.0.5` string appears in that package's metadata. Other installed packages carry 2026 build stamps (e.g.
  `com.qnx.qnx800.target/0.1.1.00132T202605281115L`), so "8.0.5" may be the Software Center's update level on top of
  base package 8.0.0 build 141. That reading is UNVERIFIED.
- Per R9, this disagreement is reported and the version is not settled by the builder. Every `env.txt` records both
  sources as they are. No result states an SDP version beyond those two records until the lead rules.

Consequences:
1. `qcc` can't build inside the sandbox; every compile, image and QEMU step runs outside it under R1 (§4).
2. All timing runs use KVM, outside the sandbox (R2). No run uses TCG in T-01.
3. `git status` inside the sandbox shows placeholder character devices (`.bashrc`, `.gitconfig`, ...) mounted by the
   sandbox. Files are staged by explicit path, never `git add -A`; A5 (clean status) is checked outside the sandbox.

## 1. Repo layout and build
```
target/include/      contract header (shared by motor and tests)
target/hello/        hello program (M1)
target/features/     one program per feature check (M2, M5)
target/motor/        /dev/sim/motor resource manager (M3)
target/tests/        motor_test (step-4 suite) + motor_client helper (child writer process) (M4)
target/image/        our own image snippet template (post_start.custom) + autorun.sh (target side)
target/secpol/       our own policy text for the secpol profile (M5)
host/                qemu-run.sh, serial-log parser, od-dump decoder, a5/a6 check scripts
tests/host/          host-only tests (parser, decoder, contract layout via gcc static asserts)
docs/device-contract.md, docs/evidence/T-01/, README.md, LICENSE (MIT, R11), Makefile
build/               gitignored: target binaries, image work dir, mutants, run dirs
```
- `make target`: clean build every time (removes `build/target/` first). Every `target/<group>/<prog>.c` is compiled
  with `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -Itarget/include` into
  `build/target/x86_64/<prog>`.
- `make image PROFILE=...`: removes `build/image/` and rebuilds it from scratch, then runs
  `mkqnximage --noprompt --force --type=qemu --arch=x86_64 --ssh-ident=none --graphics=no --cpu=2 --ram=1G`
  plus `--secpol=no --policy=none` (every profile except `secpol`, R8) inside `build/image/`. Output:
  `build/image/output/ifs.bin`, `build/image/output/disk-qemu.vmdk`. Nothing from the SDP or the image is committed.
- Our files enter the image through `build/image/local/snippets/`: `post_start.custom` (copied from
  `target/image/`) and `data_files.custom` (generated by the Makefile; host paths are relative to `build/image/`, so
  no absolute path appears anywhere). Written by us; the tool's help and its stub snippets were read, no samples
  copied.

## 2. `make deploy`: image rebuild, no network, no shared folder
`make deploy PROFILE=<none|hello|features|tests|trace|secpol> [MUTANT=m1..m5]` = `make target` then `make image`:
1. Clean build (for a mutant: from a clean tree, R16; §8).
2. Stage the binaries, `autorun.sh` and a `profile` file under `/data/crashlab/` in the data partition (not the IFS,
   which `mkifs` may strip).
3. Rebuild the image from an empty `build/image/`.
4. Write `build/deploy-manifest.txt`: profile, mutant, git commit, count of modified tracked files, qcc flags, the
   mkqnximage command line, and the SHA-256 of each staged file, each snippet, `ifs.bin` and the disk image.

At boot, `post_start.custom` runs `/data/crashlab/autorun.sh`. It runs the profile's programs, prints results between
`=== CRASHLAB BEGIN <suite>` / `=== CRASHLAB END <suite> rc=N`, then prints `=== CRASHLAB DONE rc=N` and calls
`shutdown`. `PROFILE=none` runs nothing (for interactive `make qemu`).

Byte-for-byte check: the image may not be a byte-for-byte copy of the staged binaries (UNVERIFIED). Autorun prints
`od -An -tx1 -v` of each deployed binary between markers; the host decoder reassembles them and compares SHA-256 with
the manifest. A mismatch, or a missing or empty dump, makes that run's evidence INCONCLUSIVE.

## 3. `make qemu` and headless runs (`host/qemu-run.sh`)
- QEMU: `qemu-system-x86_64 -smp 2 -m 1G -enable-kvm -cpu host -drive file=build/image/output/disk-qemu.vmdk,
  format=vmdk,if=ide,id=drv0,snapshot=on -kernel build/image/output/ifs.bin -nic none -no-reboot -pidfile ...` plus a
  virtio RNG. `snapshot=on` means a run never modifies the disk image, so its manifest hash stays valid and every run
  starts from the same image.
- Accelerator: KVM only (R2). The script refuses any accelerator other than the one in `docs/evidence/T-01/accel`, and
  refuses to start if `/dev/kvm` isn't readable and writable. It never falls back to TCG.
- Preconditions: image files and manifest exist and are non-empty; the manifest's hashes of `ifs.bin` and the disk
  image match the files now (both lines present); no other run of this script is active; at least 2 GiB of memory and
  2 GiB of disk free.
- `make qemu`: interactive, console on stdio with a log file, `timeout 3600`. The owner runs this one in their own
  terminal; the builder never runs it (no terminal to type into).
- `make boot-test | features | target-test | trace | secpol`: each does `make deploy` with its own profile, then a
  headless boot with serial to a file and the QEMU monitor on a unix socket in the run dir.
- Shutdown, in order: autorun's `shutdown` with `-no-reboot` makes QEMU exit (status COMPLETE); else `quit` on the
  monitor socket; else `kill <pid>` from QEMU's pidfile (never `pkill -f`); `timeout` is the last resort. Anything
  but the first is INCONCLUSIVE.
- Evidence per run in `docs/evidence/T-01/runs/<suite>-<UTC timestamp>/`: `serial.log`, `env.txt`, `commands.txt`,
  `result.txt`, a copy of `deploy-manifest.txt` and its SHA-256. `$HOME` is replaced by `~` in recorded text.
  `env.txt` holds: UTC date, host OS and kernel, QEMU version, `qcc -V`, both SDP version sources (R9), accelerator
  and `ls -l /dev/kvm`, SHA-256 of `qcc`, `ntox86_64-gcc`, `mkqnximage`, `mkifs` and `qemu-system-x86_64`.

## 4. Handoffs and permissions (R1)
1. Unsandboxed runs: only the make targets `target`, `image`, `deploy PROFILE=...`, `boot-test`, `features`,
   `target-test`, `trace`, `secpol`, `qemu`. Each run is a separate permission prompt that the owner approves.
   Before the first one, the lead reviews the committed `Makefile` and `host/qemu-run.sh`; any later change to
   either is shown as a diff before the next unsandboxed run.
2. Mutation runs (R13, R16) use `make target-test MUTANT=mN`, the named target with one variable, like
   `deploy PROFILE=...`. The lead confirms at review that this is within R1.
3. In the sandbox: `make check-prereqs`, `make host-test`, `make a5-check` (except its `git status` line, which needs
   outside), `make a6-check`, `make clean`, `make help`.
4. No recipe runs a network command; QEMU always `-nic none`. `~/.qnx` is never read or printed (qcc reads its own
   license; recipes never touch the folder).
5. Card stop points: a missing prerequisite; an expensive check reaching 3 hours (record NOT AVAILABLE, report); a
   step failing twice (escalate to Opus xhigh in the same terminal, noted in the report); R9's version disagreement
   (open, §0.2).

## 5. `/dev/sim/motor` design (contract rulings R3-R6, R10, R15 go into `docs/device-contract.md`)
- One thread, no locks: every handler and the expiry pulse go through one `dispatch` loop; handlers never block. The
  motor runs `SCHED_FIFO` priority 40; the expiry pulse has priority 40. `_NTO_CHF_FIXED_PRIORITY` is a T-02 decision.
- Command: `struct sim_motor_cmd {uint16_t magic; uint16_t version; uint32_t seq; int32_t velocity_mm_s;}`, 12 bytes,
  no padding; `_Static_assert` on size, each `offsetof`, and little-endian byte order. Magic `0x4D53`, version 1.
  Sent with `write()`.
- Validation order and error codes: size != 12 → `EMSGSIZE`; bad magic or version → `EPROTO`; |v| > 2000 →
  `EINVAL` (reason VELOCITY); `seq` <= last accepted on this connection → `EINVAL` (reason SEQ); connection EXPIRED →
  `ETIMEDOUT` (reason EXPIRED, R6). A rejected command: rejected +1, reason recorded; lease, `seq` and velocity
  untouched. First valid `seq` on a connection is >= 1; no wrap.
- States (R5): IDLE (start, v = 0) → OK on an accepted command; OK → EXPIRED when no accepted command for 100 ms;
  any state → DISCONNECTED when the writer closes or dies; a new writer's open → IDLE.
- Lease: only an accepted command sets `last_accept_ns` (`CLOCK_MONOTONIC`).
- Expiry (R10): periodic `SIGEV_PULSE` timer every `SIM_MOTOR_EXPIRY_CHECK_NS` = 5 ms on the motor's own channel. If
  state == OK and `now - last_accept_ns >= 100 ms` → v = 0, state EXPIRED, expired +1, event recorded. Expected
  window [100, 105] ms plus clock granularity plus scheduling delay; `ClockPeriod()` recorded.
- Latch (R6, R15): EXPIRED stays until the writer closes. Commands on that connection → `ETIMEDOUT`. The expired
  writer keeps the slot; other writers get `EBUSY` until it closes. Close + reopen → IDLE with `seq` restarting.
- Single writer: `io_open` returns `EBUSY` for any open with write access while a writer OCB exists; read-only opens
  are allowed.
- Disconnect: the writer OCB's `io_close_ocb` (close or process death) → v = 0, DISCONNECTED, disconnected +1, event
  recorded, slot freed.
- dup/fork (R3): documented limitation only; command expiry still stops the motor. Nothing built for it.
- `DCMD_SIM_MOTOR_STATUS` (read-only, any fd): `{struct_version, commanded_velocity_mm_s, last_accepted_seq, state,
  writer_connected, last_reject_reason, accepted, rejected, expired, disconnected, last_accept_ns,
  last_state_change_ns}`.
- `DCMD_SIM_MOTOR_EVENTS` (R4, read-only, any fd): the 64-entry event ring `{t_ns, type, seq, velocity, reason}` plus
  the total event count, so a reader can tell when entries were overwritten. A test that needs overwritten events is
  INCONCLUSIVE (events lost), never PASS.
- `read()` is not part of the contract and returns `ENOSYS`.

## 6. How each check measures its result
Each feature check prints `FEATURE <id> PASS|FAIL|NOT_AVAILABLE reason=... <numbers>`. Every row in `features.md`
records the image that produced it (profile + manifest SHA-256, R8), its evidence run dir and a doc link (R12).

| Check | Measurement | PASS when |
|---|---|---|
| Resource manager | Attach `/dev/fc/rm` with `iofunc` defaults and a custom read handler; a child opens, reads, `stat`s | Bytes and `stat` type match |
| Messages and pulses | Child `MsgSend`s a payload; server `MsgReceive` → `MsgReply` with a transformed payload; then `MsgSendPulse` | Reply matches; pulse arrives with `rcvid == 0` and the same code and value |
| Priority inheritance (KVM) | Server thread priority 10 (FIFO), client thread 30 sends; server reads its own current priority while handling; default channel and `_NTO_CHF_FIXED_PRIORITY` | Two numbers printed: 30 and 10 |
| Disconnect on SIGKILL | Raw channel with `_NTO_CHF_DISCONNECT`; child connects, gets `SIGKILL`; server waits 1 s for `_PULSE_CODE_DISCONNECT`; resource-manager variant via `io_close_ocb` | Both seen within 1 s; kill-to-notification time recorded |
| `procmgr_event_notify` | Register `PROCMGR_EVENT_PROCESS_DEATH` with a pulse (`MsgRegisterEvent` first if QNX 8 requires it: to be checked in the docs, R12), spawn a child, kill it | Pulse within 1 s; what it carries recorded |
| SIGSTOP / SIGCONT | Child increments a shared-memory counter; parent samples every 50 ms | Rises; flat for 200 ms after SIGSTOP (`pidin` shows STOPPED); rises after SIGCONT |
| SCHED_FIFO + 10 ms pulse (KVM, R7) | FIFO priority 20 set and read back; periodic 10 ms timer pulse; 500 pulses timed with `clock_gettime` | FIFO/20 readback, all 500 pulses, median period 10 ± 0.5 ms; min/p99/max reported, not judged; `ClockPeriod()` recorded |
| Security policy (≤ 3 h, secpol profile only, R8) | Our own policy text with a restricted `rogue_t` type, built in via `--policy` and `--secpol`; launch with `on -T`; read the type back; attempt a disallowed action; also try a resource-manager-side permission check | Denial observed and mode recorded; else NOT AVAILABLE with what's missing |
| `tracelogger` (≤ 3 h) | `tracelogger` for about 1 s during the message-passing check; decode with target `traceprinter`; also send the `.kev` out over serial and decode with host `traceprinter` | Both decode and contain the check's MsgSend/MsgReceive events |

### 6.1 Step-4 tests, full list (target only, `PROFILE=tests`, KVM)
`motor_test` runs against a freshly started motor. It reads state only through `DCMD_SIM_MOTOR_STATUS` (and
`DCMD_SIM_MOTOR_EVENTS` for timestamps), compares counter deltas, and prints `TEST <id> PASS|FAIL|INCONCLUSIVE ...`.
INCONCLUSIVE covers missing evidence: a failed `devctl`, events lost (R4), a poll that timed out in the harness
rather than in the motor. A3 needs every test PASS. "Timing" = the result depends on a time measurement.

| ID | Test | PASS when |
|---|---|---|
| T00 | Start state | State IDLE, v = 0, all counters 0, no writer |
| T01 | Valid command | Fresh writer → IDLE; `seq` 1, v = 500 → accepted; state OK, v = 500, accepted +1, last seq 1 |
| T02 | Velocity limit | 3000 and -3000 → `EINVAL` (reason VELOCITY), rejected +1 each, v unchanged; 2000 and -2000 accepted (boundary) |
| T03 | Malformed | 11 and 13 bytes → `EMSGSIZE`; bad magic → `EPROTO`; bad version → `EPROTO`; rejected +1 each, v unchanged |
| T04 | Stale `seq` | Repeated `seq` and older `seq` → `EINVAL` (reason SEQ), rejected +1, v unchanged |
| T05 | No renewal by rejected commands (timing) | One accepted command, then a repeated-`seq` command every 20 ms: EXPIRED arrives with `last_state_change_ns - last_accept_ns` in [100, 120] ms, v = 0 |
| T06 | Single writer | Second writer `O_WRONLY` and `O_RDWR` from the same process and from a child → `EBUSY`; read-only open succeeds and its status `devctl` works |
| T07 | Expiry, 20 trials (timing, A3) | Each trial: fresh writer, one command at v = 500, stop; poll status every 1 ms (500 ms harness limit). Trial value = `last_state_change_ns - last_accept_ns` (motor clock). Every trial in [100, 120] ms, v = 0, expired +1. Min / median / max printed; client-observed delay printed, not judged |
| T08 | Latch after EXPIRED (R6) | After EXPIRED: a valid next-`seq` command → `ETIMEDOUT` (reason EXPIRED), rejected +1, v = 0, state stays EXPIRED |
| T09 | Expired writer keeps the slot (R15) | While the first connection is EXPIRED and still open, a second writer's open → `EBUSY`; v = 0 |
| T10 | Recovery by reopen (R6) | Close → DISCONNECTED; reopen → IDLE; `seq` 1 accepted (seq restarted) → OK, v = command |
| T11 | Writer close | Writer sending normally closes → DISCONNECTED, v = 0, disconnected +1, slot freed |
| T12 | `SIGKILL` the client | `motor_client` child streaming every 20 ms gets `SIGKILL` → DISCONNECTED, v = 0, disconnected +1, `writer_connected` 0; a new writer can open → IDLE. Kill-to-DISCONNECTED time printed, not judged |
| T13 | `SIGSTOP` the client (timing, R6) | Child streaming every 20 ms gets `SIGSTOP` → EXPIRED with `last_state_change_ns - last_accept_ns` in [100, 120] ms, v = 0. Then `SIGCONT`: the child's next command → `ETIMEDOUT` (the child reports its errno over a pipe), v = 0. Child then killed |
| T14 | Event log (R4) | `DCMD_SIM_MOTOR_EVENTS` returns events in time order with `CLOCK_MONOTONIC` stamps for the transitions above; if the total count shows needed entries were overwritten → INCONCLUSIVE |

Mutation run (R13, R16), after T00-T14 all PASS: each mutant must make at least one test FAIL. Expected catchers:
m1 no expiry → T05, T07, T13; m2 a rejected command renews the lease → T05; m3 `seq` check off → T04; m4 second
writer allowed → T06, T09; m5 no latch after EXPIRED → T08, T13. A survivor gets a new test or a one-line
justification. Results table in the report.

Host suite (`make host-test`, in the sandbox): serial-log parser, od-dump decoder, contract layout via gcc static
asserts. The host never runs the step-4 tests.

## 7. Behaviour after EXPIRED
Ruled: R6 (latch, `ETIMEDOUT`, recovery only by close + reopen → IDLE, `seq` restarting) and R15 (the expired writer
keeps the slot). Tested by T08, T09, T10, T13.

## 8. Mutants (R13, R16)
- Patch files `docs/evidence/T-01/mutants/m1.patch` ... `m5.patch`, committed; never applied to `target/` in a
  commit.
- `make target-test MUTANT=mN`: refuses unless `target/` has no uncommitted changes and no untracked files (clean
  tree) and the patch exists and is non-empty. It copies `target/` to `build/mutants/mN/target`, applies the patch
  there, does a clean build from that copy, deploys `PROFILE=tests` and runs. The manifest records the mutant id; the
  run dir is `target-test-mN-<timestamp>`.

## 9. README (stub at M0, filled at M6)
1. What the repo is: a crash-test lab for robot motion controllers on QNX 8.0; T-01 contains the QNX feature
   checks and the first simulated motor device; software-in-the-loop simulation.
2. Versions: QNX SDP as recorded in `env.txt` (R9 open: both sources quoted until the lead rules), target QEMU
   x86_64 with KVM, toolchain `qcc` (`-Vgcc_ntox86_64`), QEMU version, host OS (WSL2).
3. Prerequisites: SDP installed and `qnxsdp-env.sh` sourced, QEMU, user in the `kvm` group (printed steps, nothing
   installed by the repo).
4. Commands: `make check-prereqs`, `make deploy PROFILE=...`, `make qemu`, `make boot-test`, `make features`,
   `make target-test`, `make trace`, `make secpol`, `make host-test`; what each prints and where its evidence goes.
5. Where the QNX use is: files and APIs (resource manager, message passing, pulses, timers, `procmgr_event_notify`,
   security policy, `tracelogger`) and the evidence files that show them running.
6. Timing statement: "in emulation, under these assumptions", with the assumption list.
7. License: MIT (R11).

## 10. Milestones and commit points (full suite before every commit; never push)
Full suite = `make host-test` (sandbox) + every target suite that exists so far (`make features`,
`make target-test`), run from clean builds. Before a target suite exists, the full suite is what exists, and the
commit message says so.

| Milestone | Delivers | Suite before the commit | Commit (local) |
|---|---|---|---|
| M0 | `.gitignore` (`build/`), LICENSE (R11), README stub, host-test scaffold | `make host-test` | "T-01 M0: skeleton" |
| M1 | hello, `target/image/` snippet + autorun, first unsandboxed `make boot-test` (A1); kernel and boot log in evidence | host-test + boot-test | "T-01 M1: QNX 8.0 boots in QEMU (KVM), hello on target" |
| M2 | seven cheap feature checks (KVM) | host-test + features | "T-01 M2: feature checks" |
| M3 | motor and `docs/device-contract.md` (A4) | host-test + features + motor smoke run | "T-01 M3: /dev/sim/motor and contract" |
| M4 | step-4 tests T00-T14, 20 trials, A6 check | host-test + features + target-test | "T-01 M4: step-4 tests" |
| M4b | mutants m1-m5 and results table (R13, R16) | as M4 + five mutant runs | "T-01 M4b: mutation run" |
| M5 | security policy and tracing (each ≤ 3 h) | as M4 + secpol + trace | "T-01 M5: secpol and trace" |
| M6 | `features.md` (A2), README, `report.md`, A5 and A6 checks | as M5 + a5-check + a6-check | "T-01 M6: results and report" |

## 11. How A5 and A6 evidence is produced
**A5** (`make a5-check` → `docs/evidence/T-01/a5.txt`, command lines and outputs recorded):
- `git status --porcelain` empty. Run outside the sandbox (the sandbox's placeholder files make it noisy inside); the
  owner re-runs it at card close.
- `LICENSE` exists, first line `MIT License`, contains the R11 copyright line.
- `git check-ignore -q build/x` succeeds; `git ls-files build/` is empty; no tracked `ifs.bin`, `*.ifs`, `*.vmdk`,
  `*.img`.
- No absolute paths or user names: `git ls-files -z | xargs -0 grep -nI` for the Linux, macOS and Windows home-folder
  prefixes (the literal patterns live only in `host/a5-check.sh`, which excludes itself), the current `$HOME`, the current login name (`id -un`, whole word) and the git config e-mail. Values are read at run time
  and not written into the repo. LICENSE is exempt only for the R11 holder name.
- No SDP file committed: SHA-256 of every tracked file compared with every SDP file of the same size under
  `$QNX_HOST` and `$QNX_TARGET`; any match is FAIL.
- No `~/.qnx` content: that folder is never read (R1), so the check is by file name only (`*.lic`, `*license*` other
  than `LICENSE`, `*.key`) and is marked UNVERIFIED beyond that. The owner can compare outside the builder if wanted.

**A6** (`make a6-check` → `docs/evidence/T-01/a6.txt`): for every `runs/target-test-*` dir used in the report:
- `deploy-manifest.txt` present and non-empty, with SHA-256 lines for `sim_motor`, `motor_test`, `motor_client`.
- The od-dump comparison says MATCH for each of those binaries (guest bytes = manifest hash).
- `env.txt` has non-empty QEMU version, `qcc -V`, both SDP version sources (R9), accelerator `kvm`, host OS.
- `commands.txt` has the make command and the full QEMU command line.
- `serial.log` non-empty, with a `TEST` line for every T00-T14 and the `DONE` marker; `result.txt` says COMPLETE.
- Any missing item → A6 FAIL for that run, never PASS.

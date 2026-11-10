## T-01 report

Card: T-01 v2, "QNX 8.0 in QEMU, feature checks, `/dev/sim/motor` with command expiry". Builder: Opus 5.5 / high.
Rulings R1-R26 and the lead's notes are recorded in `docs/evidence/T-01/plan.md`. Nothing has been pushed.

| Step | Exit code | Result |
|---|---|---|
| Prerequisites (print only) | 0 | SDP, QEMU 8.2.2, tools present; `qcc` license check fails inside the sandbox (builds run outside, R1) |
| M0 skeleton, host tests | 0 | `make host-test` PASS; commit `2a4d5e3` |
| M1 boot (KVM attempt) | 2 | QEMU `failed to initialize kvm: No such device`; INCONCLUSIVE; `runs/boot-test-20261110T002106Z` (predates fix c: its `dump_check_rc=0` means "not run"; not acceptance evidence) |
| M1 boot (TCG, R24) | 0 | COMPLETE; `hello from crashlab: QNX 8.0.0 x86pc`; `runs/boot-test-20261110T004151Z` |
| M2 feature checks | 0 | run 1: 4 PASS, 3 faults in the checks; run 2: 7 PASS; `runs/features-20261110T010410Z` |
| M3 motor + contract | 0 | `docs/device-contract.md`; contract layout checked on the host |
| M4 step-4 tests | 0 | 15/15 PASS; 20 expiry trials in [100, 120] ms; `runs/target-test-20261110T020917Z` |
| Mutation run | 0 (x5) | m1-m5 all caught; `docs/evidence/T-01/mutation.md` |
| M5 security policy | 0 | open-mode pass, then enforcing mode: PASS on run 4; `runs/secpol-20261110T023754Z` |
| M5 tracing | 0 | first run: capture OK, decode NOT AVAILABLE (no `traceprinter` in the default image); after R27: captured and decoded on the target, PASS; `runs/trace-20261110T033210Z` |
| M6 features table, README, this report | 0 | `features.md` complete (9 rows, all PASS); `make host-test` PASS (117 tests) |

Acceptance:
- **A1 PASS** (scope: one boot, TCG): `make boot-test` → `qemu-run: COMPLETE (end marker seen; guest shut QEMU
  down; all dumps match the manifest)`; condensed `runs/boot-test-20261110T004151Z/serial.log` line 39
  `hello from crashlab: QNX 8.0.0 x86pc`, line 40 `=== CRASHLAB END hello rc=0`; `dump_check_rc=0`. Lead accepted.
- **A2 PASS**: `python3 -I host/features_table.py docs/evidence/T-01/runs/features-20261110T010410Z
  docs/evidence/T-01/runs/secpol-20261110T023754Z docs/evidence/T-01/runs/trace-20261110T033210Z` → exit 0; every
  step-2 and step-5 feature has a PASS / FAIL / NOT AVAILABLE row with evidence and a QNX 8.0 doc link
  (`docs/evidence/T-01/features.md`). 9 PASS.
- **A3 PASS** (scope: one run, in emulation, under the assumptions below): `make target-test` →
  `TESTS total=15 pass=15 fail=0 inconclusive=0`; `EXPIRY_TRIALS measured=20/20 min_ms=100.510 median_ms=103.858
  max_ms=104.157 window_ms=[100,120]`. Lead accepted.
- **A4 PASS**: `docs/device-contract.md` documents the command struct, sizes, byte order, validation order, error
  codes, states, lease, expiry (R10), single writer, behaviour after EXPIRED (R6, R15), the status and events devctls
  (R4), and the dup/fork limitation (R3); `make host-test` checks its tables against the C layout
  (`tests/host/test_contract_doc.py`, 10 tests). Lead accepted.
- **A5: 5 of 6 items PASS inside the sandbox; the clean-tree item must be run outside it.** `host/a5-check.sh`
  (`make a5-check`) → PASS for license, ignored `build/`, no absolute paths / login / e-mail, no SDP file, no key or
  license file names; FAIL for `git status --porcelain` because the sandbox mounts placeholder files (`.bashrc`,
  `.gitconfig`, `tests/baseline`, ...) in the repo root. The owner runs `make a5-check` outside the sandbox at card
  close; until then A5 is UNVERIFIED for that item. Output: `docs/evidence/T-01/a5.txt`.
- **A6 PASS**: `python3 -I host/a6_check.py docs/evidence/T-01/runs` → `A6 PASS run=target-test-20261110T020917Z`
  (`docs/evidence/T-01/a6.txt`): binary hashes in the manifest and confirmed in the guest, SDP / QEMU / qcc
  versions, exact commands, all 15 TEST lines, clean tree (R21). Lead accepted.

Features table (`docs/evidence/T-01/features.md`, from the cited runs):

| Feature | Verdict | Key numbers |
|---|---|---|
| Resource manager (`resmgr_attach`, iofunc defaults) | PASS | 22 bytes read, `S_IFNAM`, `st_size=22` |
| Message passing and pulses | PASS | reply and pulse (code 1, value 12345) intact |
| Priority inheritance / `_NTO_CHF_FIXED_PRIORITY` | PASS | running priority 30 on the default channel, 10 on the fixed one (server assigned 10, client 30) |
| Disconnect on `SIGKILL` | PASS | raw disconnect pulse 927.6 µs; resmgr `close_ocb` 761.3 µs |
| `procmgr_event_notify`, process death | PASS | pulse value = dying pid, before reap, 1506.6 µs |
| `SIGSTOP` / `SIGCONT` | PASS | counter +101 / +0 / +101 per 200 ms |
| `SCHED_FIFO` + 10 ms timer | PASS | median 10009.0 µs, min 9588.4, p99 10331.1, max 10393.1; `ClockPeriod()` 1000000 ns |
| Security types and policies | PASS | types read back; `fc_allowed_t` write-open 0, `fc_rogue_t` EPERM (`secpol_check_permission`) |
| `tracelogger` + `traceprinter` | PASS | capture 78787 bytes; target decode 4987 lines, 420 send / 425 receive lines; 200 RECEIVE-state and 204 REPLY/SEND-state lines with the check's pid |

Expiry, 20 trials (motor clock, ms): 100.510, 101.993, 103.974, 104.120, 103.746, 103.821, 104.157, 103.642,
101.967, 104.020, 104.143, 104.103, 104.063, 103.891, 102.210, 103.913, 101.987, 103.771, 104.021, 103.824.
**min 100.510 / median 103.858 / max 104.157.**

Tests:
- Host: `make host-test` → `host-test: PASS (117 tests, 0 skipped)` (runner fails on an empty test set, R19).
- Target: `make target-test` → 15/15 PASS (above). Mutation run: m1-m5 each made at least one step-4 test FAIL
  (m1: T05, T07-T10, T13, T14; m2: T05; m3: T04, T05, T14; m4: T06, T09; m5: T08, T13); no survivors.

Tool versions and exact command lines:
- QNX SDP 8.0 (8.0.5) per R17: owner's Software Center reading 8.0.5; gcc package record
  `buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)`; base package `8.0.0.00141T202311271501L`. Target
  `uname -a`: `QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`; kernel `procnto-smp-instr` (instrumented).
- QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG. `qcc -Vgcc_ntox86_64` (gcc 12.2.0). Host Ubuntu 24.04.5 on WSL2
  6.18.54.1 (Windows 11 build 26200, Ryzen 7 7800X3D).
- Each run's exact `make` and QEMU command lines are in its `commands.txt`; the image tool's command line is in its
  `deploy-manifest.txt`. QEMU: `timeout --kill-after=10 <T> qemu-system-x86_64 -smp 2 -m 1G -accel tcg -cpu max
  -drive file=build/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on -kernel
  build/image/output/ifs.bin -nic none -no-reboot ...`.

Hashes (SHA-256 prefixes; full values in each run's `deploy-manifest.txt`):
| Binary / input | SHA-256 | Same in every run where it appears |
|---|---|---|
| `hello` | `f8aa0d9f4a96a043` | yes (5 runs) |
| `sim_motor` | `b7c8106b57ef0bb2` | yes (target-test, secpol, trace) |
| `motor_test` | `01bc7fd7bf01c25a` | yes |
| `motor_client` | `45a9051aebb07b54` | yes |
| `fc_resmgr` / `fc_msgpass` / `fc_prio` / `fc_disconnect` | `ce61b521…` / `15c3bdb0…` / `bc8831f5…` / `f2b2f4ee…` | yes |
| `fc_procdeath` / `fc_sigstop` / `fc_timer` | `61a3e6e5…` / `aeeb611f…` / `6077b7c2…` | yes |
| `fc_secpol` | `b549e95d…` | yes |
| `fc_trace` (R27 version, trace run `033210Z`) | see that run's manifest | - |
| `traceprinter` (SDP file, staged by R27) | `b0da37a44041f4d8` | equals the SDP's `x86_64/usr/bin/traceprinter`; `dump traceprinter: yes` |
| `target/secpol/policy.txt` (secpol run 4) | `0abe840906ad021d` | - |
| manifests: boot-test / features / target-test / secpol / trace | `fe559abd…` / `d188c3c9…` / `c0ff7c10…` / `79006a26…` / `41cdc1bc…` | - |

Commit: the final M6 commit (hash given in the builder's message to the owner; not pushed).

Model / effort used, and any escalation: Opus 5.5 / high throughout. No escalation. The card's "a step fails twice"
rule was approached once (secpol type readback: run 2 hid the failure, run 3 diagnosed it, run 4's first fix worked).

Assumptions every verdict depends on:
- Software-in-the-loop simulation; QEMU 8.2.2 with TCG (`-cpu max`), TCG CPU model lacks PCID (kernel warning at
  boot), 2 vCPUs, 1 GiB, WSL2 host as above, `ClockPeriod()` 1 ms.
- One run per cited result; timing numbers are in emulation, under these assumptions.
- The guest ran exactly the binaries in each manifest (the od-dump check, R22).
- The motor's own clock (`CLOCK_MONOTONIC`) times the expiry; there is no plant or independent checker yet (T-02+).

UNVERIFIED (not run or not checked):
- A5's clean-tree item outside the sandbox (owner runs it at card close).
- Repeatability of any timing number (one run each).
- The QEMU monitor-`quit` fallback (never needed in a real run; the sandbox blocks unix sockets).
- Run 1 `fc_procdeath` crash cause (consistent with `procmgr_event_notify(0, NULL)`).
- Why `secpol_get_type_name()` returns NULL with a NULL handle in enforcing mode.
- That `qcc` builds from different paths differ only in debug info and build-id (checked with `ntox86_64-gcc`).
- QNX's release-notes statement behind R17.

Deviations from the card and open questions:
- KVM was not usable on this machine (no SVM in WSL2); the whole card runs on TCG (R24).
- Validation order puts EXPIRED first (R6 wording; accepted by the lead).
- Tracing: the default image has `tracelogger` but not `traceprinter`. R27 (pre-approved) stages the SDP's
  `traceprinter` into `stage/bin` for the trace profile only. The exact Makefile diff (commit `34f6115`), the only
  recipe change:

```diff
@@ -123,6 +123,12 @@ image: require-qnx
 	rm -rf $(IMAGE_DIR) $(MANIFEST)
 	mkdir -p $(STAGE)/bin $(IMAGE_DIR)/local/snippets
 	cp -p $(BIN)/* $(STAGE)/bin/
+	if [ "$(PROFILE)" = trace ]; then
+	  # R27: the SDP's traceprinter, staged like our binaries (hashed in the manifest, dump-checked on the target).
+	  # It needs only libc.so.6 and libgcc_s.so.1, which the image already has.
+	  [ -s "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" ] || { echo "missing traceprinter in the SDP target tree"; exit 1; }
+	  cp -p "$(QNX_TARGET)/x86_64/usr/bin/traceprinter" $(STAGE)/bin/traceprinter
+	fi
 	cp -p target/image/autorun.sh $(STAGE)/autorun.sh
 	printf '%s\n' "$(PROFILE)" > $(STAGE)/profile
 	if [ "$(PROFILE)" = secpol ]; then
```

- `target/secpol/policy.txt` contains the rule record QNX's `secpolgenerate` produced on this image, plus our
  declarations, minus one rule; accepted by the lead as tool-generated output.
- Wording (lead ruling): QNX's name for its enforcing policy mode is one of CLAUDE.md's banned words and is used only
  as QNX's literal option value (the Makefile's `SECPOL_MODE`), in `target/secpol/policy.txt` comments (accepted
  tool-generated input of the cited run) and in recorded tool output; never in user-facing text.
- README (lead ruling): the motor sentence now reads "In the tests, when the controller was frozen (SIGSTOP) or
  killed (SIGKILL), the motor stopped." Three other sentences that stated a general fact from one run's evidence
  were reworded (the motor is "designed to stop on its own"; the mutation run is "in which the tests caught all five
  deliberate bugs"; boots are stopped by the guest's shutdown or else by the run script).
- R26: the `host/features_table.py` change (several run folders, rows by image profile) was accepted by the lead.

Mistakes this round:
- Feature-check faults in M2 run 1 (one server thread for both priority channels; a private channel another process
  had to connect to; a crash before printing). Caught by run 1's FAIL lines; fixed and re-run from a clean build.
- `fc_secpol` printed PASS in run 2 although the type readback failed: the rule was in the comment, not in the code.
  Caught by reading the run's output; the PASS was never cited; the readback was added to the code and the problem
  fixed in run 4.
- The first KVM boot check only tested `/dev/kvm` permissions (fix b), and the manifest hashed only the VMDK
  descriptor (fix a); both found from the first boot's output and fixed with tests, red then green.

Lessons for CLAUDE.md (owner applies):
- A check's PASS rule must be in its code, with every condition its description names; a description is not a guard.
- Look up libsecpol type names through one installed default handle (`secpol_open(NULL, SECPOL_USE_AS_DEFAULT)`).
- The default `mkqnximage` image has `tracelogger` but not `traceprinter`; the SDP's `traceprinter` needs only libc
  and libgcc_s.
- Tie trace events to a process with thread-state lines (`pid:`); kernel-call lines don't carry the pid.

Owner's re-run commands at card close (outside the sandbox, repo root, `qnxsdp-env.sh` sourced):
```
make host-test      # host-test: PASS (117 tests, 0 skipped)
make boot-test      # COMPLETE; "hello from crashlab: QNX 8.0.0 ..." and "=== CRASHLAB END hello rc=0"
make features       # seven "FEATURE ... PASS" lines
make target-test    # "TESTS total=15 pass=15 fail=0 inconclusive=0"; 20 TRIAL lines in [100, 120] ms
make secpol         # "FEATURE secpol PASS ... type_readback=ok ... rogue_exit=1(expected=1,EPERM)"
make trace          # "FEATURE tracelogger PASS reason=decoded_own_msgsend_and_msgreceive_events"
make a6-check       # "A6 PASS"
make a5-check       # "A5 PASS" (outside the sandbox)
python3 -I host/features_table.py docs/evidence/T-01/runs/features-20261110T010410Z \
  docs/evidence/T-01/runs/secpol-20261110T023754Z docs/evidence/T-01/runs/trace-20261110T033210Z   # exit 0
```
Each boot writes a new run folder under `docs/evidence/T-01/runs/`; the owner's runs are new evidence, the cited
runs stay as they are.

The owner's first step: run `make a5-check` outside the sandbox on the final commit and check for `A5 PASS`.

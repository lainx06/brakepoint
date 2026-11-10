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
| M5 tracing | 0 | capture OK, decode NOT AVAILABLE (no `traceprinter` in the image); `runs/trace-20261110T023936Z` |
| M6 features table, README, this report | 0 | `features.md` complete (9 rows); `make host-test` PASS (117 tests) |

Acceptance:
- **A1 PASS** (scope: one boot, TCG): `make boot-test` → `qemu-run: COMPLETE (end marker seen; guest shut QEMU
  down; all dumps match the manifest)`; condensed `runs/boot-test-20261110T004151Z/serial.log` line 39
  `hello from crashlab: QNX 8.0.0 x86pc`, line 40 `=== CRASHLAB END hello rc=0`; `dump_check_rc=0`. Lead accepted.
- **A2 PASS**: `python3 -I host/features_table.py docs/evidence/T-01/runs/features-20261110T010410Z
  docs/evidence/T-01/runs/secpol-20261110T023754Z docs/evidence/T-01/runs/trace-20261110T023936Z` → exit 0; every
  step-2 and step-5 feature has a PASS / FAIL / NOT AVAILABLE row with evidence and a QNX 8.0 doc link
  (`docs/evidence/T-01/features.md`). 8 PASS, 1 NOT AVAILABLE (tracing decode).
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
| `tracelogger` + `traceprinter` | NOT AVAILABLE | capture 81987 bytes, exit 0; no `traceprinter` / `libtraceparser` in the image |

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
| `fc_secpol` / `fc_trace` | `b549e95d…` / `bdb4ec0b…` | yes |
| `target/secpol/policy.txt` (secpol run 4) | `0abe840906ad021d` | - |
| manifests: boot-test / features / target-test / secpol / trace | `fe559abd…` / `d188c3c9…` / `c0ff7c10…` / `79006a26…` / `bcd8373b…` | - |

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
- The tracing decode is NOT AVAILABLE: the default image has `tracelogger` but not `traceprinter`, and
  `libtraceparser` is not in it. Making it available needs a Makefile recipe change (copy a `system_files.custom`
  snippet with `bin/traceprinter=usr/bin/traceprinter`, or a `-ltraceparser` link flag); proposed for the lead's
  review. `fc_trace` needs no change.
- `target/secpol/policy.txt` contains the rule record QNX's `secpolgenerate` produced on this image (generated
  output, not copied code), plus our declarations, minus one rule. Lead to confirm this is acceptable in the repo.
- QNX's name for its enforcing policy mode is one of CLAUDE.md's banned words. It remains only where it is a QNX
  literal: the `mkqnximage` option value (the `SECPOL_MODE` line in the Makefile), one backticked option name in
  `features.md`, comments in `target/secpol/policy.txt` (kept byte-identical to the cited run's input), and recorded
  tool output in the evidence folders (never edited). All prose says "enforcing mode". Lead to rule.
- R26 review items: `host/features_table.py` now takes several run folders and picks each row's run by image
  profile (diff since `7694114`); no unsandboxed run followed the change. New tool `host/a5-check.sh`.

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
- The default `mkqnximage` image has `tracelogger` but not `traceprinter`.

The owner's first step: from a shell with `qnxsdp-env.sh` sourced, outside the sandbox, run `make a5-check` on the
final commit and check for `A5 PASS`.

# host/qemu-run.sh: sandbox check against a fake QEMU (2026-11-09)

What this is: a check of the script's argument checks, refusals, stop logic and evidence files, run **inside the
sandbox** with a stand-in `qemu-system-x86_64` (a Python script first on PATH) in a scratch copy of the repo whose
accelerator lock said `tcg` (`/dev/kvm` is not visible in the sandbox). Fake image files were random bytes with a
matching manifest.

What this is not: a QEMU run. No real QEMU, no `qcc`, no image build. It says nothing about QNX booting.

UNVERIFIED by this check: the monitor-socket `quit` path. The sandbox refuses to create unix sockets
(`PermissionError: [Errno 1] Operation not permitted` from `socket.socket(AF_UNIX)` in the fake), so that path is
first exercised at the first real run. With no socket, the script fell through to `kill <pid>` from the pidfile, as
designed.

## Fake QEMU (test shim, kept outside the repo)
```python
#!/usr/bin/env python3
import os, sys, time
a = sys.argv[1:]
if a and a[0] == "--version":
    print("QEMU emulator version FAKE (test shim)"); sys.exit(0)
opt = lambda n: a[a.index(n) + 1]
open(opt("-pidfile"), "w").write(str(os.getpid()))
mode = os.environ["FAKE_MODE"]
with open(opt("-serial").split("file:", 1)[1], "w") as f:
    f.write("fake boot\r\n")
    if mode != "nomarker":
        f.write("=== CRASHLAB DONE rc=0\r\n")
if mode == "clean": time.sleep(1); sys.exit(0)
if mode == "fastexit": sys.exit(0)
if mode == "crash": sys.exit(1)
time.sleep(1000)   # hang (after marker) or nomarker
```

## Command (per case)
```
PATH="<shim dir>:$PATH" FAKE_MODE=<mode> host/qemu-run.sh --mode headless --accel tcg --suite boot-test --timeout <T>
```

## Results (final script version)
| Case | Timeout | Exit | Time | Script output |
|---|---|---|---|---|
| clean: marker, exit 0 after 1 s | 30 | 0 | 2 s | `COMPLETE (end marker seen; guest shut QEMU down)` |
| fastexit: marker, exit 0 at once | 30 | 0 | 1 s | `COMPLETE (end marker seen; guest shut QEMU down)` |
| crash: marker, exit 1 | 30 | 2 | 1 s | `INCONCLUSIVE (stopped by: qemu-exit-1-after-end-marker)` |
| hang after marker | 30 | 2 | 29 s | `INCONCLUSIVE (stopped by: timeout-after-end-marker)` |
| hang after marker | 60 | 2 | 31 s | `INCONCLUSIVE (stopped by: killed)` (no monitor socket → kill by pidfile) |
| nomarker: never prints the marker | 30 | 2 | 30 s | `INCONCLUSIVE (stopped by: timeout)` |

Refusals (exit 1, QEMU never started):
| Case | Output |
|---|---|
| `--accel kvm` with lock `tcg` | `accelerator 'kvm' differs from the card's lock 'tcg' (R2: never mix)` |
| `--suite target-test` on a `hello` image | `suite target-test needs an image built with PROFILE=tests, found 'hello'` |
| `--timeout 5` | `--timeout must be 30..3600 seconds` |
| one byte appended to `ifs.bin` | `image files differ from build/deploy-manifest.txt (rebuild with make deploy)` |

After all cases: no `build/run/active.pid`, no `build/run/*/tmp`, no fake QEMU process left (`ps -eo pid,args`
filtered for the shim path → none).

## Bugs this check found (fixed before commit)
1. A guest that printed the end marker and exited within one 1 s poll was labelled
   `exited-without-end-marker` and INCONCLUSIVE. Fixed: after QEMU exits, the log is checked for the marker again.
2. When `timeout` fired during the 30 s post-marker wait, the run was labelled `stopped by: guest` (its status was
   still INCONCLUSIVE). Fixed: COMPLETE now also needs QEMU exit 0, and the label says
   `timeout-after-end-marker`.
3. The SDP version lookup used `$QNX_HOST/../../.packages`; the SDP install folder is three levels above
   `$QNX_HOST`. Fixed before the check ran; the check's `env.txt` showed
   `sdp_version_tree=name=QNX® Software Development Platform 8.0; version=8.0.0.00141T202311271501L;
   marketingVersion=8.0 Build 141 - November 27, 2023`.

Planned at M0: turn this check into a host test under `tests/host/` so it runs with the suite.

## R19: converted to committed tests (M0)
The check above now lives in `tests/host/test_qemu_run.py` with the stand-in `tests/host/fakeqemu.py`, and runs
with `make host-test`. Regression tests for both bugs, shown red first on reconstructed pre-fix copies of the script
(scratch copies of `host/` and `tests/host/` with only the fix removed), then green on the real tree:

| Test | Pre-fix script | Real tree |
|---|---|---|
| `test_regression_bug1_fast_exit_after_marker_is_complete` | FAILED: `AssertionError: 2 != 0 : qemu-run: INCONCLUSIVE (stopped by: exited-without-end-marker)` | OK |
| `test_regression_bug2_timeout_during_post_marker_wait_is_not_guest` | FAILED: `AssertionError: 'guest' != 'timeout-after-end-marker'` | OK |

Command (per test, from `tests/host/` of each copy): `python3 -s -E -m unittest test_qemu_run.TestStopLogic.<test>`.
No build is involved (shell and Python only), so "clean build" doesn't apply here.

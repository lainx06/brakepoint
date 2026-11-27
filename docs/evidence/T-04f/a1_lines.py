#!/usr/bin/env python3
"""T-04f A1: where each row of the plan's change list (plan.md section 1, with R293's conditions and R295's order) is,
as committed. Usage: python3 -I -B a1_lines.py COMMIT   (run from the repository's top folder)

Each row has one search text, a fragment of the row's new text. The file is read from COMMIT with `git show` (never the
working tree), with the GIT_* variables removed. Prints `<row> <file>:<line> count=<n>` and exits 1 unless every text
is found exactly once. A row's text being found shows where the change is, not that it is true: each row's "Shown by"
column in plan.md names the record for that.
"""
import os
import subprocess
import sys

README = "README.md"
CG = "docs/controller-guide.md"
TF = "docs/trace-format.md"
DC = "docs/device-contract.md"
ISO = "docs/isolation.md"
BC = "docs/build-chain.md"

ROWS = [
    ("R1", README, "**What this repository holds** (at the commit that closes card T-04f"),
    ("R2", README, "fixed control cycles of 10 ms of simulated time"),
    ("R3", README, "7. A separate checker (`checker/check.py`"),
    ("R4", README, "## Where QNX is"),
    ("R4.resmgr", README, "| Resource managers (`dispatch_create_channel()`"),
    ("R4.secpol_resmgr_attach", README, "| `secpol_resmgr_attach()` |"),
    ("R4.secpol_check_permission", README, "| `secpol_check_permission()` |"),
    ("R5.version", README, "rules are `docs/device-contract.md` (version 4)"),
    ("R5.reports", README, "Card reports: `docs/evidence/<card>/report.md`."),
    ("R6", README, "Since T-02 the lease counts control cycles"),
    ("R7", README, "## Build and run"),
    ("R7.path_rule", README, "Clone into a folder whose path has only letters, digits"),
    ("R7.make_p", README, "Never run `make -p` here"),
    ("R7.Q2_column", README, "| # | Command | What it does | It ends with | Needs the pinned git or QEMU |"),
    ("R7.R295_sentence", README, "Steps 1 to 4 run in a terminal where the SDP is not loaded"),
    ("R7.step2", README, "| 2 | `make host-test` |"),
    ("R7.step5", README, "| 5 | `. <your SDP folder>/qnxsdp-env.sh` |"),
    ("R7.step8", README, "| 8 | `make a6-check` |"),
    ("R8.make", README, "| GNU make | the SDP's 4.4.1"),
    ("R8.qemu", README, "`locks/host-tools.lock`); KVM"),
    ("C1", CG, "(contract version 4); this guide only shows"),
    ("C2", CG, "a command holds for 10 control cycles (`SIM_MOTOR_LEASE_TICKS`"),
    ("C3.lidar_now", CG, "returns the reading reported during the current control cycle"),
    ("C3.lidar_age", CG, "is `lidar_latency_ticks` control cycles old"),
    ("C3.log", CG, "returns only after `log_latency_ticks` control cycles"),
    ("C4.F1", CG, "the scenario places a person ahead from a stated control cycle"),
    ("C4.F5", CG, "each write's accept and reply cycles"),
    ("C5", CG, "| F4 a second process tries to drive the motor |"),
    ("C6", CG, "**Where a controller runs.**"),
    ("C7", CG, "The checker judges the simulated plant's records"),
    ("C8", CG, "[--fault F2|F3|F4 --at-tick N]"),
    ("C9", CG, "waits for the scenario's last control cycle"),
    ("C10", CG, "0 to 3 control cycles of controller lateness"),
    ("C11", CG, "Verdicts come from the checker"),
    ("T1", TF, "fault=<none|F2|F3|F4>"),
    ("T2", TF, "settypeid=ctl euid=<n> euid_open_errno=<n>"),
    ("T3", TF, "then the identity the runner set"),
    ("T4", TF, "ctl open handler refuses any open without write access"),
    ("D1", DC, "When `libsecpol` is present, simd attaches `/dev/sim/motor` with `secpol_resmgr_attach()`"),
    ("I1", ISO, "simd's own policy checks: simd guards the motor and ctl"),
    ("B1", BC, "every file the build stages into the image and of the image files themselves"),
    ("B2", BC, "(`safe.directory`) is refused"),
    ("B3.tools", BC, "must be the file exactly one of the SDP's own package"),
    ("B3.traceprinter", BC, "descriptor lists and that passes the ELF checks"),
    ("B4", BC, "(mkqnximage runs with the SDP's `$QNX_HOST/usr/bin`"),
    ("B5", BC, "except nine names the Makefile assigns before it"),
    ("B6.MAKEFILES", BC, "when `MAKEFILES` is set to a"),
    ("B6.LD", BC, "`LD_LIBRARY_PATH` is set to a non-empty value"),
    ("B7", BC, "skips none of a build's checks"),
    ("B8", BC, "manifest from the copies after staging and stays as a second check"),
    ("B9", BC, "Only the run checks and the replay"),
    ("B10.input", BC, "An input the Makefile sets with `?=`"),
    ("B10.other", BC, "The environment's value of any other name the"),
    ("P1", BC, "Each check of a mismatch count needs its count line"),
    ("P2", BC, "(the pattern `tools/loop/handoff.sh` uses)"),
    ("P3", BC, "this is the same limit as a stamp written outside `make`"),
    ("P4", BC, "nothing new checks"),
    ("P5", BC, "each check covers only the bytes it read"),
]


def show(commit, path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["/usr/bin/git", "show", f"{commit}:{path}"], check=True, capture_output=True, env=env,
                          stdin=subprocess.DEVNULL).stdout.decode("utf-8")


def main():
    if len(sys.argv) != 2:
        print("usage: a1_lines.py COMMIT")
        sys.exit(2)
    commit = sys.argv[1]
    texts = {}
    bad = 0
    for row, path, needle in ROWS:
        if path not in texts:
            texts[path] = show(commit, path).split("\n")
        hits = [i + 1 for i, line in enumerate(texts[path]) if needle in line]
        where = ",".join(map(str, hits)) or "-"
        print(f"{row} {path}:{where} count={len(hits)}")
        bad |= len(hits) != 1
    card = show(commit, "locks/card")
    print(f"locks/card {card!r}")
    bad |= card != "T-04f\n"
    print(f"a1_lines rows={len(ROWS)} {'FAIL' if bad else 'all found once'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

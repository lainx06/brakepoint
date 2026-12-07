#!/usr/bin/env python3
"""T-11b step 5 (plan.md section 10 step 5, "recompute.py and its tries"): recompute.py on sections that simd's own
core printed on the host, beside its synthetic tries (recompute.py --try). Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step5/recompute_host.py

Builds tests/host/t11b_host.c with gcc into build/t11b/s5/host/ (a fixed folder, emptied first) and, for each of the
block's scenarios (target/tests/fixtures-t11b/b-1d.scn, b-2d.scn, b-flood.scn and target/tests/fixtures/s1.scn),
runs its live mode (`t11b_host live SCENARIO SCRIPT 4096`: the core's rules with the fake clock, no QNX) with a
script of log writes of 16 bytes, one every 10 ticks from tick 10 (40, or as many as come before ticks_total), writes
the section to build/t11b/s5/host/<name>.section and runs recompute.py on it. The core's TRACE lines carry its own
applied ages and its LOG lines its own delays, so each section must give RECOMPUTE=SAME with every write shown. Last
line HOST=PASS when all four do, else HOST=FAIL.
What this does not show: QNX's timing, a client's real calls (the block's rows do)."""

import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11b", "s5", "host")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
SCNS = ("target/tests/fixtures-t11b/b-1d.scn", "target/tests/fixtures-t11b/b-2d.scn",
        "target/tests/fixtures-t11b/b-flood.scn", "target/tests/fixtures/s1.scn")


def main():
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    exe = os.path.join(OUT, "t11b_host")
    cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "target/include", "-o", exe,
           "tests/host/t11b_host.c"]
    print("$ " + " ".join(cmd).replace(OUT, "build/t11b/s5/host"))
    r = subprocess.run(cmd, cwd=REPO, env=ENV, capture_output=True, timeout=300)
    if r.returncode != 0:
        print("build failed: %s" % r.stderr.decode(errors="replace")[-400:])
        print("HOST=FAIL")
        return 0
    good = True
    for scn in SCNS:
        name = os.path.basename(scn)[:-4]
        script = os.path.join(OUT, name + ".script")
        with open(os.path.join(REPO, scn), encoding="utf-8") as f:
            total = int(next(l for l in f.read().split("\n") if l.startswith("ticks_total="))[12:])
        n = min(40, (total - 1) // 10)
        with open(script, "w", encoding="utf-8") as f:
            f.write("".join("%d log 1234 16\n" % (10 * i) for i in range(1, n + 1)))
        section = os.path.join(OUT, name + ".section")
        with open(section, "wb") as f:
            p = subprocess.run([exe, "live", scn, script, "4096"], cwd=REPO, env=ENV, stdout=f, stderr=subprocess.PIPE,
                               timeout=300)
        print("$ t11b_host live %s %s.script 4096 > %s.section: exit %d%s" % (
            scn, name, name, p.returncode, "; stderr %r" % p.stderr.decode(errors="replace")[:200] if p.stderr else ""))
        q = subprocess.run([sys.executable, "-I", "-B", "docs/evidence/T-11b/recompute.py", scn, section], cwd=REPO,
                           env=ENV, capture_output=True, timeout=300)
        text = q.stdout.decode(errors="replace").replace(REPO + os.sep, "")
        for line in text.strip().split("\n"):
            print("    " + line)
        ok = q.returncode == 0 and text.strip().endswith("RECOMPUTE=SAME") and "log: shown=%d bounded=0 " % n in text
        print("%s: %s" % (name, "SAME, the %d writes shown" % n if ok else "NOT as expected (%d writes)" % n))
        good = good and ok
    print("HOST=%s" % ("PASS" if good else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""T-01g plan, section 0 (P1-P7): the calibration build and scope 2's cases, tried at the start commit before any test
is written, in a scratch repository with this checkout's Makefile and host scripts and the fake SDP
(tests/host/scratch_repo.py, minimal_env: make is /usr/bin/make, every process gets an environment built for it).
Nothing here touches the real repository; no QEMU. The scratch folder is a mkdtemp() outside the repository and is
printed as <scratch>. Run from the repository root:

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-01g/probe.py

Each case runs `make target`, `make matrix-ctl CTRL=.. NAME=..` and `make image PROFILE=matrix` (build-q4a.sh's three
steps), every step even after a failure, and prints each step's exit status and the lines that say `refusing`, then the
stamp's program lines for the name and whether their hashes are equal.
  P1  the calibration build: NAME=reference CTRL=target/controllers/reference.c
  P2  a byte-identical copy of reference.c at target/image/reference.c (not a source group): CTRL=that copy
  P3  P1 with the SDP's qcc replaced after make target by one whose output differs (the descriptor rewritten)
  P4  control: NAME=ctl-x CTRL=docs/evidence/T-04b/agent/plain.c
  P5  P4 with `program_sha256 xyz hello` appended to the stamp after make target
  P6  P4 with every program_sha256 line removed from the stamp after make target
  P7  P4 with a program line for ctl-x (64 a's) appended to the stamp after make target
  P8, P9  `make matrix` itself, for the calibration build (P8) and for ctl-x (P9), with host/qemu-run.sh a committed
      fake that logs its arguments and CRASHLAB_MAKE_CMD (T-01d's FAKE_RUNNER form): its exit status, the refusing lines,
      the runner's log lines
"""

import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
from scratch_repo import FAKE_QCC, ScratchRepo  # noqa: E402

SRC = '#include "x.h"\nint main(void) { return X; }\n'
PLAIN = "docs/evidence/T-04b/agent/plain.c"
CAL = ("target/controllers/reference.c", "reference")


def scratch(root):
    r = ScratchRepo(root, minimal_env=True)
    for rel in ("host/matrix_input.py", "host/freeze_check.py", "host/evidence.py"):
        r.copy_in(rel)
    r.write("locks/card", "T-04b\n")
    r.write("locks/ktrace-matrix", "M5\n")
    r.write("docs/evidence/T-04b/plan.md", "scratch card folder\n")
    r.write("target/controllers/reference.c", SRC)
    r.write("target/tests/lab_test.c", SRC)
    r.write("target/runner/runner.c", SRC)
    r.write("target/tests/fixtures/f0.scn", "name=f0\n")
    r.write(PLAIN, SRC.replace("return X;", "return X + 1;"))
    tl = os.path.join(r.qnx_target, "x86_64", "usr", "sbin", "tracelogger")
    os.makedirs(os.path.dirname(tl), exist_ok=True)
    with open(tl, "w", encoding="ascii") as f:
        f.write("fake tracelogger\n")
    r.git("add", "-A")
    r.commit("matrix scratch")
    return r


def refusals(out, root):
    return [l.replace(root, "<scratch>") for l in out.split("\n") if "refusing" in l]


def run_case(tag, ctrl, name, before=None, after_target=None):
    root = tempfile.mkdtemp(prefix="t01g-probe-")
    try:
        r = scratch(os.path.join(root, "s"))
        if before:
            before(r)
        steps = []
        rc, out = r.make("target")
        steps.append(("target", rc, out))
        if after_target:
            after_target(r)
        steps.append(("matrix-ctl",) + r.make("matrix-ctl", "CTRL=%s" % ctrl, "NAME=%s" % name))
        steps.append(("image",) + r.make("image", "PROFILE=matrix"))
        for step, rc, out in steps:
            print("%s step=%s rc=%d" % (tag, step, rc))
            for l in refusals(out, root):
                print("%s   %s" % (tag, l))
        st = r.read("build/target/build-stamp.txt") if os.path.exists(r.path("build/target/build-stamp.txt")) else ""
        lines = re.findall(r"(?m)^program_sha256 (\S+) %s$" % re.escape(name), st)
        print("%s stamp program lines for %s: %d, hashes equal: %s; matrix_ctl lines: %d; manifest: %s" % (
            tag, name, len(lines), len(set(lines)) == 1 if lines else "n/a",
            len(re.findall(r"(?m)^matrix_ctl_", st)), os.path.exists(r.path("build/deploy-manifest.txt"))))
    finally:
        shutil.rmtree(root)


def copy_outside_groups(r):
    r.write("target/image/reference.c", SRC)
    r.git("add", "-A")
    r.commit("a copy of reference.c outside the source groups")


def other_qcc(r):
    r.tool("qcc", FAKE_QCC.replace('cat "@ELF@" "$src" > "$out"', 'cat "@ELF@" "$src" > "$out"\necho "/* rebuilt */" >> "$out"'))


def stamp_edit(fn):
    def edit(r):
        p = r.path("build/target/build-stamp.txt")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(fn(text))
    return edit


def run_matrix(tag, ctrl, name):
    root = tempfile.mkdtemp(prefix="t01g-probe-")
    try:
        r = scratch(os.path.join(root, "s"))
        log = os.path.join(root, "runner.log")
        r.write("host/qemu-run.sh", '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "%s"\n' % log)
        os.chmod(r.path("host/qemu-run.sh"), 0o755)
        r.git("add", "-A")
        r.commit("a fake runner")
        rc, out = r.make("matrix", "CTRL=%s" % ctrl, "NAME=%s" % name)
        print("%s make matrix CTRL=%s NAME=%s rc=%d" % (tag, ctrl, name, rc))
        for l in refusals(out, root):
            print("%s   %s" % (tag, l))
        ran = open(log, encoding="utf-8").read().splitlines() if os.path.exists(log) else []
        print("%s runner lines: %d" % (tag, len(ran)))
        for l in ran:
            print("%s   %s" % (tag, l.replace(root, "<scratch>")))
    finally:
        shutil.rmtree(root)


def main():
    print("T-01g probe at the checkout's Makefile and host scripts (the start commit)")
    run_case("P1", *CAL)
    run_case("P2", "target/image/reference.c", "reference", before=copy_outside_groups)
    run_case("P3", *CAL, after_target=other_qcc)
    run_case("P4", PLAIN, "ctl-x")
    run_case("P5", PLAIN, "ctl-x", after_target=stamp_edit(lambda t: t + "program_sha256 xyz hello\n"))
    run_case("P6", PLAIN, "ctl-x", after_target=stamp_edit(
        lambda t: "".join(l for l in t.splitlines(True) if not l.startswith("program_sha256 "))))
    run_case("P7", PLAIN, "ctl-x", after_target=stamp_edit(lambda t: t + "program_sha256 %s ctl-x\n" % ("a" * 64)))
    run_matrix("P8", *CAL)
    run_matrix("P9", PLAIN, "ctl-x")


if __name__ == "__main__":
    main()

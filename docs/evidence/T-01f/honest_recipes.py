#!/usr/bin/env python3
"""T-01f scope 2 (plan 1.2, R288 Q3): each of the ten recipes that gain make-caller, run once by an honest caller with
this checkout's Makefile and host scripts in a scratch repository with the fake SDP (tests/host/scratch_repo.py,
minimal_env: an environment built here, never the caller's), a fake host/qemu-run.sh and a fake tests/host/run.py that
only log (no QEMU). The new tests show the refusals; this shows an honest call still reaches each recipe's work.
Usage, from the repository root:  python3 -I -B docs/evidence/T-01f/honest_recipes.py
One line per target: make's exit status and what it reached; exit 0 when each reached what it should."""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests", "host"))
from scratch_repo import ScratchRepo  # noqa: E402


def main():
    print("# T-01f scope 2: the ten recipes that gain make-caller, each run once by an honest caller (scratch")
    print("# repository, fake SDP, a fake host/qemu-run.sh and tests/host/run.py that log; this checkout's Makefile)")
    ok = True
    with tempfile.TemporaryDirectory() as t:
        r = ScratchRepo(os.path.join(t, "s"), minimal_env=True)
        log = os.path.join(t, "logged.log")
        r.write("host/qemu-run.sh", '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "%s"\n' % log)
        os.chmod(r.path("host/qemu-run.sh"), 0o755)
        r.write("tests/host/run.py", "import sys\nopen(%r, 'a').write('run.py %%s\\n' %% ' '.join(sys.argv[1:]))\n" % log)
        r.git("add", "-A")
        r.commit("fake runner, fake test runner")

        def logged():
            with open(log) as f:
                return [l.replace(t, "<tmp>") for l in f.read().splitlines()]

        checks = [("help", [], lambda rc, out: rc == 0 and "Outside the sandbox (R1):" in out),
                  ("check-prereqs", [], lambda rc, out: rc == 0 and "\nqcc " in "\n" + out),
                  ("card-check", [], lambda rc, out: rc == 0),
                  ("qemu", [], lambda rc, out: rc == 0 and len(logged()) == 1 and "--suite qemu" in logged()[0]),
                  ("matrix-judge", ["RUN=matrix-x-20261120T120000Z"],
                   lambda rc, out: rc != 0 and "no run folder docs/evidence/T-02/runs/matrix-x-20261120T120000Z" in out),
                  ("host-test", [], lambda rc, out: rc == 0 and logged() == ["run.py tests/host"]),
                  ("hero-test", [], lambda rc, out: "hero-test:" in out and (rc != 0 or logged() == ["run.py tests/hero hero-test"])),
                  ("a5-check", [], lambda rc, out: os.path.isfile(r.path("build/a5/a5.txt")) and "A5 " in out),
                  ("a6-check", [], lambda rc, out: os.path.isdir(r.path("build/a6"))),
                  ("clean", [], lambda rc, out: rc == 0 and not os.path.exists(r.path("build")))]
        for target, args, good in checks:
            open(log, "w").close()
            os.makedirs(r.path("build"), exist_ok=True)
            rc, out = r.make(target, *args)
            reached = good(rc, out)
            ok = ok and reached and "the caller's make" not in out
            print("make %-14s exit %d; reached its work: %s; make-caller refused: %s; logged: %s" % (
                target, rc, reached, "the caller's make" in out, " | ".join(logged()) or "-"))
            if not reached:
                print(out.replace(t, "<tmp>")[-1500:])
    print("honest_recipes: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

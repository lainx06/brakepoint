#!/usr/bin/env python3
"""throwaway, not product code (S-03 A2, A5): the red runs, each printed with its command, exit status and lines.

Usage (repository root):
  env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 TMPDIR="$TMPDIR" python3 -I -B docs/evidence/S-03/a2_red.py
Each case is a scratch tree made by docs/evidence/S-03/tools/s03kit.py (a temporary folder, never tests/host) with
one passing module, tests/host/test_a.py, and one planted module; the tree's own tools/loop/suite-par.py copy runs
there in parallel mode. A2 wants, for each of the card's five plants: FAIL, a non-zero exit, and the module named.
A5: a copy of /usr/bin/sleep named qemu-system-x86_64 runs (its process name is qemu-system-x86) and the system's
pgrep is used; suite-par.py must refuse to start. Prints each run's `suite-par: module`, `suite-par: FAIL`,
`suite-par: REFUSED` and `host-test` lines whole. Last lines: A2=PASS|FAIL, A5=PASS|FAIL; exit 0 only if both PASS.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from s03kit import PLANTS, Tree, last_line  # noqa: E402

CASES = (("a failing test", "fail", ()), ("an erroring test", "error", ()),
         ("a module that fails to import", "import", ()),
         ("a module that hangs past its timeout", "hang", ("--timeout", "3")),
         ("an empty test set", "empty", ()))
SHOW = ("suite-par: module ", "suite-par: FAIL", "suite-par: REFUSED", "host-test")


def show(out):
    for line in out.split("\n"):
        if line.startswith(SHOW):
            print("    | " + line)


def main():
    bad = []
    for title, kind, args in CASES:
        t = Tree()
        try:
            t.ok("a")
            path = t.plant(kind)
            rc, out = t.run(*args)
            print("A2 %s: tests/host/test_a.py (passes) and %s:" % (title, path))
            for line in PLANTS[kind].split("\n")[6:]:
                if line.strip():
                    print("    > " + line)
            print("  $ python3 -I tools/loop/suite-par.py %s   # exit %d" % (" ".join(args), rc))
            show(out)
            ok = rc != 0 and last_line(out).startswith("host-test: FAIL (") and \
                "suite-par: FAIL %s" % path in out.split("\n") and \
                not [x for x in out.split("\n") if x.startswith("host-test") and ": PASS" in x]
            print("  -> FAIL shown, exit not 0, module named: %s" % ("yes" if ok else "NO"))
            if not ok:
                bad.append(kind)
        finally:
            t.close()
    print("A2=%s" % ("PASS (5 of 5 plants: FAIL, a non-zero exit, the module named)" if not bad
                     else "FAIL (%s)" % ", ".join(bad)))
    t = Tree()
    a5 = False
    try:
        t.ok("a")
        os.remove(t.p("bin/pgrep"))
        shutil.copyfile("/usr/bin/sleep", t.p("bin/qemu-system-x86_64"))
        os.chmod(t.p("bin/qemu-system-x86_64"), 0o755)
        p = subprocess.Popen([t.p("bin/qemu-system-x86_64"), "120"], stdin=subprocess.DEVNULL)
        try:
            with open("/proc/%d/comm" % p.pid) as f:
                comm = f.read().strip()
            rc, out = t.run()
        finally:
            p.kill()
            p.wait()
        print("A5 a stand-in process (a copy of /usr/bin/sleep named qemu-system-x86_64; /proc/<pid>/comm: %s), "
              "the system's pgrep:" % comm)
        print("  $ python3 -I tools/loop/suite-par.py   # exit %d" % rc)
        show(out)
        a5 = rc == 2 and "suite-par: REFUSED, " in out and not t.ran("a") and comm == "qemu-system-x86"
        rc2, out2 = t.run()
        print("  the stand-in ended, the same command again:   # exit %d" % rc2)
        show(out2)
        a5 = a5 and rc2 == 0 and t.ran("a")
    finally:
        t.close()
    print("A5=%s" % ("PASS (refused with the stand-in running, nothing run; runs once it has ended)" if a5 else "FAIL"))
    return 0 if not bad and a5 else 1


if __name__ == "__main__":
    sys.exit(main())

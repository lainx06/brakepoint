#!/usr/bin/python3 -I
"""guest_stand_in_c.py: throwaway, not product code (T-12b step 14). Stands in for the programs that
docs/evidence/T-12b/t12b_c_autorun.sh runs in the guest, so that the autorun itself runs on the host under dash in
docs/evidence/T-12b/try-t12b-c.sh (part 5), from a copy whose /data/crashlab is a scratch folder (replaced as data). It
is T-11b's docs/evidence/T-11b/step5/guest_stand_in.py with block C's calls: the runner takes the extra words block C
passes (`--fault F2|F3 --at-tick 250`, `--hog <D>/bin/hog`), the label c7-cut runs until `slay -9 -f simd` is called
(at most 8 s), and slay takes that call; no memory sampling (block C's autorun has none). The try copies this file to
each name; the name it runs under picks the program:
  runner    `runner --simd S --controller C --scenario F --label L --out D [--fault F2|F3 --at-tick 250 | --hog H]`:
            checks those words, prints a runner section with its argv to stdout, writes D/simd.L.trace (a simd
            section); for the label c7-cut it waits for the marker file <STAND_IN_D>/slain (slay's), then writes the
            simd section without its END line and exits 1 (with STAND_IN_CUT_EARLY set, it exits 0 at once instead);
            any other label exits 1 when it is STAND_IN_FAIL, else 0
  pidin     `pidin -p 1 arg`, `pidin info`
  slay      `slay -p sshd`: prints nothing, exit 1 (no sshd); `slay -9 -f simd`: writes the marker, exit 0
  shutdown  prints one marker line, exit 0
  uname     `uname -a`: prints one made-up line
Nothing here is a QNX program or its output; every line is made-up data in the shape the autorun handles. Exit 2 on a
call the autorun does not make.
"""

import os
import sys
import time

ME = "stand-in (T-12b step 14 try, not the guest's)"


def die(msg):
    sys.stderr.write("%s %s: %s\n" % (os.path.basename(sys.argv[0]), ME, msg))
    sys.exit(2)


def mark():
    return os.path.join(os.environ.get("STAND_IN_D", "/nonexistent"), "slain")


def runner(args):
    keys = ["--simd", "--controller", "--scenario", "--label", "--out"]
    if len(args) < 10 or args[0:10:2] != keys:
        die("unexpected arguments %r" % args)
    v = dict(zip(args[0:10:2], args[1:10:2]))
    extra = args[10:]
    if extra not in ([], ["--fault", "F2", "--at-tick", "250"], ["--fault", "F3", "--at-tick", "250"]) and \
            not (len(extra) == 2 and extra[0] == "--hog" and os.path.isfile(extra[1])):
        die("unexpected extra arguments %r" % extra)
    label, out = v["--label"], v["--out"]
    if not os.path.isfile(v["--scenario"]) or not os.path.isfile(v["--controller"]) or not os.path.isdir(out):
        die("a named file or folder is missing: %r" % args)
    print("=== CRASHLAB BEGIN runner.%s" % label)
    print("STAND_IN_RUNNER %s argv=%s" % (ME, " ".join(a.replace(os.environ.get("STAND_IN_D", "\0"), "<D>")
                                                         for a in args)))
    sys.stdout.flush()
    rc = 1 if os.environ.get("STAND_IN_FAIL") == label else 0
    end = "=== CRASHLAB END simd.%s rc=0\n" % label
    if label == "c7-cut":
        if os.environ.get("STAND_IN_CUT_EARLY"):
            rc = 0
        else:
            for _ in range(80):
                if os.path.exists(mark()):
                    break
                time.sleep(0.1)
            rc, end = 1, ""
    with open(os.path.join(out, "simd.%s.trace" % label), "w", encoding="ascii") as f:
        f.write("=== CRASHLAB BEGIN simd.%s\nSTAND_IN_SIMD %s\n%s" % (label, ME, end))
    print("=== CRASHLAB END runner.%s rc=%d" % (label, rc))
    sys.stdout.flush()
    return rc


def pidin(args):
    if args == ["-p", "1", "arg"]:
        print("     pid Arguments (%s)" % ME)
        print("       1 procnto-smp-instr")
        return 0
    if args == ["info"]:
        print("CPU:X86_64 (%s)" % ME)
        return 0
    die("unexpected arguments %r" % args)


def slay(args):
    if args == ["-p", "sshd"]:
        return 1
    if args == ["-9", "-f", "simd"]:
        with open(mark(), "w", encoding="ascii") as f:
            f.write("slain\n")
        return 0
    die("unexpected arguments %r" % args)


def shutdown(args):
    if args:
        die("unexpected arguments %r" % args)
    print("STAND_IN_SHUTDOWN %s" % ME)
    return 0


def uname(args):
    if args != ["-a"]:
        die("unexpected arguments %r" % args)
    print("QNX stand-in 8.0.0 (%s) x86_64" % ME)
    return 0


TOOLS = {"runner": runner, "pidin": pidin, "slay": slay, "shutdown": shutdown, "uname": uname}

if __name__ == "__main__":
    tool = TOOLS.get(os.path.basename(sys.argv[0]))
    if tool is None:
        die("run under one of the names " + " ".join(sorted(TOOLS)))
    sys.exit(tool(sys.argv[1:]))

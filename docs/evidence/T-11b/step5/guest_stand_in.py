#!/usr/bin/python3 -I
"""guest_stand_in.py: throwaway, not product code (T-11b step 5). Stands in for the programs that
docs/evidence/T-11b/t11b_autorun.sh runs in the guest, so that the autorun itself runs on the host under dash in
docs/evidence/T-11b/try-t11b.sh (part 5), from a copy whose /data/crashlab is a scratch folder (replaced as data). It is
T-11's docs/evidence/T-11/step4/guest_stand_in.py with the label that sleeps changed to T-11b's flood (3 s: the
autorun's memory loop samples every second). The try copies this file to each name; the name it runs under picks the
program:
  runner    the lab's runner as the autorun starts it (`runner --simd S --controller C --scenario F --label L --out D`):
            checks those ten words, prints a runner section with its argv to stdout, writes D/simd.L.trace (a simd
            section) and D/controller.L.txt (one line naming the controller), sleeps 3 s for the label `flood` (so the
            autorun's 1 s memory loop takes samples), and exits 1 for the label in STAND_IN_FAIL, else 0
  mono_ns   prints mono_ns=<the host's CLOCK_MONOTONIC in ns> (T-11b's autorun does not run it)
  pidin     `pidin -p 1 arg`, `pidin info`, `pidin -P <pid> -F %a %n` (a header line, then <pid> runner and <pid+1>
            simd, as made-up lines: the real format is UNVERIFIED until the block; with STAND_IN_NO_SIMD set, no simd
            line) and `pidin -p <pid> mem` (one made-up line); anything else exit 2
  slay      `slay -p sshd`: prints nothing, exit 1 (no sshd)
  shutdown  prints one marker line, exit 0
  uname     `uname -a`: prints one made-up line
Nothing here is a QNX program or its output; every line is made-up data in the shape the autorun handles. Exit 2 on a
call the autorun does not make.
"""

import os
import sys
import time

ME = "stand-in (T-11b step 5 try, not the guest's)"


def die(msg):
    sys.stderr.write("%s %s: %s\n" % (os.path.basename(sys.argv[0]), ME, msg))
    sys.exit(2)


def runner(args):
    keys = ["--simd", "--controller", "--scenario", "--label", "--out"]
    if len(args) != 10 or args[0::2] != keys:
        die("unexpected arguments %r" % args)
    v = dict(zip(args[0::2], args[1::2]))
    label, out = v["--label"], v["--out"]
    if not os.path.isfile(v["--scenario"]) or not os.path.isfile(v["--controller"]) or not os.path.isdir(out):
        die("a named file or folder is missing: %r" % args)
    print("=== CRASHLAB BEGIN runner.%s" % label)
    print("STAND_IN_RUNNER %s argv=%s" % (ME, " ".join(a.replace(os.environ.get("STAND_IN_D", "\0"), "<D>")
                                                         for a in args)))
    with open(os.path.join(out, "simd.%s.trace" % label), "w", encoding="ascii") as f:
        f.write("=== CRASHLAB BEGIN simd.%s\nSTAND_IN_SIMD %s\n=== CRASHLAB END simd.%s rc=0\n" % (label, ME, label))
    with open(os.path.join(out, "controller.%s.txt" % label), "w", encoding="ascii") as f:
        f.write("STAND_IN_CONTROLLER %s %s\n" % (os.path.basename(v["--controller"]), label))
    if label == "flood":
        time.sleep(3)
    rc = 1 if os.environ.get("STAND_IN_FAIL") == label else 0
    print("=== CRASHLAB END runner.%s rc=%d" % (label, rc))
    sys.stdout.flush()
    return rc


def mono_ns(args):
    if args:
        die("unexpected arguments %r" % args)
    print("mono_ns=%d" % time.monotonic_ns())
    return 0


def pidin(args):
    if args == ["-p", "1", "arg"]:
        print("     pid Arguments (%s)" % ME)
        print("       1 procnto-smp-instr")
        return 0
    if args == ["info"]:
        print("CPU:X86_64 (%s)" % ME)
        return 0
    if len(args) == 4 and args[0] == "-P" and args[1].isdigit() and args[2:] == ["-F", "%a %n"]:
        p = int(args[1])
        print("     pid name (%s)" % ME)
        print("%8d data/crashlab/bin/runner" % p)
        if not os.environ.get("STAND_IN_NO_SIMD"):
            print("%8d data/crashlab/bin/simd" % (p + 1))
        return 0
    if len(args) == 3 and args[0] == "-p" and args[1].isdigit() and args[2] == "mem":
        print("     pid tid name               prio STATE       code  data        stack (%s)" % ME)
        print("%8s   1 data/crashlab/bin/simd  10r RECEIVE     64K  1234K      8192(512K)*" % args[1])
        return 0
    die("unexpected arguments %r" % args)


def slay(args):
    if args != ["-p", "sshd"]:
        die("unexpected arguments %r" % args)
    return 1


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


TOOLS = {"runner": runner, "mono_ns": mono_ns, "pidin": pidin, "slay": slay, "shutdown": shutdown, "uname": uname}

if __name__ == "__main__":
    tool = TOOLS.get(os.path.basename(sys.argv[0]))
    if tool is None:
        die("run under one of the names " + " ".join(sorted(TOOLS)))
    sys.exit(tool(sys.argv[1:]))

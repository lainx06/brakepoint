#!/usr/bin/python3 -I
"""guest_stand_in_c2.py: throwaway, not product code (T-12b, NEXT 127 item 2; R403 item 2). Stands in for the programs
that docs/evidence/T-12b/t12b_c2_autorun.sh runs in the guest, so that the autorun itself runs on the host under dash
in docs/evidence/T-12b/try-t12b-c2.sh (part 5), from a copy whose /data/crashlab is a scratch folder (replaced as
data). It is block C's docs/evidence/T-12b/step14/guest_stand_in_c.py with block C2's calls and without the cut row,
and its runner writes every file the real runner writes for a row (R403 item 2): its section to stdout, DIR/simd.L.trace
and, with --hog, DIR/hog.L.txt (target/runner/runner.c: the hog's stdout on DIR/hog.L.txt), each copied from the row's
made-up files in <STAND_IN_D>/rows/ (L.runner, L.simd, L.hog: written by docs/evidence/T-12b/c2_try_rows.py from the
host's section printer, so the try can judge every row through the readout). The try copies this file to each name;
the name it runs under picks the program:
  runner    `runner --simd S --controller C --scenario F --label L --out D [--fault F2 --at-tick 250 | --hog H]`:
            checks those words against the row's L.words file, prints L.runner to stdout, writes D/simd.L.trace from
            L.simd and, with --hog, D/hog.L.txt from L.hog; exits 1 when the label is STAND_IN_FAIL, else 0; with
            STAND_IN_NO_HOG set it writes no hog file (the try shows the readout then refuses the row)
  pidin     `pidin -p 1 arg`, `pidin info`
  slay      `slay -p sshd`: prints nothing, exit 1 (no sshd)
  shutdown  prints one marker line, exit 0
  uname     `uname -a`: prints one made-up line
Nothing here is a QNX program or its output; every line is made-up data in the shape the autorun handles. Exit 2 on a
call the autorun does not make.
"""

import os
import sys

ME = "stand-in (T-12b block C2 try, not the guest's)"


def die(msg):
    sys.stderr.write("%s %s: %s\n" % (os.path.basename(sys.argv[0]), ME, msg))
    sys.exit(2)


def row_file(label, kind):
    return os.path.join(os.environ.get("STAND_IN_D", "/nonexistent"), "rows", "%s.%s" % (label, kind))


def read(path):
    try:
        with open(path, encoding="latin-1") as f:
            return f.read()
    except OSError:
        die("no made-up file %s" % path)


def runner(args):
    keys = ["--simd", "--controller", "--scenario", "--label", "--out"]
    if len(args) < 10 or args[0:10:2] != keys:
        die("unexpected arguments %r" % args)
    v = dict(zip(args[0:10:2], args[1:10:2]))
    extra = args[10:]
    label, out = v["--label"], v["--out"]
    if not os.path.isfile(v["--scenario"]) or not os.path.isfile(v["--controller"]) or not os.path.isdir(out):
        die("a named file or folder is missing: %r" % args)
    d = os.environ.get("STAND_IN_D", "\0")
    words = " ".join([os.path.basename(v["--controller"]), v["--scenario"].replace(d, "<D>")] +
                     [a.replace(d, "<D>") for a in extra])
    want = read(row_file(label, "words")).strip()
    if words != want:
        die("row %s: words %r, the made-up row's %r" % (label, words, want))
    sys.stdout.write(read(row_file(label, "runner")))
    sys.stdout.flush()
    with open(os.path.join(out, "simd.%s.trace" % label), "w", encoding="latin-1") as f:
        f.write(read(row_file(label, "simd")))
    if extra[:1] == ["--hog"] and not os.environ.get("STAND_IN_NO_HOG"):
        with open(os.path.join(out, "hog.%s.txt" % label), "w", encoding="latin-1") as f:
            f.write(read(row_file(label, "hog")))
    return 1 if os.environ.get("STAND_IN_FAIL") == label else 0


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

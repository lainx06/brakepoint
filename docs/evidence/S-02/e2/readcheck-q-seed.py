#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186). The seed try of e2/readcheck-q.py: each check seen to fail once.

Copies readcheck-q.py's inputs into build/s02/q2/seed/<case>/ (the serial logs as symbolic links to the run folders'
files, but in case p06, where a short copy stands in), plants one fault per case, as data (str.replace on the copy),
and runs readcheck-q.py on the copy (--scratch, --log) with an environment built for it (PATH, LC_ALL, HOME). Each
case names the exact set of checks that must FAIL (c00, the unplanted copy: none, readcheck=PASS); a case is as
expected only if the FAIL set is that set, the last line says readcheck=FAIL (PASS for c00) and the exit status is 1
(0 for c00). Reads only the inputs; writes only under build/s02/q2/seed/ (refused if it exists). Not a record of the
build or the boots. Prints one line per case and seed=PASS or seed=FAIL last.
Usage (repository root): python3 -I -B docs/evidence/S-02/e2/readcheck-q-seed.py
"""

import os
import re
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
SRC = os.path.join(HOME, "s02-scratch", "q2")
BLOCK = "build/run-block/76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f-20261128T231242Z"
OUT = "build/s02/q2/seed"
HANG, CRASH = "e2-hang-20261128T231242Z", "e2-crash-20261128T231526Z"
RUNFILES = ("run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt")
REC = "q2/records/build-q2.txt"
LOG = "rb.log"


def run_path(name, f):
    return "q2/runs/%s/%s" % (name, f)


def step(f):
    return "q2/records/build-q2-logs/" + f


def sub(old, new, count=1):
    """A plant: replace `old` by `new` in the file's text, `count` times exactly (refused otherwise)."""
    def f(text):
        if text.count(old) != count:
            raise SystemExit("seed: STOPPED: a plant's text is found %d times, not %d: %r" % (
                text.count(old), count, old))
        return text.replace(old, new)
    return f


def line_sub(prefix, old, new):
    """Replace `old` by `new` only in the one line that starts with `prefix`."""
    def f(text):
        lines = text.split("\n")
        hit = [i for i, l in enumerate(lines) if l.startswith(prefix)]
        if len(hit) != 1 or lines[hit[0]].count(old) != 1:
            raise SystemExit("seed: STOPPED: plant line %r found %d times" % (prefix, len(hit)))
        lines[hit[0]] = lines[hit[0]].replace(old, new)
        return "\n".join(lines)
    return f


SMP = "-smp 2 "
MON_HANG = "unix:~/s02-scratch/q2/runs/%s/mon.sock" % HANG
MCTL_CRASH = "matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_crash.c NAME=e2-crash)"
CASES = [
    ("c00", "no plant", [], set()),
    ("p01", "build record: one byte added at its end", [(REC, lambda t: t + "\n")], {"build"}),
    ("p02", "log: block exit=1", [(LOG, sub("run-block: block exit=0", "run-block: block exit=1"))], {"log_exit"}),
    ("p03", "log: run-time check line counts 741 execs",
     [(LOG, line_sub("run-block: run-time check: PASS (", "execs checked: 742;", "execs checked: 741;"))],
     {"log_guard"}),
    ("p04", "log: the crash boot's line serial_bytes+1",
     [(LOG, line_sub("e2-run: e2-crash: qemu_rc=", "serial_bytes=11555434", "serial_bytes=11555435"))],
     {"e2run_crash"}),
    ("p05", "hang run.txt: ctrl=e2-crash", [(run_path(HANG, "run.txt"), sub("ctrl=e2-hang\n", "ctrl=e2-crash\n"))],
     {"runtxt_hang"}),
    ("p06", "hang serial.log: its first 4096 bytes only", [("serial-short", None)], {"serial_hang"}),
    ("p07", "hang qemu-word-diff.txt: one line added",
     [(run_path(HANG, "qemu-word-diff.txt"), lambda t: t + "x\n")], {"worddiff_file_hang"}),
    ("p08", "crash ref-qemu.txt: -smp 3", [(run_path(CRASH, "ref-qemu.txt"), sub(SMP, "-smp 3 "))],
     {"ref_crash", "worddiff_crash"}),
    ("p09", "hang qemu-line.txt (not run.txt): -smp 1", [(run_path(HANG, "qemu-line.txt"), sub(SMP, "-smp 1 "))],
     {"qemu_line_hang", "worddiff_hang"}),
    ("p10", "hang qemu-line.txt and run.txt: -smp 1 (a sixth word differs)",
     [(run_path(HANG, "qemu-line.txt"), sub(SMP, "-smp 1 ")), (run_path(HANG, "run.txt"), sub(SMP, "-smp 1 "))],
     {"worddiff_hang"}),
    ("p11", "hang qemu-line.txt and run.txt: -monitor path in another run folder",
     [(run_path(HANG, "qemu-line.txt"), sub(MON_HANG, MON_HANG.replace("231242Z", "000000Z"))),
      (run_path(HANG, "run.txt"), sub(MON_HANG, MON_HANG.replace("231242Z", "000000Z")))],
     {"worddiff_hang"}),
    ("p12", "build record: crash's matrix-ctl command runs make matrix",
     [(REC, sub(MCTL_CRASH, "matrix CTRL=docs/evidence/S-02/scratch/e2_crash.c NAME=e2-crash)"))],
     {"build", "no_make_matrix", "make_steps_crash"}),
    ("p13", "build record: hang's target and matrix-ctl commands swapped",
     [(REC, lambda t: swap_lines(t, "cmd make-target-hang: ", "cmd make-matrix-ctl-hang: "))],
     {"build", "make_steps_hang"}),
    ("p14", "build record: rc make-matrix-ctl-hang=2",
     [(REC, sub("rc make-matrix-ctl-hang=0\n", "rc make-matrix-ctl-hang=2\n"))], {"build", "make_steps_hang"}),
    ("p15", "hang matrix-ctl step log: no matrix_ctl_elf_check=ok line",
     [(step("make-matrix-ctl-hang.txt"), sub("matrix_ctl_elf_check=ok\n", ""))], {"matrix_ctl_hang"}),
    ("p16", "crash matrix-ctl step log: checker_v7_changed_files=1",
     [(step("make-matrix-ctl-crash.txt"), sub("checker_v7_changed_files=0", "checker_v7_changed_files=1"))],
     {"matrix_ctl_crash"}),
    ("p17", "hang matrix-ctl step log: another binary hash",
     [(step("make-matrix-ctl-hang.txt"), sub("matrix_ctl_bin_sha256=4825", "matrix_ctl_bin_sha256=0825"))],
     {"matrix_ctl_hang"}),
    ("p18", "crash qemu-line.txt removed", [(run_path(CRASH, "qemu-line.txt"), "remove")], {"inputs"}),
    ("p19", "log: the block summary says crash exit=1",
     [(LOG, sub("e2-run hang exit=0 crash exit=0\n", "e2-run hang exit=0 crash exit=1\n"))], {"log_summary"}),
]


def swap_lines(text, a, b):
    lines = text.split("\n")
    ia = [i for i, l in enumerate(lines) if l.startswith(a)]
    ib = [i for i, l in enumerate(lines) if l.startswith(b)]
    if len(ia) != 1 or len(ib) != 1:
        raise SystemExit("seed: STOPPED: swap lines not found once")
    lines[ia[0]], lines[ib[0]] = lines[ib[0]], lines[ia[0]]
    return "\n".join(lines)


def copy_inputs(case_dir):
    os.makedirs(os.path.join(case_dir, "q2", "records", "build-q2-logs"))
    shutil.copyfile(os.path.join(SRC, "records", "build-q2.txt"), os.path.join(case_dir, REC))
    for f in sorted(os.listdir(os.path.join(SRC, "records", "build-q2-logs"))):
        shutil.copyfile(os.path.join(SRC, "records", "build-q2-logs", f), os.path.join(case_dir, step(f)))
    for name in (HANG, CRASH):
        os.makedirs(os.path.join(case_dir, "q2", "runs", name))
        for f in RUNFILES:
            shutil.copyfile(os.path.join(SRC, "runs", name, f), os.path.join(case_dir, run_path(name, f)))
        os.symlink(os.path.join(SRC, "runs", name, "serial.log"), os.path.join(case_dir, run_path(name, "serial.log")))
    shutil.copyfile(BLOCK + ".log", os.path.join(case_dir, "rb.log"))
    shutil.copyfile(BLOCK + "-guard.txt", os.path.join(case_dir, "rb-guard.txt"))


def plant(case_dir, rel, how):
    p = os.path.join(case_dir, rel)
    if rel == "serial-short":
        p = os.path.join(case_dir, run_path(HANG, "serial.log"))
        with open(os.path.join(SRC, "runs", HANG, "serial.log"), "rb") as f:
            head = f.read(4096)
        os.unlink(p)
        with open(p, "wb") as f:
            f.write(head)
        return
    if how == "remove":
        os.unlink(p)
        return
    with open(p, "rb") as f:
        text = f.read().decode("latin-1")
    with open(p, "wb") as f:
        f.write(how(text).encode("latin-1"))


def main():
    if not os.path.isfile("docs/evidence/S-02/e2/readcheck-q.py"):
        print("seed: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("seed: STOPPED: %s exists (refusing to reuse it)" % OUT)
        return 1
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME}
    ok_all = True
    for cid, what, plants, want in CASES:
        d = os.path.join(OUT, cid)
        copy_inputs(d)
        for rel, how in plants:
            plant(d, rel, how)
        p = subprocess.run([sys.executable, "-I", "-B", "docs/evidence/S-02/e2/readcheck-q.py", "--scratch",
                            os.path.join(d, "q2"), "--log", os.path.join(d, "rb")], stdin=subprocess.DEVNULL,
                           capture_output=True, env=env, timeout=300)
        out = p.stdout.decode("utf-8", "replace")
        with open(os.path.join(d, "readcheck-q.txt"), "w") as f:
            f.write(out + p.stderr.decode("utf-8", "replace"))
        fails = set(re.findall(r"^readcheck\.(\S+)=FAIL ", out, re.M))
        last = out.rstrip("\n").split("\n")[-1] if out else ""
        want_last = "readcheck=PASS" if not want else "readcheck=FAIL"
        want_rc = 0 if not want else 1
        ok = fails == want and last.startswith(want_last) and p.returncode == want_rc and not p.stderr
        ok_all &= ok
        print("seed %s %s: FAIL set %s (want %s); last line '%s'; exit %d: %s" % (
            cid, what, sorted(fails) or "{}", sorted(want) or "{}", last, p.returncode,
            "as expected" if ok else "NOT as expected"))
    print("seed=%s (%d cases)" % ("PASS" if ok_all else "FAIL", len(CASES)))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())

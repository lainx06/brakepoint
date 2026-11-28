#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186). NEXT 45 steps 1 and 2: the checks before E1's readout.

Read only: no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only) and stdin from /dev/null. Prints each command and its output, the home folder written as
~ (as data, by str.replace), one line per check, and readcheck=PASS or readcheck=FAIL last.
1. build: the build record ~/s02-scratch/records/build-q1.txt has the SHA-256 the owner's third build printed
   (NEXT 45): 50f2f7f1...e100e.
2. block: the block's log (build/run-block/<block sha256>-20261128T221124Z.log) says `run-block: block exit=0` and
   `run-block: run-time check: PASS`; its e1-run result line has the values the owner sent (NEXT 45); the word diff it
   printed is byte for byte the run folder's qemu-word-diff.txt; and the two command lines it compares (the run
   folder's ref-qemu.txt, the lab's, and qemu-line.txt, this run's) differ only in the run folder's prefix of the
   -drive, -kernel, -pidfile, -serial and -monitor paths (stop-q1.md section 3): the same number of words, exactly
   five words differ, each after one of those five options, and each equal after the one prefix swap
   `build/run/lab-20261119T173829Z/` -> `~/s02-scratch/runs/e1-20261128T221125Z/` (e1-run.sh writes the home folder
   as ~, its line 88).
3. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the three raw listings build-q1.sh read (clone, trial, e1, under
   ~/s02-scratch/records/build-q1-logs/), each first shown to exist and be non-empty. As data, not decisive: each raw
   listing against the copy build-q1.sh's nock() made of it (cmp), and its line count.
Usage (repository root): python3 -I -B docs/evidence/S-02/e1/readcheck.py
"""

import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch")
RUN_NAME = "e1-20261128T221125Z"
RUN = os.path.join(S, "runs", RUN_NAME)
BUILD = os.path.join(S, "records", "build-q1.txt")
LOGS = os.path.join(S, "records", "build-q1-logs")
BLOCK_SHA = "6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f"
LOG = "build/run-block/%s-20261128T221124Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261128T221124Z-guard.txt" % BLOCK_SHA
BUILD_SHA = "50f2f7f10c4385e6852d2eb509e411911af733ddc7ec7bc1b8603b279e37100e"
OWNER_E1_RUN = {"qemu_rc": "0", "stop_how": "guest",
                "serial_sha256": "8defca8d49bd9e3d656a660769560d962995720efaf242d32ae01419e01e29bd",
                "serial_bytes": "303905", "done_lines": "1"}
OLD_PREFIX = "build/run/lab-20261119T173829Z/"
NEW_PREFIX = "~/s02-scratch/runs/%s/" % RUN_NAME
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv):
    """Print the command, run it, print its output and exit status; return (rc, stdout text)."""
    print("$ " + " ".join(t(a) if " " not in a else "'%s'" % t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    out = p.stdout.decode("utf-8", "replace")
    for line in (out + p.stderr.decode("utf-8", "replace")).splitlines():
        print("  " + t(line))
    print("  (exit %d)" % p.returncode)
    return p.returncode, out


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def check(name, ok, detail):
    results.append(ok)
    print("readcheck.%s=%s %s" % (name, "PASS" if ok else "FAIL", detail))


def main():
    me = read(os.path.realpath(__file__))
    print("readcheck: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    inputs = [BUILD, LOG, GUARD] + [os.path.join(RUN, f) for f in (
        "run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt")] + [
        os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n in ("clone", "trial", "e1")]
    missing = [t(p) for p in inputs if not read(p)]
    check("inputs", not missing, "every input exists and is non-empty" if not missing else "missing or empty: %s" %
          ", ".join(missing))
    if missing:
        print("readcheck=FAIL")
        return 1
    run(["/usr/bin/sha256sum"] + inputs)
    run(["/usr/bin/stat", "-c", "%s %n"] + inputs)

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0] if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 45: %s" % (got, BUILD_SHA))

    # 2. the block's log
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    res = [l for l in lines if l.startswith("e1-run: qemu_rc=")]
    kv = dict(w.split("=", 1) for w in res[0][len("e1-run: "):].split()) if len(res) == 1 else {}
    check("e1run", kv == OWNER_E1_RUN, "the log's e1-run line: %s; the owner's (NEXT 45): %s" % (
        t(res[0]).strip() if len(res) == 1 else "%d lines" % len(res),
        " ".join("%s=%s" % i for i in OWNER_E1_RUN.items())))
    try:
        a = next(i for i, l in enumerate(lines) if l.endswith("word diff (R223):"))
        b = next(i for i, l in enumerate(lines) if i > a and l.startswith("e1-run: running QEMU"))
        printed = "\n".join(lines[a + 1:b]) + "\n"
    except StopIteration:
        printed = None
    wd = read(os.path.join(RUN, "qemu-word-diff.txt")).decode("utf-8", "replace")
    check("worddiff_file", printed == wd, "the word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" %
          ("equals" if printed == wd else "differs from", len(wd)))
    ref = read(os.path.join(RUN, "ref-qemu.txt")).decode("utf-8", "replace")
    mine = read(os.path.join(RUN, "qemu-line.txt")).decode("utf-8", "replace")
    runtxt = read(os.path.join(RUN, "run.txt")).decode("utf-8", "replace")
    ql = [l[len("qemu_line="):] for l in runtxt.split("\n") if l.startswith("qemu_line=")]
    check("qemu_line", ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
          "qemu-line.txt is run.txt's one qemu_line= value" if ql == [mine.rstrip("\n")] else "it is not")
    rw, mw = ref.split(), mine.split()
    diffs = [(i, rw[i], mw[i]) for i in range(min(len(rw), len(mw))) if rw[i] != mw[i]]
    for i, x, y in diffs:
        print("  word %d after %s: %s -> %s" % (i, rw[i - 1], t(x), t(y)))
    after = [rw[i - 1] for i, _, _ in diffs]
    swap_ok = all(x.count(OLD_PREFIX) == 1 and y.count(NEW_PREFIX) == 1 and x.replace(OLD_PREFIX, NEW_PREFIX) == y
                  for _, x, y in diffs)
    ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(OLD_PREFIX, NEW_PREFIX) == mine
    check("worddiff", ok, "words %d and %d; %d differ, after %s; each only by the prefix %s -> %s: %s" % (
        len(rw), len(mw), len(diffs), " ".join(after), OLD_PREFIX, NEW_PREFIX, "yes" if swap_ok else "no"))
    for opt in ("sleep=", "-icount"):
        print("  data: %r in this run's line: %d" % (opt, mine.count(opt)))

    # 3. R307's read check
    rc, out = run(["/usr/bin/grep", "^trial_ifs_checksums ", BUILD])
    tl = out.split("\n")[0] if out else ""
    check("checksums_record", out.count("\n") == 1 and tl.startswith("trial_ifs_checksums clone=[] trial=[] "),
          "the build record's line: %s" % t(tl))
    for n in ("clone", "trial", "e1"):
        raw = os.path.join(LOGS, "dumpifs-list-%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        check("checksums_%s" % n, out.strip() == "0", "grep -c '^Checksums:' of %s printed %s" % (
            t(raw), out.strip() or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, "trial-cmp", "list-%s.txt" % n)])
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

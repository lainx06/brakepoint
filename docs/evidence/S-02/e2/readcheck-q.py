#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186). NEXT 46 step 1: the checks on E2q's build and block records.

Read only: no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only) and stdin from /dev/null. Prints each command and its output, the home folder written as
~ (as data, by str.replace), one line per check, and readcheck=PASS or readcheck=FAIL last.
1. build: the build record <scratch>/records/build-q2.txt has the SHA-256 the owner's step B printed (NEXT 46):
   5be72238...b402c.
2. block: the block's log (build/run-block/<block sha256>-20261128T231242Z.log) has one `run-block: block exit=0` line,
   one `run-block: run-time check: PASS (...)` line holding the owner's counts (execs checked 742, pinned QEMU programs
   traced 4), and one `== block-q2 summary: e2-run hang exit=0 crash exit=0` line. For each of the two boots (hang,
   crash): the log's one `e2-run: e2-<n>: qemu_rc=` line has the five values the owner sent (NEXT 46), and so has the
   run folder's run.txt (with run= and ctrl= its own); serial.log's SHA-256 and size are run.txt's; the word diff the
   log printed for that boot is byte for byte the run folder's qemu-word-diff.txt; ref-qemu.txt is line 3 of
   docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/commands.txt as committed at HEAD; qemu-line.txt is
   run.txt's one qemu_line= value; and the two lines differ only in the run folder's prefix of the -drive, -kernel,
   -pidfile, -serial and -monitor paths (stop-q2.md section 3): the same number of words, exactly five words differ,
   each after one of those five options, and each equal after the one prefix swap
   `build/run/matrix-logblock-20261119T175705Z/` -> `~/s02-scratch/q2/runs/<run>/` (e2-run.sh writes the home folder
   as ~).
3. matrix-ctl alone (stop-q2.md section 5's first UNVERIFIED item): in the build record, each clone's make commands
   are exactly, in this order, `make target`, `make matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_<n>.c NAME=e2-<n>`
   and `make image PROFILE=matrix`, each its own command with rc 0, and no command of the record runs a make target
   `matrix`; and that matrix-ctl step's log names the controller it built (the QCC line, matrix_ctl_name=e2-<n>,
   matrix_ctl_src=docs/evidence/S-02/scratch/e2_<n>.c, matrix_ctl_src_sha256= the SHA-256 of that file's blob at the
   record's commit, matrix_ctl_bin_sha256= the record's e2_<n>_bin_sha256 file value, matrix_ctl_elf_check=ok) and
   holds the freeze check's lines lab_freeze=none and checker_v7_changed_files=0.
Usage (repository root): python3 -I -B docs/evidence/S-02/e2/readcheck-q.py [--scratch DIR] [--log PREFIX]
  --scratch (default ~/s02-scratch/q2) and --log (default build/run-block/<block sha256>-20261128T231242Z) exist for
  the seed try on planted copies (e2/readcheck-q-seed.sh); the record uses the defaults.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
BLOCK_SHA = "76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f"
BUILD_SHA = "5be7223839be2d5592f3be0b178f5f84ba253a87b8dc5c4bbaf98e725b8b402c"
OWNER = {
    "hang": ("e2-hang-20261128T231242Z", {
        "qemu_rc": "0", "stop_how": "guest",
        "serial_sha256": "c1fff789f863334bd2afab055f4522be6cafdb651578fed226c4f2101a035da4",
        "serial_bytes": "13660004", "done_lines": "1"}),
    "crash": ("e2-crash-20261128T231526Z", {
        "qemu_rc": "0", "stop_how": "guest",
        "serial_sha256": "8cd813c9d0bd5e7cdbede786be77055123f8e3dcacf198a3bb39acc623a00e25",
        "serial_bytes": "11555434", "done_lines": "1"}),
}
OWNER_GUARD = ("execs checked: 742;", "pinned QEMU programs traced (locks/host-tools.lock): 4;")
SUMMARY = "== block-q2 summary: e2-run hang exit=0 crash exit=0"
REF_PATH = "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/commands.txt"
OLD_PREFIX = "build/run/matrix-logblock-20261119T175705Z/"
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
MAKE = "~/qnx800/host/linux/x86_64/usr/bin/make"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv, show=True):
    """Print the command, run it, print its output and exit status; return (rc, stdout bytes)."""
    print("$ " + " ".join(t(a) if " " not in a else "'%s'" % t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    if show:
        for line in (p.stdout + p.stderr).decode("utf-8", "replace").splitlines():
            print("  " + t(line))
    print("  (exit %d)" % p.returncode)
    return p.returncode, p.stdout


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(name, ok, detail):
    results.append(ok)
    print("readcheck.%s=%s %s" % (name, "PASS" if ok else "FAIL", detail))


def kvs(text):
    return dict(l.split("=", 1) for l in text.split("\n") if re.match(r"^[a-z_0-9]+=", l))


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--scratch", default=os.path.join(HOME, "s02-scratch", "q2"))
    ap.add_argument("--log", default="build/run-block/%s-20261128T231242Z" % BLOCK_SHA)
    a = ap.parse_args(argv)
    S = a.scratch
    build_path = os.path.join(S, "records", "build-q2.txt")
    logs = os.path.join(S, "records", "build-q2-logs")
    log_path, guard_path = a.log + ".log", a.log + "-guard.txt"
    me = read(os.path.realpath(__file__))
    print("readcheck-q: script sha256=%s; HOME written as ~" % sha(me))
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    runs = {n: os.path.join(S, "runs", OWNER[n][0]) for n in OWNER}
    inputs = [build_path, log_path, guard_path]
    for n in OWNER:
        inputs += [os.path.join(runs[n], f) for f in ("run.txt", "ref-qemu.txt", "qemu-line.txt",
                                                      "qemu-word-diff.txt", "serial.log")]
        inputs += [os.path.join(logs, "make-%s-%s.txt" % (s, n)) for s in ("target", "matrix-ctl", "image")]
    missing = [t(p) for p in inputs if not read(p)]
    check("inputs", not missing, "every input (%d) exists and is non-empty" % len(inputs) if not missing else
          "missing or empty: %s" % ", ".join(missing))
    if missing:
        print("readcheck=FAIL")
        return 1
    run(["/usr/bin/sha256sum"] + inputs)
    run(["/usr/bin/stat", "-c", "%s %n"] + inputs)
    print("  data: the other step logs (clone, checkout), size in bytes:")
    for f in sorted(os.listdir(logs)):
        if not f.startswith("make-"):
            print("    %s %d" % (f, os.path.getsize(os.path.join(logs, f))))

    # 1. the build record
    build = read(build_path)
    check("build", sha(build) == BUILD_SHA, "the build record's sha256 %s; the owner's (NEXT 46): %s" % (
        sha(build), BUILD_SHA))
    btext = build.decode("utf-8", "replace")

    # 2. the block's log and the two boots
    log = read(log_path).decode("utf-8", "replace")
    lines = log.split("\n")
    n1 = [l for l in lines if l == "run-block: block exit=0"]
    check("log_exit", len(n1) == 1, "%d line(s) 'run-block: block exit=0'" % len(n1))
    n2 = [l for l in lines if l.startswith("run-block: run-time check: PASS (")]
    ok = len(n2) == 1 and all(x in n2[0] for x in OWNER_GUARD)
    check("log_guard", ok, "%d line(s) 'run-block: run-time check: PASS (...'; holds %s: %s" % (
        len(n2), " and ".join("'%s'" % x for x in OWNER_GUARD), "yes" if ok else "no"))
    n3 = [l for l in lines if l == SUMMARY]
    check("log_summary", len(n3) == 1, "%d line(s) '%s'" % (len(n3), SUMMARY))
    head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:" + REF_PATH], show=False)[1]
    ref_line = head.decode("utf-8", "replace").split("\n")[2] + "\n" if head.count(b"\n") >= 3 else None
    print("  data: %s at HEAD, line 3: %d bytes" % (REF_PATH, len(ref_line or "")))
    for n in OWNER:
        name, want = OWNER[n]
        rd = runs[n]
        tag = "e2-run: e2-%s: " % n
        res = [l for l in lines if l.startswith(tag + "qemu_rc=")]
        kv = dict(w.split("=", 1) for w in res[0][len(tag):].split()) if len(res) == 1 else {}
        check("e2run_%s" % n, kv == want, "the log's line: %s; the owner's (NEXT 46): %s" % (
            t(res[0]).strip() if len(res) == 1 else "%d lines" % len(res),
            " ".join("%s=%s" % i for i in want.items())))
        runtxt = read(os.path.join(rd, "run.txt")).decode("utf-8", "replace")
        rk = kvs(runtxt)
        got = {k: rk.get(k) for k in want}
        ok = got == want and rk.get("run") == name and rk.get("ctrl") == "e2-" + n
        check("runtxt_%s" % n, ok, "run.txt: run=%s ctrl=%s %s" % (rk.get("run"), rk.get("ctrl"), " ".join(
            "%s=%s" % i for i in got.items())))
        serial = read(os.path.join(rd, "serial.log"))
        ok = sha(serial) == rk.get("serial_sha256") and str(len(serial)) == rk.get("serial_bytes")
        check("serial_%s" % n, ok, "serial.log sha256=%s bytes=%d; run.txt: %s %s" % (
            sha(serial), len(serial), rk.get("serial_sha256"), rk.get("serial_bytes")))
        try:
            s = next(i for i, l in enumerate(lines) if l.startswith(tag) and l.endswith("word diff (R223):"))
            e = next(i for i, l in enumerate(lines) if i > s and l.startswith(tag + "running QEMU"))
            printed = "\n".join(lines[s + 1:e]) + "\n"
        except StopIteration:
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%s" % n, printed == wd, "the word diff in the log %s the run folder's "
              "qemu-word-diff.txt (%d bytes)" % ("equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        check("ref_%s" % n, ref_line is not None and ref == ref_line,
              "ref-qemu.txt %s line 3 of %s at HEAD" % ("is" if ref == ref_line else "is not", REF_PATH))
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        ql = [l[len("qemu_line="):] for l in runtxt.split("\n") if l.startswith("qemu_line=")]
        ok = ql == [mine.rstrip("\n")] and mine.count("\n") == 1
        check("qemu_line_%s" % n, ok, "qemu-line.txt %s run.txt's one qemu_line= value" % ("is" if ok else "is not"))
        new_prefix = "~/s02-scratch/q2/runs/%s/" % name
        rw, mw = ref.split(), mine.split()
        diffs = [(i, rw[i], mw[i]) for i in range(min(len(rw), len(mw))) if rw[i] != mw[i]]
        for i, x, y in diffs:
            print("  word %d after %s: %s -> %s" % (i, rw[i - 1], t(x), t(y)))
        after = [rw[i - 1] for i, _, _ in diffs]
        swap_ok = all(x.count(OLD_PREFIX) == 1 and y.count(new_prefix) == 1 and
                      x.replace(OLD_PREFIX, new_prefix) == y for _, x, y in diffs)
        ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(OLD_PREFIX, new_prefix) == mine
        check("worddiff_%s" % n, ok, "words %d and %d; %d differ, after %s; each only by the prefix %s -> %s: %s" % (
            len(rw), len(mw), len(diffs), " ".join(after), OLD_PREFIX, new_prefix, "yes" if swap_ok else "no"))
        for opt in ("sleep=", "-icount"):
            print("  data: %r in this run's line: %d" % (opt, mine.count(opt)))

    # 3. matrix-ctl run alone, outside make matrix
    cmds = [l for l in btext.split("\n") if l.startswith("cmd ")]
    rcs = dict(re.match(r"^rc ([a-z0-9-]+)=(.*)$", l).groups() for l in btext.split("\n")
               if re.match(r"^rc [a-z0-9-]+=", l))
    targets = []
    for l in cmds:
        m = re.match(r"^cmd [a-z0-9-]+: \(cd \S+ && \[env:sdp\] (\S+) (.*)\)$", l)
        if m and m.group(1) == MAKE:
            targets.append(m.group(2).split()[0] if m.group(2).split() else "")
    print("  data: the record's make targets, in order: %s" % " ".join(targets))
    check("no_make_matrix", targets and "matrix" not in targets and set(targets) == {"target", "matrix-ctl", "image"},
          "the record runs make targets %s; none is 'matrix'" % sorted(set(targets)))
    commit = kvs(btext).get("commit", "")
    for n in OWNER:
        want_cmds = ["cmd make-target-%s: (cd ~/s02-scratch/q2/%s/clone && [env:sdp] %s target)" % (n, n, MAKE),
                     "cmd make-matrix-ctl-%s: (cd ~/s02-scratch/q2/%s/clone && [env:sdp] %s matrix-ctl "
                     "CTRL=docs/evidence/S-02/scratch/e2_%s.c NAME=e2-%s)" % (n, n, MAKE, n, n),
                     "cmd make-image-%s: (cd ~/s02-scratch/q2/%s/clone && [env:sdp] %s image PROFILE=matrix)" % (
                         n, n, MAKE)]
        mine = [l for l in cmds if l.startswith("cmd make-") and l.endswith(")") and
                re.match(r"^cmd make-[a-z-]+-%s: " % n, l)]
        rc_ok = all(rcs.get("make-%s-%s" % (s, n)) == "0" for s in ("target", "matrix-ctl", "image"))
        check("make_steps_%s" % n, mine == want_cmds and rc_ok,
              "the record's %s make commands are target, matrix-ctl CTRL=... NAME=e2-%s, image PROFILE=matrix, "
              "in that order, each its own command: %s; rc 0 each: %s" % (n, n, "yes" if mine == want_cmds else
                                                                         "no (%s)" % mine, "yes" if rc_ok else "no"))
        steplog = read(os.path.join(logs, "make-matrix-ctl-%s.txt" % n)).decode("utf-8", "replace")
        sl = steplog.split("\n")
        sk = kvs(steplog)
        rc, src = run(["/usr/bin/git", "cat-file", "blob", "%s:docs/evidence/S-02/scratch/e2_%s.c" % (commit, n)],
                      show=False)
        bins = [l for l in btext.split("\n") if l.startswith("e2_%s_bin_sha256 " % n)]
        binfile = dict(w.split("=", 1) for w in bins[0].split()[1:]).get("file") if len(bins) == 1 else None
        want = {"matrix_ctl_name": "e2-" + n, "matrix_ctl_src": "docs/evidence/S-02/scratch/e2_%s.c" % n,
                "matrix_ctl_src_sha256": sha(src) if rc == 0 else "no blob",
                "matrix_ctl_bin_sha256": binfile or "none in the record", "matrix_ctl_elf_check": "ok",
                "lab_freeze": "none", "checker_v7_changed_files": "0"}
        got = {k: sk.get(k) for k in want}
        qcc = "QCC docs/evidence/S-02/scratch/e2_%s.c -> build/target/x86_64/e2-%s" % (n, n)
        ok = got == want and sl.count(qcc) == 1
        check("matrix_ctl_%s" % n, ok, "make-matrix-ctl-%s.txt: '%s' %d time(s); %s" % (
            n, qcc, sl.count(qcc), " ".join("%s=%s%s" % (k, got[k], "" if got[k] == want[k] else
                                                          " (want %s)" % want[k]) for k in want)))
        img = read(os.path.join(logs, "make-image-%s.txt" % n)).decode("utf-8", "replace").rstrip("\n").split("\n")
        print("  data: make-image-%s.txt last line: %s" % (n, t(img[-1])))
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

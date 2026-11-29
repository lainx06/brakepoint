#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186). NEXT 47 step 1: the read checks of R309 Q-Q1d-2 before E1's second
readout (run 2, after the e1_srv attach-order fix approved by R309).

Read only: no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only) and stdin from /dev/null. Prints each command and its output, the home folder written as
~ (as data, by str.replace), one line per check, and readcheck=PASS or readcheck=FAIL last. It is e1/readcheck.py (the
first run's, 81ad7168...) with the second run's values, and with sections 0, 4 and 5 added (stricter, R309 Q-Q1d-2).
0. the owner's step B lines (NEXT 47) as the record holds them: commit=46591ec..., one trial=SAME line, build_q1=OK
   as the last line.
1. build: the build record ~/s02-scratch/records/build-q1.txt has the SHA-256 the owner's fourth build printed
   (NEXT 47): ff671f60...0f1.
2. block: the block's log (build/run-block/<block sha256>-20261129T171737Z.log) says `run-block: block exit=0` and
   `run-block: run-time check: PASS` with the owner's `execs checked: 127`; its e1-run result line has the values the
   owner sent (NEXT 47); the word diff it printed is byte for byte the run folder's qemu-word-diff.txt; and the two
   command lines it compares (the run folder's ref-qemu.txt, the lab's, and qemu-line.txt, this run's) differ only in
   the run folder's prefix of the -drive, -kernel, -pidfile, -serial and -monitor paths (stop-q1.md section 3): the
   same number of words, exactly five words differ, each after one of those five options, and each equal after the
   one prefix swap `build/run/lab-20261119T173829Z/` -> `~/s02-scratch/runs/e1-20261129T171737Z/`.
3. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the three raw listings build-q1.sh read (clone, trial, e1, under
   ~/s02-scratch/records/build-q1-logs/), each first shown to exist and be non-empty. As data, not decisive: each raw
   listing against the copy build-q1.sh's nock() made of it (cmp), and its line count.
4. R309 Q-Q1d-2's tie of the sources to commits: the build record's `file e1_srv_src` line has the SHA-256 and size of
   the blob of docs/evidence/S-02/scratch/e1_srv.c at 88626ae (593744b3..., the fix R309 approved), and its
   `e1_cli_src` and `e1_autorun_src` lines those of e1_cli.c and e1_autorun.sh at 88fa041 (e6ec4f20..., 04f55414...);
   and each of the three files is the same blob at the record's commit (the clone's) as at its named commit.
5. The first run's folders, kept (NEXT 47 step 2): ~/s02-scratch-try3/records/build-q1.txt is the first run's build
   record (50f2f7f1..., e1/records/build-q1.txt) and ~/s02-scratch-try3/runs/e1-20261128T221125Z/run.txt is the first
   run's run.txt (e1/records/run.txt), each compared with the committed copy at HEAD (git cat-file, not the tree).
Usage (repository root): python3 -I -B docs/evidence/S-02/e1/run2/readcheck.py
"""

import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch")
RUN_NAME = "e1-20261129T171737Z"
RUN = os.path.join(S, "runs", RUN_NAME)
BUILD = os.path.join(S, "records", "build-q1.txt")
LOGS = os.path.join(S, "records", "build-q1-logs")
BLOCK_SHA = "6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f"
LOG = "build/run-block/%s-20261129T171737Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261129T171737Z-guard.txt" % BLOCK_SHA
BUILD_SHA = "ff671f606132ac2692976337ddfc645a8765a1d0efe9ae7c67a9952750fee0f1"
BUILD_COMMIT = "46591ec407336351f9d8d527f11c7b3514fadf34"
OWNER_EXECS = "execs checked: 127;"
OWNER_E1_RUN = {"qemu_rc": "0", "stop_how": "guest",
                "serial_sha256": "cfd975f1b607520f34b542fc090ffbb20536d72a116ebec230258719ef068b56",
                "serial_bytes": "313392", "done_lines": "1"}
OLD_PREFIX = "build/run/lab-20261119T173829Z/"
NEW_PREFIX = "~/s02-scratch/runs/%s/" % RUN_NAME
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
SCRATCH = "docs/evidence/S-02/scratch/"
TIES = [("e1_srv_src", "e1_srv.c", "88626ae", "593744b3205a1ccaf86d13b9d8670f37abdaa4ba20e5248bf0ddb83d0a3fb28d"),
        ("e1_cli_src", "e1_cli.c", "88fa041", "e6ec4f2005c2ed437e06b9697cb4accb2e3ee77bc18f378fe041a06ef6a652e7"),
        ("e1_autorun_src", "e1_autorun.sh", "88fa041",
         "04f554143177dff290427868752da1c2618020650d929714b5dc225c2a18c2ba")]
TRY3 = os.path.join(HOME, "s02-scratch-try3")
KEPT = [(os.path.join(TRY3, "records", "build-q1.txt"), "docs/evidence/S-02/e1/records/build-q1.txt"),
        (os.path.join(TRY3, "runs", "e1-20261128T221125Z", "run.txt"), "docs/evidence/S-02/e1/records/run.txt")]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv, quiet=False):
    """Print the command, run it, print its output (unless quiet) and exit status; return (rc, stdout bytes)."""
    print("$ " + " ".join(t(a) if " " not in a else "'%s'" % t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=60)
    shown = p.stderr if quiet else p.stdout + p.stderr
    for line in shown.decode("utf-8", "replace").splitlines():
        print("  " + t(line))
    if quiet:
        print("  (%d bytes of output, sha256 %s)" % (len(p.stdout), hashlib.sha256(p.stdout).hexdigest()))
    print("  (exit %d)" % p.returncode)
    return p.returncode, p.stdout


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
        os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n in ("clone", "trial", "e1")] + [k for k, _ in KEPT]
    missing = [t(p) for p in inputs if not read(p)]
    check("inputs", not missing, "every input exists and is non-empty" if not missing else "missing or empty: %s" %
          ", ".join(missing))
    if missing:
        print("readcheck=FAIL")
        return 1
    run(["/usr/bin/sha256sum"] + inputs)
    run(["/usr/bin/stat", "-c", "%s %n"] + inputs)
    build = read(BUILD).decode("utf-8", "replace")
    blines = build.split("\n")
    if blines and blines[-1] == "":
        blines.pop()

    # 0. the owner's step B lines, as the record holds them
    check("build_commit", blines.count("commit=" + BUILD_COMMIT) == 1 and
          len([l for l in blines if l.startswith("commit=")]) == 1,
          "the record's commit= line: %s" % [l for l in blines if l.startswith("commit=")])
    check("build_trial", blines.count("trial=SAME") == 1 and not [l for l in blines if l.startswith("trial=") and
                                                                  l != "trial=SAME"],
          "the record's trial= lines: %s" % [l for l in blines if l.startswith("trial=")])
    check("build_last", bool(blines) and blines[-1] == "build_q1=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 47: %s" % (got, BUILD_SHA))

    # 2. the block's log
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    check("log_execs", len(rt) == 1 and ("(" + OWNER_EXECS) in rt[0],
          "the run-time check line holds '(%s' (the owner's, NEXT 47): %s" % (OWNER_EXECS, "yes" if len(rt) == 1 and (
              "(" + OWNER_EXECS) in rt[0] else "no"))
    res = [l for l in lines if l.startswith("e1-run: qemu_rc=")]
    kv = dict(w.split("=", 1) for w in res[0][len("e1-run: "):].split()) if len(res) == 1 else {}
    check("e1run", kv == OWNER_E1_RUN, "the log's e1-run line: %s; the owner's (NEXT 47): %s" % (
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
    rb = [l[len("build_record_sha256="):] for l in runtxt.split("\n") if l.startswith("build_record_sha256=")]
    check("run_build", rb == [BUILD_SHA], "run.txt's build_record_sha256 line(s): %s" % rb)

    # 3. R307's read check
    rc, out = run(["/usr/bin/grep", "^trial_ifs_checksums ", BUILD])
    out = out.decode("utf-8", "replace")
    tl = out.split("\n")[0] if out else ""
    check("checksums_record", out.count("\n") == 1 and tl.startswith("trial_ifs_checksums clone=[] trial=[] "),
          "the build record's line: %s" % t(tl))
    for n in ("clone", "trial", "e1"):
        raw = os.path.join(LOGS, "dumpifs-list-%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        out = out.decode().strip()
        check("checksums_%s" % n, out == "0", "grep -c '^Checksums:' of %s printed %s" % (t(raw), out or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, "trial-cmp", "list-%s.txt" % n)])

    # 4. R309 Q-Q1d-2: the sources' tie to commits
    for name, fname, rev, want in TIES:
        path = SCRATCH + fname
        rec = [l for l in blines if l.startswith("file %s " % name)]
        words = rec[0].split() if len(rec) == 1 else []
        rsha = words[3][len("sha256="):] if len(words) == 5 and words[3].startswith("sha256=") else None
        rbytes = words[4][len("bytes="):] if len(words) == 5 and words[4].startswith("bytes=") else None
        rpath = words[2] if len(words) == 5 else None
        rc1, blob = run(["/usr/bin/git", "cat-file", "blob", "%s:%s" % (rev, path)], quiet=True)
        bsha = hashlib.sha256(blob).hexdigest() if rc1 == 0 else None
        rc2, at_rev = run(["/usr/bin/git", "rev-parse", "%s:%s" % (rev, path)])
        rc3, at_build = run(["/usr/bin/git", "rev-parse", "%s:%s" % (BUILD_COMMIT, path)])
        same_blob = rc2 == 0 and rc3 == 0 and at_rev.strip() == at_build.strip() and at_rev.strip() != b""
        ok = (rsha == want == bsha and rbytes == str(len(blob)) and rpath == "clone/" + path and same_blob)
        check("tie_%s" % name, ok, "record %s sha256=%s bytes=%s; %s:%s sha256=%s bytes=%d; blob at %s %s at %s %s" % (
            rpath, rsha, rbytes, rev, fname, bsha, len(blob), rev, at_rev.decode().strip(), BUILD_COMMIT[:7],
            at_build.decode().strip()))
    rc, old = run(["/usr/bin/git", "cat-file", "blob", "88fa041:%se1_srv.c" % SCRATCH], quiet=True)
    print("  data: e1_srv.c at 88fa041 sha256=%s (the first run's source; differs from 88626ae's: %s)" % (
        hashlib.sha256(old).hexdigest(), "yes" if hashlib.sha256(old).hexdigest() != TIES[0][3] else "NO"))
    for name in ("e1_srv_bin", "e1_cli_bin"):
        print("  data: this record's %s" % [l for l in blines if l.startswith("file %s " % name)])

    # 5. the first run's folders, kept
    run(["/usr/bin/ls", TRY3])
    for kept, committed in KEPT:
        rc, blob = run(["/usr/bin/git", "cat-file", "blob", "HEAD:%s" % committed], quiet=True)
        k = read(kept)
        check("kept", rc == 0 and k == blob and len(blob) > 0, "%s %s the committed %s (%d and %d bytes)" % (
            t(kept), "equals" if k == blob else "differs from", committed, len(k), len(blob)))
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

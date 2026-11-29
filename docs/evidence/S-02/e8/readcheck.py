#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 49 step 1: the read checks of stop-q3.md section 6 ("Then the
builder", item 1) before E8's readout, with R312's and R313's shadow checks added (stricter).

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_all.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e1/run2/readcheck.py (a489a8c2...) with E8's values, two boots in place
of one, and sections 6 and 7 in place of the first run's kept files.
0. the owner's step B lines (NEXT 49) as the record holds them: one commit=b29c4f4... line, one trial= line
   (trial=SAME), build_q3=OK as the last line, and script_sha256= the blob of q3/build-q3.sh at that commit (0f2a00e9...,
   the script R313 approved).
1. build: the build record ~/s02-scratch/q3/records/build-q3.txt has the SHA-256 the owner's step B printed (NEXT 49):
   300ebfc5...f620.
2. block: the block's log (build/run-block/<block sha256>-20261129T195912Z.log) says `run-block: block exit=0` and
   `run-block: run-time check: PASS` with the owner's `execs checked: 1001` and `pinned QEMU programs traced
   (locks/host-tools.lock): 4`, and `== block-q3 summary: e8-run e8a exit=0 e8b exit=0`; the block file run-block kept
   (build/run-block/<sha256>.sh) has that SHA-256 and is q3/block-q3.sh at HEAD.
3. each boot (e8a, e8b): the log's e8-run result line has the values the owner sent (NEXT 49); the word diff it printed
   is byte for byte the run folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the two command
   lines (ref-qemu.txt, the lab's, and qemu-line.txt, this boot's) differ only in the run folder's prefix of the
   -drive, -kernel, -pidfile, -serial and -monitor paths: the same number of words, exactly five words differ, each
   after one of those five options, each equal after the one swap `build/run/lab-20261119T173829Z/` ->
   `~/s02-scratch/q3/runs/<boot>/`; run.txt names the build record's SHA-256 and e8-run.sh's (42195c35..., the uses
   file); serial.log has the SHA-256 and size the owner sent.
4. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the four raw listings build-q3.sh read (clone, trial, e8a, e8b, under
   ~/s02-scratch/q3/records/build-q3-logs/), each first shown to exist and be non-empty. As data, not decisive: each raw
   listing against the copy build-q3.sh made of it (cmp), and its line count.
5. the tie of the sources to commits (NEXT 49): the build record's `file e8_monitor_src`, `e8_lab_test_src` and
   `e8_autorun_src` lines have the SHA-256, size and clone path of the blobs of those files at ebde21b (c553cf41...,
   8743ba83..., 917e0847...), and each is the same blob at the record's commit as at ebde21b.
6. R312/R313: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines
   clone=2 trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1 (guard
   4); trial_build_files=same; and no field 2 of any of the 16 shadow files (nor a part of one) is in any input
   (e8/nofield2_all.py, which runs q3b/nofield2.py for each of 8 pairs).
7. the first E8 build's folder, kept and not used (NEXT 49): ~/s02-scratch-q3-try1/records/build-q3.txt is the record
   R312 names (37c2d88b...), the folder has no runs/ folder, and neither run.txt names that record.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8/readcheck.py
"""

import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q3")
RUNS = {"e8a": "e8a-20261129T195912Z", "e8b": "e8b-20261129T200328Z"}
BUILD = os.path.join(S, "records", "build-q3.txt")
LOGS = os.path.join(S, "records", "build-q3-logs")
BLOCK_SHA = "1be7351118d69d1a50106aef6bddba14010e0f9ce540daabb9e45a132d18bea7"
LOG = "build/run-block/%s-20261129T195912Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261129T195912Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "300ebfc5e34978f2837a0497d775d9fcfe49fc420f1cd8e17063dd746258f620"
BUILD_COMMIT = "b29c4f490ba9736a0deabd321f2083e9d76fcb5b"
BUILD_SCRIPT = "0f2a00e9b587f4a198dd3732699174e71d824aa2319cf2c8e66484341edd2af1"
E8_RUN_SH = "42195c3533f2fba6577b4c85f1b5fee06c00961167ca073d5655395453123c17"
OWNER_EXECS = ["execs checked: 1001;", "pinned QEMU programs traced (locks/host-tools.lock): 4;"]
OWNER_SUMMARY = "== block-q3 summary: e8-run e8a exit=0 e8b exit=0"
OWNER_RUN = {
    "e8a": {"qemu_rc": "0", "stop_how": "guest",
            "serial_sha256": "6fa9a45ce902b546f82c14f32179fd445826162f8411f7cde250cfdf36a22b0a",
            "serial_bytes": "18050537", "done_lines": "1"},
    "e8b": {"qemu_rc": "0", "stop_how": "guest",
            "serial_sha256": "f85bb7ca1a4d7bb092d1e9f227421ffa8cfc193828ccf8a7243625d63da8d6c1",
            "serial_bytes": "4892850", "done_lines": "1"}}
OLD_PREFIX = "build/run/lab-20261119T173829Z/"
NEW_PREFIX = {x: "~/s02-scratch/q3/runs/%s/" % n for x, n in RUNS.items()}
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
SCRATCH = "docs/evidence/S-02/scratch/"
TIE_REV = "ebde21b"
TIES = [("e8_monitor_src", "e8_monitor.c", "c553cf4192cd3a7154b3e04fa70e8736ac114091163e34b78c5f49b01ccbc8c0"),
        ("e8_lab_test_src", "e8_lab_test.c", "8743ba83231c16d4658cec01db59634a8b0c45bafc4c7d41c355b84e311466e7"),
        ("e8_autorun_src", "e8_autorun.sh", "917e0847abcf41e8521534ea74d17646f4bd6f8f71de9d2955f46784978d5029")]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = ["clone", "trial", "e8a", "e8b"]
TRY1 = os.path.join(HOME, "s02-scratch-q3-try1")
TRY1_RECORD = os.path.join(TRY1, "records", "build-q3.txt")
TRY1_SHA = "37c2d88b8c03207e3b4efa6e42a7d8f5c6279a9d9d09bbde7ab041db83abbcc2"
NOFIELD2_ALL = "docs/evidence/S-02/e8/nofield2_all.py"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv, quiet=False, env=None):
    """Print the command, run it, print its output (unless quiet) and exit status; return (rc, stdout bytes)."""
    print("$ " + " ".join(t(a) if " " not in a else "'%s'" % t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=env or ENV, timeout=900)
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


def rundir(x):
    return os.path.join(S, "runs", RUNS[x])


def main():
    me = read(os.path.realpath(__file__))
    print("readcheck: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    inputs = [BUILD, LOG, GUARD, BLOCK_COPY]
    for x in RUNS:
        inputs += [os.path.join(rundir(x), f) for f in (
            "run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt", "serial.log")]
    inputs += [os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n in LISTINGS] + [TRY1_RECORD]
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
    check("build_last", bool(blines) and blines[-1] == "build_q3=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    rc, blob = run(["/usr/bin/git", "cat-file", "blob", "%s:docs/evidence/S-02/q3/build-q3.sh" % BUILD_COMMIT],
                   quiet=True)
    ss = [l for l in blines if l.startswith("script_sha256=")]
    bs = hashlib.sha256(blob).hexdigest() if rc == 0 else None
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and bs == BUILD_SCRIPT,
          "the record's %s; q3/build-q3.sh at %s sha256=%s (R313: %s)" % (ss, BUILD_COMMIT[:7], bs, BUILD_SCRIPT))

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 49: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 49): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q3 summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    rc, at_head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:docs/evidence/S-02/q3/block-q3.sh"], quiet=True)
    check("block_file", hashlib.sha256(copy).hexdigest() == BLOCK_SHA and rc == 0 and at_head == copy,
          "%s sha256=%s; q3/block-q3.sh at HEAD %s it" % (BLOCK_COPY, hashlib.sha256(copy).hexdigest(),
                                                          "equals" if at_head == copy else "differs from"))

    # 3. each boot
    for x in RUNS:
        rd = rundir(x)
        res = [l for l in lines if l.startswith("e8-run: %s: qemu_rc=" % x)]
        kv = dict(w.split("=", 1) for w in res[0][len("e8-run: %s: " % x):].split()) if len(res) == 1 else {}
        check("run_%s" % x, kv == OWNER_RUN[x], "the log's e8-run %s line: %s; the owner's (NEXT 49): %s" % (
            x, t(res[0]).strip() if len(res) == 1 else "%d lines" % len(res),
            " ".join("%s=%s" % i for i in OWNER_RUN[x].items())))
        try:
            a = next(i for i, l in enumerate(lines) if l.startswith("e8-run: %s: " % x) and
                     l.endswith("word diff (R223):"))
            b = next(i for i, l in enumerate(lines) if i > a and l.startswith("e8-run: %s: running QEMU" % x))
            printed = "\n".join(lines[a + 1:b]) + "\n"
        except StopIteration:
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%s" % x, printed == wd,
              "the %s word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
                  x, "equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        runtxt = read(os.path.join(rd, "run.txt")).decode("utf-8", "replace")
        rlines = runtxt.split("\n")
        ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
        check("qemu_line_%s" % x, ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
              "qemu-line.txt is run.txt's one qemu_line= value" if ql == [mine.rstrip("\n")] else "it is not")
        rw, mw = ref.split(), mine.split()
        diffs = [(i, rw[i], mw[i]) for i in range(min(len(rw), len(mw))) if rw[i] != mw[i]]
        for i, p, q in diffs:
            print("  %s word %d after %s: %s -> %s" % (x, i, rw[i - 1], t(p), t(q)))
        after = [rw[i - 1] for i, _, _ in diffs]
        new = NEW_PREFIX[x]
        swap_ok = all(p.count(OLD_PREFIX) == 1 and q.count(new) == 1 and p.replace(OLD_PREFIX, new) == q
                      for _, p, q in diffs)
        ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(OLD_PREFIX, new) == mine
        check("worddiff_%s" % x, ok, "words %d and %d; %d differ, after %s; each only by the prefix %s -> %s: %s" % (
            len(rw), len(mw), len(diffs), " ".join(after), OLD_PREFIX, new, "yes" if swap_ok else "no"))
        for opt in ("sleep=", "-icount"):
            print("  data: %r in %s's line: %d" % (opt, x, mine.count(opt)))
        rb = [l[len("build_record_sha256="):] for l in rlines if l.startswith("build_record_sha256=")]
        check("run_build_%s" % x, rb == [BUILD_SHA], "%s run.txt's build_record_sha256 line(s): %s" % (x, rb))
        rs = [l[len("e8_run_sh_sha256="):] for l in rlines if l.startswith("e8_run_sh_sha256=")]
        im = [l for l in rlines if l.startswith("image=")]
        check("run_sh_%s" % x, rs == [E8_RUN_SH] and im == ["image=" + x],
              "%s run.txt's e8_run_sh_sha256 %s (the uses file: %s) and %s" % (x, rs, E8_RUN_SH, im))
        rc, out = run(["/usr/bin/sha256sum", os.path.join(rd, "serial.log")])
        got = out.split()[0].decode() if rc == 0 and out.split() else None
        size = len(read(os.path.join(rd, "serial.log")))
        check("serial_%s" % x, got == OWNER_RUN[x]["serial_sha256"] and str(size) == OWNER_RUN[x]["serial_bytes"],
              "%s serial.log sha256=%s bytes=%d; the owner's %s %s" % (
                  x, got, size, OWNER_RUN[x]["serial_sha256"], OWNER_RUN[x]["serial_bytes"]))

    # 4. R307's read check
    rc, out = run(["/usr/bin/grep", "^trial_ifs_checksums ", BUILD])
    out = out.decode("utf-8", "replace")
    tl = out.split("\n")[0] if out else ""
    check("checksums_record", out.count("\n") == 1 and tl.startswith("trial_ifs_checksums clone=[] trial=[] "),
          "the build record's line: %s" % t(tl))
    for n in LISTINGS:
        raw = os.path.join(LOGS, "dumpifs-list-%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        out = out.decode().strip()
        check("checksums_%s" % n, out == "0", "grep -c '^Checksums:' of %s printed %s" % (t(raw), out or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, "trial-cmp", "list-%s.txt" % n)])

    # 5. the sources' tie to ebde21b
    for name, fname, want in TIES:
        path = SCRATCH + fname
        rec = [l for l in blines if l.startswith("file %s " % name)]
        words = rec[0].split() if len(rec) == 1 else []
        rsha = words[3][len("sha256="):] if len(words) == 5 and words[3].startswith("sha256=") else None
        rbytes = words[4][len("bytes="):] if len(words) == 5 and words[4].startswith("bytes=") else None
        rpath = words[2] if len(words) == 5 else None
        rc1, blob = run(["/usr/bin/git", "cat-file", "blob", "%s:%s" % (TIE_REV, path)], quiet=True)
        bsha = hashlib.sha256(blob).hexdigest() if rc1 == 0 else None
        rc2, at_rev = run(["/usr/bin/git", "rev-parse", "%s:%s" % (TIE_REV, path)])
        rc3, at_build = run(["/usr/bin/git", "rev-parse", "%s:%s" % (BUILD_COMMIT, path)])
        same_blob = rc2 == 0 and rc3 == 0 and at_rev.strip() == at_build.strip() and at_rev.strip() != b""
        ok = (rsha == want == bsha and rbytes == str(len(blob)) and rpath == "clone/" + path and same_blob)
        check("tie_%s" % name, ok, "record %s sha256=%s bytes=%s; %s:%s sha256=%s bytes=%d; blob at %s %s at %s %s" % (
            rpath, rsha, rbytes, TIE_REV, fname, bsha, len(blob), TIE_REV, at_rev.decode().strip(), BUILD_COMMIT[:7],
            at_build.decode().strip()))
    for name in ("e8_monitor_bin", "e8_lab_test_bin", "e8_libsecpolev"):
        print("  data: this record's %s" % [l for l in blines if l.startswith("file %s " % name)])

    # 6. R312/R313: the shadow guards and no field 2
    sh = [l for l in blines if l.startswith("trial_shadow")]
    ok = len(sh) == 1 and sh[0].startswith(SHADOW_HEAD) and all(p in sh[0] for p in SHADOW_PARTS)
    check("shadow_record", ok, "one trial_shadow line, %s..., with %s: %s" % (
        SHADOW_HEAD.strip(), "; ".join(SHADOW_PARTS), "yes" if ok else "no (%d line(s))" % len(sh)))
    bf = [l for l in blines if l.startswith("trial_build_files=")]
    check("shadow_build_files", len(bf) == 1 and bf[0].startswith("trial_build_files=same "),
          "the record's trial_build_files line(s): %s" % bf)
    rc, out = run([sys.executable, "-I", "-B", NOFIELD2_ALL] + inputs,
                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_all=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_all=PASS (8 of 8 pairs PASS)"),
          "no field 2 of the 16 shadow files in the %d inputs: %s" % (len(inputs), last))

    # 7. the first E8 build's folder, kept and not used
    rc, out = run(["/usr/bin/sha256sum", TRY1_RECORD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    run(["/usr/bin/ls", TRY1])
    no_runs = not os.path.lexists(os.path.join(TRY1, "runs"))
    named = [x for x in RUNS if ("build_record_sha256=" + TRY1_SHA) in read(os.path.join(rundir(x), "run.txt"))
             .decode("utf-8", "replace").split("\n")]
    check("kept_try1", got == TRY1_SHA and no_runs and not named,
          "%s sha256=%s (R312: %s); runs/ in it: %s; run.txt naming it: %s" % (
              t(TRY1_RECORD), got, TRY1_SHA, "no" if no_runs else "yes", named or "none"))
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). NEXT 53 step 1: the read checks of stop-q4a.md section 6 ("Then the
builder", item 1) before E5 (a)'s readout.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_q4a.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e8/readcheck.py (4c3ca27) with E5's values, twelve boots in place of
two, and the kept first build's folder of R315 in place of R312's. It is that form, not a new read check, so no seed
try is made (R317 item 4).
0. the owner's step B lines as the record holds them: one commit=44c3dce... line (R318's commit, NEXT 53), one trial=
   line (trial=SAME), build_q4a=OK as the last line, and script_sha256= the blob of q4a/build-q4a.sh at that commit
   (e9c2a873..., the script R314 read).
1. build: the build record ~/s02-scratch/q4a/records/build-q4a.txt has the SHA-256 the owner's step B printed (NEXT
   53): e6304fe8...c754.
2. block: the block's log (build/run-block/<block sha256>-20261130T180527Z.log) says `block-q4a: HEAD 44c3dce` first,
   `run-block: block exit=0` and `run-block: run-time check: PASS` with the owner's `execs checked: 10772` and `pinned
   QEMU programs traced (locks/host-tools.lock): 24`, and the owner's summary line (NEXT 53); the block file run-block
   kept (build/run-block/<sha256>.sh) has that SHA-256 and is q4a/block-q4a.sh at HEAD.
3. each boot, in the block's order: the log's twelve e5-run result lines name the run folders NEXT 53 lists, in its
   order, each with qemu_rc=0 stop_how=guest done_lines=1 (the owner's, NEXT 53) and the serial_sha256 and
   serial_bytes of run.txt and of the serial.log on disk; the serial size is in the owner's range (e5u about 1.96 MB:
   1.9-2.0 MB; e5t 78-79 MB: 78-80 MB); the word diff the log printed is byte for byte the run folder's
   qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the two command lines (ref-qemu.txt, the T-04d
   matrix-reference run's, and qemu-line.txt, this boot's) differ only in the run folder's prefix of the -drive,
   -kernel, -pidfile, -serial and -monitor paths: the same number of words, exactly five words differ, each after one of
   those five options, each equal after the one swap `build/run/matrix-reference-20261119T175128Z/` ->
   `~/s02-scratch/q4a/runs/<boot>/`; run.txt names the build record's SHA-256, e5-run.sh's (e44425a3..., the uses
   file), the image its folder's name starts with, and repo_head 44c3dce.
4. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the four raw listings build-q4a.sh read (clone, trial, e5u, e5t, under
   ~/s02-scratch/q4a/records/build-q4a-logs/), each first shown to exist and be non-empty. As data, not decisive: each
   raw listing against the copy build-q4a.sh made of it (cmp), and its line count.
5. the tie to 0c8112a (NEXT 53): the blobs of q4a/build-q4a.sh, q4a/e5-run.sh, q4a/block-q4a.sh and
   scratch/e5_gate.py at 0c8112a have the SHA-256s stop-q4a.md section 5 gives (e9c2a873..., e44425a3..., a5a482dc...,
   77b52010...), each is the same blob at the build's commit (44c3dce) and at HEAD, and the readout's file in the
   working tree is that blob.
6. R312/R314: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines
   clone=2 trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1 (guard
   4); trial_build_files=same; and no field 2 of any of the 8 shadow files (nor a part of one) is in any input
   (e5/nofield2_q4a.py, which runs q3b/nofield2.py for each of 4 pairs).
7. the first E5 build's folder, kept and not used (R315, NEXT 53): ~/s02-scratch-q4a-try1/records/build-q4a.txt ends
   build_q4a=STOPPED at make-image, the folder has no runs/ folder, and no run.txt names that record's SHA-256.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5/readcheck.py
"""

import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q4a")
RUNS = ["e5u-20261130T180527Z", "e5t-20261130T180641Z", "e5u-20261130T181834Z", "e5t-20261130T181946Z",
        "e5u-20261130T183128Z", "e5t-20261130T183236Z", "e5u-20261130T184420Z", "e5t-20261130T184529Z",
        "e5u-20261130T185717Z", "e5t-20261130T185824Z", "e5u-20261130T191010Z", "e5t-20261130T191116Z"]
BUILD = os.path.join(S, "records", "build-q4a.txt")
LOGS = os.path.join(S, "records", "build-q4a-logs")
BLOCK_SHA = "a5a482dc75973b228ecd1e8201076a4b9bc56a84986cf022708b0b8088ca6d92"
LOG = "build/run-block/%s-20261130T180527Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261130T180527Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "e6304fe8a35f12d974667d775a7880780f8e4067e6e2f877a85c448e9687c754"
BUILD_COMMIT = "44c3dcec69c3feaeb93c62b9d633616e00c9a5c2"
STOP_REV = "0c8112a"
BUILD_SCRIPT = "e9c2a873cd88f90cf2b0cd547d72068a21d3d9fe898cea76119acd90ed788314"
E5_RUN_SH = "e44425a3111821328f2cee7446670d321783525ece585080fe9bd139ab2d9e32"
GATE_SHA = "77b52010d0b25bbb499fcb4ff84ef5d97efdadd601e9678b96bb407d87da00ee"
OWNER_EXECS = ["execs checked: 10772;", "pinned QEMU programs traced (locks/host-tools.lock): 24;"]
OWNER_SUMMARY = ("== block-q4a summary: e5-run 1:e5u exit=0 2:e5t exit=0 3:e5u exit=0 4:e5t exit=0 5:e5u exit=0 "
                 "6:e5t exit=0 7:e5u exit=0 8:e5t exit=0 9:e5u exit=0 10:e5t exit=0 11:e5u exit=0 12:e5t exit=0")
OWNER_RUN = {"qemu_rc": "0", "stop_how": "guest", "done_lines": "1"}
SIZE_RANGE = {"e5u": (1_900_000, 2_000_000), "e5t": (78_000_000, 80_000_000)}
OLD_PREFIX = "build/run/matrix-reference-20261119T175128Z/"
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
TIES = [("docs/evidence/S-02/q4a/build-q4a.sh", BUILD_SCRIPT), ("docs/evidence/S-02/q4a/e5-run.sh", E5_RUN_SH),
        ("docs/evidence/S-02/q4a/block-q4a.sh", BLOCK_SHA), ("docs/evidence/S-02/scratch/e5_gate.py", GATE_SHA)]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = ["clone", "trial", "e5u", "e5t"]
TRY1 = os.path.join(HOME, "s02-scratch-q4a-try1")
TRY1_RECORD = os.path.join(TRY1, "records", "build-q4a.txt")
NOFIELD2 = "docs/evidence/S-02/e5/nofield2_q4a.py"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv, quiet=False, env=None):
    """Print the command, run it, print its output (unless quiet) and exit status; return (rc, stdout bytes)."""
    print("$ " + " ".join(t(a) if " " not in a else "'%s'" % t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=env or ENV, timeout=1800)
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


def rundir(n):
    return os.path.join(S, "runs", n)


def blob(rev, path):
    rc, b = run(["/usr/bin/git", "cat-file", "blob", "%s:%s" % (rev, path)], quiet=True)
    return b if rc == 0 else None


def main():
    me = read(os.path.realpath(__file__))
    print("readcheck: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    inputs = [BUILD, LOG, GUARD, BLOCK_COPY]
    for n in RUNS:
        inputs += [os.path.join(rundir(n), f) for f in (
            "run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt", "serial.log")]
    inputs += [os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n in LISTINGS] + [TRY1_RECORD]
    missing = [t(p) for p in inputs if not read(p)]
    check("inputs", not missing, "every input (%d) exists and is non-empty" % len(inputs) if not missing else
          "missing or empty: %s" % ", ".join(missing))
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
    check("build_last", bool(blines) and blines[-1] == "build_q4a=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    b = blob(BUILD_COMMIT, "docs/evidence/S-02/q4a/build-q4a.sh")
    ss = [l for l in blines if l.startswith("script_sha256=")]
    bs = hashlib.sha256(b).hexdigest() if b is not None else None
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and bs == BUILD_SCRIPT,
          "the record's %s; q4a/build-q4a.sh at %s sha256=%s (stop-q4a.md: %s)" % (ss, BUILD_COMMIT[:7], bs,
                                                                                  BUILD_SCRIPT))

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 53: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    check("log_head", bool(lines) and lines[0] == "block-q4a: HEAD " + BUILD_COMMIT[:7],
          "the log's first line: %s" % (lines[0] if lines else "none"))
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 53): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q4a summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    rc, at_head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:docs/evidence/S-02/q4a/block-q4a.sh"], quiet=True)
    check("block_file", hashlib.sha256(copy).hexdigest() == BLOCK_SHA and rc == 0 and at_head == copy,
          "%s sha256=%s; q4a/block-q4a.sh at HEAD %s it" % (BLOCK_COPY, hashlib.sha256(copy).hexdigest(),
                                                            "equals" if at_head == copy else "differs from"))

    # 3. each boot, in the block's order
    res = [l for l in lines if l.startswith("e5-run: e5") and ": qemu_rc=" in l]
    folders = [l for l in lines if l.startswith("e5-run: e5") and ": running QEMU" in l]
    names = [l.rsplit("/", 1)[-1] for l in folders]
    check("run_order", names == RUNS and len(res) == len(RUNS),
          "the log's %d running-QEMU lines name %s; %d result lines; NEXT 53's order: %s" % (
              len(folders), " ".join(names), len(res), "same" if names == RUNS else "DIFFERENT"))
    for i, n in enumerate(RUNS):
        x = n[:3]
        rd = rundir(n)
        kv = {}
        if i < len(res) and res[i].startswith("e5-run: %s: qemu_rc=" % x):
            kv = dict(w.split("=", 1) for w in res[i][len("e5-run: %s: " % x):].split())
        runtxt = read(os.path.join(rd, "run.txt")).decode("utf-8", "replace")
        rlines = runtxt.split("\n")
        rk = dict(l.split("=", 1) for l in rlines if "=" in l and not l.startswith("file ") and
                  not l.startswith("e5-run:"))
        serial = read(os.path.join(rd, "serial.log"))
        ssha, sbytes = hashlib.sha256(serial).hexdigest(), len(serial)
        lo, hi = SIZE_RANGE[x]
        ok = (all(kv.get(k) == v for k, v in OWNER_RUN.items()) and kv.get("serial_sha256") == ssha ==
              rk.get("serial_sha256") and kv.get("serial_bytes") == str(sbytes) == rk.get("serial_bytes") and
              lo <= sbytes <= hi)
        check("run_%02d_%s" % (i + 1, x), ok, "%s: the log's result %s; run.txt serial_sha256=%s serial_bytes=%s; "
              "serial.log sha256=%s bytes=%d (owner's range %d-%d)" % (
                  n, " ".join("%s=%s" % kvp for kvp in kv.items()), rk.get("serial_sha256"), rk.get("serial_bytes"),
                  ssha, sbytes, lo, hi))
        try:
            a = [j for j, l in enumerate(lines) if l.startswith("e5-run: %s: " % x) and
                 l.endswith("word diff (R223):")][i // 2]
            b2 = next(j for j, l in enumerate(lines) if j > a and l.startswith("e5-run: %s: running QEMU" % x))
            printed = "\n".join(lines[a + 1:b2]) + "\n"
        except (IndexError, StopIteration):
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%02d" % (i + 1), printed == wd,
              "%s: the word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
                  n, "equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
        check("qemu_line_%02d" % (i + 1), ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
              "%s: qemu-line.txt is run.txt's one qemu_line= value: %s" % (n, "yes" if ql == [mine.rstrip("\n")]
                                                                           else "no"))
        rw, mw = ref.split(), mine.split()
        diffs = [(j, rw[j], mw[j]) for j in range(min(len(rw), len(mw))) if rw[j] != mw[j]]
        after = [rw[j - 1] for j, _, _ in diffs]
        new = "~/s02-scratch/q4a/runs/%s/" % n
        swap_ok = all(p.count(OLD_PREFIX) == 1 and q.count(new) == 1 and p.replace(OLD_PREFIX, new) == q
                      for _, p, q in diffs)
        ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(OLD_PREFIX, new) == mine
        check("worddiff_%02d" % (i + 1), ok, "%s: words %d and %d; %d differ, after %s; each only by the prefix "
              "%s -> %s: %s" % (n, len(rw), len(mw), len(diffs), " ".join(after), OLD_PREFIX, new,
                               "yes" if swap_ok else "no"))
        for opt in ("sleep=", "-icount"):
            if mine.count(opt):
                print("  data: %r in %s's line: %d" % (opt, n, mine.count(opt)))
        ok = (rk.get("build_record_sha256") == BUILD_SHA and rk.get("e5_run_sh_sha256") == E5_RUN_SH and
              rk.get("image") == x and rk.get("run") == n and rk.get("repo_head") == BUILD_COMMIT)
        check("run_txt_%02d" % (i + 1), ok, "%s: run.txt run=%s image=%s repo_head=%s build_record_sha256=%s "
              "e5_run_sh_sha256=%s" % (n, rk.get("run"), rk.get("image"), (rk.get("repo_head") or "")[:7],
                                       (rk.get("build_record_sha256") or "")[:16],
                                       (rk.get("e5_run_sh_sha256") or "")[:16]))
        print("  data: %s start_utc=%s end_utc=%s" % (n, rk.get("start_utc"), rk.get("end_utc")))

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

    # 5. the tie to 0c8112a
    for path, want in TIES:
        b_stop, b_build, b_head = blob(STOP_REV, path), blob(BUILD_COMMIT, path), blob("HEAD", path)
        wt = read(path)
        s_stop = hashlib.sha256(b_stop).hexdigest() if b_stop is not None else None
        ok = s_stop == want and b_stop == b_build == b_head == wt
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (stop-q4a.md: %s); at %s, at HEAD and in the working tree: %s" % (
                  path, STOP_REV, s_stop, want, BUILD_COMMIT[:7], "the same bytes" if ok else "NOT the same"))

    # 6. R312/R314: the shadow guards and no field 2
    sh = [l for l in blines if l.startswith("trial_shadow")]
    ok = len(sh) == 1 and sh[0].startswith(SHADOW_HEAD) and all(p in sh[0] for p in SHADOW_PARTS)
    check("shadow_record", ok, "one trial_shadow line, %s..., with %s: %s" % (
        SHADOW_HEAD.strip(), "; ".join(SHADOW_PARTS), "yes" if ok else "no (%d line(s))" % len(sh)))
    bf = [l for l in blines if l.startswith("trial_build_files=")]
    check("shadow_build_files", len(bf) == 1 and bf[0].startswith("trial_build_files=same "),
          "the record's trial_build_files line(s): %s" % bf)
    rc, out = run([sys.executable, "-I", "-B", NOFIELD2] + inputs,
                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_q4a=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_q4a=PASS (4 of 4 pairs PASS)"),
          "no field 2 of the 8 shadow files in the %d inputs: %s" % (len(inputs), last))

    # 7. the first E5 build's folder, kept and not used
    rc, out = run(["/usr/bin/sha256sum", TRY1_RECORD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    run(["/usr/bin/ls", TRY1])
    tr = read(TRY1_RECORD).decode("utf-8", "replace").rstrip("\n").split("\n")
    no_runs = not os.path.lexists(os.path.join(TRY1, "runs"))
    named = [n for n in RUNS if ("build_record_sha256=%s" % got) in read(os.path.join(rundir(n), "run.txt"))
             .decode("utf-8", "replace").split("\n")]
    check("kept_try1", tr[-1].startswith("build_q4a=STOPPED make-image failed") and no_runs and not named and
          got != BUILD_SHA, "%s sha256=%s, last line %s; runs/ in it: %s; run.txt naming it: %s" % (
              t(TRY1_RECORD), got, t(tr[-1])[:60], "no" if no_runs else "yes", named or "none"))
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

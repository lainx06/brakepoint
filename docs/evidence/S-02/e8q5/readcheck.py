#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 56 step 1: the read checks of stop-q5.md section 6 ("Then the
builder": read checks in e8/readcheck.py's form) on the owner's block-A build and boot, before learned.py.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_q5a.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e8/readcheck.py with stop Q5's values, one boot in place of two, the
tie to 50d0713's blobs in place of ebde21b's, and the kernel-log data of docs/evidence/S-02/e5c/readcheck.py in place
of the kept first build's folder.
0. the owner's build lines (NEXT 56) as the record holds them: one commit=7a40a64... line, one trial= line
   (trial=SAME), build_q5a=OK as the last line, script_sha256= the blob of q5/build-q5a.sh at that commit (daa6849e...);
   one e8l_ktrace_rows=none line (R321 Q-Q5-3); and (stricter) e8l_mkqnximage_args is mkqnximage_args with the one
   word --secpol=secure changed to --secpol=open (the clone's line holds that word once).
1. build: the build record ~/s02-scratch/q5a/records/build-q5a.txt has the SHA-256 the owner's command printed
   (NEXT 56): 3f127548...6d0.
2. block: the block's log (build/run-block/<block sha256>-20261201T032814Z.log) says `run-block: block exit=0` and
   `run-block: run-time check: PASS` with the owner's `execs checked: 380` and `pinned QEMU programs traced
   (locks/host-tools.lock): 2`, and `== block-q5a summary: e8-run-q5 1:e8l exit=0`; the block file run-block kept
   (build/run-block/<sha256>.sh) has that SHA-256 (R321's listing) and is q5/block-q5a.sh at HEAD.
3. the boot (e8l): the log's e8-run-q5 result line has the values the owner sent (NEXT 56); the word diff it printed is
   byte for byte the run folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the two command
   lines (ref-qemu.txt, the lab's, and qemu-line.txt, this boot's) differ only in the run folder's prefix of the
   -drive, -kernel, -pidfile, -serial and -monitor paths: the same number of words, exactly five words differ, each
   after one of those five options, each equal after the one swap `build/run/lab-20261119T173829Z/` ->
   `~/s02-scratch/q5a/runs/e8l-20261201T032815Z/`; run.txt names the build record's SHA-256, e8-run-q5.sh's
   (cedf0b0b..., the uses file), image=e8l and repo_head=7a40a64...; serial.log has the SHA-256 and size the owner sent.
4. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the three raw listings build-q5a.sh read (clone, trial, e8l, under
   ~/s02-scratch/q5a/records/build-q5a-logs/), each first shown to exist and be non-empty. As data, not decisive: each
   raw listing against the copy build-q5a.sh made of it (cmp), and its line count.
5. the tie to 50d0713 (NEXT 56): the blobs of q5/build-q5a.sh, q5/e8-run-q5.sh, q5/block-q5a.sh, q5/learned.py,
   q5/e8mon-type.txt and scratch/e8q5_autorun.sh at 50d0713 have the SHA-256s q5-files.sha256 gives, each is the same
   blob at the build's commit (7a40a64) and at HEAD, and the file in the working tree is that blob; the build record's
   `file` lines for e8_monitor_src, e8_lab_test_src, e8q5_autorun_src, lab_policy_src and e8mon_type_src have the
   SHA-256, size and clone path of those files' blobs at 50d0713 (e8_monitor.c and e8_lab_test.c also the same blobs as
   at ebde21b, E8's); and (stricter) the record's policy_copy is the lab policy's blob followed by e8mon-type.txt's blob
   at 50d0713, and the learning image's staged image-e8l/stage/policy.txt is that file.
6. R312: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines clone=2
   trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1 (guard 4);
   trial_build_files=same; and no field 2 of any of the 6 shadow files (nor a part of one) is in any input
   (e8q5/nofield2_q5a.py, which runs q3b/nofield2.py for each of 4 pairs).
Data, no check (NEXT 56): the owner's machine note as NEXT 56 gives it; the kernel log's I/O-error lines, each with its
kernel time, its disk and its time in UTC (boot time = the clock at the read minus /proc/uptime; an estimate), which
fall in the block's window (the block's start, NEXT 56, to run.txt's end_utc), the newest kernel line's time, and the
last "Time jumped" line.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8q5/readcheck.py
"""

import datetime
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q5a")
RUN = "e8l-20261201T032815Z"
RD = os.path.join(S, "runs", RUN)
BUILD = os.path.join(S, "records", "build-q5a.txt")
LOGS = os.path.join(S, "records", "build-q5a-logs")
BLOCK_SHA = "f8738f000448fe3d6c0041e0154b6b43c9fe45f56220a0cfdeb55e5e9fcbc07f"
BLOCK_START = "2026-12-01T03:28:14Z"
LOG = "build/run-block/%s-20261201T032814Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261201T032814Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "3f127548cd79a9031562000ccfaa0ee0513734a526c2fbb18e9960b6d02f56d0"
BUILD_COMMIT = "7a40a64acedf49eb3affcf76b0ea7acda3a9907b"
BUILD_SCRIPT = "daa6849efa9af978a1301ec97c1ac30ed3a6f60b93c0a9e3df4dc9e56dc63979"
E8_RUN_SH = "cedf0b0be5db91f837ab691dd2f36b69f7b32155cdf06c403ebf411f4a567bfc"
OWNER_EXECS = ["execs checked: 380;", "pinned QEMU programs traced (locks/host-tools.lock): 2;"]
OWNER_SUMMARY = "== block-q5a summary: e8-run-q5 1:e8l exit=0"
OWNER_RUN = {"qemu_rc": "0", "stop_how": "guest",
             "serial_sha256": "fe5b350fdab10e2e6b6d44d77cda94eec39bb5c6a42e33fb96a897b2f6fd5692",
             "serial_bytes": "4905860", "done_lines": "1"}
OWNER_DATA = ["NEXT 56: Docker Desktop was quit before the block (the owner's note, as pasted to the lead)"]
OLD_PREFIX = "build/run/lab-20261119T173829Z/"
NEW_PREFIX = "~/s02-scratch/q5a/runs/%s/" % RUN
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
STOP_REV = "50d0713"
TIES = [("docs/evidence/S-02/q5/build-q5a.sh", BUILD_SCRIPT),
        ("docs/evidence/S-02/q5/e8-run-q5.sh", E8_RUN_SH),
        ("docs/evidence/S-02/q5/block-q5a.sh", BLOCK_SHA),
        ("docs/evidence/S-02/q5/learned.py", "43872fa72a22fbf7437d4a716633552b576c63bc412dec45a4b653d202861632"),
        ("docs/evidence/S-02/q5/e8mon-type.txt", "3802e37a1560cd11d87370eb055d7e894a156f0d4b94f746afe92aba1a31744a"),
        ("docs/evidence/S-02/scratch/e8q5_autorun.sh",
         "bdc91ed479a910fa1f17b3f372e52eb22873c05c84878c6063d241112420a417")]
SRC = [("e8_monitor_src", "docs/evidence/S-02/scratch/e8_monitor.c", "ebde21b"),
       ("e8_lab_test_src", "docs/evidence/S-02/scratch/e8_lab_test.c", "ebde21b"),
       ("e8q5_autorun_src", "docs/evidence/S-02/scratch/e8q5_autorun.sh", None),
       ("lab_policy_src", "target/secpol/lab-policy.txt", None),
       ("e8mon_type_src", "docs/evidence/S-02/q5/e8mon-type.txt", None)]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = [("clone", "trial-cmp/list-clone.txt"), ("trial", "trial-cmp/list-trial.txt"),
            ("e8l", "trial-cmp/list-e8l.txt")]
NOFIELD2 = "docs/evidence/S-02/e8q5/nofield2_q5a.py"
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


def blob(rev, path):
    rc, b = run(["/usr/bin/git", "cat-file", "blob", "%s:%s" % (rev, path)], quiet=True)
    return b if rc == 0 else None


def sha(b):
    return hashlib.sha256(b).hexdigest() if b is not None else None


def utc(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def kernel_log(first_start, last_end):
    """Data only: the kernel log's I/O-error lines with their times, and which fall in the block's window."""
    print("kernel log (data, NEXT 56): I/O-error lines; block window %s .. %s" % (first_start, last_end))
    now = datetime.datetime.now(datetime.timezone.utc)
    up = float(read("/proc/uptime").split()[0])
    boot = now - datetime.timedelta(seconds=up)
    print("  data: clock at the read %s, /proc/uptime %.2f s, so boot about %s (an estimate)" % (
        now.strftime("%Y-%m-%dT%H:%M:%SZ"), up, boot.strftime("%Y-%m-%dT%H:%M:%SZ")))
    rc, out = run(["/usr/bin/timeout", "10", "/usr/bin/dmesg"], quiet=True)
    lines = out.decode("utf-8", "replace").splitlines()
    ws = (utc(first_start) - boot).total_seconds()
    we = (utc(last_end) - boot).total_seconds()
    print("  data: the window in kernel time: about %.1f s .. %.1f s; kernel log lines: %d" % (ws, we, len(lines)))
    pat = re.compile(r"traps|segfault|general protection|fatal signal|i/o error|hardware error|mce", re.I)
    faults = [l for l in lines if pat.search(l)]
    io = [l for l in lines if re.search(r"i/o error", l, re.I)]
    print("  data: lines matching suite-e5a.txt's pattern: %d; of them I/O-error lines: %d" % (len(faults), len(io)))
    inside = []
    for l in io:
        m = re.match(r"\[\s*([0-9.]+)\]", l)
        k = float(m.group(1)) if m else None
        d = re.search(r"\b(sd[a-z]+)", l)
        when = (boot + datetime.timedelta(seconds=k)).strftime("%Y-%m-%dT%H:%M:%SZ") if k is not None else "?"
        inw = k is not None and ws - 5 <= k <= we + 5
        if inw:
            inside.append(l)
        print("  io: kernel %s s, about %s, disk %s, %s: %s" % (m.group(1) if m else "?", when,
                                                              d.group(1) if d else "?",
                                                              "IN the window" if inw else "outside", l.strip()))
    last = lines[-1] if lines else ""
    print("  data: the kernel log's last line: %s" % last.strip()[:200])
    m = re.match(r"\[\s*([0-9.]+)\]", last)
    if m:
        print("  data: the newest kernel line is at %s s, %s the window's start (%.1f s)" % (
            m.group(1), "before" if float(m.group(1)) < ws else "NOT before", ws))
    jumps = [l for l in lines if "Time jumped" in l]
    print("  data: journald 'Time jumped' lines (the wall clock was moved; the UTC times above use today's offset): "
          "%d, the last: %s" % (len(jumps), jumps[-1].strip() if jumps else "none"))
    print("kernel_log: %d I/O-error line(s) in the block's window (5 s margin each side); %d in the whole log" % (
        len(inside), len(io)))


def main():
    me = read(os.path.realpath(__file__))
    print("readcheck: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    inputs = [BUILD, LOG, GUARD, BLOCK_COPY]
    inputs += [os.path.join(RD, f) for f in ("run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt",
                                             "serial.log")]
    inputs += [os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n, _ in LISTINGS]
    inputs += [os.path.join(S, cp) for _, cp in LISTINGS]
    inputs += [os.path.join(S, "e8-bin", "policy-copy.txt"), os.path.join(S, "image-e8l", "stage", "policy.txt")]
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

    # 0. the owner's build lines, as the record holds them
    check("build_commit", blines.count("commit=" + BUILD_COMMIT) == 1 and
          len([l for l in blines if l.startswith("commit=")]) == 1,
          "the record's commit= line: %s" % [l for l in blines if l.startswith("commit=")])
    check("build_trial", blines.count("trial=SAME") == 1 and not [l for l in blines if l.startswith("trial=") and
                                                                  l != "trial=SAME"],
          "the record's trial= lines: %s" % [l for l in blines if l.startswith("trial=")])
    check("build_last", bool(blines) and blines[-1] == "build_q5a=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    b = blob(BUILD_COMMIT, "docs/evidence/S-02/q5/build-q5a.sh")
    ss = [l for l in blines if l.startswith("script_sha256=")]
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and sha(b) == BUILD_SCRIPT,
          "the record's %s; q5/build-q5a.sh at %s sha256=%s (stop-q5.md: %s)" % (ss, BUILD_COMMIT[:7], sha(b),
                                                                                BUILD_SCRIPT))
    kr = [l for l in blines if l.startswith("e8l_ktrace_rows=")]
    check("build_rows", kr == ["e8l_ktrace_rows=none"], "the record's e8l_ktrace_rows line(s): %s" % kr)
    ma = [l[len("mkqnximage_args="):] for l in blines if l.startswith("mkqnximage_args=")]
    ea = [l[len("e8l_mkqnximage_args="):] for l in blines if l.startswith("e8l_mkqnximage_args=")]
    ok = False
    if len(ma) == 1 and len(ea) == 1:
        mw, ew = ma[0].split(), ea[0].split(" (")[0].split()
        diff = [(x, y) for x, y in zip(mw, ew) if x != y]
        ok = (len(mw) == len(ew) and diff == [("--secpol=secure", "--secpol=open")]
              and mw.count("--secpol=secure") == 1)
        print("  data: mkqnximage words %d and %d; differing pairs %s" % (len(mw), len(ew), diff))
    check("build_open", ok, "e8l's mkqnximage line is the clone's with only --secpol=secure -> --secpol=open: %s" % (
        "yes" if ok else "no"))

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 56: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 56): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q5a summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    at_head = blob("HEAD", "docs/evidence/S-02/q5/block-q5a.sh")
    check("block_file", sha(copy) == BLOCK_SHA and at_head == copy,
          "%s sha256=%s; q5/block-q5a.sh at HEAD %s it" % (BLOCK_COPY, sha(copy),
                                                          "equals" if at_head == copy else "differs from"))

    # 3. the boot
    res = [l for l in lines if l.startswith("e8-run-q5: e8l: qemu_rc=")]
    kv = dict(w.split("=", 1) for w in res[0][len("e8-run-q5: e8l: "):].split()) if len(res) == 1 else {}
    check("run_e8l", kv == OWNER_RUN, "the log's e8-run-q5 e8l line: %s; the owner's (NEXT 56): %s" % (
        t(res[0]).strip() if len(res) == 1 else "%d lines" % len(res),
        " ".join("%s=%s" % i for i in OWNER_RUN.items())))
    try:
        a = next(i for i, l in enumerate(lines) if l.startswith("e8-run-q5: e8l: ") and
                 l.endswith("word diff (R223):"))
        bb = next(i for i, l in enumerate(lines) if i > a and l.startswith("e8-run-q5: e8l: running QEMU"))
        printed = "\n".join(lines[a + 1:bb]) + "\n"
    except StopIteration:
        printed = None
    wd = read(os.path.join(RD, "qemu-word-diff.txt")).decode("utf-8", "replace")
    check("worddiff_file_e8l", printed == wd,
          "the e8l word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
              "equals" if printed == wd else "differs from", len(wd)))
    ref = read(os.path.join(RD, "ref-qemu.txt")).decode("utf-8", "replace")
    mine = read(os.path.join(RD, "qemu-line.txt")).decode("utf-8", "replace")
    rlines = read(os.path.join(RD, "run.txt")).decode("utf-8", "replace").split("\n")
    ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
    check("qemu_line_e8l", ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
          "qemu-line.txt is run.txt's one qemu_line= value" if ql == [mine.rstrip("\n")] else "it is not")
    rw, mw = ref.split(), mine.split()
    diffs = [(i, rw[i], mw[i]) for i in range(min(len(rw), len(mw))) if rw[i] != mw[i]]
    for i, p, q in diffs:
        print("  e8l word %d after %s: %s -> %s" % (i, rw[i - 1], t(p), t(q)))
    after = [rw[i - 1] for i, _, _ in diffs]
    swap_ok = all(p.count(OLD_PREFIX) == 1 and q.count(NEW_PREFIX) == 1 and p.replace(OLD_PREFIX, NEW_PREFIX) == q
                  for _, p, q in diffs)
    ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(OLD_PREFIX, NEW_PREFIX) == mine
    check("worddiff_e8l", ok, "words %d and %d; %d differ, after %s; each only by the prefix %s -> %s: %s" % (
        len(rw), len(mw), len(diffs), " ".join(after), OLD_PREFIX, NEW_PREFIX, "yes" if swap_ok else "no"))
    for opt in ("sleep=", "-icount"):
        print("  data: %r in e8l's line: %d" % (opt, mine.count(opt)))
    rb = [l[len("build_record_sha256="):] for l in rlines if l.startswith("build_record_sha256=")]
    check("run_build_e8l", rb == [BUILD_SHA], "run.txt's build_record_sha256 line(s): %s" % rb)
    rs = [l[len("e8_run_q5_sh_sha256="):] for l in rlines if l.startswith("e8_run_q5_sh_sha256=")]
    im = [l for l in rlines if l.startswith("image=")]
    hd = [l for l in rlines if l.startswith("repo_head=")]
    check("run_sh_e8l", rs == [E8_RUN_SH] and im == ["image=e8l"] and hd == ["repo_head=" + BUILD_COMMIT],
          "run.txt's e8_run_q5_sh_sha256 %s (the uses file: %s), %s and %s" % (rs, E8_RUN_SH, im, hd))
    rc, out = run(["/usr/bin/sha256sum", os.path.join(RD, "serial.log")])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    size = len(read(os.path.join(RD, "serial.log")))
    check("serial_e8l", got == OWNER_RUN["serial_sha256"] and str(size) == OWNER_RUN["serial_bytes"],
          "serial.log sha256=%s bytes=%d; the owner's %s %s" % (got, size, OWNER_RUN["serial_sha256"],
                                                                OWNER_RUN["serial_bytes"]))
    st = [l for l in rlines if l.startswith("start_utc=")]
    en = [l for l in rlines if l.startswith("end_utc=")]

    # 4. R307's read check
    rc, out = run(["/usr/bin/grep", "^trial_ifs_checksums ", BUILD])
    out = out.decode("utf-8", "replace")
    tl = out.split("\n")[0] if out else ""
    check("checksums_record", out.count("\n") == 1 and tl.startswith("trial_ifs_checksums clone=[] trial=[] "),
          "the build record's line: %s" % t(tl))
    for n, cp in LISTINGS:
        raw = os.path.join(LOGS, "dumpifs-list-%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        out = out.decode().strip()
        check("checksums_%s" % n, out == "0", "grep -c '^Checksums:' of %s printed %s" % (t(raw), out or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, cp)])

    # 5. the tie to 50d0713
    for path, want in TIES:
        b_stop, b_build, b_head = blob(STOP_REV, path), blob(BUILD_COMMIT, path), blob("HEAD", path)
        wt = read(path)
        ok = sha(b_stop) == want and b_stop == b_build == b_head == wt
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (q5-files.sha256: %s); at %s, at HEAD and in the working tree: %s" % (
                  path, STOP_REV, sha(b_stop), want, BUILD_COMMIT[:7], "the same bytes" if ok else "NOT the same"))
    for name, path, old in SRC:
        rec = [l for l in blines if l.startswith("file %s " % name)]
        words = rec[0].split() if len(rec) == 1 else []
        rsha = words[3][len("sha256="):] if len(words) == 5 and words[3].startswith("sha256=") else None
        rbytes = words[4][len("bytes="):] if len(words) == 5 and words[4].startswith("bytes=") else None
        rpath = words[2] if len(words) == 5 else None
        b_stop = blob(STOP_REV, path)
        b_old = blob(old, path) if old else b_stop
        ok = (b_stop is not None and rsha == sha(b_stop) and rbytes == str(len(b_stop)) and rpath == "clone/" + path
              and b_old == b_stop)
        check("src_%s" % name, ok, "record %s sha256=%s bytes=%s; %s at %s sha256=%s bytes=%s%s" % (
            rpath, rsha, rbytes, path, STOP_REV, sha(b_stop), len(b_stop) if b_stop is not None else None,
            "; the same blob at %s: %s" % (old, "yes" if b_old == b_stop else "NO") if old else ""))
    want_copy = (blob(STOP_REV, "target/secpol/lab-policy.txt") or b"") + (
        blob(STOP_REV, "docs/evidence/S-02/q5/e8mon-type.txt") or b"")
    pc = [l for l in blines if l.startswith("file policy_copy ")]
    pw = pc[0].split() if len(pc) == 1 else []
    rsha = pw[3][len("sha256="):] if len(pw) == 5 else None
    copy_f = read(os.path.join(S, "e8-bin", "policy-copy.txt"))
    staged = read(os.path.join(S, "image-e8l", "stage", "policy.txt"))
    ok = rsha == sha(want_copy) and copy_f == want_copy and staged == want_copy and len(want_copy) > 12086
    check("policy_copy", ok, "record policy_copy sha256=%s; lab-policy.txt + e8mon-type.txt at %s: sha256=%s bytes=%d;"
          " e8-bin/policy-copy.txt %s it; image-e8l/stage/policy.txt %s it" % (
              rsha, STOP_REV, sha(want_copy), len(want_copy), "is" if copy_f == want_copy else "is NOT",
              "is" if staged == want_copy else "is NOT"))

    # 6. R312: the shadow guards and no field 2
    sh = [l for l in blines if l.startswith("trial_shadow")]
    ok = len(sh) == 1 and sh[0].startswith(SHADOW_HEAD) and all(p in sh[0] for p in SHADOW_PARTS)
    check("shadow_record", ok, "one 'trial_shadow' line, %s..., with %s: %s" % (
        SHADOW_HEAD.strip(), "; ".join(SHADOW_PARTS), "yes" if ok else "no (%d line(s))" % len(sh)))
    bf = [l for l in blines if l.startswith("trial_build_files=")]
    check("shadow_build_files", len(bf) == 1 and bf[0].startswith("trial_build_files=same "),
          "the record's trial_build_files line(s): %s" % bf)
    rc, out = run([sys.executable, "-I", "-B", NOFIELD2] + inputs,
                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_q5a=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_q5a=PASS (4 of 4 pairs PASS)"),
          "no field 2 of the 6 shadow files in the %d inputs: %s" % (len(inputs), last))

    # data: the owner's lines, and the kernel log during the block
    for d in OWNER_DATA:
        print("data: " + d)
    if len(en) == 1 and len(st) == 1:
        print("data: run.txt %s %s" % (st[0], en[0]))
        kernel_log(BLOCK_START, en[0][len("end_utc="):])
    else:
        print("kernel_log: not read (run.txt has not one start_utc and one end_utc)")
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 57 step 1: the read checks on the owner's stop-Q5 block-B build
and its two boots (e8a, e8b), before E8's readout.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_q5b.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e8q5/readcheck.py (block A's) with block B's values and two boots in
place of one, the two-boot form of docs/evidence/S-02/e8/readcheck.py (E8's first record), and NEXT 57's list:
0. the owner's build lines (NEXT 57) as the record holds them: one commit=ec84d47... line, one trial= line
   (trial=SAME), build_q5b=OK as the last line, script_sha256= the blob of q5/build-q5b.sh at that commit (c83a3625...);
   one e8a_ktrace_rows=C9 and one e8b_ktrace_rows=none line (the owner's "5. image e8a (ktrace-rows: C9)", "6. image
   e8b (ktrace-rows: none)"); (stricter) one learned_check=ok statements=2 line, and the trial, e8a and e8b mkqnximage
   command lines each end with the clone's mkqnximage_args, which hold --secpol=secure once (enforcing, unchanged).
1. build: the build record ~/s02-scratch/q5b/records/build-q5b.txt has the SHA-256 the owner's command printed
   (NEXT 57): 11293266...0c00.
2. block: the block's log (build/run-block/<block sha256>-20261201T163625Z.log) says `run-block: block exit=0` and
   `run-block: run-time check: PASS` with the owner's `execs checked: 991` and `pinned QEMU programs traced
   (locks/host-tools.lock): 4`, and `== block-q5b summary: e8-run-q5 1:e8a exit=0 2:e8b exit=0`; the block file
   run-block kept (build/run-block/<sha256>.sh) has that SHA-256 (R322's listing) and is q5/block-q5b.sh at HEAD.
3. each boot (e8a, e8b): the log's e8-run-q5 result line has the values the owner sent (NEXT 57); the word diff it
   printed is byte for byte the run folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the two
   command lines (ref-qemu.txt, the lab's, and qemu-line.txt, this boot's) differ only in the run folder's prefix of the
   -drive, -kernel, -pidfile, -serial and -monitor paths: the same number of words, exactly five words differ, each
   after one of those five options, each equal after the one swap `build/run/lab-20261119T173829Z/` ->
   `~/s02-scratch/q5b/runs/<boot>/`; run.txt names the build record's SHA-256, e8-run-q5.sh's (cedf0b0b..., the uses
   file), image=<x> and repo_head=ec84d47...; (stricter) run.txt's three image file lines have the SHA-256 and size the
   build record gives that image; serial.log has the SHA-256 and size the owner sent.
4. R307's read check: the build record's trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the four raw listings build-q5b.sh read (clone, trial, e8a, e8b, under
   ~/s02-scratch/q5b/records/build-q5b-logs/), each first shown to exist and be non-empty. As data, not decisive: each
   raw listing against the copy build-q5b.sh made of it (cmp), and its line count.
5. the tie to 50d0713 and ec84d47 (NEXT 57, R322): the blobs of q5/build-q5b.sh, q5/e8-run-q5.sh, q5/block-q5b.sh,
   q5/e8mon-type.txt, scratch/e8q5_autorun.sh and scratch/e8q5_readout.py at 50d0713 have the SHA-256s 50d0713's
   q5-files.sha256 gives, each is the same blob at the build's commit (ec84d47) and at HEAD, and the file in the working
   tree is that blob; q5/e8mon-learned.txt's blob at ec84d47 (R322's commit) is the same at HEAD and in the working
   tree; the build record's `file` lines for e8_monitor_src, e8_lab_test_src, e8q5_autorun_src, lab_policy_src,
   e8mon_type_src (each at 50d0713; e8_monitor.c and e8_lab_test.c also the same blobs as at ebde21b, E8's first
   record) and e8mon_learned_src (at ec84d47) have the SHA-256, size and clone path of those blobs; the lab policy is
   the same blob at 50d0713, ec84d47 and HEAD; and the record's policy_copy, e8-bin/policy-copy.txt, both images'
   staged stage/policy.txt and the record's e8a_staged_policy and e8b_staged_policy lines are all the lab policy's
   blob followed by e8mon-type.txt's blob, followed by e8mon-learned.txt's blob, byte for byte.
6. R312: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines clone=2
   trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1 (guard 4);
   trial_build_files=same; and no field 2 of any of the 8 shadow files (nor a part of one) is in any input
   (e8q5/nofield2_q5b.py, which runs q3b/nofield2.py for each of 4 pairs).
Data, no check (NEXT 57): what NEXT 57 says of the machine before the block; this build's monitor, lab_test and
libsecpolev binaries and the staged files of both images against E8's first build record (e8/records/build-q3.txt,
committed), file by file; the kernel log's I/O-error lines, each with its kernel time, its disk and its time in UTC
(boot time = the clock at the read minus /proc/uptime; an estimate), which fall in the block's window (the block's
start, NEXT 57, to e8b's run.txt end_utc), the newest kernel line's time, and the last "Time jumped" line.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8q5/readcheck_q5b.py
"""

import datetime
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q5b")
RUNS = {"e8a": "e8a-20261201T163625Z", "e8b": "e8b-20261201T164044Z"}
BUILD = os.path.join(S, "records", "build-q5b.txt")
LOGS = os.path.join(S, "records", "build-q5b-logs")
BLOCK_SHA = "500b22c5b133886185504885a41e244da1e0db70c61144b22b7b3115250c3bbc"
BLOCK_START = "2026-12-01T16:36:25Z"
LOG = "build/run-block/%s-20261201T163625Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261201T163625Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "1129326637ef2680cb9179ee11cd045c7c0c0c31edbfd54678e2fe0fca438c00"
BUILD_COMMIT = "ec84d47bf5ee425da393c58f1ae8dfdab965a235"
BUILD_SCRIPT = "c83a36257fe3fcd0481b2efeb773e5c42d57b564f7d56e21d2d82af910057d28"
E8_RUN_SH = "cedf0b0be5db91f837ab691dd2f36b69f7b32155cdf06c403ebf411f4a567bfc"
OWNER_EXECS = ["execs checked: 991;", "pinned QEMU programs traced (locks/host-tools.lock): 4;"]
OWNER_SUMMARY = "== block-q5b summary: e8-run-q5 1:e8a exit=0 2:e8b exit=0"
OWNER_RUN = {
    "e8a": {"qemu_rc": "0", "stop_how": "guest",
            "serial_sha256": "e1179e3b8f2c7d24d2e488e10f49b00a63c032185ea38ca7f7d9fae3795f8842",
            "serial_bytes": "18176439", "done_lines": "1"},
    "e8b": {"qemu_rc": "0", "stop_how": "guest",
            "serial_sha256": "ff64414ce8097dfa05bb9ac6c22864cc68335a8b8717c4a4241d4eec0f7af293",
            "serial_bytes": "4920455", "done_lines": "1"}}
OWNER_ROWS = {"e8a": "C9", "e8b": "none"}
OWNER_DATA = ["NEXT 57 gives the owner's build and block lines only; it does not say whether Docker Desktop was quit "
              "before the block (R322 order item 2): not stated, so not recorded as done"]
OLD_PREFIX = "build/run/lab-20261119T173829Z/"
NEW_PREFIX = {x: "~/s02-scratch/q5b/runs/%s/" % n for x, n in RUNS.items()}
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
STOP_REV = "50d0713"
RULING_REV = BUILD_COMMIT  # R322's commit, which added q5/e8mon-learned.txt
FILES_LIST = "docs/evidence/S-02/q5-files.sha256"
TIES = [("docs/evidence/S-02/q5/build-q5b.sh", BUILD_SCRIPT),
        ("docs/evidence/S-02/q5/e8-run-q5.sh", E8_RUN_SH),
        ("docs/evidence/S-02/q5/block-q5b.sh", BLOCK_SHA),
        ("docs/evidence/S-02/q5/e8mon-type.txt", "3802e37a1560cd11d87370eb055d7e894a156f0d4b94f746afe92aba1a31744a"),
        ("docs/evidence/S-02/scratch/e8q5_autorun.sh",
         "bdc91ed479a910fa1f17b3f372e52eb22873c05c84878c6063d241112420a417"),
        ("docs/evidence/S-02/scratch/e8q5_readout.py",
         "a698469d1da6fbf83621c745e52d0a43f9930eb22356eb85d96930d75ac8bcf1")]
LEARNED = ("docs/evidence/S-02/q5/e8mon-learned.txt", "397d5000a130c4ee98bc0f201a46e09a59d6f8a9175a38e4c73218e0ec87c782")
LAB_POLICY = "target/secpol/lab-policy.txt"
TYPE_FILE = "docs/evidence/S-02/q5/e8mon-type.txt"
SRC = [("e8_monitor_src", "docs/evidence/S-02/scratch/e8_monitor.c", STOP_REV, "ebde21b"),
       ("e8_lab_test_src", "docs/evidence/S-02/scratch/e8_lab_test.c", STOP_REV, "ebde21b"),
       ("e8q5_autorun_src", "docs/evidence/S-02/scratch/e8q5_autorun.sh", STOP_REV, None),
       ("lab_policy_src", LAB_POLICY, STOP_REV, None),
       ("e8mon_type_src", TYPE_FILE, STOP_REV, None),
       ("e8mon_learned_src", LEARNED[0], RULING_REV, None)]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = ["clone", "trial", "e8a", "e8b"]
NOFIELD2 = "docs/evidence/S-02/e8q5/nofield2_q5b.py"
FIRST_RECORD = "docs/evidence/S-02/e8/records/build-q3.txt"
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


def rundir(x):
    return os.path.join(S, "runs", RUNS[x])


def utc(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def filerec(lines, name):
    """The record's one `file <name> <path> sha256=<hex> bytes=<n>` line as (path, sha, bytes), else None."""
    rec = [l for l in lines if l.startswith("file %s " % name)]
    w = rec[0].split() if len(rec) == 1 else []
    if len(w) == 5 and w[3].startswith("sha256=") and w[4].startswith("bytes="):
        return w[2], w[3][len("sha256="):], w[4][len("bytes="):]
    return None


def kernel_log(first_start, last_end):
    """Data only: the kernel log's I/O-error lines with their times, and which fall in the block's window."""
    print("kernel log (data, NEXT 57): I/O-error lines; block window %s .. %s" % (first_start, last_end))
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
    for l in faults:
        if l not in io:
            print("  other: %s" % l.strip())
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
    for x in RUNS:
        inputs += [os.path.join(rundir(x), f) for f in (
            "run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt", "serial.log")]
    inputs += [os.path.join(LOGS, "dumpifs-list-%s.txt" % n) for n in LISTINGS]
    inputs += [os.path.join(S, "trial-cmp", "list-%s.txt" % n) for n in LISTINGS]
    inputs += [os.path.join(S, "e8-bin", "policy-copy.txt")]
    inputs += [os.path.join(S, "image-%s" % x, "stage", "policy.txt") for x in RUNS]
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
    check("build_last", bool(blines) and blines[-1] == "build_q5b=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    b = blob(BUILD_COMMIT, "docs/evidence/S-02/q5/build-q5b.sh")
    ss = [l for l in blines if l.startswith("script_sha256=")]
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and sha(b) == BUILD_SCRIPT,
          "the record's %s; q5/build-q5b.sh at %s sha256=%s (stop-q5.md: %s)" % (ss, BUILD_COMMIT[:7], sha(b),
                                                                                BUILD_SCRIPT))
    for x, want in OWNER_ROWS.items():
        kr = [l for l in blines if l.startswith("%s_ktrace_rows=" % x)]
        check("build_rows_%s" % x, kr == ["%s_ktrace_rows=%s" % (x, want)],
              "the record's %s_ktrace_rows line(s): %s; the owner's: %s" % (x, kr, want))
    lc = [l for l in blines if l.startswith("learned_check=")]
    check("build_learned", lc == ["learned_check=ok statements=2 (%s)" % LEARNED[0]],
          "the record's learned_check line(s): %s" % lc)
    ma = [l[len("mkqnximage_args="):] for l in blines if l.startswith("mkqnximage_args=")]
    ok = len(ma) == 1 and ma[0].split().count("--secpol=secure") == 1 and "--secpol=open" not in ma[0]
    for x in ("trial", "e8a", "e8b"):
        cl = [l for l in blines if l.startswith("cmd mkqnximage-%s: " % x)]
        m = re.match(r"^cmd mkqnximage-%s: \(cd \S+ && \[env:mki\] \S+/mkqnximage (.*)\)$" % x, cl[0]) \
            if len(cl) == 1 else None
        same = bool(m) and len(ma) == 1 and m.group(1) == ma[0]
        print("  data: mkqnximage-%s's arguments %s the clone's mkqnximage_args" % (x, "are" if same else "are NOT"))
        ok = ok and same
    check("build_enforcing", ok, "the trial, e8a and e8b mkqnximage lines end with the clone's mkqnximage_args, which hold "
          "--secpol=secure once: %s" % ("yes" if ok else "no"))

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 57: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 57): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q5b summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    at_head = blob("HEAD", "docs/evidence/S-02/q5/block-q5b.sh")
    check("block_file", sha(copy) == BLOCK_SHA and at_head == copy,
          "%s sha256=%s; q5/block-q5b.sh at HEAD %s it" % (BLOCK_COPY, sha(copy),
                                                          "equals" if at_head == copy else "differs from"))

    # 3. each boot
    ends = {}
    for x in RUNS:
        rd = rundir(x)
        res = [l for l in lines if l.startswith("e8-run-q5: %s: qemu_rc=" % x)]
        kv = dict(w.split("=", 1) for w in res[0][len("e8-run-q5: %s: " % x):].split()) if len(res) == 1 else {}
        check("run_%s" % x, kv == OWNER_RUN[x], "the log's e8-run-q5 %s line: %s; the owner's (NEXT 57): %s" % (
            x, t(res[0]).strip() if len(res) == 1 else "%d lines" % len(res),
            " ".join("%s=%s" % i for i in OWNER_RUN[x].items())))
        try:
            a = next(i for i, l in enumerate(lines) if l.startswith("e8-run-q5: %s: " % x) and
                     l.endswith("word diff (R223):"))
            bb = next(i for i, l in enumerate(lines) if i > a and l.startswith("e8-run-q5: %s: running QEMU" % x))
            printed = "\n".join(lines[a + 1:bb]) + "\n"
        except StopIteration:
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%s" % x, printed == wd,
              "the %s word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
                  x, "equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        rlines = read(os.path.join(rd, "run.txt")).decode("utf-8", "replace").split("\n")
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
        rs = [l[len("e8_run_q5_sh_sha256="):] for l in rlines if l.startswith("e8_run_q5_sh_sha256=")]
        im = [l for l in rlines if l.startswith("image=")]
        hd = [l for l in rlines if l.startswith("repo_head=")]
        check("run_sh_%s" % x, rs == [E8_RUN_SH] and im == ["image=" + x] and hd == ["repo_head=" + BUILD_COMMIT],
              "%s run.txt's e8_run_q5_sh_sha256 %s (the uses file: %s), %s and %s" % (x, rs, E8_RUN_SH, im, hd))
        oks = []
        for k in ("ifs", "vmdk", "disk"):
            r_run, r_build = filerec(rlines, "%s_%s" % (x, k)), filerec(blines, "%s_%s" % (x, k))
            oks.append(r_run is not None and r_build is not None and r_run[1:] == r_build[1:])
            print("  %s_%s: run.txt %s; build record %s" % (x, k, r_run and r_run[1:], r_build and r_build[1:]))
        check("run_image_%s" % x, all(oks), "%s run.txt's three image files have the build record's sha256 and size: "
              "%s" % (x, "yes" if all(oks) else "no"))
        rc, out = run(["/usr/bin/sha256sum", os.path.join(rd, "serial.log")])
        got = out.split()[0].decode() if rc == 0 and out.split() else None
        size = len(read(os.path.join(rd, "serial.log")))
        check("serial_%s" % x, got == OWNER_RUN[x]["serial_sha256"] and str(size) == OWNER_RUN[x]["serial_bytes"],
              "%s serial.log sha256=%s bytes=%d; the owner's %s %s" % (
                  x, got, size, OWNER_RUN[x]["serial_sha256"], OWNER_RUN[x]["serial_bytes"]))
        st = [l for l in rlines if l.startswith("start_utc=")]
        en = [l for l in rlines if l.startswith("end_utc=")]
        print("  data: %s run.txt %s %s" % (x, st, en))
        ends[x] = en[0][len("end_utc="):] if len(en) == 1 else None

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

    # 5. the tie to 50d0713 and ec84d47
    listed = (blob(STOP_REV, FILES_LIST) or b"").decode("utf-8", "replace").split("\n")
    for path, want in TIES:
        b_stop, b_build, b_head = blob(STOP_REV, path), blob(BUILD_COMMIT, path), blob("HEAD", path)
        wt = read(path)
        in_list = ("%s  %s" % (want, path)) in listed
        ok = sha(b_stop) == want and in_list and b_stop == b_build == b_head == wt
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (%s at %s lists %s: %s); at %s, at HEAD and in the working tree: %s" % (
                  path, STOP_REV, sha(b_stop), FILES_LIST, STOP_REV, want, "yes" if in_list else "NO",
                  BUILD_COMMIT[:7], "the same bytes" if b_stop == b_build == b_head == wt else "NOT the same"))
    b_rule, b_head, wt = blob(RULING_REV, LEARNED[0]), blob("HEAD", LEARNED[0]), read(LEARNED[0])
    b_before = blob(STOP_REV, LEARNED[0])
    ok = sha(b_rule) == LEARNED[1] and b_rule == b_head == wt
    check("tie_e8mon_learned_txt", ok, "%s at %s (R322) sha256=%s (want %s); at HEAD and in the working tree: %s; "
          "data: at %s it %s" % (LEARNED[0], RULING_REV[:7], sha(b_rule), LEARNED[1],
                                 "the same bytes" if b_rule == b_head == wt else "NOT the same", STOP_REV,
                                 "does not exist" if b_before is None else "exists"))
    for name, path, rev, old in SRC:
        rec = filerec(blines, name)
        b_rev = blob(rev, path)
        b_old = blob(old, path) if old else b_rev
        ok = (b_rev is not None and rec is not None and rec == ("clone/" + path, sha(b_rev), str(len(b_rev)))
              and b_old == b_rev)
        check("src_%s" % name, ok, "record %s; %s at %s sha256=%s bytes=%s%s" % (
            rec, path, rev, sha(b_rev), len(b_rev) if b_rev is not None else None,
            "; the same blob at %s: %s" % (old, "yes" if b_old == b_rev else "NO") if old else ""))
    lab = [blob(r, LAB_POLICY) for r in (STOP_REV, BUILD_COMMIT, "HEAD")]
    check("lab_policy_unchanged", lab[0] is not None and lab[0] == lab[1] == lab[2] == read(LAB_POLICY),
          "%s is the same blob at %s, %s, HEAD and in the working tree: %s" % (
              LAB_POLICY, STOP_REV, BUILD_COMMIT[:7], "yes" if lab[0] == lab[1] == lab[2] == read(LAB_POLICY)
              else "no"))
    want_copy = (lab[0] or b"") + (blob(STOP_REV, TYPE_FILE) or b"") + (b_rule or b"")
    pc = filerec(blines, "policy_copy")
    copy_f = read(os.path.join(S, "e8-bin", "policy-copy.txt"))
    staged = {x: read(os.path.join(S, "image-%s" % x, "stage", "policy.txt")) for x in RUNS}
    srec = {x: filerec(blines, "%s_staged_policy" % x) for x in RUNS}
    wantrec = (sha(want_copy), str(len(want_copy)))
    ok = (pc is not None and pc[1:] == wantrec and copy_f == want_copy and len(want_copy) == 12086 + 454 + 681
          and all(staged[x] == want_copy for x in RUNS) and all(srec[x] is not None and srec[x][1:] == wantrec
                                                                for x in RUNS))
    check("policy_copy", ok, "lab-policy.txt + e8mon-type.txt at %s + e8mon-learned.txt at %s: sha256=%s bytes=%d; "
          "record policy_copy %s; e8-bin/policy-copy.txt %s it; image-e8a/stage/policy.txt %s it; "
          "image-e8b/stage/policy.txt %s it; record e8a_staged_policy %s, e8b_staged_policy %s" % (
              STOP_REV, RULING_REV[:7], sha(want_copy), len(want_copy), pc and pc[1:],
              "is" if copy_f == want_copy else "is NOT", "is" if staged["e8a"] == want_copy else "is NOT",
              "is" if staged["e8b"] == want_copy else "is NOT", srec["e8a"] and srec["e8a"][1:],
              srec["e8b"] and srec["e8b"][1:]))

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
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_q5b=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_q5b=PASS (4 of 4 pairs PASS)"),
          "no field 2 of the 8 shadow files in the %d inputs: %s" % (len(inputs), last))

    # data: the owner's lines, E8's first build against this one, and the kernel log during the block
    for d in OWNER_DATA:
        print("data: " + d)
    first = (read(FIRST_RECORD) or b"").decode("utf-8", "replace").split("\n")
    print("data: this build's files against E8's first build record (%s, sha256 %s), by name:" % (
        FIRST_RECORD, sha(read(FIRST_RECORD))))
    names = sorted({l.split()[1] for l in blines + first if l.startswith("file ") and len(l.split()) == 5 and
                    (l.split()[1].startswith(("e8a_staged_", "e8b_staged_")) or
                     l.split()[1] in ("e8_monitor_bin", "e8_lab_test_bin", "e8_libsecpolev", "e8_monitor_src",
                                      "e8_lab_test_src", "lab_policy_src"))})
    for n in names:
        a, q = filerec(first, n), filerec(blines, n)
        print("  %s: %s" % (n, "same sha256 and size" if a and q and a[1:] == q[1:] else
                            "first %s; this %s" % (a and a[1:], q and q[1:])))
    if ends.get("e8b"):
        kernel_log(BLOCK_START, ends["e8b"])
    else:
        print("kernel_log: not read (e8b's run.txt has not one end_utc)")
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

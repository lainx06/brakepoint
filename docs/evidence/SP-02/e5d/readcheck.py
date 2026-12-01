#!/usr/bin/env python3
"""throwaway, not product code (SP-02 scope 1, E5d). NEXT 60 step 1: the read checks of stop-1.md's form (section 7;
plan.md section 2.4) before E5d's readout.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; TZ=UTC too for journalctl; HOME too for nofield2_q4c.py) and stdin from /dev/null.
Prints each command and its output, the home folder written as ~ (as data, by str.replace), one line per check, and
readcheck=PASS or readcheck=FAIL last. It is docs/evidence/S-02/e5c/readcheck.py (57b01a4) with stop 1's values: the
same build record and commit (stop Q4c's image, reused, plan 2.1), six e5o boots of block-e5d.sh, no e5r. It is that
form, not a new read check, so no seed try is made (R317 item 4). Its one change of method is the kernel log's clock
(S-02's lesson: kernel-log times map to UTC from the journal's boot list, not the clock minus /proc/uptime); both are
data, not checks.
0. the build record as stop Q4c's read check and stop 1's reuse check read it: one commit=5d4586b... line, exactly one
   trial= line (trial=SAME), one line each of trial_ifs_listing=same, trial_ifs_image_lines=ok, trial_ifs_files=same,
   trial_build_date=ok, trial_build_files=same, build_q4c=OK as the last line, script_sha256= the blob of
   q4c/build-q4c.sh at that commit (b0ee00de...); one e5c_vs_clone_image=stage/ktrace-rows line and one
   e5c_ktrace_rows=none line.
1. build: the build record has the SHA-256 that stop 1's reuse record (HEAD's blob of e5d/reuse-check.txt, its
   reuse.record=PASS line) and stop Q4c's read check give: cbe6d1e4...85c9; the reuse record ends reuse=YES.
2. block: the block's log (build/run-block/<block sha256>-20261201T195652Z.log) says `block-e5d: HEAD 5b31e28` first
   (the owner's HEAD, NEXT 60), `run-block: block exit=0` and `run-time check: PASS` with the owner's `execs checked:
   1255` and `pinned QEMU programs traced (locks/host-tools.lock): 12`, and the owner's summary line (NEXT 60); the
   block file run-block kept (build/run-block/<sha256>.sh) has that SHA-256 and is e5d/block-e5d.sh at HEAD.
3. each boot, in the block's order: the log's six e5-run-q4c result lines name the run folders NEXT 60 lists, in its
   order, each with qemu_rc=0 stop_how=guest done_lines=1 (the owner's, NEXT 60) and the serial_sha256 and
   serial_bytes of run.txt and of the serial.log on disk (the size is data); the word diff the log printed is byte for
   byte the run folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; ref-qemu.txt is line 3 of
   T-04d's matrix-reference commands.txt; the two lines have the same number of words, exactly six differ: the word
   after -smp (2 -> 1), and one after each of -drive -kernel -pidfile -serial -monitor, each equal after the one swap
   `build/run/matrix-reference-<UTC>/` -> `~/s02-scratch/q4c/runs/<boot>/`; no `sleep=` (R216), no -icount; the three
   image files run.txt names have the build record's e5c_ifs, e5c_vmdk and e5c_disk SHA-256s; run.txt names the build
   record's SHA-256, e5-run-q4c.sh's (8c99e8e4..., the uses file), image=e5o, its own folder, and repo_head 5b31e28
   (the block's HEAD). Data: start_utc, end_utc, the qemu= line, and the image copies' SHA-256s on disk now.
4. R307's read check: the build record's one trial_ifs_checksums line reads `clone=[] trial=[]`, and `grep -c
   '^Checksums:'` prints 0 for each of the three raw listings build-q4c.sh read, each first shown to exist and be
   non-empty (data: each against the copy build-q4c.sh made of it, and its line count).
5. the scripts tied to their blobs: q4c/e5-run-q4c.sh at dfc5464 (8c99e8e4...) and e5d/block-e5d.sh at f59f710
   (bd2b9671...) are the same blob at the block's HEAD (5b31e28), at HEAD and in the working tree; scratch/e5c_gate.py
   at dfc5464 (a9bb705b...), scratch/e5_gate.py at 0c8112a (77b52010...) and e5d/e5d_gate.py at f59f710 (23d4091a...)
   are the same blob at f59f710 (the readout's --rev), at HEAD and in the working tree; block-e5d.sh's `# uses:` line
   names e5-run-q4c.sh with 8c99e8e4.... Data: `git diff --name-only` from the build's commit to the block's HEAD
   (paths outside docs/ and CLAUDE.md).
6. R312: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines clone=2
   trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1; and no field 2
   of any of the 6 shadow files (nor a part of one) is in any input (S-02/e5c/nofield2_q4c.py, unchanged, which runs
   q3b/nofield2.py for each of 4 pairs).
Data, no check (NEXT 60): the owner's blockcheck line and machine note as NEXT 60 gives them; the journal's boot list
(TZ=UTC) and the boot's start from it; the kernel log's I/O-error lines and journald's "Time jumped" lines, each with
its kernel time and its time in UTC by that boot start, and which fall in the block's window (the first run.txt's
start_utc to the last one's end_utc, 5 s margin each side); the journal's own kernel lines in that window (its stored
times, the host name not printed), each beside the kernel log's line with the same text and its mapped time; the older
clock-minus-uptime estimate beside it.
Usage (repository root): python3 -I -B docs/evidence/SP-02/e5d/readcheck.py
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q4c")
RUNS = ["e5o-20261201T195652Z", "e5o-20261201T195752Z", "e5o-20261201T195853Z", "e5o-20261201T195954Z",
        "e5o-20261201T200054Z", "e5o-20261201T200156Z"]
BUILD = os.path.join(S, "records", "build-q4c.txt")
LOGS = os.path.join(S, "records", "build-q4c-logs")
BLOCK_SHA = "bd2b9671a336e3a6cdf08d18326c8ae2b152562da464cf394d00e037dcde3ba7"
LOG = "build/run-block/%s-20261201T195652Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261201T195652Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BLOCK_PATH = "docs/evidence/SP-02/e5d/block-e5d.sh"
REUSE = "docs/evidence/SP-02/e5d/reuse-check.txt"
BUILD_SHA = "cbe6d1e4fa4d5537310af0d702a5bb79777b159fc9db8804b8e04c590f4685c9"
BUILD_COMMIT = "5d4586bd8e0d65c645b3f63ff2a1a4e5810f1d1d"
RUN_HEAD = "5b31e285440aac36d736f67f857b5c51ff2d1242"
STOP1 = "f59f710"
BUILD_SCRIPT = "b0ee00de7107b60eb971c2947e79dcf411020599a3a1a438431f3a3110471972"
E5_RUN_SH = "8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4"
GATEC_SHA = "a9bb705b53e51088ce460d9de15e8415a0aea85204a64510adf91b08b0059b60"
GATE_SHA = "77b52010d0b25bbb499fcb4ff84ef5d97efdadd601e9678b96bb407d87da00ee"
GATED_SHA = "23d4091ab83c010d8ab1068b3747375a69cd314233fdeda20ff133eadf440c74"
OWNER_EXECS = ["execs checked: 1255;", "pinned QEMU programs traced (locks/host-tools.lock): 12;"]
OWNER_SUMMARY = ("== block-e5d summary: e5-run-q4c 1:e5o exit=0 2:e5o exit=0 3:e5o exit=0 4:e5o exit=0 5:e5o exit=0 "
                 "6:e5o exit=0")
OWNER_RUN = {"qemu_rc": "0", "stop_how": "guest", "done_lines": "1"}
REF_O = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt"
AFTER = ["-smp", "-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
# (path, the commit that names its blob, its SHA-256 there, the commits and places it must equal)
TIES = [("docs/evidence/S-02/q4c/e5-run-q4c.sh", "dfc5464", E5_RUN_SH, [RUN_HEAD, "HEAD"]),
        (BLOCK_PATH, STOP1, BLOCK_SHA, [RUN_HEAD, "HEAD"]),
        ("docs/evidence/S-02/scratch/e5c_gate.py", "dfc5464", GATEC_SHA, [STOP1, "HEAD"]),
        ("docs/evidence/S-02/scratch/e5_gate.py", "0c8112a", GATE_SHA, [STOP1, "HEAD"]),
        ("docs/evidence/SP-02/e5d/e5d_gate.py", STOP1, GATED_SHA, ["HEAD"])]
TRIAL_LINES = ["trial_ifs_listing=same ", "trial_ifs_image_lines=ok ", "trial_ifs_files=same ", "trial_build_date=ok ",
               "trial_build_files=same "]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = {"dumpifs-list-clone": "trial-cmp/list-clone.txt", "dumpifs-list-trial": "trial-cmp/list-trial.txt",
            "dumpifs-list-e5c": "trial-cmp/list-e5c.txt"}
IMG_FILES = {"e5c_ifs": "image/output/ifs.bin", "e5c_vmdk": "image/output/disk-qemu.vmdk",
             "e5c_disk": "image/output/disk-qemu"}
NOFIELD2 = "docs/evidence/S-02/e5c/nofield2_q4c.py"
OWNER_DATA = ["blockcheck (the owner's paste, NEXT 60): `blockcheck PASS (icount values checked: 1)`",
              "the machine (the owner, NEXT 60): the block ran \"with Docker Desktop quit\"; no `wsl -l -v` output is "
              "in NEXT 60"]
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


def utc(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def fmt(d):
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def kernel_log(first_start, last_end):
    """Data only: the kernel log's I/O-error and "Time jumped" lines, mapped to UTC by the journal's boot list."""
    print("kernel log (data, NEXT 60): I/O-error lines; block window %s .. %s" % (first_start, last_end))
    jenv = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TZ": "UTC"}
    rc, out = run(["/usr/bin/timeout", "10", "/usr/bin/journalctl", "--list-boots", "--no-pager"], quiet=True,
                  env=jenv)
    blist = out.decode("utf-8", "replace").splitlines()
    for line in blist[-3:]:
        print("  boots: " + line)
    cur = [l for l in blist if re.match(r"^\s*0\s+[0-9a-f]{32}\s", l)]
    m = re.match(r"^\s*0\s+[0-9a-f]{32}\s+\w{3} (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) UTC ", cur[0]) if len(cur) == 1 else None
    if not m:
        print("kernel_log: not mapped (the journal's boot list has no one boot 0 line with a UTC time)")
        return
    boot = datetime.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    print("  data: boot 0's first journal entry (the journal's boot list, TZ=UTC): %s; kernel times below are mapped "
          "to UTC from it (S-02's lesson)" % fmt(boot))
    now = datetime.datetime.now(datetime.timezone.utc)
    up = float(read("/proc/uptime").split()[0])
    est = now - datetime.timedelta(seconds=up)
    print("  data: the older estimate, the clock at the read %s minus /proc/uptime %.2f s: %s, %+.0f s from the boot "
          "list's (not used)" % (fmt(now), up, fmt(est), (est - boot).total_seconds()))
    rc, out = run(["/usr/bin/timeout", "10", "/usr/bin/dmesg"], quiet=True)
    lines = out.decode("utf-8", "replace").splitlines()
    ws = (utc(first_start) - boot).total_seconds()
    we = (utc(last_end) - boot).total_seconds()
    print("  data: the window in kernel time: about %.1f s .. %.1f s; kernel log lines: %d" % (ws, we, len(lines)))
    pat = re.compile(r"traps|segfault|general protection|fatal signal|i/o error|hardware error|mce", re.I)
    faults = [l for l in lines if pat.search(l)]
    io = [l for l in lines if re.search(r"i/o error", l, re.I)]
    jumps = [l for l in lines if "Time jumped" in l]
    print("  data: lines matching suite-e5a.txt's pattern: %d; of them I/O-error lines: %d; journald 'Time jumped' "
          "lines: %d" % (len(faults), len(io), len(jumps)))
    inside = []
    for kind, group in (("io", io), ("jump", jumps)):
        for l in group:
            mm = re.match(r"\[\s*([0-9.]+)\]", l)
            k = float(mm.group(1)) if mm else None
            d = re.search(r"\b(sd[a-z]+)", l)
            when = fmt(boot + datetime.timedelta(seconds=k)) if k is not None else "?"
            inw = k is not None and ws - 5 <= k <= we + 5
            if inw and kind == "io":
                inside.append(l)
            print("  %s: kernel %s s, about %s, %s%s: %s" % (kind, mm.group(1) if mm else "?", when,
                                                           "disk %s, " % (d.group(1) if d else "?") if kind == "io"
                                                           else "", "IN the window" if inw else "outside", l.strip()))
    last = lines[-1] if lines else ""
    print("  data: the kernel log's last line: %s" % last.strip()[:200])
    since, until = fmt(utc(first_start) - datetime.timedelta(seconds=5)), fmt(utc(last_end) +
                                                                            datetime.timedelta(seconds=5))
    rc, out = run(["/usr/bin/timeout", "20", "/usr/bin/journalctl", "-k", "-b", "0", "--no-pager", "-o", "json",
                   "--output-fields=MESSAGE", "--since", since.replace("T", " ").rstrip("Z"), "--until",
                   until.replace("T", " ").rstrip("Z")], quiet=True, env=jenv)
    jl = [x for x in out.decode("utf-8", "replace").splitlines() if x.strip()]
    jio = 0
    for x in jl:
        try:
            e = json.loads(x)
            rt = datetime.datetime.fromtimestamp(int(e["__REALTIME_TIMESTAMP"]) / 1e6, datetime.timezone.utc)
            mono = int(e["__MONOTONIC_TIMESTAMP"]) / 1e6
            msg = e.get("MESSAGE")
            msg = msg if isinstance(msg, str) else "(not text)"
        except (ValueError, KeyError, TypeError):
            print("  journal: a line that is not one entry (%d bytes)" % len(x))
            continue
        jio += 1 if re.search(r"i/o error", msg, re.I) else 0
        print("  journal: stored %s, the journal's monotonic time %.3f s (another clock than the kernel log's; not "
              "mapped): %s" % (rt.strftime("%Y-%m-%dT%H:%M:%S.%fZ"), mono, t(msg)[:200]))
        for l in lines:
            mm = re.match(r"\[\s*([0-9.]+)\]\s?(.*)$", l)
            if mm and msg and msg in mm.group(2):
                k = boot + datetime.timedelta(seconds=float(mm.group(1)))
                if abs((k - rt).total_seconds()) <= 60:
                    print("    the kernel log's line at %s s, by the boot list %s: %+.1f s from the journal's stored "
                          "time (the mapping's error, about)" % (mm.group(1), fmt(k), (k - rt).total_seconds()))
    print("  data: the journal's own kernel lines stored %s .. %s: %d, of them I/O-error lines: %d" % (
        since, until, len(jl), jio))
    print("kernel_log: %d I/O-error line(s) in the block's window by the boot list (5 s margin each side); %d in the "
          "whole kernel log; %d in the journal's own window" % (len(inside), len(io), jio))


def main():
    me = read(os.path.realpath(__file__))
    print("readcheck: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    run(["/usr/bin/git", "rev-parse", "HEAD"])
    inputs = [BUILD, LOG, GUARD, BLOCK_COPY]
    for n in RUNS:
        inputs += [os.path.join(rundir(n), f) for f in (
            "run.txt", "ref-qemu.txt", "qemu-line.txt", "qemu-word-diff.txt", "serial.log")]
    inputs += [os.path.join(LOGS, "%s.txt" % n) for n in LISTINGS]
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

    # 0. the build record's lines
    check("build_commit", blines.count("commit=" + BUILD_COMMIT) == 1 and
          len([l for l in blines if l.startswith("commit=")]) == 1,
          "the record's commit= line: %s" % [l for l in blines if l.startswith("commit=")])
    tr = [l for l in blines if l.startswith("trial=")]
    check("build_trial", tr == ["trial=SAME"], "the record's trial= line(s): %s" % tr)
    for want in TRIAL_LINES:
        n = [l for l in blines if l.startswith(want.split("=")[0] + "=")]
        check("build_" + want.split("=")[0], len(n) == 1 and n[0].startswith(want),
              "the record's %s line(s): %s" % (want.split("=")[0], [x[:120] for x in n]))
    check("build_last", bool(blines) and blines[-1] == "build_q4c=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    b = blob(BUILD_COMMIT, "docs/evidence/S-02/q4c/build-q4c.sh")
    ss = [l for l in blines if l.startswith("script_sha256=")]
    bs = hashlib.sha256(b).hexdigest() if b is not None else None
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and bs == BUILD_SCRIPT,
          "the record's %s; q4c/build-q4c.sh at %s sha256=%s (stop-q4c.md: %s)" % (ss, BUILD_COMMIT[:7], bs,
                                                                                  BUILD_SCRIPT))
    n = [l for l in blines if l.startswith("e5c_vs_clone_image=")]
    check("build_e5c_vs_clone", len(n) == 1 and n[0].startswith("e5c_vs_clone_image=stage/ktrace-rows "),
          "the record's line(s): %s" % n)
    n = [l for l in blines if l.startswith("e5c_ktrace_rows=")]
    check("build_e5c_ktrace_rows", n == ["e5c_ktrace_rows=none"], "the record's line(s): %s" % n)
    img = {}
    for k in IMG_FILES:
        m = [l for l in blines if l.startswith("file %s " % k)]
        img[k] = re.search(r" sha256=([0-9a-f]{64}) ", m[0]).group(1) if len(m) == 1 and " sha256=" in m[0] else None
    print("  data: the build record's image files: %s" % " ".join("%s=%s" % (k, (v or "none")[:16])
                                                                 for k, v in img.items()))

    # 1. the build record against stop 1's reuse record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    rb = blob("HEAD", REUSE)
    rl = rb.decode("utf-8", "replace").rstrip("\n").split("\n") if rb else []
    rec = [l for l in rl if l.startswith("reuse.record=PASS ")]
    named = re.search(r": sha256 ok ([0-9a-f]{64}) ", rec[0]).group(1) if len(rec) == 1 and \
        re.search(r": sha256 ok ([0-9a-f]{64}) ", rec[0]) else None
    check("build", got == BUILD_SHA == named and bool(rl) and rl[-1].startswith("reuse=YES "),
          "the build record's sha256 %s; stop 1's reuse record (HEAD's %s) names %s and ends %s; stop Q4c's read "
          "check: %s" % (got, REUSE, named, repr(rl[-1]) if rl else "nothing", BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    check("log_head", bool(lines) and lines[0] == "block-e5d: HEAD " + RUN_HEAD[:7],
          "the log's first line: %s" % (lines[0] if lines else "none"))
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 60): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-e5d summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    rc, at_head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:" + BLOCK_PATH], quiet=True)
    check("block_file", hashlib.sha256(copy).hexdigest() == BLOCK_SHA and rc == 0 and at_head == copy,
          "%s sha256=%s; %s at HEAD %s it" % (BLOCK_COPY, hashlib.sha256(copy).hexdigest(), BLOCK_PATH,
                                              "equals" if at_head == copy else "differs from"))

    # 3. each boot, in the block's order
    res = [l for l in lines if l.startswith("e5-run-q4c: e5") and ": qemu_rc=" in l]
    folders = [l for l in lines if l.startswith("e5-run-q4c: e5") and ": running QEMU" in l]
    names = [l.rsplit("/", 1)[-1] for l in folders]
    check("run_order", names == RUNS and len(res) == len(RUNS),
          "the log's %d running-QEMU lines name %s; %d result lines; NEXT 60's order: %s" % (
              len(folders), " ".join(names), len(res), "same" if names == RUNS else "DIFFERENT"))
    wd_marks = [j for j, l in enumerate(lines) if l.startswith("e5-run-q4c: e5") and l.endswith("word diff (R223):")]
    ends = []
    cmds = read(REF_O)
    want_ref = cmds.decode("utf-8", "replace").split("\n")[2] + "\n" if cmds else None
    for i, n in enumerate(RUNS):
        x = n[:3]
        rd = rundir(n)
        kv = {}
        if i < len(res) and res[i].startswith("e5-run-q4c: %s: qemu_rc=" % x):
            kv = dict(w.split("=", 1) for w in res[i][len("e5-run-q4c: %s: " % x):].split())
        runtxt = read(os.path.join(rd, "run.txt")).decode("utf-8", "replace")
        rlines = runtxt.split("\n")
        rk = dict(l.split("=", 1) for l in rlines if "=" in l and not l.startswith("file ") and
                  not l.startswith("e5-run"))
        serial = read(os.path.join(rd, "serial.log"))
        ssha, sbytes = hashlib.sha256(serial).hexdigest(), len(serial)
        ok = (all(kv.get(k) == v for k, v in OWNER_RUN.items()) and kv.get("serial_sha256") == ssha ==
              rk.get("serial_sha256") and kv.get("serial_bytes") == str(sbytes) == rk.get("serial_bytes"))
        check("run_%02d_%s" % (i + 1, x), ok, "%s: the log's result %s; run.txt serial_sha256=%s serial_bytes=%s; "
              "serial.log sha256=%s bytes=%d (size: data)" % (
                  n, " ".join("%s=%s" % kvp for kvp in kv.items()), rk.get("serial_sha256"), rk.get("serial_bytes"),
                  ssha, sbytes))
        try:
            a = wd_marks[i]
            ok_a = lines[a].startswith("e5-run-q4c: %s: " % x)
            b2 = next(j for j, l in enumerate(lines) if j > a and l.startswith("e5-run-q4c: %s: running QEMU" % x))
            printed = "\n".join(lines[a + 1:b2]) + "\n" if ok_a else None
        except (IndexError, StopIteration):
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%02d" % (i + 1), printed == wd,
              "%s: the word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
                  n, "equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        swaps = [("build/run/matrix-reference-20261119T175128Z/", "~/s02-scratch/q4c/runs/%s/" % n)]
        check("ref_line_%02d" % (i + 1), want_ref is not None and ref == want_ref,
              "%s: ref-qemu.txt is line 3 of %s: %s" % (n, REF_O, "yes" if want_ref is not None and ref == want_ref
                                                        else "no"))
        ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
        check("qemu_line_%02d" % (i + 1), ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
              "%s: qemu-line.txt is run.txt's one qemu_line= value: %s" % (n, "yes" if ql == [mine.rstrip("\n")]
                                                                           else "no"))
        rw, mw = ref.split(), mine.split()
        diffs = [(j, rw[j], mw[j]) for j in range(min(len(rw), len(mw))) if rw[j] != mw[j]]
        after = [rw[j - 1] for j, _, _ in diffs]

        def swap(s):
            for old, new in swaps:
                s = s.replace(old, new)
            return s
        word_ok = []
        for j, p, q in diffs:
            if rw[j - 1] == "-smp":
                word_ok.append(p == "2" and q == "1")
            else:
                word_ok.append(sum(p.count(old) for old, _ in swaps) >= 1 and swap(p) == q)
        whole = ref.replace("-smp 2 ", "-smp 1 ", 1)
        ok = (len(rw) == len(mw) and after == AFTER and all(word_ok) and len(word_ok) == 6 and swap(whole) == mine)
        check("worddiff_%02d" % (i + 1), ok, "%s: words %d and %d; %d differ, after %s; each by -smp 2 -> 1 or the "
              "swap: %s; the whole line equal after that: %s" % (n, len(rw), len(mw), len(diffs), " ".join(after),
                                                                 "yes" if all(word_ok) else "no",
                                                                 "yes" if swap(whole) == mine else "no"))
        print("  data: swaps %s" % "; ".join("%s -> %s" % s for s in swaps))
        ic = mine.split().count("-icount")
        check("options_%02d" % (i + 1), "sleep=" not in mine and ic == 0,
              "%s: 'sleep=' in the line: %d; -icount words: %d (want 0)" % (n, mine.count("sleep="), ic))
        fl = {}
        for l in rlines:
            m = re.match(r"file (e5c_\w+) (\S+) sha256=([0-9a-f]{64}) ", l)
            if m:
                fl[m.group(1)] = (m.group(2), m.group(3))
        ok = all(k in fl and fl[k][1] == img[k] and fl[k][0] == "runs/%s/%s" % (n, IMG_FILES[k]) for k in IMG_FILES)
        check("image_files_%02d" % (i + 1), ok, "%s: run.txt's file lines e5c_ifs, e5c_vmdk, e5c_disk name the run "
              "folder's copies with the build record's SHA-256s: %s" % (n, "yes" if ok else "no (%s)" % fl))
        now = []
        for k, rel in IMG_FILES.items():
            h = hashlib.sha256()
            try:
                with open(os.path.join(rd, rel), "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                now.append("%s %s" % (k, "same" if h.hexdigest() == img[k] else "DIFFERS (%s)" % h.hexdigest()))
            except OSError as e:
                now.append("%s unreadable (%s)" % (k, e.strerror))
        print("  data: %s: the image copies on disk now, against the build record: %s" % (n, "; ".join(now)))
        ok = (rk.get("build_record_sha256") == BUILD_SHA and rk.get("e5_run_q4c_sh_sha256") == E5_RUN_SH and
              rk.get("image") == x and rk.get("run") == n and rk.get("repo_head") == RUN_HEAD)
        check("run_txt_%02d" % (i + 1), ok, "%s: run.txt run=%s image=%s repo_head=%s build_record_sha256=%s "
              "e5_run_q4c_sh_sha256=%s" % (n, rk.get("run"), rk.get("image"), (rk.get("repo_head") or "")[:7],
                                           (rk.get("build_record_sha256") or "")[:16],
                                           (rk.get("e5_run_q4c_sh_sha256") or "")[:16]))
        print("  data: %s start_utc=%s end_utc=%s; qemu=%s" % (n, rk.get("start_utc"), rk.get("end_utc"),
                                                              rk.get("qemu")))
        ends.append((rk.get("start_utc"), rk.get("end_utc")))

    # 4. R307's read check
    rc, out = run(["/usr/bin/grep", "trial_ifs_checksums ", BUILD])
    cl = out.decode("utf-8", "replace").rstrip("\n").split("\n") if out else []
    ok = len(cl) == 1 and cl[0].startswith("trial_ifs_checksums clone=[] trial=[] ")
    check("checksums_record", ok, "the build record's line(s): %s" % [t(c) for c in cl])
    for n, cp in LISTINGS.items():
        raw = os.path.join(LOGS, "%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        out = out.decode().strip()
        check("checksums_%s" % n.replace("-", "_"), out == "0",
              "grep -c '^Checksums:' of %s printed %s" % (t(raw), out or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, cp)])

    # 5. the scripts tied to their blobs
    for path, rev, want, more in TIES:
        b_rev = blob(rev, path)
        s_rev = hashlib.sha256(b_rev).hexdigest() if b_rev is not None else None
        others = [blob(r, path) for r in more]
        wt = read(path)
        ok = s_rev == want and all(o == b_rev for o in others) and wt == b_rev
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (want %s); at %s and in the working tree: %s" % (
                  path, rev, s_rev, want, ", ".join(r[:7] for r in more), "the same bytes" if ok else "NOT the same"))
    bl = (read(BLOCK_PATH) or b"").decode("utf-8", "replace").split("\n")
    uses = [l for l in bl if l.startswith("# uses:")]
    check("block_uses", uses == ["# uses: docs/evidence/S-02/q4c/e5-run-q4c.sh " + E5_RUN_SH],
          "block-e5d.sh's '# uses:' line(s): %s" % uses)
    rc, out = run(["/usr/bin/git", "diff", "--name-only", BUILD_COMMIT, RUN_HEAD], quiet=True)
    paths = [p for p in out.decode("utf-8", "replace").split("\n") if p]
    outside = [p for p in paths if not p.startswith("docs/") and p != "CLAUDE.md"]
    print("  data: git diff --name-only %s %s (exit %d): %d paths, outside docs/ and CLAUDE.md %d%s" % (
        BUILD_COMMIT[:7], RUN_HEAD[:7], rc, len(paths), len(outside), (": " + " ".join(outside)) if outside else ""))

    # 6. R312: the shadow guards and no field 2
    sh = [l for l in blines if l.startswith("trial_shadow")]
    ok = len(sh) == 1 and sh[0].startswith(SHADOW_HEAD) and all(p in sh[0] for p in SHADOW_PARTS)
    check("shadow_record", ok, "one 'trial_shadow' line, %s..., with %s: %s" % (
        SHADOW_HEAD.strip(), "; ".join(SHADOW_PARTS), "yes" if ok else "no (%d line(s))" % len(sh)))
    rc, out = run([sys.executable, "-I", "-B", NOFIELD2] + inputs,
                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_q4c=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_q4c=PASS (4 of 4 pairs PASS)"),
          "no field 2 of the 6 shadow files in the %d inputs: %s" % (len(inputs), last))

    # data: the owner's lines, and the kernel log during the block
    for d in OWNER_DATA:
        print("data: " + d)
    first = [s for s, _ in ends if s]
    last_end = [e for _, e in ends if e]
    if first and last_end:
        kernel_log(first[0], last_end[-1])
    else:
        print("kernel_log: not read (a run.txt has no start_utc or end_utc)")
    v = "PASS" if all(results) else "FAIL"
    print("readcheck=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

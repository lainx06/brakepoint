#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). NEXT 55 step 1: the read checks of stop-q4c.md's form (section 6,
"Then the builder", item 1) before the Q4c readout.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_q4c.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e5b/readcheck.py (af6b44f) with Q4c's values: one clone with its trial
(no ref:/lb: prefixes), one image (e5c), four boots, two reference QEMU lines (T-04d's matrix-reference line 3 for e5o,
S-01's Rn2b command.txt for e5r). It is that form, not a new read check, so no seed try is made (R317 item 4).
0. the owner's build lines as the record holds them: one commit=5d4586b... line (R320's commit, NEXT 55), exactly one
   trial= line (trial=SAME), one line each of trial_ifs_listing=same, trial_ifs_image_lines=ok, trial_ifs_files=same,
   trial_build_date=ok, trial_build_files=same (the owner's "listing same, image lines ok, files same, build.date ok,
   build files same", NEXT 55), build_q4c=OK as the last line, script_sha256= the blob of q4c/build-q4c.sh at that
   commit (b0ee00de..., the script R320 read); one e5c_vs_clone_image=stage/ktrace-rows line and one
   e5c_ktrace_rows=none line (the owner's "4. image e5c (ktrace-rows: none)").
1. build: the build record ~/s02-scratch/q4c/records/build-q4c.txt has the SHA-256 the owner's build printed (NEXT
   55): cbe6d1e4...85c9.
2. block: the block's log (build/run-block/<block sha256>-20261201T020919Z.log) says `block-q4c: HEAD 5d4586b` first,
   `run-block: block exit=0` and `run-block: run-time check: PASS` with the owner's `execs checked: 852` and `pinned
   QEMU programs traced (locks/host-tools.lock): 8`, and the owner's summary line (NEXT 55); the block file run-block
   kept (build/run-block/<sha256>.sh) has that SHA-256 and is q4c/block-q4c.sh at HEAD.
3. each boot, in the block's order: the log's four e5-run-q4c result lines name the run folders NEXT 55 lists, in its
   order, each with qemu_rc=0 stop_how=guest done_lines=1 (the owner's, NEXT 55) and the serial_sha256 and
   serial_bytes of run.txt and of the serial.log on disk (the size is data); for e5r also replay_bin_sha256 and
   replay_bin_bytes as run.txt and the replay.bin on disk give them, the bytes NEXT 55's (52205879, 52210465), and
   serial.log one file with serial.raw.log (the same inode); the word diff the log printed is byte for byte the run
   folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the three image files run.txt names have
   the build record's e5c_ifs, e5c_vmdk and e5c_disk SHA-256s.
   - e5o: ref-qemu.txt is line 3 of T-04d's matrix-reference commands.txt; the two lines have the same number of
     words, exactly six differ: the word after -smp (2 -> 1), and one after each of -drive -kernel -pidfile -serial
     -monitor, each equal after the one swap `build/run/matrix-reference-<UTC>/` -> `~/s02-scratch/q4c/runs/<boot>/`.
   - e5r: ref-qemu.txt is S-01's Rn2b command.txt (its one line); the same number of words, exactly six differ, after
     -icount, the first -drive, -kernel, -pidfile, -serial and -monitor, the line equal after S-01's two folders are
     swapped: `~/s01-scratch/runs/Rn2b/` -> `~/s02-scratch/q4c/runs/<boot>/` and `~/s01-scratch/image/` ->
     `~/s02-scratch/q4c/runs/<boot>/image/output/`.
   - neither line holds `sleep=` (R216); e5o holds no -icount, e5r one.
   - run.txt names the build record's SHA-256, e5-run-q4c.sh's (8c99e8e4..., the uses file), the boot's mode, its
     own folder, and repo_head 5d4586b.
4. R307's read check: the build record's one trial_ifs_checksums line reads `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the three raw listings build-q4c.sh read (clone, trial, e5c, under
   ~/s02-scratch/q4c/records/build-q4c-logs/), each first shown to exist and be non-empty. As data, not decisive:
   each raw listing against the copy build-q4c.sh made of it (cmp), and its line count.
5. the tie to dfc5464 (NEXT 55): the blobs of q4c/build-q4c.sh, q4c/e5-run-q4c.sh, q4c/block-q4c.sh and
   scratch/e5c_gate.py at dfc5464 have the SHA-256s q4c-files.sha256 gives (b0ee00de..., 8c99e8e4..., 8773f0c0...,
   a9bb705b...), each is the same blob at the build's commit (5d4586b) and at HEAD, and the file in the working tree is
   that blob. scratch/e5_gate.py (which e5c_gate.py imports and requires at --rev) at dfc5464 equals 0c8112a's
   (77b52010...) and the working tree's.
6. R312: the record's one trial_shadow line says trial_shadow=ok guard1=ok guard2=ok guard3=ok with lines clone=2
   trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1 (guard 4); and no
   field 2 of any of the 6 shadow files (nor a part of one) is in any input (e5c/nofield2_q4c.py, which runs
   q3b/nofield2.py for each of 4 pairs).
Data, no check (NEXT 55): the owner's blockcheck line and machine note as NEXT 55 gives them; the kernel log's
I/O-error lines, each with its kernel time, its disk and its time in UTC (boot time = the clock at the read minus
/proc/uptime; an estimate), which fall in the block's window (the first run.txt's start_utc to the last one's end_utc),
the newest kernel line's time, and the last "Time jumped" line.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5c/readcheck.py
"""

import datetime
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q4c")
RUNS = ["e5o-20261201T020919Z", "e5r-20261201T021023Z", "e5o-20261201T021133Z", "e5r-20261201T021237Z"]
REPLAY_BYTES = {"e5r-20261201T021023Z": "52205879", "e5r-20261201T021237Z": "52210465"}
BUILD = os.path.join(S, "records", "build-q4c.txt")
LOGS = os.path.join(S, "records", "build-q4c-logs")
BLOCK_SHA = "8773f0c0edffa86969c552bdc55fa21c5bbfcd8ba583d833594e13bb2c73c03a"
LOG = "build/run-block/%s-20261201T020919Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261201T020919Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "cbe6d1e4fa4d5537310af0d702a5bb79777b159fc9db8804b8e04c590f4685c9"
BUILD_COMMIT = "5d4586bd8e0d65c645b3f63ff2a1a4e5810f1d1d"
STOP_REV = "dfc5464"
BUILD_SCRIPT = "b0ee00de7107b60eb971c2947e79dcf411020599a3a1a438431f3a3110471972"
E5_RUN_SH = "8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4"
GATEC_SHA = "a9bb705b53e51088ce460d9de15e8415a0aea85204a64510adf91b08b0059b60"
GATE_SHA = "77b52010d0b25bbb499fcb4ff84ef5d97efdadd601e9678b96bb407d87da00ee"
OWNER_EXECS = ["execs checked: 852;", "pinned QEMU programs traced (locks/host-tools.lock): 8;"]
OWNER_SUMMARY = "== block-q4c summary: e5-run-q4c 1:e5o exit=0 2:e5r exit=0 3:e5o exit=0 4:e5r exit=0"
OWNER_RUN = {"qemu_rc": "0", "stop_how": "guest", "done_lines": "1"}
REF_O = "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt"
REF_R = "docs/evidence/S-01/part1c/Rn2b/command.txt"
AFTER = {"e5o": ["-smp", "-drive", "-kernel", "-pidfile", "-serial", "-monitor"],
         "e5r": ["-icount", "-drive", "-kernel", "-pidfile", "-serial", "-monitor"]}
TIES = [("docs/evidence/S-02/q4c/build-q4c.sh", BUILD_SCRIPT), ("docs/evidence/S-02/q4c/e5-run-q4c.sh", E5_RUN_SH),
        ("docs/evidence/S-02/q4c/block-q4c.sh", BLOCK_SHA), ("docs/evidence/S-02/scratch/e5c_gate.py", GATEC_SHA)]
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
OWNER_DATA = ["blockcheck (the owner's paste, NEXT 55): `icount values checked: 1` (`icount shift=2,rr=record,"
              "rrfile=$RUN/replay.bin matches a reference (only rrfile may differ)`)",
              "the machine (the owner, NEXT 55): Docker Desktop quit and `docker-desktop` Stopped; the owner checked "
              "`wsl -l -v` during the block (its full output is not in NEXT 55)"]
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


def kernel_log(first_start, last_end):
    """Data only: the kernel log's I/O-error lines with their times, and which fall in the block's window."""
    print("kernel log (data, NEXT 55): I/O-error lines; block window %s .. %s" % (first_start, last_end))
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

    # 0. the owner's build lines, as the record holds them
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

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 55: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    check("log_head", bool(lines) and lines[0] == "block-q4c: HEAD " + BUILD_COMMIT[:7],
          "the log's first line: %s" % (lines[0] if lines else "none"))
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 55): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q4c summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    rc, at_head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:docs/evidence/S-02/q4c/block-q4c.sh"], quiet=True)
    check("block_file", hashlib.sha256(copy).hexdigest() == BLOCK_SHA and rc == 0 and at_head == copy,
          "%s sha256=%s; q4c/block-q4c.sh at HEAD %s it" % (BLOCK_COPY, hashlib.sha256(copy).hexdigest(),
                                                            "equals" if at_head == copy else "differs from"))

    # 3. each boot, in the block's order
    res = [l for l in lines if l.startswith("e5-run-q4c: e5") and ": qemu_rc=" in l]
    folders = [l for l in lines if l.startswith("e5-run-q4c: e5") and ": running QEMU" in l]
    names = [l.rsplit("/", 1)[-1] for l in folders]
    check("run_order", names == RUNS and len(res) == len(RUNS),
          "the log's %d running-QEMU lines name %s; %d result lines; NEXT 55's order: %s" % (
              len(folders), " ".join(names), len(res), "same" if names == RUNS else "DIFFERENT"))
    wd_marks = [j for j, l in enumerate(lines) if l.startswith("e5-run-q4c: e5") and l.endswith("word diff (R223):")]
    ends = []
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
        if x == "e5r":
            rb = read(os.path.join(rd, "replay.bin"))
            rsha, rbytes = (hashlib.sha256(rb).hexdigest(), len(rb)) if rb else (None, 0)
            ok = (kv.get("replay_bin_sha256") == rsha == rk.get("replay_bin_sha256") and
                  kv.get("replay_bin_bytes") == str(rbytes) == rk.get("replay_bin_bytes") == REPLAY_BYTES[n])
            check("replay_%02d" % (i + 1), ok, "%s: the log's replay_bin_sha256=%s replay_bin_bytes=%s; run.txt "
                  "%s %s; replay.bin on disk sha256=%s bytes=%d; NEXT 55: %s bytes" % (
                      n, kv.get("replay_bin_sha256"), kv.get("replay_bin_bytes"), rk.get("replay_bin_sha256"),
                      rk.get("replay_bin_bytes"), rsha, rbytes, REPLAY_BYTES[n]))
            try:
                st_a, st_b = os.stat(os.path.join(rd, "serial.log")), os.stat(os.path.join(rd, "serial.raw.log"))
                same = (st_a.st_dev, st_a.st_ino) == (st_b.st_dev, st_b.st_ino)
            except OSError:
                same = False
            check("serial_link_%02d" % (i + 1), same, "%s: serial.log and serial.raw.log are one file (same device "
                  "and inode): %s" % (n, "yes" if same else "no"))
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
        if x == "e5o":
            cmds = read(REF_O)
            want_ref = cmds.decode("utf-8", "replace").split("\n")[2] + "\n" if cmds else None
            where = "line 3 of %s" % REF_O
            swaps = [("build/run/matrix-reference-20261119T175128Z/", "~/s02-scratch/q4c/runs/%s/" % n)]
        else:
            cmds = read(REF_R)
            cl = cmds.decode("utf-8", "replace") if cmds else ""
            want_ref = cl if cl.count("\n") == 1 and cl.endswith("\n") else None
            where = "%s (its one line)" % REF_R
            swaps = [("~/s01-scratch/runs/Rn2b/", "~/s02-scratch/q4c/runs/%s/" % n),
                     ("~/s01-scratch/image/", "~/s02-scratch/q4c/runs/%s/image/output/" % n)]
        check("ref_line_%02d" % (i + 1), want_ref is not None and ref == want_ref,
              "%s: ref-qemu.txt is %s: %s" % (n, where, "yes" if want_ref is not None and ref == want_ref else "no"))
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
            if x == "e5o" and rw[j - 1] == "-smp":
                word_ok.append(p == "2" and q == "1")
            else:
                word_ok.append(sum(p.count(old) for old, _ in swaps) >= 1 and swap(p) == q)
        whole = ref.replace("-smp 2 ", "-smp 1 ", 1) if x == "e5o" else ref
        ok = (len(rw) == len(mw) and after == AFTER[x] and all(word_ok) and len(word_ok) == 6 and
              swap(whole) == mine)
        check("worddiff_%02d" % (i + 1), ok, "%s: words %d and %d; %d differ, after %s; each %s: %s; the whole line "
              "equal after that: %s" % (n, len(rw), len(mw), len(diffs), " ".join(after),
                                        "by -smp 2 -> 1 or the swap " if x == "e5o" else "by the swaps ",
                                        "yes" if all(word_ok) else "no",
                                        "yes" if swap(whole) == mine else "no"))
        print("  data: swaps %s" % "; ".join("%s -> %s" % s for s in swaps))
        ic = mine.split().count("-icount")
        check("options_%02d" % (i + 1), "sleep=" not in mine and ic == (0 if x == "e5o" else 1),
              "%s: 'sleep=' in the line: %d; -icount words: %d (want %d)" % (n, mine.count("sleep="), ic,
                                                                           0 if x == "e5o" else 1))
        fl = {}
        for l in rlines:
            m = re.match(r"file (e5c_\w+) (\S+) sha256=([0-9a-f]{64}) ", l)
            if m:
                fl[m.group(1)] = (m.group(2), m.group(3))
        ok = all(k in fl and fl[k][1] == img[k] and fl[k][0] == "runs/%s/%s" % (n, IMG_FILES[k]) for k in IMG_FILES)
        check("image_files_%02d" % (i + 1), ok, "%s: run.txt's file lines e5c_ifs, e5c_vmdk, e5c_disk name the run "
              "folder's copies with the build record's SHA-256s: %s" % (n, "yes" if ok else "no (%s)" % fl))
        ok = (rk.get("build_record_sha256") == BUILD_SHA and rk.get("e5_run_q4c_sh_sha256") == E5_RUN_SH and
              rk.get("image") == x and rk.get("run") == n and rk.get("repo_head") == BUILD_COMMIT)
        check("run_txt_%02d" % (i + 1), ok, "%s: run.txt run=%s image=%s repo_head=%s build_record_sha256=%s "
              "e5_run_q4c_sh_sha256=%s" % (n, rk.get("run"), rk.get("image"), (rk.get("repo_head") or "")[:7],
                                           (rk.get("build_record_sha256") or "")[:16],
                                           (rk.get("e5_run_q4c_sh_sha256") or "")[:16]))
        print("  data: %s start_utc=%s end_utc=%s%s" % (n, rk.get("start_utc"), rk.get("end_utc"),
                                                       " timeout=%s" % rk.get("timeout") if x == "e5r" else ""))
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

    # 5. the tie to dfc5464
    for path, want in TIES:
        b_stop, b_build, b_head = blob(STOP_REV, path), blob(BUILD_COMMIT, path), blob("HEAD", path)
        wt = read(path)
        s_stop = hashlib.sha256(b_stop).hexdigest() if b_stop is not None else None
        ok = s_stop == want and b_stop == b_build == b_head == wt
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (q4c-files.sha256: %s); at %s, at HEAD and in the working tree: %s" % (
                  path, STOP_REV, s_stop, want, BUILD_COMMIT[:7], "the same bytes" if ok else "NOT the same"))
    g_stop, g_old = blob(STOP_REV, "docs/evidence/S-02/scratch/e5_gate.py"), blob("0c8112a",
                                                                                "docs/evidence/S-02/scratch/e5_gate.py")
    wt = read("docs/evidence/S-02/scratch/e5_gate.py")
    ok = g_stop is not None and hashlib.sha256(g_stop).hexdigest() == GATE_SHA and g_stop == g_old == wt
    check("tie_e5_gate_py", ok, "scratch/e5_gate.py at %s, at 0c8112a (%s) and in the working tree: %s" % (
        STOP_REV, GATE_SHA[:16], "the same bytes" if ok else "NOT the same"))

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

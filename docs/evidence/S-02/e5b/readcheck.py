#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). NEXT 54 step 1: the read checks of stop-q4b.md's form (section 6,
"Then the builder", item 1) before the Q4b readout.

Read only; no QEMU, no network, no AI; stdlib only; each command runs by its absolute path with an environment built
for it (PATH and LC_ALL only; HOME too for nofield2_q4b.py) and stdin from /dev/null. Prints each command and its
output, the home folder written as ~ (as data, by str.replace), one line per check, and readcheck=PASS or
readcheck=FAIL last. It is docs/evidence/S-02/e5/readcheck.py (7857f7d) with Q4b's values: two clones (ref, lb), each
with its own trial, ten boots, two reference QEMU lines (T-04d's matrix-reference for e5ha/e5hb, matrix-logblock for
e5qb/e5qa), and no kept first build (R315's item 7 has no Q4b counterpart). It is that form, not a new read check,
so no seed try is made (R317 item 4).
0. the owner's build lines as the record holds them: one commit=3c3a37f... line (R319's commit, NEXT 54), exactly one
   unprefixed trial= line (trial=SAME), trial_ref=SAME and trial_lb=SAME, `ref: trial=SAME` and `lb: trial=SAME`,
   build_q4b=OK as the last line, script_sha256= the blob of q4b/build-q4b.sh at that commit (d3c5faa6..., the script
   R319 read); the two images-differ lines the owner pasted (NEXT 54: "e5ha/e5hb and e5qb/e5qa differ only in
   stage/e5-hog"); e5_hog_src_blob_sha256 = stop-q4b.md's e5_hog.c (ef3036c0...).
1. build: the build record ~/s02-scratch/q4b/records/build-q4b.txt has the SHA-256 the owner's build printed (NEXT
   54): cbe8b246...6ff0.
2. block: the block's log (build/run-block/<block sha256>-20261201T000558Z.log) says `block-q4b: HEAD 3c3a37f` first,
   `run-block: block exit=0` and `run-block: run-time check: PASS` with the owner's `execs checked: 2287` and `pinned
   QEMU programs traced (locks/host-tools.lock): 20`, and the owner's summary line (NEXT 54); the block file run-block
   kept (build/run-block/<sha256>.sh) has that SHA-256 and is q4b/block-q4b.sh at HEAD.
3. each boot, in the block's order: the log's ten e5-run-q4b result lines name the run folders NEXT 54 lists, in its
   order, each with qemu_rc=0 stop_how=guest done_lines=1 (the owner's, NEXT 54) and the serial_sha256 and
   serial_bytes of run.txt and of the serial.log on disk (the size is data: NEXT 54 gives no range); the word diff the
   log printed is byte for byte the run folder's qemu-word-diff.txt; qemu-line.txt is run.txt's qemu_line= value; the
   two command lines (ref-qemu.txt, the T-04d matrix run's for this image's controller, and qemu-line.txt, this
   boot's) differ only in the run folder's prefix of the -drive, -kernel, -pidfile, -serial and -monitor paths: the
   same number of words, exactly five words differ, each after one of those five options, each equal after the one
   swap `build/run/matrix-<reference|logblock>-<UTC>/` -> `~/s02-scratch/q4b/runs/<boot>/`; ref-qemu.txt is line 3 of
   that T-04d run's committed commands.txt; run.txt names the build record's SHA-256, e5-run-q4b.sh's (ed3d090c...,
   the uses file), the image its folder's name starts with, and repo_head 3c3a37f.
4. R307's read check: the build record's two trial_ifs_checksums lines (ref, lb) read `clone=[] trial=[]`, and
   `grep -c '^Checksums:'` prints 0 for each of the eight raw listings build-q4b.sh read (ref/ and lb/ clone and trial,
   e5ha, e5hb, e5qb, e5qa, under ~/s02-scratch/q4b/records/build-q4b-logs/), each first shown to exist and be
   non-empty. As data, not decisive: each raw listing against the copy build-q4b.sh made of it (cmp), and its line
   count.
5. the tie to 66ade0a (NEXT 54): the blobs of q4b/build-q4b.sh, q4b/e5-run-q4b.sh, scratch/e5_hog.c,
   scratch/e5_autorun.sh and scratch/e5b_gate.py at 66ade0a have the SHA-256s q4b-files.sha256 gives (d3c5faa6...,
   ed3d090c..., ef3036c0..., b9988610..., b7a389d8...), each is the same blob at the build's commit (3c3a37f) and at
   HEAD, and the file in the working tree is that blob. Stricter, added: q4b/block-q4b.sh (5f76103d...) the same way,
   and scratch/e5_gate.py (which e5b_gate.py imports and requires at --rev) at 66ade0a equal to 0c8112a's (77b52010...).
6. R312: the record's two trial_shadow lines (ref, lb) each say trial_shadow=ok guard1=ok guard2=ok guard3=ok with
   lines clone=2 trial=2, users clone=[rootish ctl_user] trial=[rootish ctl_user] and lines_left_out clone=1 trial=1
   (guard 4); both trial_build_files lines say same; and no field 2 of any of the 16 shadow files (nor a part of one)
   is in any input (e5b/nofield2_q4b.py, which runs q3b/nofield2.py for each of 8 pairs).
Data, no check (NEXT 54): the kernel log's I/O-error lines, each with its kernel time, its disk and its time in UTC
(boot time = the clock at the read minus /proc/uptime; an estimate: journald's "Time jumped" lines show the wall
clock was moved earlier in this boot), which fall in the block's window (the first run.txt's start_utc to the last
one's end_utc), the newest kernel line's time, and the last "Time jumped" line.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5b/readcheck.py
"""

import datetime
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q4b")
RUNS = ["e5ha-20261201T000558Z", "e5hb-20261201T000713Z", "e5ha-20261201T000825Z", "e5hb-20261201T000938Z",
        "e5ha-20261201T001051Z", "e5hb-20261201T001205Z", "e5ha-20261201T001317Z", "e5hb-20261201T001431Z",
        "e5qb-20261201T001544Z", "e5qa-20261201T001657Z"]
BUILD = os.path.join(S, "records", "build-q4b.txt")
LOGS = os.path.join(S, "records", "build-q4b-logs")
BLOCK_SHA = "5f76103d118494bfe66c1616bbc2c68a6883b521123635315d062bec08a00a91"
LOG = "build/run-block/%s-20261201T000558Z.log" % BLOCK_SHA
GUARD = "build/run-block/%s-20261201T000558Z-guard.txt" % BLOCK_SHA
BLOCK_COPY = "build/run-block/%s.sh" % BLOCK_SHA
BUILD_SHA = "cbe8b2464ecac9e34bc39aadc01309f89de32bc3c74d9eed64a920e6cbc56ff0"
BUILD_COMMIT = "3c3a37f0ad5f2dec1ed44eadbac39d19c5cc92c3"
STOP_REV = "66ade0a"
BUILD_SCRIPT = "d3c5faa68912d25343bc50fc70a0646b30896de4eaf661949bed913321694a99"
E5_RUN_SH = "ed3d090c915f6c8986ef08c2a35cdda8c7c243d1970c4b4835540d0374cb9539"
HOG_SHA = "ef3036c08010b4fb0a3f5ff98956e2368fb4ba7ffb98d1c2e915c62caef6a11c"
AUTORUN_SHA = "b9988610210b0393044f00ef9534051d0c4faec2ff2422b0566ccee172989803"
GATEB_SHA = "b7a389d87889ec01e7d06511f88046871c0a909021f22ce4d510b0c5da94c957"
GATE_SHA = "77b52010d0b25bbb499fcb4ff84ef5d97efdadd601e9678b96bb407d87da00ee"
OWNER_EXECS = ["execs checked: 2287;", "pinned QEMU programs traced (locks/host-tools.lock): 20;"]
OWNER_SUMMARY = ("== block-q4b summary: e5-run-q4b 1:e5ha exit=0 2:e5hb exit=0 3:e5ha exit=0 4:e5hb exit=0 "
                 "5:e5ha exit=0 6:e5hb exit=0 7:e5ha exit=0 8:e5hb exit=0 9:e5qb exit=0 10:e5qa exit=0")
OWNER_RUN = {"qemu_rc": "0", "stop_how": "guest", "done_lines": "1"}
REF_RUN = {"e5ha": "matrix-reference-20261119T175128Z", "e5hb": "matrix-reference-20261119T175128Z",
           "e5qb": "matrix-logblock-20261119T175705Z", "e5qa": "matrix-logblock-20261119T175705Z"}
OPTIONS = ["-drive", "-kernel", "-pidfile", "-serial", "-monitor"]
TIES = [("docs/evidence/S-02/q4b/build-q4b.sh", BUILD_SCRIPT), ("docs/evidence/S-02/q4b/e5-run-q4b.sh", E5_RUN_SH),
        ("docs/evidence/S-02/scratch/e5_hog.c", HOG_SHA), ("docs/evidence/S-02/scratch/e5_autorun.sh", AUTORUN_SHA),
        ("docs/evidence/S-02/scratch/e5b_gate.py", GATEB_SHA), ("docs/evidence/S-02/q4b/block-q4b.sh", BLOCK_SHA)]
SHADOW_HEAD = "trial_shadow=ok guard1=ok guard2=ok guard3=ok "
SHADOW_PARTS = ["lines clone=2 trial=2", "users clone=[rootish ctl_user] trial=[rootish ctl_user]",
                "lines_left_out clone=1 trial=1"]
LISTINGS = ["ref/dumpifs-list-clone", "ref/dumpifs-list-trial", "lb/dumpifs-list-clone", "lb/dumpifs-list-trial",
            "dumpifs-list-e5ha", "dumpifs-list-e5hb", "dumpifs-list-e5qb", "dumpifs-list-e5qa"]
COPIES = {"ref/dumpifs-list-clone": "trial-cmp-ref/list-clone.txt", "ref/dumpifs-list-trial":
          "trial-cmp-ref/list-trial.txt", "lb/dumpifs-list-clone": "trial-cmp-lb/list-clone.txt",
          "lb/dumpifs-list-trial": "trial-cmp-lb/list-trial.txt", "dumpifs-list-e5ha": "trial-cmp-ref/list-e5ha.txt",
          "dumpifs-list-e5hb": "trial-cmp-ref/list-e5hb.txt", "dumpifs-list-e5qb": "trial-cmp-lb/list-e5qb.txt",
          "dumpifs-list-e5qa": "trial-cmp-lb/list-e5qa.txt"}
IMG_DIFFER = ["e5ha_e5hb_images_differ=stage/e5-hog ", "e5qb_e5qa_images_differ=stage/e5-hog "]
NOFIELD2 = "docs/evidence/S-02/e5b/nofield2_q4b.py"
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
    print("kernel log (data, NEXT 54): I/O-error lines; block window %s .. %s" % (first_start, last_end))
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
    tl_ = [l for l in blines if l.startswith("trial")]
    tr = [l for l in blines if l.startswith("trial=")]
    check("build_trial", tr == ["trial=SAME"] and blines.count("trial_ref=SAME") == 1 and
          blines.count("trial_lb=SAME") == 1 and blines.count("ref: trial=SAME") == 1 and
          blines.count("lb: trial=SAME") == 1 and not [l for l in blines if re.match(r"(ref: |lb: )?trial(_ref|_lb)?="
                                                                                    r"(?!SAME$)", l)],
          "the record's trial=, trial_ref=, trial_lb= lines %s; ref: trial= %d, lb: trial= %d" % (
              [l for l in tl_ if re.match(r"trial(_ref|_lb)?=", l)], blines.count("ref: trial=SAME"),
              blines.count("lb: trial=SAME")))
    check("build_last", bool(blines) and blines[-1] == "build_q4b=OK",
          "the record's last line: %s" % (blines[-1] if blines else "none"))
    b = blob(BUILD_COMMIT, "docs/evidence/S-02/q4b/build-q4b.sh")
    ss = [l for l in blines if l.startswith("script_sha256=")]
    bs = hashlib.sha256(b).hexdigest() if b is not None else None
    check("build_script", ss == ["script_sha256=" + BUILD_SCRIPT] and bs == BUILD_SCRIPT,
          "the record's %s; q4b/build-q4b.sh at %s sha256=%s (stop-q4b.md: %s)" % (ss, BUILD_COMMIT[:7], bs,
                                                                                  BUILD_SCRIPT))
    for want in IMG_DIFFER:
        n = [l for l in blines if l.startswith(want.split("=")[0] + "=")]
        check("build_" + want.split("_images")[0], len(n) == 1 and n[0].startswith(want),
              "the record's line(s): %s" % n)
    hs = [l for l in blines if l.startswith("e5_hog_src_blob_sha256=")]
    check("build_hog_src", len(hs) == 1 and hs[0].startswith("e5_hog_src_blob_sha256=%s " % HOG_SHA),
          "the record's line(s): %s" % hs)

    # 1. the build record
    rc, out = run(["/usr/bin/sha256sum", BUILD])
    got = out.split()[0].decode() if rc == 0 and out.split() else None
    check("build", got == BUILD_SHA, "the build record's sha256 %s; NEXT 54: %s" % (got, BUILD_SHA))

    # 2. the block's log and the block file run-block kept
    log = read(LOG).decode("utf-8", "replace")
    lines = log.split("\n")
    check("log_head", bool(lines) and lines[0] == "block-q4b: HEAD " + BUILD_COMMIT[:7],
          "the log's first line: %s" % (lines[0] if lines else "none"))
    for want in ("run-block: block exit=0", "run-block: run-time check: PASS"):
        n = [l for l in lines if l == want or l.startswith(want + " ")]
        check("log", len(n) == 1, "%d line(s) %s%s" % (len(n), want, "" if len(n) != 1 else ": " + t(n[0])[:160]))
    rt = [l for l in lines if l.startswith("run-block: run-time check: PASS ")]
    has = len(rt) == 1 and all(("(" if i == 0 else "; ") + e in rt[0] for i, e in enumerate(OWNER_EXECS))
    check("log_execs", has, "the run-time check line holds '(%s' and '; %s' (the owner's, NEXT 54): %s" % (
        OWNER_EXECS[0], OWNER_EXECS[1], "yes" if has else "no"))
    sm = [l for l in lines if l.startswith("== block-q4b summary:")]
    check("log_summary", sm == [OWNER_SUMMARY], "the log's summary line(s): %s" % sm)
    copy = read(BLOCK_COPY)
    rc, at_head = run(["/usr/bin/git", "cat-file", "blob", "HEAD:docs/evidence/S-02/q4b/block-q4b.sh"], quiet=True)
    check("block_file", hashlib.sha256(copy).hexdigest() == BLOCK_SHA and rc == 0 and at_head == copy,
          "%s sha256=%s; q4b/block-q4b.sh at HEAD %s it" % (BLOCK_COPY, hashlib.sha256(copy).hexdigest(),
                                                            "equals" if at_head == copy else "differs from"))

    # 3. each boot, in the block's order
    res = [l for l in lines if l.startswith("e5-run-q4b: e5") and ": qemu_rc=" in l]
    folders = [l for l in lines if l.startswith("e5-run-q4b: e5") and ": running QEMU" in l]
    names = [l.rsplit("/", 1)[-1] for l in folders]
    check("run_order", names == RUNS and len(res) == len(RUNS),
          "the log's %d running-QEMU lines name %s; %d result lines; NEXT 54's order: %s" % (
              len(folders), " ".join(names), len(res), "same" if names == RUNS else "DIFFERENT"))
    wd_marks = [j for j, l in enumerate(lines) if l.startswith("e5-run-q4b: e5") and l.endswith("word diff (R223):")]
    ends = []
    for i, n in enumerate(RUNS):
        x = n[:4]
        rd = rundir(n)
        kv = {}
        if i < len(res) and res[i].startswith("e5-run-q4b: %s: qemu_rc=" % x):
            kv = dict(w.split("=", 1) for w in res[i][len("e5-run-q4b: %s: " % x):].split())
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
            ok_a = lines[a].startswith("e5-run-q4b: %s: " % x)
            b2 = next(j for j, l in enumerate(lines) if j > a and l.startswith("e5-run-q4b: %s: running QEMU" % x))
            printed = "\n".join(lines[a + 1:b2]) + "\n" if ok_a else None
        except (IndexError, StopIteration):
            printed = None
        wd = read(os.path.join(rd, "qemu-word-diff.txt")).decode("utf-8", "replace")
        check("worddiff_file_%02d" % (i + 1), printed == wd,
              "%s: the word diff in the log %s the run folder's qemu-word-diff.txt (%d bytes)" % (
                  n, "equals" if printed == wd else "differs from", len(wd)))
        ref = read(os.path.join(rd, "ref-qemu.txt")).decode("utf-8", "replace")
        mine = read(os.path.join(rd, "qemu-line.txt")).decode("utf-8", "replace")
        cmds = read("docs/evidence/T-04d/runs/%s/commands.txt" % REF_RUN[x])
        line3 = cmds.decode("utf-8", "replace").split("\n")[2] + "\n" if cmds else None
        check("ref_line_%02d" % (i + 1), line3 is not None and ref == line3,
              "%s: ref-qemu.txt is line 3 of docs/evidence/T-04d/runs/%s/commands.txt: %s" % (
                  n, REF_RUN[x], "yes" if line3 is not None and ref == line3 else "no"))
        ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
        check("qemu_line_%02d" % (i + 1), ql == [mine.rstrip("\n")] and mine.count("\n") == 1,
              "%s: qemu-line.txt is run.txt's one qemu_line= value: %s" % (n, "yes" if ql == [mine.rstrip("\n")]
                                                                           else "no"))
        old = "build/run/%s/" % REF_RUN[x]
        rw, mw = ref.split(), mine.split()
        diffs = [(j, rw[j], mw[j]) for j in range(min(len(rw), len(mw))) if rw[j] != mw[j]]
        after = [rw[j - 1] for j, _, _ in diffs]
        new = "~/s02-scratch/q4b/runs/%s/" % n
        swap_ok = all(p.count(old) == 1 and q.count(new) == 1 and p.replace(old, new) == q for _, p, q in diffs)
        ok = len(rw) == len(mw) and after == OPTIONS and swap_ok and ref.replace(old, new) == mine
        check("worddiff_%02d" % (i + 1), ok, "%s: words %d and %d; %d differ, after %s; each only by the prefix "
              "%s -> %s: %s" % (n, len(rw), len(mw), len(diffs), " ".join(after), old, new,
                               "yes" if swap_ok else "no"))
        for opt in ("sleep=", "-icount"):
            if mine.count(opt):
                print("  data: %r in %s's line: %d" % (opt, n, mine.count(opt)))
        ok = (rk.get("build_record_sha256") == BUILD_SHA and rk.get("e5_run_q4b_sh_sha256") == E5_RUN_SH and
              rk.get("image") == x and rk.get("run") == n and rk.get("repo_head") == BUILD_COMMIT)
        check("run_txt_%02d" % (i + 1), ok, "%s: run.txt run=%s image=%s repo_head=%s build_record_sha256=%s "
              "e5_run_q4b_sh_sha256=%s" % (n, rk.get("run"), rk.get("image"), (rk.get("repo_head") or "")[:7],
                                           (rk.get("build_record_sha256") or "")[:16],
                                           (rk.get("e5_run_q4b_sh_sha256") or "")[:16]))
        print("  data: %s start_utc=%s end_utc=%s" % (n, rk.get("start_utc"), rk.get("end_utc")))
        ends.append((rk.get("start_utc"), rk.get("end_utc")))

    # 4. R307's read check
    rc, out = run(["/usr/bin/grep", "trial_ifs_checksums ", BUILD])
    cl = out.decode("utf-8", "replace").rstrip("\n").split("\n") if out else []
    ok = (len(cl) == 2 and cl[0].startswith("ref: trial_ifs_checksums clone=[] trial=[] ") and
          cl[1].startswith("lb: trial_ifs_checksums clone=[] trial=[] "))
    check("checksums_record", ok, "the build record's lines: %s" % [t(c) for c in cl])
    for n in LISTINGS:
        raw = os.path.join(LOGS, "%s.txt" % n)
        rc, out = run(["/usr/bin/grep", "-c", "^Checksums:", raw])
        out = out.decode().strip()
        check("checksums_%s" % n.replace("/", "_").replace("-", "_"), out == "0",
              "grep -c '^Checksums:' of %s printed %s" % (t(raw), out or "nothing"))
        run(["/usr/bin/wc", "-l", raw])
        run(["/usr/bin/cmp", raw, os.path.join(S, COPIES[n])])

    # 5. the tie to 66ade0a
    for path, want in TIES:
        b_stop, b_build, b_head = blob(STOP_REV, path), blob(BUILD_COMMIT, path), blob("HEAD", path)
        wt = read(path)
        s_stop = hashlib.sha256(b_stop).hexdigest() if b_stop is not None else None
        ok = s_stop == want and b_stop == b_build == b_head == wt
        check("tie_%s" % os.path.basename(path).replace("-", "_").replace(".", "_"), ok,
              "%s at %s sha256=%s (q4b-files.sha256: %s); at %s, at HEAD and in the working tree: %s" % (
                  path, STOP_REV, s_stop, want, BUILD_COMMIT[:7], "the same bytes" if ok else "NOT the same"))
    g_stop, g_old = blob(STOP_REV, "docs/evidence/S-02/scratch/e5_gate.py"), blob("0c8112a",
                                                                                "docs/evidence/S-02/scratch/e5_gate.py")
    wt = read("docs/evidence/S-02/scratch/e5_gate.py")
    ok = g_stop is not None and hashlib.sha256(g_stop).hexdigest() == GATE_SHA and g_stop == g_old == wt
    check("tie_e5_gate_py", ok, "scratch/e5_gate.py at %s, at 0c8112a (%s) and in the working tree: %s" % (
        STOP_REV, GATE_SHA[:16], "the same bytes" if ok else "NOT the same"))

    # 6. R312: the shadow guards and no field 2
    for side in ("ref", "lb"):
        sh = [l for l in blines if l.startswith(side + ": trial_shadow")]
        ok = (len(sh) == 1 and sh[0].startswith(side + ": " + SHADOW_HEAD) and all(p in sh[0] for p in SHADOW_PARTS))
        check("shadow_record_%s" % side, ok, "one '%s: trial_shadow' line, %s..., with %s: %s" % (
            side, SHADOW_HEAD.strip(), "; ".join(SHADOW_PARTS), "yes" if ok else "no (%d line(s))" % len(sh)))
        bf = [l for l in blines if l.startswith(side + ": trial_build_files=")]
        check("shadow_build_files_%s" % side, len(bf) == 1 and bf[0].startswith(side + ": trial_build_files=same "),
              "the record's %s: trial_build_files line(s): %s" % (side, bf))
    rc, out = run([sys.executable, "-I", "-B", NOFIELD2] + inputs,
                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME})
    last = [l for l in out.decode("utf-8", "replace").split("\n") if l.startswith("nofield2_q4b=")]
    check("nofield2", rc == 0 and len(last) == 1 and last[0].startswith("nofield2_q4b=PASS (8 of 8 pairs PASS)"),
          "no field 2 of the 16 shadow files in the %d inputs: %s" % (len(inputs), last))

    # data: the kernel log during the block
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

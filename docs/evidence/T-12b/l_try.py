#!/usr/bin/env python3
"""l_try.py: throwaway, not product code (T-12b step 14h; NEXT 129 item 1; R407 item 3). The helper of
docs/evidence/T-12b/try-t12b-l.sh, the builder's try of block L in the sandbox. Nothing here is a QNX program, a QEMU
or a copy of one; every file it writes is made-up data in a run's shape.
  qemu-run ARGS...   the stand-in for host/qemu-run.sh (the try commits a two-line host/qemu-run.sh that runs this
                     mode in its trial clone only). Run in a clone, with host/qemu-run.sh's arguments: it checks them
                     as host/qemu-run.sh does (--mode, --accel, --runs-dir the card's runs folder from locks/card,
                     --suite, --timeout) and that they are the Makefile's for lab or matrix-reference, then writes
                     <runs-dir>/<suite>-<UTC>/ with the file names and layout of the latest committed run of that suite
                     (R407 item 3: docs/evidence/T-04d/runs/lab-20261119T173829Z or
                     matrix-reference-20261119T175128Z, as git ls-files lists them in the clone) and made-up content:
                     commands.txt naming CRASHLAB_MAKE_CMD and the arguments; deploy-manifest.txt the clone's
                     build/deploy-manifest.txt and deploy-manifest.sha256 its hash; result.txt status=COMPLETE;
                     ktrace.txt in host/serial_dump.py's form for the manifest's ktrace_rows, each ktrace/<row>.kev
                     made-up bytes that its line names (match=yes usable=yes), overall=OK; serial.log one stand-in line
                     and the committed run's TEST and TESTS lines; the other files one made-up line each. The raw serial
                     log goes to build/run/<id>/serial.log, as host/qemu-run.sh keeps it.
  traceprinter -f KEV -o TXT   the stand-in for the SDP's traceprinter: TXT holds two made-up lines naming KEV's
                     sha256 and size.
  decode RUN_DIR OUT [--drop ROW]   writes OUT, a decode record in the Makefile's ktrace-decode form for the run folder
                     RUN_DIR's ktrace.txt rows (made-up text hashes), for the readout's green path on a committed run;
                     --drop leaves one row out (a red).
  plant SRC_RUN DST_RUNS KIND   copies the run folder SRC_RUN into DST_RUNS/<its name> and plants KIND in the copy:
                     no_test (row C3's TEST line removed and the TESTS line counted again), malformed (row C4's reason
                     gains a trace_malformed reason), inconclusive (row C1 INCONCLUSIVE, the TESTS line counted again),
                     differs (row C2 FAIL, counted again), result (result.txt's status=INCONCLUSIVE), tests_line (the
                     TESTS line's total one more), none (a plain copy).
stdlib only; no network; writes only where its arguments say. Exit 0 on success, 1 on a refused argument, 2 on misuse.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time

ME = "stand-in (T-12b step 14h try, not the lab's runner, not QEMU)"
LATEST = {"lab": "docs/evidence/T-04d/runs/lab-20261119T173829Z",
          "matrix-reference": "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"}
MAKE_CMD = {"lab": "make lab", "matrix-reference": "make matrix CTRL=target/controllers/reference.c NAME=reference"}


def die(msg, code=1):
    sys.stderr.write("l_try: %s\n" % msg)
    sys.exit(code)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())


def qemu_run(argv):
    a = {}
    while argv:
        if len(argv) < 2 or argv[0] not in ("--mode", "--accel", "--suite", "--timeout", "--runs-dir"):
            die("qemu-run: bad arguments %r" % argv)
        a[argv[0]] = argv[1]
        argv = argv[2:]
    card = open("locks/card", encoding="ascii").read().strip()
    suite = a.get("--suite")
    want = {"--mode": "headless", "--accel": "tcg", "--runs-dir": "docs/evidence/%s/runs" % card, "--timeout": "1200"}
    for k, v in want.items():
        if a.get(k) != v:
            die("qemu-run: %s is %r, the Makefile gives %r" % (k, a.get(k), v))
    if suite not in LATEST:
        die("qemu-run: --suite %r is neither lab nor matrix-reference" % suite)
    if os.environ.get("CRASHLAB_MAKE_CMD") != MAKE_CMD[suite]:
        die("qemu-run: CRASHLAB_MAKE_CMD is %r, the Makefile's is %r" % (os.environ.get("CRASHLAB_MAKE_CMD"),
                                                                       MAKE_CMD[suite]))
    names = subprocess.run(["/usr/bin/git", "ls-files", "--", LATEST[suite]], capture_output=True, text=True,
                           check=True, stdin=subprocess.DEVNULL).stdout.split()
    rel = sorted(os.path.relpath(n, LATEST[suite]) for n in names)
    if not rel:
        die("qemu-run: no committed files under %s" % LATEST[suite])
    rid = "%s-%s" % (suite, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    run = os.path.join(a["--runs-dir"], rid)
    if os.path.exists(run):
        die("qemu-run: %s exists" % run)
    with open("build/deploy-manifest.txt", "rb") as f:
        man = f.read()
    rows = re.search(rb"(?m)^ktrace_rows=(.*)$", man).group(1).decode().split()
    with open(os.path.join(LATEST[suite], "serial.log"), "rb") as f:
        tl = [l.rstrip("\r") for l in f.read().decode("latin-1").split("\n") if re.match(r"^TESTS? ", l)]
    serial = "stand-in serial log (made-up content), %s\r\n" % ME + "".join(l + "\r\n" for l in tl)
    kev = {r: ("made-up kernel trace bytes of row %s, %s\n" % (r, ME)).encode() * 64 for r in rows}
    files = {
        "commands.txt": "make: %s\nqemu-run: host/qemu-run.sh %s\nqemu: none (%s)\n" % (
            os.environ["CRASHLAB_MAKE_CMD"], " ".join("%s %s" % (k, a[k]) for k in
                                                      ("--mode", "--accel", "--runs-dir", "--suite", "--timeout")), ME),
        "deploy-manifest.txt": man,
        "deploy-manifest.sha256": sha(man) + "\n",
        "result.txt": "status=COMPLETE\nreason=%s\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\n" % ME,
        "ktrace.txt": "ktrace_rows=%s\n" % " ".join(rows) + "".join(
            "row=%s state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s dump_bytes=%d dump_sha256=%s match=yes "
            "usable=yes\n" % (r, len(kev[r]), sha(kev[r]), len(kev[r]), sha(kev[r])) for r in rows) + "overall=OK\n",
        "serial.log": serial,
        "serial-raw.sha256": sha(serial.encode()) + "  raw serial log, kept at build/run/\n",
    }
    for r in rows:
        files["ktrace/%s.kev" % r] = kev[r]
    for n in rel:
        if n.startswith("ktrace/") and n not in files:
            continue   # the committed run's own traced rows; this run's are the manifest's
        files.setdefault(n, "made-up %s of %s, %s\n" % (n, rid, ME))
    for n, data in files.items():
        write(os.path.join(run, n), data)
    write(os.path.join("build", "run", rid, "serial.log"), serial)
    print("qemu-run: %s: run %s written (%d files: the committed run's names %s)" % (ME, rid, len(files),
                                                                                    LATEST[suite]))
    print("qemu-run: status=COMPLETE")
    return 0


def traceprinter(argv):
    if len(argv) != 4 or argv[0] != "-f" or argv[2] != "-o":
        die("traceprinter: usage -f KEV -o TXT")
    with open(argv[1], "rb") as f:
        b = f.read()
    write(argv[3], "made-up trace text, %s\nkev sha256 %s bytes %d\n" % (ME.replace("lab's runner", "traceprinter"),
                                                                        sha(b), len(b)))
    print("stand-in traceprinter")
    return 0


def decode(argv):
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--drop"):
        die("decode: usage RUN_DIR OUT [--drop ROW]", 2)
    run, out = argv[0], argv[1]
    drop = argv[3] if len(argv) == 4 else None
    kt = open(os.path.join(run, "ktrace.txt"), encoding="ascii").read()
    rows = [r for r in re.findall(r"(?m)^row=(\S+) .* match=yes .*$", kt) if r != drop]
    lines = ["run=%s" % os.path.basename(os.path.normpath(run)), "traceprinter=<stand-in>",
             "traceprinter_sha256=%s" % sha(ME.encode())]
    for r in rows:
        t = sha(("made-up text of %s" % r).encode())
        lines += ["row=%s usable=yes" % r, "kev=%s/ktrace/%s.kev" % (run, r),
                  "text=build/ktrace/x/%s.txt text_bytes=64 text_sha256=%s second_pass=identical" % (r, t)]
    write(out, "\n".join(lines) + "\n")
    print("decode record %s rows %s" % (out, " ".join(rows)))
    return 0


def recount(lines):
    got = [re.match(r"^TEST \S+ (PASS|FAIL|INCONCLUSIVE)", l) for l in lines]
    n = [sum(1 for m in got if m and m.group(1) == k) for k in ("PASS", "FAIL", "INCONCLUSIVE")]
    return ["TESTS total=%d pass=%d fail=%d inconclusive=%d" % ((sum(n),) + tuple(n)) if l.startswith("TESTS ") else l
            for l in lines]


def plant(argv):
    if len(argv) != 3:
        die("plant: usage SRC_RUN DST_RUNS KIND", 2)
    src, dst_runs, kind = argv
    dst = os.path.join(dst_runs, os.path.basename(os.path.normpath(src)))
    if os.path.exists(dst):
        die("plant: %s exists" % dst)
    shutil.copytree(src, dst)
    p = os.path.join(dst, "serial.log")
    lines = open(p, "rb").read().decode("latin-1").split("\n")
    eol = [l.endswith("\r") for l in lines]
    lines = [l.rstrip("\r") for l in lines]

    def sub(pattern, repl, again=True):
        nonlocal lines
        hits = [i for i, l in enumerate(lines) if re.match(pattern, l)]
        if len(hits) != 1:
            die("plant %s: %r matches %d lines" % (kind, pattern, len(hits)))
        i = hits[0]
        if repl is None:
            del lines[i]
            del eol[i]
        else:
            lines[i] = re.sub(pattern, repl, lines[i])
        if again:
            lines = recount(lines)
    if kind == "no_test":
        sub(r"^TEST C3 ", None)
    elif kind == "malformed":
        sub(r"^(TEST C4 PASS .*)$", r"\1 c4_trace_malformed_line_9", again=False)
    elif kind == "inconclusive":
        sub(r"^TEST C1 PASS ", "TEST C1 INCONCLUSIVE ")
    elif kind == "differs":
        sub(r"^TEST C2 PASS ", "TEST C2 FAIL ")
    elif kind == "tests_line":
        sub(r"^TESTS total=(\d+) ", lambda m: "TESTS total=%d " % (int(m.group(1)) + 1), again=False)
    elif kind == "result":
        r = os.path.join(dst, "result.txt")
        t = open(r, encoding="ascii").read()
        if t.count("status=COMPLETE\n") != 1:
            die("plant result: no single status=COMPLETE line")
        write(r, t.replace("status=COMPLETE\n", "status=INCONCLUSIVE\n"))
    elif kind != "none":
        die("plant: unknown kind %s" % kind, 2)
    write(p, "\n".join(l + ("\r" if e else "") for l, e in zip(lines, eol)))
    print("planted %s in %s" % (kind, dst))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        die("usage: l_try.py qemu-run|traceprinter|decode|plant ...", 2)
    fn = {"qemu-run": qemu_run, "traceprinter": traceprinter, "decode": decode, "plant": plant}.get(sys.argv[1])
    if fn is None:
        die("unknown mode %s" % sys.argv[1], 2)
    sys.exit(fn(sys.argv[2:]))

#!/usr/bin/env python3
"""throwaway, not product code (SP-02 scope 1, E5d). NEXT 60 step 1: E5d's records into
docs/evidence/SP-02/e5d/records/, made as docs/evidence/S-02/e5c/records_c.py (57b01a4) made stop Q4c's; only the
runs, the block log and the output folder change, and the build's files are not copied again.

Copies, byte for byte: each boot's run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt (from the six run
folders under ~/s02-scratch/q4c/runs/, into records/<run folder>/), and the block's log and guard record
(build/run-block/<block sha256>-20261201T195652Z{.log,-guard.txt}). The build record, the clone's deploy manifest and
the eight non-empty step logs are stop Q4c's (the image was reused, plan 2.1) and are already committed under
docs/evidence/S-02/e5c/records/: this script only shows each committed copy is byte for byte its source today, and
stops if one is not. It refuses an empty source and a source that holds the home folder's path. Every file it writes
is checked first to hold neither the home folder's path nor the login name as a whole word (read at run time), and
(R312) no text in the form of a shadow field 2 (@S@ and 8 or more base64 characters). As data: the count of lines
naming a shadow user (rootish, ctl_user) in each serial log. No serial log, image or binary is copied. Writes
records/<run folder>/serial-excerpt.txt per boot: the serial log's SHA-256 and size (checked against run.txt), then
every line outside the od dumps of the binaries and the kernel-trace dumps, numbered as in the log, a trailing CR
removed; each dump is one line naming its range. Read only but for docs/evidence/SP-02/e5d/records/; no QEMU, no
network, no AI; stdlib only. Refuses to overwrite.
Usage (repository root): python3 -I -B docs/evidence/SP-02/e5d/records_d.py
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~").rstrip("/")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
S = os.path.join(HOME, "s02-scratch", "q4c")
RUNS = ["e5o-20261201T195652Z", "e5o-20261201T195752Z", "e5o-20261201T195853Z", "e5o-20261201T195954Z",
        "e5o-20261201T200054Z", "e5o-20261201T200156Z"]
BLOCK = "build/run-block/bd2b9671a336e3a6cdf08d18326c8ae2b152562da464cf394d00e037dcde3ba7-20261201T195652Z"
OUT = "docs/evidence/SP-02/e5d/records"
Q4C = "docs/evidence/S-02/e5c/records"
RECORDS = ["build-q4c.txt", "clone-deploy-manifest.txt"]
STEPS = ["make-target", "make-matrix-ctl", "make-image", "mkqnximage-trial", "mkqnximage-e5c",
         "dumpifs-list-clone", "dumpifs-list-trial", "dumpifs-list-e5c"]
TILDE_OK = ("make-image.txt", "mkqnximage-trial.txt", "mkqnximage-e5c.txt")
FIELD2 = re.compile(rb"@S@[A-Za-z0-9+/]{8,}")
USERS = re.compile(rb"(?<![A-Za-z0-9_])(rootish|ctl_user)(?![A-Za-z0-9_])")


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sources():
    out = []
    for run in RUNS:
        for n in ("run.txt", "qemu-line.txt", "ref-qemu.txt", "qemu-word-diff.txt"):
            out.append((os.path.join(S, "runs", run, n), "%s/%s" % (run, n)))
    out += [(BLOCK + ".log", "run-block.log"), (BLOCK + "-guard.txt", "run-block-guard.txt")]
    return out


def committed(home_b):
    """Stop Q4c's build files: each committed copy under Q4C is byte for byte its source today (the home folder
    written as ~ in the three step logs where stop Q4c's copy did so). Returns the names that are not."""
    bad = []
    for n in RECORDS + ["build-q4c-logs/%s.txt" % st for st in STEPS]:
        src = os.path.join(S, "records", n)
        try:
            b = open(src, "rb").read()
            c = open(os.path.join(Q4C, n), "rb").read()
        except OSError as e:
            print("records_d: %s: %s" % (n, e.strerror))
            bad.append(n)
            continue
        swapped = os.path.basename(n) in TILDE_OK and home_b in b
        same = (b.replace(home_b, b"~") if swapped else b) == c and len(b) > 0
        print("data: stop Q4c's %s: source sha256=%s bytes=%d; committed %s/%s sha256=%s; the same%s: %s" % (
            n, sha(b), len(b), Q4C, n, sha(c), " (the home folder as ~)" if swapped else "", "yes" if same else "NO"))
        if not same:
            bad.append(n)
    return bad


def excerpt(run, serial, want):
    ex = ["serial-excerpt: ~/s02-scratch/q4c/runs/%s/serial.log sha256=%s bytes=%d (run.txt: %s, %s)" % (
        run, sha(serial), len(serial), want["serial_sha256"], want["serial_bytes"]),
        "every line outside the od dumps of the binaries and the kernel-trace dumps, numbered as in the log, a "
        "trailing CR removed (made by SP-02/e5d/records_d.py)"]
    text = serial.decode("latin-1").split("\n")
    if text and text[-1] == "":
        text.pop()
    dump = None
    for n, raw in enumerate(text, 1):
        line = raw[:-1] if raw.endswith("\r") else raw
        m = re.match(r"^=== CRASHLAB (DUMP|KDUMP) BEGIN (\S+) (\d+)$", line)
        if dump is None and m:
            dump = (m.group(1), m.group(2), n)
            continue
        if dump is not None:
            if line == "=== CRASHLAB %s END %s" % (dump[0], dump[1]):
                ex.append("%6d-%d: [the %s of %s, %d lines, BEGIN and END included: left out]" % (
                    dump[2], n, "od dump" if dump[0] == "DUMP" else "kernel-trace dump", dump[1], n - dump[2] + 1))
                dump = None
            continue
        ex.append("%6d: %s" % (n, line))
    if dump is not None:
        ex.append("[the %s of %s from line %d never ended]" % dump)
    return ("\n".join(ex) + "\n").encode("latin-1")


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("records_d: script sha256=%s; HOME written as ~" % sha(me))
    if not os.path.isfile("docs/evidence/SP-02/e5d/records_d.py"):
        print("records_d: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("records_d: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    home_b = os.fsencode(HOME)
    login_re = re.compile(rb"(?<![A-Za-z0-9_])" + re.escape(os.fsencode(LOGIN)) + rb"(?![A-Za-z0-9_])")
    writes, notes = {}, {}
    for src, name in sources():
        try:
            with open(src, "rb") as f:
                b = f.read()
        except OSError as e:
            print("records_d: STOPPED: %s: %s" % (t(src), e.strerror))
            return 1
        if not b:
            print("records_d: STOPPED: %s is empty" % t(src))
            return 1
        if home_b in b:
            if os.path.basename(name) not in TILDE_OK:
                print("records_d: STOPPED: %s holds the home folder's path" % t(src))
                return 1
            notes[name] = "source sha256=%s bytes=%d; the home folder written as ~ %d time(s)" % (
                sha(b), len(b), b.count(home_b))
            b = b.replace(home_b, b"~")
        writes[name] = (src, b)
    bad = committed(home_b)
    if bad:
        print("records_d: STOPPED: stop Q4c's committed copy is not its source today: %s" % " ".join(bad))
        return 1
    for run in RUNS:
        serial = open(os.path.join(S, "runs", run, "serial.log"), "rb").read()
        runtxt = writes["%s/run.txt" % run][1].decode()
        want = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"^serial_(sha256|bytes)=", l))
        if want.get("serial_sha256") != sha(serial) or want.get("serial_bytes") != str(len(serial)):
            print("records_d: STOPPED: %s's serial.log is not the file run.txt records" % run)
            return 1
        print("data: %s serial.log lines naming a shadow user (rootish, ctl_user, as whole words): %d" % (
            run, len([l for l in serial.split(b"\n") if USERS.search(l)])))
        writes["%s/serial-excerpt.txt" % run] = ("(made from %s/serial.log)" % t(os.path.join(S, "runs", run)),
                                                 excerpt(run, serial, want))
    bad = [n for n, (_, b) in writes.items() if home_b in b or login_re.search(b)]
    if bad:
        print("records_d: STOPPED: would write the home folder's path or the login name in: %s" % " ".join(bad))
        return 1
    f2 = [n for n, (_, b) in writes.items() if FIELD2.search(b)]
    if f2:
        print("records_d: STOPPED: would write text in a shadow field 2's form in: %s" % " ".join(f2))
        return 1
    print("records_d: every file to be written holds neither the home folder's path nor the login name as a whole "
          "word, nor text in a shadow field 2's form (%d files)" % len(writes))
    os.mkdir(OUT)
    for name, (src, b) in writes.items():
        d = os.path.dirname(os.path.join(OUT, name))
        if not os.path.isdir(d):
            os.makedirs(d)
        with open(os.path.join(OUT, name), "xb") as f:
            f.write(b)
        print("%s %s -> %s/%s sha256=%s bytes=%d%s" % (
            "wrote" if name.endswith("serial-excerpt.txt") else "copied", t(src), OUT, name, sha(b), len(b),
            "; lines=%d" % b.count(b"\n") if name.endswith("serial-excerpt.txt") else
            ("; " + notes[name]) if name in notes else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

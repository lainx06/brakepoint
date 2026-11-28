#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186). NEXT 46 step 2: E2q's records into docs/evidence/S-02/e2/records-q/.

Copies, byte for byte: each boot's run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt (from
~/s02-scratch/q2/runs/e2-hang-20261128T231242Z and e2-crash-20261128T231526Z, into records-q/e2-hang/ and
records-q/e2-crash/); the build record and the two deploy manifests (~/s02-scratch/q2/records/); the six make step logs
(~/s02-scratch/q2/records/build-q2-logs/make-{target,matrix-ctl,image}-{hang,crash}.txt, into records-q/build-q2-logs/;
the four clone and checkout step logs are empty and are only listed); and the block's log and guard record
(build/run-block/<block sha256>-20261128T231242Z{.log,-guard.txt}). It refuses an empty source, and a source that holds
the home folder's path, but for the two make-image step logs, where mkqnximage prints its repository path: there the
home folder is written as ~ (as data, str.replace), and the record names the source's own SHA-256 and size and the
count replaced. Every file it writes is checked first to hold neither the home folder's path nor the login name as a
whole word (read at run time). No serial log, image, .kev or binary is copied (card scope 3). Writes
records-q/<ctrl>/serial-excerpt.txt per boot: the serial log's SHA-256 and size (checked against run.txt), then every
line outside the od dumps of the binaries and the kernel-trace dump, numbered as in the log, a trailing CR removed;
each dump is one line naming its range. Read only but for docs/evidence/S-02/e2/records-q/; no QEMU, no network, no
AI; stdlib only. Refuses to overwrite.
Usage (repository root): python3 -I -B docs/evidence/S-02/e2/records-q.py
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~").rstrip("/")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
S = os.path.join(HOME, "s02-scratch", "q2")
RUNS = (("e2-hang", "e2-hang-20261128T231242Z"), ("e2-crash", "e2-crash-20261128T231526Z"))
BLOCK = "build/run-block/76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f-20261128T231242Z"
OUT = "docs/evidence/S-02/e2/records-q"
TILDE_OK = ("make-image-hang.txt", "make-image-crash.txt")


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sources():
    out = []
    for ctrl, run in RUNS:
        for n in ("run.txt", "qemu-line.txt", "ref-qemu.txt", "qemu-word-diff.txt"):
            out.append((os.path.join(S, "runs", run, n), "%s/%s" % (ctrl, n)))
    for n in ("build-q2.txt", "e2-hang-deploy-manifest.txt", "e2-crash-deploy-manifest.txt"):
        out.append((os.path.join(S, "records", n), n))
    for step in ("target", "matrix-ctl", "image"):
        for ctrl in ("hang", "crash"):
            n = "make-%s-%s.txt" % (step, ctrl)
            out.append((os.path.join(S, "records", "build-q2-logs", n), "build-q2-logs/" + n))
    out += [(BLOCK + ".log", "run-block.log"), (BLOCK + "-guard.txt", "run-block-guard.txt")]
    return out


def excerpt(ctrl, run, serial, want):
    ex = ["serial-excerpt: ~/s02-scratch/q2/runs/%s/serial.log sha256=%s bytes=%d (run.txt: %s, %s)" % (
        run, sha(serial), len(serial), want["serial_sha256"], want["serial_bytes"]),
        "every line outside the od dumps of the binaries and the kernel-trace dump, numbered as in the log, a "
        "trailing CR removed (made by e2/records-q.py)"]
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
    print("records-q: script sha256=%s; HOME written as ~" % sha(me))
    if not os.path.isfile("docs/evidence/S-02/e2/records-q.py"):
        print("records-q: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("records-q: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    home_b = os.fsencode(HOME)
    login_re = re.compile(rb"(?<![A-Za-z0-9_])" + re.escape(os.fsencode(LOGIN)) + rb"(?![A-Za-z0-9_])")
    writes, notes = {}, {}
    for src, name in sources():
        try:
            with open(src, "rb") as f:
                b = f.read()
        except OSError as e:
            print("records-q: STOPPED: %s: %s" % (t(src), e.strerror))
            return 1
        if not b:
            print("records-q: STOPPED: %s is empty" % t(src))
            return 1
        if home_b in b:
            if os.path.basename(name) not in TILDE_OK:
                print("records-q: STOPPED: %s holds the home folder's path" % t(src))
                return 1
            notes[name] = "source sha256=%s bytes=%d; the home folder written as ~ %d time(s)" % (
                sha(b), len(b), b.count(home_b))
            b = b.replace(home_b, b"~")
        writes[name] = (src, b)
    print("data: the empty step logs, not copied: %s" % " ".join(
        "%s(%d bytes)" % (f, os.path.getsize(os.path.join(S, "records", "build-q2-logs", f))) for f in sorted(
            os.listdir(os.path.join(S, "records", "build-q2-logs"))) if not f.startswith("make-")))
    for ctrl, run in RUNS:
        serial = open(os.path.join(S, "runs", run, "serial.log"), "rb").read()
        runtxt = writes["%s/run.txt" % ctrl][1].decode()
        want = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"^serial_(sha256|bytes)=", l))
        if want.get("serial_sha256") != sha(serial) or want.get("serial_bytes") != str(len(serial)):
            print("records-q: STOPPED: %s's serial.log is not the file run.txt records" % run)
            return 1
        writes["%s/serial-excerpt.txt" % ctrl] = ("(made from %s/serial.log)" % t(os.path.join(S, "runs", run)),
                                                  excerpt(ctrl, run, serial, want))
    bad = [n for n, (_, b) in writes.items() if home_b in b or login_re.search(b)]
    if bad:
        print("records-q: STOPPED: would write the home folder's path or the login name in: %s" % " ".join(bad))
        return 1
    print("records-q: every file to be written holds neither the home folder's path nor the login name as a whole "
          "word (%d files)" % len(writes))
    os.mkdir(OUT)
    for name, (src, b) in writes.items():
        d = os.path.dirname(os.path.join(OUT, name))
        if not os.path.isdir(d):
            os.mkdir(d)
        with open(os.path.join(OUT, name), "xb") as f:
            f.write(b)
        print("%s %s -> %s/%s sha256=%s bytes=%d%s" % (
            "wrote" if name.endswith("serial-excerpt.txt") else "copied", t(src), OUT, name, sha(b), len(b),
            "; lines=%d" % b.count(b"\n") if name.endswith("serial-excerpt.txt") else
            ("; " + notes[name]) if name in notes else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

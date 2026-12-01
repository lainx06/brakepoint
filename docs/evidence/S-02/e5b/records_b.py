#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). NEXT 54 step 2: the Q4b records into docs/evidence/S-02/e5b/records/,
made as e5/records_a.py (e70a96fd..., 7857f7d) made E5 (a)'s; only the runs, the build's files, the block log and the
output folder change.

Copies, byte for byte: each boot's run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt (from the ten run
folders under ~/s02-scratch/q4b/runs/, into records/<run folder>/); the build record, the two clones' deploy manifests
and the two trial records (~/s02-scratch/q4b/records/); the twenty step logs that are not empty
(~/s02-scratch/q4b/records/build-q4b-logs/, ref/ and lb/ included, into records/build-q4b-logs/; the empty ones,
among them qcc-e5_hog.txt, are only listed); and the block's log and guard record
(build/run-block/<block sha256>-20261201T000558Z{.log,-guard.txt}). It refuses an empty source, and a source that holds
the home folder's path, but for the make-image and mkqnximage step logs, where mkqnximage prints its folder: there the
home folder is written as ~ (as data, str.replace), and the record names the source's own SHA-256 and size and the
count replaced. Every file it writes is checked first to hold neither the home folder's path nor the login name as a
whole word (read at run time), and (R312) no text in the form of a shadow field 2 (@S@ and 8 or more base64
characters). As data: the count of lines naming a shadow user (rootish, ctl_user) in each serial log. No serial log,
image or binary is copied (card scope 3). Writes records/<run folder>/serial-excerpt.txt per boot: the serial log's
SHA-256 and size (checked against run.txt), then every line outside the od dumps of the binaries and the kernel-trace
dumps, numbered as in the log, a trailing CR removed; each dump is one line naming its range. Read only but for
docs/evidence/S-02/e5b/records/; no QEMU, no network, no AI; stdlib only. Refuses to overwrite.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5b/records_b.py
"""

import hashlib
import os
import pwd
import re
import sys

HOME = os.path.expanduser("~").rstrip("/")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
S = os.path.join(HOME, "s02-scratch", "q4b")
RUNS = ["e5ha-20261201T000558Z", "e5hb-20261201T000713Z", "e5ha-20261201T000825Z", "e5hb-20261201T000938Z",
        "e5ha-20261201T001051Z", "e5hb-20261201T001205Z", "e5ha-20261201T001317Z", "e5hb-20261201T001431Z",
        "e5qb-20261201T001544Z", "e5qa-20261201T001657Z"]
BLOCK = "build/run-block/5f76103d118494bfe66c1616bbc2c68a6883b521123635315d062bec08a00a91-20261201T000558Z"
OUT = "docs/evidence/S-02/e5b/records"
RECORDS = ["build-q4b.txt", "clone-ref-deploy-manifest.txt", "clone-lb-deploy-manifest.txt", "trial-ref.txt",
           "trial-lb.txt"]
STEPS = ["make-target-ref", "make-matrix-ctl-ref", "make-image-ref", "make-target-lb", "make-matrix-ctl-lb",
         "make-image-lb", "mkqnximage-e5ha", "mkqnximage-e5hb", "mkqnximage-e5qb", "mkqnximage-e5qa",
         "dumpifs-list-e5ha", "dumpifs-list-e5hb", "dumpifs-list-e5qb", "dumpifs-list-e5qa",
         "ref/mkqnximage-trial", "ref/dumpifs-list-clone", "ref/dumpifs-list-trial",
         "lb/mkqnximage-trial", "lb/dumpifs-list-clone", "lb/dumpifs-list-trial"]
TILDE_OK = ("make-image-ref.txt", "make-image-lb.txt", "mkqnximage-e5ha.txt", "mkqnximage-e5hb.txt",
            "mkqnximage-e5qb.txt", "mkqnximage-e5qa.txt", "mkqnximage-trial.txt")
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
    for n in RECORDS:
        out.append((os.path.join(S, "records", n), n))
    for step in STEPS:
        n = step + ".txt"
        out.append((os.path.join(S, "records", "build-q4b-logs", n), "build-q4b-logs/" + n))
    out += [(BLOCK + ".log", "run-block.log"), (BLOCK + "-guard.txt", "run-block-guard.txt")]
    return out


def excerpt(run, serial, want):
    ex = ["serial-excerpt: ~/s02-scratch/q4b/runs/%s/serial.log sha256=%s bytes=%d (run.txt: %s, %s)" % (
        run, sha(serial), len(serial), want["serial_sha256"], want["serial_bytes"]),
        "every line outside the od dumps of the binaries and the kernel-trace dumps, numbered as in the log, a "
        "trailing CR removed (made by e5b/records_b.py)"]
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
    print("records_b: script sha256=%s; HOME written as ~" % sha(me))
    if not os.path.isfile("docs/evidence/S-02/e5b/records_b.py"):
        print("records_b: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("records_b: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    home_b = os.fsencode(HOME)
    login_re = re.compile(rb"(?<![A-Za-z0-9_])" + re.escape(os.fsencode(LOGIN)) + rb"(?![A-Za-z0-9_])")
    writes, notes = {}, {}
    for src, name in sources():
        try:
            with open(src, "rb") as f:
                b = f.read()
        except OSError as e:
            print("records_b: STOPPED: %s: %s" % (t(src), e.strerror))
            return 1
        if not b:
            print("records_b: STOPPED: %s is empty" % t(src))
            return 1
        if home_b in b:
            if os.path.basename(name) not in TILDE_OK:
                print("records_b: STOPPED: %s holds the home folder's path" % t(src))
                return 1
            notes[name] = "source sha256=%s bytes=%d; the home folder written as ~ %d time(s)" % (
                sha(b), len(b), b.count(home_b))
            b = b.replace(home_b, b"~")
        writes[name] = (src, b)
    logs = os.path.join(S, "records", "build-q4b-logs")
    every = sorted(os.path.relpath(os.path.join(dp, f), logs) for dp, _, fs in os.walk(logs) for f in fs)
    print("data: the step logs not copied: %s" % " ".join(
        "%s(%d bytes)" % (f, os.path.getsize(os.path.join(logs, f))) for f in every
        if f[:-len(".txt")] not in STEPS))
    for run in RUNS:
        serial = open(os.path.join(S, "runs", run, "serial.log"), "rb").read()
        runtxt = writes["%s/run.txt" % run][1].decode()
        want = dict(l.split("=", 1) for l in runtxt.split("\n") if re.match(r"^serial_(sha256|bytes)=", l))
        if want.get("serial_sha256") != sha(serial) or want.get("serial_bytes") != str(len(serial)):
            print("records_b: STOPPED: %s's serial.log is not the file run.txt records" % run)
            return 1
        print("data: %s serial.log lines naming a shadow user (rootish, ctl_user, as whole words): %d" % (
            run, len([l for l in serial.split(b"\n") if USERS.search(l)])))
        writes["%s/serial-excerpt.txt" % run] = ("(made from %s/serial.log)" % t(os.path.join(S, "runs", run)),
                                                 excerpt(run, serial, want))
    bad = [n for n, (_, b) in writes.items() if home_b in b or login_re.search(b)]
    if bad:
        print("records_b: STOPPED: would write the home folder's path or the login name in: %s" % " ".join(bad))
        return 1
    f2 = [n for n, (_, b) in writes.items() if FIELD2.search(b)]
    if f2:
        print("records_b: STOPPED: would write text in a shadow field 2's form in: %s" % " ".join(f2))
        return 1
    print("records_b: every file to be written holds neither the home folder's path nor the login name as a whole "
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
